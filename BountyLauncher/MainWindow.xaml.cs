using System.Windows;
using System.Windows.Controls;\nusing System.IO;\nusing Microsoft.Win32;
using CmlLib.Core;
using CmlLib.Core.Auth;
using CmlLib.Core.ProcessBuilder;

namespace BountyLauncher;

public partial class MainWindow : Window
{
    private MinecraftLauncher? _launcher;
    private bool _busy;

    public MainWindow()
    {
        InitializeComponent();
        Loaded += async (_, _) => await InitializeLauncherAsync();
    }

    private async Task InitializeLauncherAsync()
    {
        RefreshButton.IsEnabled = false;
        try
        {
            StatusText.Text = "Получаем список версий Minecraft...";
            _launcher ??= new MinecraftLauncher();
            var versions = await _launcher.GetAllVersionsAsync();

            VersionBox.Items.Clear();
            foreach (var version in versions)
                VersionBox.Items.Add(version.Name);

            var latestRelease = versions
                .Where(v => string.Equals(
                    v.Type?.ToString(),
                    "release",
                    StringComparison.OrdinalIgnoreCase))
                .OrderByDescending(v => v.ReleaseTime)
                .FirstOrDefault();

            if (latestRelease is not null)
                VersionBox.SelectedItem = latestRelease.Name;
            else if (VersionBox.Items.Count > 0)
                VersionBox.SelectedIndex = 0;

            StatusText.Text = $"Готово. Доступно версий: {VersionBox.Items.Count}.";
        }
        catch (Exception ex)
        {
            StatusText.Text = "Не удалось загрузить версии. Проверь интернет и нажми «Обновить список версий». " + ex.Message;
        }
        finally
        {
            RefreshButton.IsEnabled = true;
        }
    }

    private async void RefreshVersionsButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        await InitializeLauncherAsync();
    }

    private async void LaunchButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;

        var nick = NickBox.Text.Trim();
        var version = VersionBox.SelectedItem?.ToString();
        if (nick.Length is < 3 or > 16 || !nick.All(c => char.IsLetterOrDigit(c) || c == '_'))
        {
            MessageBox.Show("Ник должен содержать 3–16 символов: латинские буквы, цифры или _.", "BL");
            return;
        }

        if (string.IsNullOrWhiteSpace(version) || _launcher is null)
        {
            MessageBox.Show("Сначала дождись загрузки списка версий.", "BL");
            return;
        }

        _busy = true;
        LaunchButton.IsEnabled = false;
        RefreshButton.IsEnabled = false;
        DownloadProgress.Value = 0;

        try
        {
            StatusText.Text = $"Подготовка Minecraft {version}...";
            _launcher.FileProgressChanged += Launcher_FileProgressChanged;
            await _launcher.InstallAsync(version);

            var ramText = (RamBox.SelectedItem as ComboBoxItem)?.Content?.ToString() ?? "2048 MB";
            var ram = int.Parse(ramText.Split(' ')[0]);
            var options = new MLaunchOption
            {
                Session = MSession.CreateOfflineSession(nick),
                MaximumRamMb = ram
            };

            StatusText.Text = "Запускаем Minecraft...";
            var process = await _launcher.BuildProcessAsync(version, options);
            process.Start();
            StatusText.Text = "Minecraft запущен. Приятной игры!";
        }
        catch (Exception ex)
        {
            StatusText.Text = "Ошибка запуска.";
            MessageBox.Show(ex.ToString(), "Не удалось запустить Minecraft");
        }
        finally
        {
            if (_launcher is not null)
                _launcher.FileProgressChanged -= Launcher_FileProgressChanged;

            LaunchButton.IsEnabled = true;
            RefreshButton.IsEnabled = true;
            _busy = false;
        }
    }


    private string GetModsFolder()
    {
        var folder = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
            ".minecraft", "mods");
        Directory.CreateDirectory(folder);
        return folder;
    }

    private void ImportModButton_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFileDialog
        {
            Title = "Выбери мод Minecraft Java",
            Filter = "Java-моды (*.jar)|*.jar|Все файлы (*.*)|*.*",
            Multiselect = true
        };
        if (dialog.ShowDialog() != true) return;

        try
        {
            var modsFolder = GetModsFolder();
            var copied = 0;
            foreach (var file in dialog.FileNames)
            {
                var destination = Path.Combine(modsFolder, Path.GetFileName(file));
                File.Copy(file, destination, true);
                copied++;
            }
            StatusText.Text = $"Добавлено файлов: {copied}. Папка: {modsFolder}";
            MessageBox.Show($"Добавлено файлов: {copied}\\n\\nДля запуска модов установи совместимый Forge, Fabric или NeoForge и выбери соответствующий профиль.", "BL — Моды");
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "Не удалось импортировать мод");
        }
    }

    private void OpenModsFolderButton_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            var folder = GetModsFolder();
            System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo
            {
                FileName = "explorer.exe",
                Arguments = $"\\"{folder}\\"",
                UseShellExecute = true
            });
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "BL");
        }
    }

    private void Launcher_FileProgressChanged(object? sender, CmlLib.Core.Installers.InstallerProgressChangedEventArgs e)
    {
        Dispatcher.Invoke(() =>
        {
            StatusText.Text = $"{e.Name} ({e.ProgressedTasks}/{e.TotalTasks})";
            DownloadProgress.Value = e.TotalTasks > 0
                ? e.ProgressedTasks * 100.0 / e.TotalTasks
                : 0;
        });
    }
}
