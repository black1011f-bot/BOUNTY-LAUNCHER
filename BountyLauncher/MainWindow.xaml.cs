using System;
using System.IO;
using System.Linq;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Media.Media3D;
using Microsoft.Win32;
using CmlLib.Core;
using CmlLib.Core.Auth;
using CmlLib.Core.Auth.Microsoft;
using CmlLib.Core.ProcessBuilder;

namespace BountyLauncher;

public partial class MainWindow : Window
{
    private MinecraftLauncher? _launcher;
    private JELoginHandler? _loginHandler;
    private MSession? _microsoftSession;
    private bool _busy;
    private CancellationTokenSource? _installCts;

    private readonly string _gameDir = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "BL-Launcher", "game");
    private string ConfigFolder => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "BL-Launcher");
    private string SettingsFile => Path.Combine(ConfigFolder, "settings.json");
    private string SkinFile => Path.Combine(ConfigFolder, "skin.png");
    private string? _savedVersion;

    private sealed class LauncherSettings
    {
        public string Nickname { get; set; } = "Player";
        public string? Version { get; set; }
        public string Ram { get; set; } = "4096 MB";
        public int AccountMode { get; set; }
        public int RenderDistance { get; set; } = 8;
        public int SimulationDistance { get; set; } = 6;
        public int FpsLimit { get; set; } = 60;
        public string GraphicsPreset { get; set; } = "fast";
        public string Clouds { get; set; } = "fast";
        public string Particles { get; set; } = "all";
        public bool SmoothLighting { get; set; } = true;
        public bool EntityShadows { get; set; }
        public bool VSync { get; set; }
    }

    public MainWindow()
    {
        InitializeComponent();
        ShowPage("home");
        Directory.CreateDirectory(ConfigFolder);
        _loginHandler = JELoginHandlerBuilder.BuildDefault();
        LoadSettings();
        RefreshHomeSummary();
        BuildSkinPreview(null);
        Loaded += async (_, _) => await InitializeLauncherAsync();
    }


    private void ShowPage(string page)
    {
        PageHome.Visibility = page == "home" ? Visibility.Visible : Visibility.Collapsed;
        PageVersions.Visibility = page == "versions" ? Visibility.Visible : Visibility.Collapsed;
        PageAccounts.Visibility = page == "accounts" ? Visibility.Visible : Visibility.Collapsed;
        PageSkins.Visibility = page == "skins" ? Visibility.Visible : Visibility.Collapsed;
        PageSettings.Visibility = page == "settings" ? Visibility.Visible : Visibility.Collapsed;
        PagePerformance.Visibility = page == "performance" ? Visibility.Visible : Visibility.Collapsed;
        PageControls.Visibility = page == "controls" ? Visibility.Visible : Visibility.Collapsed;
        PageAbout.Visibility = page == "about" ? Visibility.Visible : Visibility.Collapsed;

        PageTitleText.Text = page switch
        {
            "versions" => "Версии",
            "accounts" => "Аккаунты",
            "skins" => "Скины",
            "settings" => "Настройки",
            "performance" => "Графика и FPS",
            "controls" => "Управление",
            "about" => "О лаунчере",
            _ => "Главная"
        };

        SetNavActive(page);
        if (page == "home") RefreshHomeSummary();
    }

    private void SetNavActive(string page)
    {
        var buttons = new (Button Button, string Page)[]
        {
            (NavHomeButton, "home"),
            (NavVersionsButton, "versions"),
            (NavAccountsButton, "accounts"),
            (NavSkinsButton, "skins"),
            (NavSettingsButton, "settings"),
            (NavPerformanceButton, "performance"),
            (NavControlsButton, "controls"),
            (NavAboutButton, "about")
        };

        foreach (var item in buttons)
        {
            var active = item.Page == page;
            item.Button.Background = new SolidColorBrush(active
                ? Color.FromRgb(43, 50, 61)
                : Color.FromRgb(17, 21, 27));
            item.Button.Foreground = new SolidColorBrush(active
                ? Colors.White
                : Color.FromRgb(154, 164, 178));
        }
    }

    private void RefreshHomeSummary()
    {
        if (SelectedVersionText is not null)
            SelectedVersionText.Text = VersionBox?.SelectedItem?.ToString() ?? "Выбери версию";

        if (HomeAccountSummary is not null)
            HomeAccountSummary.Text = _microsoftSession is not null
                ? "Microsoft • " + _microsoftSession.Username
                : "Офлайн • " + (string.IsNullOrWhiteSpace(NickBox?.Text) ? "Player" : NickBox.Text.Trim());

        if (HomeRamSummary is not null)
            HomeRamSummary.Text = (RamBox?.SelectedItem as ComboBoxItem)?.Content?.ToString() ?? "4096 MB";
    }

    private void VersionBox_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        RefreshHomeSummary();
        if (IsLoaded) SaveSettings();
    }

    private void NavHomeButton_Click(object sender, RoutedEventArgs e) => ShowPage("home");
    private void NavVersionsButton_Click(object sender, RoutedEventArgs e) => ShowPage("versions");
    private void NavAccountsButton_Click(object sender, RoutedEventArgs e) => ShowPage("accounts");
    private void NavSkinsButton_Click(object sender, RoutedEventArgs e) => ShowPage("skins");
    private void NavSettingsButton_Click(object sender, RoutedEventArgs e) => ShowPage("settings");
    private void NavPerformanceButton_Click(object sender, RoutedEventArgs e) => ShowPage("performance");
    private void NavControlsButton_Click(object sender, RoutedEventArgs e) => ShowPage("controls");
    private void NavAboutButton_Click(object sender, RoutedEventArgs e) => ShowPage("about");
    private void GoVersionsButton_Click(object sender, RoutedEventArgs e) => ShowPage("versions");
    private void GoAccountsButton_Click(object sender, RoutedEventArgs e) => ShowPage("accounts");
    private void GoSettingsButton_Click(object sender, RoutedEventArgs e) => ShowPage("settings");

    private static string SelectedValue(ComboBox combo) =>
        (combo.SelectedItem as ComboBoxItem)?.Content?.ToString() ?? string.Empty;

    private static int SelectedNumber(ComboBox combo, int fallback)
    {
        var match = Regex.Match(SelectedValue(combo), @"\d+");
        return match.Success && int.TryParse(match.Value, out var value) ? value : fallback;
    }

    private static void SelectCombo(ComboBox combo, int value)
    {
        var item = combo.Items.OfType<ComboBoxItem>()
            .FirstOrDefault(x => int.TryParse(Regex.Match(x.Content?.ToString() ?? "", @"\d+").Value, out var n) && n == value);
        if (item is not null) combo.SelectedItem = item;
    }

    private static void SelectCombo(ComboBox combo, string value)
    {
        var item = combo.Items.OfType<ComboBoxItem>()
            .FirstOrDefault(x => string.Equals(x.Content?.ToString(), value, StringComparison.OrdinalIgnoreCase));
        if (item is not null) combo.SelectedItem = item;
    }

    private void GameOption_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (IsLoaded) SaveSettings();
    }

    private void GameOption_Toggled(object sender, RoutedEventArgs e)
    {
        if (IsLoaded) SaveSettings();
    }

    private void ApplyGameOptions()
    {
        Directory.CreateDirectory(_gameDir);
        var optionsPath = Path.Combine(_gameDir, "options.txt");
        var values = new System.Collections.Generic.Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        if (File.Exists(optionsPath))
        {
            foreach (var line in File.ReadAllLines(optionsPath))
            {
                var split = line.IndexOf(':');
                if (split > 0) values[line[..split]] = line[(split + 1)..];
            }
        }

        values["renderDistance"] = SelectedNumber(RenderDistanceBox, 8).ToString();
        values["simulationDistance"] = SelectedNumber(SimulationDistanceBox, 6).ToString();
        values["maxFps"] = (SelectedValue(FpsLimitBox) == "Без ограничений" ? 260 : SelectedNumber(FpsLimitBox, 60)).ToString();
        values["graphics"] = SelectedValue(GraphicsPresetBox) == "Красивая" ? "1" : "0";
        values["clouds"] = SelectedValue(CloudsBox) switch { "Выключены" => "0", "Красивые" => "2", _ => "1" };
        values["particles"] = SelectedValue(ParticlesBox) switch { "Минимум" => "2", "Уменьшенные" => "1", _ => "0" };
        values["ao"] = SmoothLightingCheck.IsChecked == true ? "true" : "false";
        values["entityShadows"] = EntityShadowsCheck.IsChecked == true ? "true" : "false";
        values["enableVsync"] = VSyncCheck.IsChecked == true ? "true" : "false";

        var output = values.Select(pair => pair.Key + ":" + pair.Value);
        File.WriteAllLines(optionsPath, output, new UTF8Encoding(false));
    }

    private void ApplyGameOptionsButton_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            SaveSettings();
            ApplyGameOptions();
            StatusText.Text = "Графические настройки записаны в options.txt.";
            MessageBox.Show("Настройки графики применены. Minecraft использует их при следующем запуске.",
                "BL-Launcher", MessageBoxButton.OK, MessageBoxImage.Information);
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "BL-Launcher — настройки графики",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private void OpenOptionsFileButton_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            Directory.CreateDirectory(_gameDir);
            var path = Path.Combine(_gameDir, "options.txt");
            if (!File.Exists(path)) File.WriteAllText(path, "", new UTF8Encoding(false));
            System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo
            {
                FileName = "notepad.exe",
                Arguments = "\"" + path + "\"",
                UseShellExecute = true
            });
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "BL-Launcher", MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private void OpenRepositoryButton_Click(object sender, RoutedEventArgs e) =>
        System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(
            "https://github.com/black1011f-bot/BOUNTY-LAUNCHER/tree/bl-launcher-windows") { UseShellExecute = true });

    private void OpenReleasesButton_Click(object sender, RoutedEventArgs e) =>
        System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(
            "https://github.com/black1011f-bot/BOUNTY-LAUNCHER/releases/tag/bl-launcher-windows") { UseShellExecute = true });

    private void LoadSettings()
    {
        try
        {
            if (!File.Exists(SettingsFile)) return;
            var settings = JsonSerializer.Deserialize<LauncherSettings>(File.ReadAllText(SettingsFile));
            if (settings is null) return;

            NickBox.Text = settings.Nickname;
            _savedVersion = settings.Version;
            AccountModeBox.SelectedIndex = Math.Clamp(settings.AccountMode, 0, 1);
            SelectCombo(RenderDistanceBox, settings.RenderDistance);
            SelectCombo(SimulationDistanceBox, settings.SimulationDistance);
            SelectCombo(FpsLimitBox, settings.FpsLimit >= 260 ? "Без ограничений" : settings.FpsLimit + " FPS");
            SelectCombo(GraphicsPresetBox, settings.GraphicsPreset == "fancy" ? "Красивая" : "Быстрая");
            SelectCombo(CloudsBox, settings.Clouds switch { "off" => "Выключены", "fancy" => "Красивые", _ => "Быстрые" });
            SelectCombo(ParticlesBox, settings.Particles switch { "minimal" => "Минимум", "decreased" => "Уменьшенные", _ => "Все" });
            SmoothLightingCheck.IsChecked = settings.SmoothLighting;
            EntityShadowsCheck.IsChecked = settings.EntityShadows;
            VSyncCheck.IsChecked = settings.VSync;
            for (var i = 0; i < RamBox.Items.Count; i++)
            {
                if (RamBox.Items[i] is ComboBoxItem item &&
                    string.Equals(item.Content?.ToString(), settings.Ram, StringComparison.Ordinal))
                {
                    RamBox.SelectedIndex = i;
                    break;
                }
            }
        }
        catch
        {
            StatusText.Text = "Не удалось прочитать настройки. Используем значения по умолчанию.";
        }
    }

    private void SaveSettings()
    {
        try
        {
            Directory.CreateDirectory(ConfigFolder);
            var settings = new LauncherSettings
            {
                Nickname = NickBox.Text.Trim(),
                Version = VersionBox.SelectedItem?.ToString(),
                Ram = (RamBox.SelectedItem as ComboBoxItem)?.Content?.ToString() ?? "4096 MB",
                AccountMode = AccountModeBox.SelectedIndex,
                RenderDistance = SelectedNumber(RenderDistanceBox, 8),
                SimulationDistance = SelectedNumber(SimulationDistanceBox, 6),
                FpsLimit = SelectedValue(FpsLimitBox) == "Без ограничений" ? 260 : SelectedNumber(FpsLimitBox, 60),
                GraphicsPreset = SelectedValue(GraphicsPresetBox) == "Красивая" ? "fancy" : "fast",
                Clouds = SelectedValue(CloudsBox) switch { "Выключены" => "off", "Красивые" => "fancy", _ => "fast" },
                Particles = SelectedValue(ParticlesBox) switch { "Минимум" => "minimal", "Уменьшенные" => "decreased", _ => "all" },
                SmoothLighting = SmoothLightingCheck.IsChecked == true,
                EntityShadows = EntityShadowsCheck.IsChecked == true,
                VSync = VSyncCheck.IsChecked == true
            };
            File.WriteAllText(SettingsFile,
                JsonSerializer.Serialize(settings, new JsonSerializerOptions { WriteIndented = true }));
        }
        catch (Exception ex)
        {
            StatusText.Text = "Не удалось сохранить настройки: " + ex.Message;
        }
    }

    private async Task InitializeLauncherAsync()
    {
        RefreshButton.IsEnabled = false;
        try
        {
            StatusText.Text = "Получаем официальный каталог версий Minecraft...";
            _launcher ??= new MinecraftLauncher(new MinecraftPath(_gameDir));
            var versions = await _launcher.GetAllVersionsAsync();

            VersionBox.Items.Clear();
            foreach (var version in versions.OrderByDescending(v => v.ReleaseTime))
                VersionBox.Items.Add(version.Name);

            if (!string.IsNullOrWhiteSpace(_savedVersion) &&
                VersionBox.Items.Contains(_savedVersion))
            {
                VersionBox.SelectedItem = _savedVersion;
            }
            else
            {
                var latest = versions
                    .Where(v => string.Equals(v.Type?.ToString(), "release",
                        StringComparison.OrdinalIgnoreCase))
                    .OrderByDescending(v => v.ReleaseTime)
                    .FirstOrDefault();

                if (latest is not null) VersionBox.SelectedItem = latest.Name;
                else if (VersionBox.Items.Count > 0) VersionBox.SelectedIndex = 0;
            }

            StatusText.Text = $"Каталог загружен. Доступно версий: {VersionBox.Items.Count}.";
            RefreshHomeSummary();
            SaveSettings();
            if (File.Exists(SkinFile)) LoadSkinPreview(SkinFile);
        }
        catch (Exception ex)
        {
            StatusText.Text = "Не удалось загрузить версии. Проверь подключение к интернету.";
            MessageBox.Show(ex.Message, "BL-Launcher — ошибка каталога",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
        finally
        {
            RefreshButton.IsEnabled = true;
        }
    }

    private async void RefreshVersionsButton_Click(object sender, RoutedEventArgs e)
    {
        if (!_busy) await InitializeLauncherAsync();
    }

    private void AccountModeBox_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (NickBox is null || AccountModeBox is null) return;
        var microsoftMode = AccountModeBox.SelectedIndex == 1;
        NickBox.IsEnabled = !microsoftMode || _microsoftSession is null;

        if (_microsoftSession is not null)
        {
            NickBox.Text = _microsoftSession.Username;
            NickBox.IsEnabled = false;
            AuthButton.Content = "СМЕНИТЬ АККАУНТ";
            AccountStatusText.Text = "Microsoft: " + _microsoftSession.Username;
        }
        else if (microsoftMode)
        {
            AuthButton.Content = "ВОЙТИ MICROSOFT";
            AccountStatusText.Text = "Требуется вход в Microsoft.";
        }
        else
        {
            AuthButton.Content = "ВОЙТИ ЧЕРЕЗ MICROSOFT";
            AccountStatusText.Text = "Режим: офлайн-профиль";
        }
        RefreshHomeSummary();
    }

    private async void AuthButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;
        AuthButton.IsEnabled = false;
        try
        {
            StatusText.Text = "Открываем безопасный вход Microsoft...";
            _loginHandler ??= JELoginHandlerBuilder.BuildDefault();
            _microsoftSession = await _loginHandler.AuthenticateInteractively();

            AccountModeBox.SelectedIndex = 1;
            NickBox.Text = _microsoftSession.Username;
            NickBox.IsEnabled = false;
            AccountStatusText.Text = "Microsoft: " + _microsoftSession.Username;
            AuthButton.Content = "СМЕНИТЬ АККАУНТ";
            StatusText.Text = "Аккаунт Microsoft подключён.";
            RefreshHomeSummary();
            SaveSettings();

            await TryLoadOfficialSkinAsync(_microsoftSession.UUID);
        }
        catch (Exception ex)
        {
            _microsoftSession = null;
            AccountModeBox.SelectedIndex = 0;
            NickBox.IsEnabled = true;
            AccountStatusText.Text = "Режим: офлайн-профиль";
            StatusText.Text = "Не удалось войти через Microsoft.";
            RefreshHomeSummary();
            MessageBox.Show(ex.Message, "BL-Launcher — вход Microsoft",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
        finally
        {
            AuthButton.IsEnabled = true;
        }
    }

    private async Task TryLoadOfficialSkinAsync(string uuid)
    {
        try
        {
            var cleanUuid = uuid.Replace("-", "");
            using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(12) };
            var profileJson = await http.GetStringAsync(
                $"https://sessionserver.mojang.com/session/minecraft/profile/{cleanUuid}");

            using var profile = JsonDocument.Parse(profileJson);
            var encoded = profile.RootElement.GetProperty("properties")
                .EnumerateArray()
                .First(p => p.GetProperty("name").GetString() == "textures")
                .GetProperty("value").GetString();

            if (string.IsNullOrWhiteSpace(encoded)) return;
            var textureJson = Encoding.UTF8.GetString(Convert.FromBase64String(encoded));
            using var textureDoc = JsonDocument.Parse(textureJson);
            var skinUrl = textureDoc.RootElement.GetProperty("textures")
                .GetProperty("SKIN").GetProperty("url").GetString();

            if (string.IsNullOrWhiteSpace(skinUrl)) return;
            var bytes = await http.GetByteArrayAsync(skinUrl);
            await File.WriteAllBytesAsync(SkinFile, bytes);
            LoadSkinPreview(SkinFile);
        }
        catch
        {
            // Official skin lookup is optional; the launcher remains usable if the profile has no skin.
        }
    }

    private async void LaunchButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy) return;

        var version = VersionBox.SelectedItem?.ToString();
        if (string.IsNullOrWhiteSpace(version) || _launcher is null)
        {
            MessageBox.Show("Сначала загрузи список версий Minecraft.", "BL-Launcher");
            return;
        }

        MSession session;
        if (AccountModeBox.SelectedIndex == 1)
        {
            if (_microsoftSession is null)
            {
                MessageBox.Show("Сначала войди через Microsoft. Нужен аккаунт с Minecraft: Java Edition.",
                    "BL-Launcher");
                return;
            }
            session = _microsoftSession;
        }
        else
        {
            var nick = NickBox.Text.Trim();
            if (!Regex.IsMatch(nick, "^[A-Za-z0-9_]{3,16}$"))
            {
                MessageBox.Show("Офлайн-ник должен содержать 3–16 латинских букв, цифр или символов _.",
                    "BL-Launcher");
                return;
            }
            session = MSession.CreateOfflineSession(nick);
        }

        _busy = true;
        _installCts = new CancellationTokenSource();
        LaunchButton.IsEnabled = false;
        CancelDownloadButton.IsEnabled = true;
        RefreshButton.IsEnabled = false;
        AuthButton.IsEnabled = false;
        DownloadProgress.Value = 0;

        try
        {
            SaveSettings();
            ApplyGameOptions();
            StatusText.Text = $"Проверяем и устанавливаем Minecraft {version}...";
            _launcher.FileProgressChanged += Launcher_FileProgressChanged;
            await _launcher.InstallAsync(version, _installCts.Token);
            _installCts.Token.ThrowIfCancellationRequested();

            var ramText = (RamBox.SelectedItem as ComboBoxItem)?.Content?.ToString() ?? "4096 MB";
            var ram = int.Parse(ramText.Split(' ')[0]);
            var options = new MLaunchOption
            {
                Session = session,
                MaximumRamMb = ram
            };

            StatusText.Text = "Подготавливаем запуск Minecraft...";
            var process = await _launcher.BuildProcessAsync(version, options);
            process.Start();

            DownloadProgress.Value = 100;
            StatusText.Text = $"Minecraft {version} запущен. Можно свернуть лаунчер.";
        }
        catch (OperationCanceledException)
        {
            StatusText.Text = "Загрузка отменена. Уже скачанные файлы сохранены.";
            DownloadProgress.Value = 0;
        }
        catch (Exception ex)
        {
            StatusText.Text = "Не удалось запустить Minecraft.";
            MessageBox.Show(ex.ToString(), "BL-Launcher — ошибка запуска",
                MessageBoxButton.OK, MessageBoxImage.Error);
        }
        finally
        {
            if (_launcher is not null)
                _launcher.FileProgressChanged -= Launcher_FileProgressChanged;

            _installCts?.Dispose();
            _installCts = null;
            LaunchButton.IsEnabled = true;
            CancelDownloadButton.IsEnabled = false;
            RefreshButton.IsEnabled = true;
            AuthButton.IsEnabled = true;
            _busy = false;
        }
    }

    private void CancelDownloadButton_Click(object sender, RoutedEventArgs e)
    {
        if (_installCts is null) return;
        StatusText.Text = "Отменяем загрузку...";
        CancelDownloadButton.IsEnabled = false;
        _installCts.Cancel();
    }

    private void Launcher_FileProgressChanged(object? sender,
        CmlLib.Core.Installers.InstallerProgressChangedEventArgs e)
    {
        Dispatcher.Invoke(() =>
        {
            StatusText.Text = $"{e.Name} ({e.ProgressedTasks}/{e.TotalTasks})";
            DownloadProgress.Value = e.TotalTasks > 0
                ? e.ProgressedTasks * 100.0 / e.TotalTasks
                : 0;
        });
    }

    private void SkinButton_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFileDialog
        {
            Title = "Выбери скин Minecraft",
            Filter = "PNG skin (*.png)|*.png",
            Multiselect = false
        };
        if (dialog.ShowDialog() != true) return;

        try
        {
            var image = new BitmapImage();
            image.BeginInit();
            image.CacheOption = BitmapCacheOption.OnLoad;
            image.UriSource = new Uri(dialog.FileName);
            image.EndInit();
            image.Freeze();

            if (image.PixelWidth < 64 || image.PixelHeight < 32)
                throw new InvalidDataException("Размер PNG-скина должен быть не меньше 64×32 пикселей.");

            Directory.CreateDirectory(ConfigFolder);
            File.Copy(dialog.FileName, SkinFile, true);
            LoadSkinPreview(SkinFile);
            StatusText.Text = "Скин загружен в предпросмотр лаунчера.";
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "BL-Launcher — скин",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private void LoadSkinPreview(string path)
    {
        var bitmap = new BitmapImage();
        bitmap.BeginInit();
        bitmap.CacheOption = BitmapCacheOption.OnLoad;
        bitmap.UriSource = new Uri(path);
        bitmap.EndInit();
        bitmap.Freeze();
        BuildSkinPreview(bitmap);
    }

    private void BuildSkinPreview(BitmapSource? skin)
    {
        var face = skin is null ? Color.FromRgb(194, 151, 112) : AverageColor(skin, new Int32Rect(8, 8, 8, 8), Color.FromRgb(194, 151, 112));
        var shirt = skin is null ? Color.FromRgb(55, 126, 158) : AverageColor(skin, new Int32Rect(20, 20, 8, 12), Color.FromRgb(55, 126, 158));
        var rightArm = skin is null ? shirt : AverageColor(skin, new Int32Rect(44, 20, 4, 12), shirt);
        var leftArm = skin is null ? shirt : AverageColor(skin, new Int32Rect(36, 52, 4, 12), shirt);
        var rightLeg = skin is null ? Color.FromRgb(45, 70, 130) : AverageColor(skin, new Int32Rect(4, 20, 4, 12), Color.FromRgb(45, 70, 130));
        var leftLeg = skin is null ? rightLeg : AverageColor(skin, new Int32Rect(20, 52, 4, 12), rightLeg);

        var group = new Model3DGroup();
        group.Children.Add(new AmbientLight(Color.FromRgb(160, 160, 160)));
        group.Children.Add(new DirectionalLight(Colors.White, new Vector3D(-1, -2, -3)));

        AddBox(group, 0, 2.25, 0, 0.9, 0.9, 0.9, face);
        AddBox(group, 0, 1.15, 0, 0.9, 1.25, 0.48, shirt);
        AddBox(group, -0.62, 1.15, 0, 0.32, 1.2, 0.42, leftArm);
        AddBox(group, 0.62, 1.15, 0, 0.32, 1.2, 0.42, rightArm);
        AddBox(group, -0.23, 0.05, 0, 0.42, 1.0, 0.44, leftLeg);
        AddBox(group, 0.23, 0.05, 0, 0.42, 1.0, 0.44, rightLeg);

        if (skin is not null && skin.PixelWidth >= 64 && skin.PixelHeight >= 64)
        {
            AddSkinFace(group, skin, new Int32Rect(8, 8, 8, 8), 0, 2.25, 0.452, 0.9, 0.9);
            AddSkinFace(group, skin, new Int32Rect(20, 20, 8, 12), 0, 1.15, 0.242, 0.9, 1.25);
            AddSkinFace(group, skin, new Int32Rect(36, 52, 4, 12), -0.62, 1.15, 0.212, 0.32, 1.2);
            AddSkinFace(group, skin, new Int32Rect(44, 20, 4, 12), 0.62, 1.15, 0.212, 0.32, 1.2);
            AddSkinFace(group, skin, new Int32Rect(20, 52, 4, 12), -0.23, 0.05, 0.222, 0.42, 1.0);
            AddSkinFace(group, skin, new Int32Rect(4, 20, 4, 12), 0.23, 0.05, 0.222, 0.42, 1.0);
        }

        SkinViewport.Children.Clear();
        SkinViewport.Camera = new PerspectiveCamera(
            new Point3D(2.4, 2.15, 5.8),
            new Vector3D(-2.4, -1.2, -5.8),
            new Vector3D(0, 1, 0), 36);
        SkinViewport.Children.Add(new ModelVisual3D { Content = group });
    }

    private static void AddSkinFace(Model3DGroup group, BitmapSource skin, Int32Rect region,
        double x, double y, double z, double width, double height)
    {
        if (skin.PixelWidth < region.X + region.Width || skin.PixelHeight < region.Y + region.Height)
            return;

        var crop = new CroppedBitmap(skin, region);
        crop.Freeze();
        var material = new DiffuseMaterial(new ImageBrush(crop)
        {
            Stretch = Stretch.Fill,
            ViewportUnits = BrushMappingMode.RelativeToBoundingBox
        });
        var mesh = new MeshGeometry3D();
        mesh.Positions.Add(new Point3D(x - width / 2, y - height / 2, z));
        mesh.Positions.Add(new Point3D(x + width / 2, y - height / 2, z));
        mesh.Positions.Add(new Point3D(x + width / 2, y + height / 2, z));
        mesh.Positions.Add(new Point3D(x - width / 2, y + height / 2, z));
        mesh.TextureCoordinates.Add(new System.Windows.Point(0, 1));
        mesh.TextureCoordinates.Add(new System.Windows.Point(1, 1));
        mesh.TextureCoordinates.Add(new System.Windows.Point(1, 0));
        mesh.TextureCoordinates.Add(new System.Windows.Point(0, 0));
        mesh.TriangleIndices.Add(0); mesh.TriangleIndices.Add(1); mesh.TriangleIndices.Add(2);
        mesh.TriangleIndices.Add(0); mesh.TriangleIndices.Add(2); mesh.TriangleIndices.Add(3);
        group.Children.Add(new GeometryModel3D(mesh, material) { BackMaterial = material });
    }

    private static Color AverageColor(BitmapSource source, Int32Rect region, Color fallback)
    {
        if (source.PixelWidth < region.X + region.Width ||
            source.PixelHeight < region.Y + region.Height)
            return fallback;

        var converted = new FormatConvertedBitmap(source, PixelFormats.Bgra32, null, 0);
        var stride = converted.PixelWidth * 4;
        var pixels = new byte[stride * converted.PixelHeight];
        converted.CopyPixels(pixels, stride, 0);

        long red = 0, green = 0, blue = 0, count = 0;
        for (var y = region.Y; y < region.Y + region.Height; y++)
        for (var x = region.X; x < region.X + region.Width; x++)
        {
            var index = y * stride + x * 4;
            blue += pixels[index];
            green += pixels[index + 1];
            red += pixels[index + 2];
            count++;
        }

        if (count == 0) return fallback;
        return Color.FromRgb((byte)(red / count), (byte)(green / count), (byte)(blue / count));
    }

    private static void AddBox(Model3DGroup group, double x, double y, double z,
        double width, double height, double depth, Color color)
    {
        var hx = width / 2;
        var hy = height / 2;
        var hz = depth / 2;
        var mesh = new MeshGeometry3D();

        void Face(Point3D a, Point3D b, Point3D c, Point3D d)
        {
            var start = mesh.Positions.Count;
            mesh.Positions.Add(a);
            mesh.Positions.Add(b);
            mesh.Positions.Add(c);
            mesh.Positions.Add(d);
            mesh.TriangleIndices.Add(start);
            mesh.TriangleIndices.Add(start + 1);
            mesh.TriangleIndices.Add(start + 2);
            mesh.TriangleIndices.Add(start);
            mesh.TriangleIndices.Add(start + 2);
            mesh.TriangleIndices.Add(start + 3);
        }

        var lbf = new Point3D(x - hx, y - hy, z + hz);
        var ltf = new Point3D(x - hx, y + hy, z + hz);
        var rtf = new Point3D(x + hx, y + hy, z + hz);
        var rbf = new Point3D(x + hx, y - hy, z + hz);
        var lbb = new Point3D(x - hx, y - hy, z - hz);
        var ltb = new Point3D(x - hx, y + hy, z - hz);
        var rtb = new Point3D(x + hx, y + hy, z - hz);
        var rbb = new Point3D(x + hx, y - hy, z - hz);

        Face(lbf, rbf, rtf, ltf);
        Face(rbf, rbb, rtb, rtf);
        Face(rbb, lbb, ltb, rtb);
        Face(lbb, lbf, ltf, ltb);
        Face(ltf, rtf, rtb, ltb);
        Face(lbb, rbb, rbf, lbf);

        var material = new DiffuseMaterial(new SolidColorBrush(color));
        group.Children.Add(new GeometryModel3D(mesh, material) { BackMaterial = material });
    }

    private void OpenGameFolderButton_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            Directory.CreateDirectory(_gameDir);
            System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo
            {
                FileName = "explorer.exe",
                Arguments = "\"" + _gameDir + "\"",
                UseShellExecute = true
            });
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "BL-Launcher");
        }
    }
}