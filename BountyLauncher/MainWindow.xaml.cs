using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using Microsoft.Win32;
using CmlLib.Core;
using CmlLib.Core.Auth;
using CmlLib.Core.ProcessBuilder;

namespace BountyLauncher;

public partial class MainWindow : Window
{
    private MinecraftLauncher? _launcher;
    private bool _busy;
    private readonly string _gameDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), ".minecraft");
    private string ModsFolder => Path.Combine(_gameDir, "mods");
    private string PacksFolder => Path.Combine(_gameDir, "resourcepacks");
    private string ConfigFolder => Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "BL-Launcher");
    private string ServersFile => Path.Combine(ConfigFolder, "servers.json");
    private string HudFile => Path.Combine(ConfigFolder, "hud.json");

    public MainWindow()
    {
        InitializeComponent();
        Directory.CreateDirectory(ConfigFolder);
        HudScaleSlider.ValueChanged += (_, _) => HudScaleText.Text = $"{HudScaleSlider.Value:0}%";
        Loaded += async (_, _) => { LoadServers(); LoadHud(); RefreshModLists(); await InitializeLauncherAsync(); };
    }

    private async Task InitializeLauncherAsync()
    {
        RefreshButton.IsEnabled = false;
        try
        {
            StatusText.Text = "Получаем каталог версий Minecraft...";
            _launcher ??= new MinecraftLauncher();
            var versions = await _launcher.GetAllVersionsAsync();
            VersionBox.Items.Clear();
            foreach (var version in versions.OrderByDescending(v => v.ReleaseTime))
                VersionBox.Items.Add(version.Name);
            var latest = versions.Where(v => string.Equals(v.Type?.ToString(), "release", StringComparison.OrdinalIgnoreCase))
                .OrderByDescending(v => v.ReleaseTime).FirstOrDefault();
            if (latest != null) VersionBox.SelectedItem = latest.Name;
            else if (VersionBox.Items.Count > 0) VersionBox.SelectedIndex = 0;
            StatusText.Text = $"Каталог загружен. Доступно версий: {VersionBox.Items.Count}.";
        }
        catch (Exception ex) { StatusText.Text = "Не удалось получить версии. Проверь интернет. " + ex.Message; }
        finally { RefreshButton.IsEnabled = true; }
    }

    private async void RefreshVersionsButton_Click(object sender, RoutedEventArgs e)
    {
        if (!_busy) await InitializeLauncherAsync();
    }

    private async void LaunchButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        var nick = NickBox.Text.Trim();
        var version = VersionBox.SelectedItem?.ToString();
        if (nick.Length is < 3 or > 16 || !nick.All(c => char.IsLetterOrDigit(c) || c == '_'))
        { MessageBox.Show("Ник: 3–16 символов, латинские буквы, цифры или _.", "BL-Launcher"); return; }
        if (string.IsNullOrWhiteSpace(version) || _launcher is null)
        { MessageBox.Show("Сначала загрузи список версий.", "BL-Launcher"); return; }

        _busy = true; LaunchButton.IsEnabled = false; RefreshButton.IsEnabled = false; DownloadProgress.Value = 0;
        try
        {
            StatusText.Text = $"Установка Minecraft {version}...";
            _launcher.FileProgressChanged += Launcher_FileProgressChanged;
            await _launcher.InstallAsync(version);
            var ramText = (RamBox.SelectedItem as ComboBoxItem)?.Content?.ToString() ?? "2048 MB";
            var ram = int.Parse(ramText.Split(' ')[0]);
            var options = new MLaunchOption { Session = MSession.CreateOfflineSession(nick), MaximumRamMb = ram };
            StatusText.Text = "Запускаем игру...";
            var process = await _launcher.BuildProcessAsync(version, options);
            process.Start();
            StatusText.Text = $"Minecraft {version} запущен.";
        }
        catch (Exception ex) { StatusText.Text = "Ошибка запуска."; MessageBox.Show(ex.ToString(), "BL-Launcher"); }
        finally
        {
            if (_launcher != null) _launcher.FileProgressChanged -= Launcher_FileProgressChanged;
            LaunchButton.IsEnabled = true; RefreshButton.IsEnabled = true; _busy = false;
        }
    }

    private void Launcher_FileProgressChanged(object? sender, CmlLib.Core.Installers.InstallerProgressChangedEventArgs e)
    {
        Dispatcher.Invoke(() => { StatusText.Text = $"{e.Name} ({e.ProgressedTasks}/{e.TotalTasks})"; DownloadProgress.Value = e.TotalTasks > 0 ? e.ProgressedTasks * 100.0 / e.TotalTasks : 0; });
    }

    private void ImportModButton_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFileDialog { Title = "Импорт Java-модов", Filter = "Моды (*.jar)|*.jar", Multiselect = true };
        if (dialog.ShowDialog() != true) return;
        try
        {
            Directory.CreateDirectory(ModsFolder);
            foreach (var file in dialog.FileNames) File.Copy(file, Path.Combine(ModsFolder, Path.GetFileName(file)), true);
            RefreshModLists(); StatusText.Text = $"Импортировано модов: {dialog.FileNames.Length}.";
        }
        catch (Exception ex) { MessageBox.Show(ex.Message, "Ошибка импорта"); }
    }

    private void RemoveModButton_Click(object sender, RoutedEventArgs e)
    {
        if (ModsList.SelectedItem is not string selected) return;
        try { File.Delete(Path.Combine(ModsFolder, selected)); RefreshModLists(); }
        catch (Exception ex) { MessageBox.Show(ex.Message, "BL-Launcher"); }
    }

    private void ImportPackButton_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFileDialog { Title = "Импорт ресурс-пака", Filter = "Архивы ресурсов (*.zip)|*.zip", Multiselect = true };
        if (dialog.ShowDialog() != true) return;
        try
        {
            Directory.CreateDirectory(PacksFolder);
            foreach (var file in dialog.FileNames) File.Copy(file, Path.Combine(PacksFolder, Path.GetFileName(file)), true);
            RefreshModLists(); StatusText.Text = $"Импортировано ресурс-паков: {dialog.FileNames.Length}.";
        }
        catch (Exception ex) { MessageBox.Show(ex.Message, "Ошибка импорта"); }
    }

    private void RefreshModLists()
    {
        Directory.CreateDirectory(ModsFolder); Directory.CreateDirectory(PacksFolder);
        ModsList.ItemsSource = Directory.GetFiles(ModsFolder, "*.jar").Select(Path.GetFileName).Where(x => x != null).ToList();
        PacksList.ItemsSource = Directory.GetFiles(PacksFolder, "*.zip").Select(Path.GetFileName).Where(x => x != null).ToList();
    }

    private void OpenFolder(string folder)
    {
        Directory.CreateDirectory(folder);
        System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo { FileName = "explorer.exe", Arguments = "\"" + folder + "\"", UseShellExecute = true });
    }
    private void OpenModsFolderButton_Click(object sender, RoutedEventArgs e) => OpenFolder(ModsFolder);
    private void OpenPacksFolderButton_Click(object sender, RoutedEventArgs e) => OpenFolder(PacksFolder);
    private void OpenGameFolderButton_Click(object sender, RoutedEventArgs e) => OpenFolder(_gameDir);

    private void LoadServers()
    {
        try
        {
            if (File.Exists(ServersFile))
                ServersList.ItemsSource = JsonSerializer.Deserialize<string[]>(File.ReadAllText(ServersFile)) ?? Array.Empty<string>();
        }
        catch { ServersList.ItemsSource = Array.Empty<string>(); }
    }
    private void SaveServers()
    {
        Directory.CreateDirectory(ConfigFolder);
        File.WriteAllText(ServersFile, JsonSerializer.Serialize(ServersList.Items.Cast<string>().ToArray(), new JsonSerializerOptions { WriteIndented = true }));
    }
    private void AddServerButton_Click(object sender, RoutedEventArgs e)
    {
        var address = ServerAddressBox.Text.Trim();
        if (string.IsNullOrWhiteSpace(address) || address.Contains(' ')) { MessageBox.Show("Введи адрес сервера в формате host или host:port."); return; }
        var values = ServersList.Items.Cast<string>().Append(address).Distinct(StringComparer.OrdinalIgnoreCase).ToArray();
        ServersList.ItemsSource = values; SaveServers(); ServerAddressBox.Clear();
    }
    private void RemoveServerButton_Click(object sender, RoutedEventArgs e)
    {
        if (ServersList.SelectedItem is not string selected) return;
        ServersList.ItemsSource = ServersList.Items.Cast<string>().Where(x => x != selected).ToArray(); SaveServers();
    }

    private void SaveHudButton_Click(object sender, RoutedEventArgs e)
    {
        var config = new { aspect = "4:9", scale = HudScaleSlider.Value, fps = HudFpsCheck.IsChecked == true, coordinates = HudCoordsCheck.IsChecked == true, ping = HudPingCheck.IsChecked == true };
        Directory.CreateDirectory(ConfigFolder);
        File.WriteAllText(HudFile, JsonSerializer.Serialize(config, new JsonSerializerOptions { WriteIndented = true }));
        HudStatusText.Text = "Настройки сохранены. Для отображения HUD в самой игре потребуется BL Client Mod (Fabric/Forge).";
    }
    private void LoadHud()
    {
        try
        {
            if (!File.Exists(HudFile)) return;
            using var doc = JsonDocument.Parse(File.ReadAllText(HudFile));
            var root = doc.RootElement;
            if (root.TryGetProperty("scale", out var scale)) HudScaleSlider.Value = scale.GetDouble();
            if (root.TryGetProperty("fps", out var fps)) HudFpsCheck.IsChecked = fps.GetBoolean();
            if (root.TryGetProperty("coordinates", out var coords)) HudCoordsCheck.IsChecked = coords.GetBoolean();
            if (root.TryGetProperty("ping", out var ping)) HudPingCheck.IsChecked = ping.GetBoolean();
        }
        catch { HudStatusText.Text = "Не удалось прочитать настройки HUD. Будут использованы значения по умолчанию."; }
    }
}