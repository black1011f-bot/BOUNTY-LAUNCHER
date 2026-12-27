using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Threading;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Imaging;
using System.Windows.Media.Media3D;
using System.Windows.Input;
using System.Windows.Threading;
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
    private GameOverlayWindow? _gameOverlay;
    private Process? _runningMinecraftProcess;

    private readonly string _gameDir = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), ".minecraft");
    private string ConfigFolder => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "BOUNTY CLIENT");
    private string SelectedGameDirectory =>
        _selectedHomeBuild is { } build && !string.IsNullOrWhiteSpace(build.Directory)
            ? build.Directory
            : _gameDir;
    private string SettingsFile => Path.Combine(ConfigFolder, "settings.json");
    private string SkinFile => Path.Combine(ConfigFolder, "skin.png");
    private string? _savedVersion;
    private WindowsBuildProfile? _selectedHomeBuild;
    private bool _isFilteringVersions;
    private bool _checkingWindowsUpdate;
    private string? _windowsUpdateTargetUrl;
    private bool _firstRunGuideCompleted;
    private bool _responsiveLayoutPending;
    private readonly List<LauncherVersionEntry> _versionCatalog = new();
    private readonly Dictionary<Border, Brush?> _originalPanelBackgrounds = new();
    private readonly Dictionary<Border, Brush?> _originalBorderBrushes = new();
    private readonly DispatcherTimer _skinRotateTimer = new();
    private AxisAngleRotation3D? _skinRotation;
    private double _skinYaw;
    private bool _skinDragActive;
    private Point _skinDragPoint;

    private sealed record LauncherVersionEntry(string Name, string Category);
    private sealed record WindowsReleaseCandidate(Version Version, string Tag, string PageUrl, string? SetupUrl);

    private sealed record HomeVersionEntry(string Label, string Version, WindowsBuildProfile? ManagedBuild)
    {
        public override string ToString() => Label;
    }

    private sealed class LauncherSettings
    {
        public string Nickname { get; set; } = "Player";
        public string? Version { get; set; }
        public string Ram { get; set; } = "4096 MB";
        public int AccountMode { get; set; }
        public bool UiAnimations { get; set; } = true;
        public bool OutlineOn { get; set; } = true;
        public int UiScalePercent { get; set; } = 100;
        public int PanelOpacityPct { get; set; } = 100;
        public int BgDim { get; set; } = 38;
        public bool FirstRunGuideCompleted { get; set; }
    }

    public MainWindow()
    {
        InitializeComponent();
        InitializeSkinViewer();
        Directory.CreateDirectory(ConfigFolder);
        try { _loginHandler = JELoginHandlerBuilder.BuildDefault(); }
        catch (Exception ex) { SaveDiagnostic("Microsoft auth initialization", ex); }
        LoadSettings();
        WindowsWindowSizing.FitToWorkArea(this, 1360, 860, 560, 460);
        SizeChanged += (_, _) => QueueResponsiveLayout();
        var installedVersion = typeof(MainWindow).Assembly.GetName().Version ?? new Version(1, 0, 55);
        WindowsUpdateVersionText.Text = $"Установлена версия {installedVersion.Major}.{installedVersion.Minor}.{Math.Max(0, installedVersion.Build)}";
        LoadFeatureSettings();
        BuildSkinPreview(null);
        RefreshWindowsPaths();
        GpuStretchStatusText.Text = GetGpuStretchStatusText();
        Loaded += async (_, _) =>
        {
            ApplyResponsiveLayout();
            ApplyUiSettings();
            ShowFirstRunGuideIfNeeded();
            await InitializeLauncherAsync();
        };
    }

    private void LoadSettings()
    {
        try
        {
            if (!File.Exists(SettingsFile)) return;
            var settings = JsonSerializer.Deserialize<LauncherSettings>(File.ReadAllText(SettingsFile));
            if (settings is null) return;

            NickBox.Text = settings.Nickname;
            _savedVersion = settings.Version;
            UiAnimationsCheckBox.IsChecked = settings.UiAnimations;
            OutlineCardsCheckBox.IsChecked = settings.OutlineOn;
            UiScaleSlider.Value = Math.Clamp(settings.UiScalePercent, 80, 130);
            PanelOpacitySlider.Value = Math.Clamp(settings.PanelOpacityPct, 45, 100);
            HomeDimSlider.Value = Math.Clamp(settings.BgDim, 0, 90);
            _firstRunGuideCompleted = settings.FirstRunGuideCompleted;
            AccountModeBox.SelectedIndex = 0;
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
                UiAnimations = UiAnimationsCheckBox.IsChecked == true,
                OutlineOn = OutlineCardsCheckBox.IsChecked == true,
                UiScalePercent = (int)Math.Round(UiScaleSlider.Value),
                PanelOpacityPct = (int)Math.Round(PanelOpacitySlider.Value),
                BgDim = (int)Math.Round(HomeDimSlider.Value),
                FirstRunGuideCompleted = _firstRunGuideCompleted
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

            _versionCatalog.Clear();
            foreach (var version in versions.OrderByDescending(v => v.ReleaseTime))
            {
                var rawType = version.Type?.ToString()?.ToLowerInvariant() ?? "release";
                var category = rawType.Contains("snapshot") ? "Snapshot"
                    : rawType.Contains("beta") ? "Beta"
                    : rawType.Contains("alpha") ? "Alpha"
                    : "Release";
                _versionCatalog.Add(new LauncherVersionEntry(version.Name, category));
            }

            VersionCategoryBox.SelectedIndex = 0;
            ApplyVersionFilters(_savedVersion);
            RefreshInstalledVersions();
            StatusText.Text = $"Каталог загружен. Доступно версий: {_versionCatalog.Count}. Выбери тип и версию.";
            SaveSettings();
            if (File.Exists(SkinFile)) LoadSkinPreview(SkinFile);
        }
        catch (Exception ex)
        {
            StatusText.Text = "Не удалось загрузить версии. Проверь подключение к интернету.";
            MessageBox.Show(ex.Message, "BOUNTY LAUNCHER — ошибка каталога",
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

    private void VersionFilters_Changed(object sender, RoutedEventArgs e)
    {
        if (_isFilteringVersions || _versionCatalog.Count == 0) return;
        ApplyVersionFilters(VersionBox.SelectedItem?.ToString());
    }

    private void ApplyVersionFilters(string? preferredVersion)
    {
        var category = (VersionCategoryBox.SelectedItem as ComboBoxItem)?.Content?.ToString() ?? "Все";
        var query = VersionSearchBox.Text.Trim();
        var filtered = _versionCatalog.Where(item =>
            (category == "Все" || item.Category.Equals(category, StringComparison.OrdinalIgnoreCase)) &&
            (string.IsNullOrWhiteSpace(query) || item.Name.Contains(query, StringComparison.OrdinalIgnoreCase)))
            .ToList();

        _isFilteringVersions = true;
        try
        {
            VersionBox.Items.Clear();
            foreach (var item in filtered) VersionBox.Items.Add(item.Name);

            if (!string.IsNullOrWhiteSpace(preferredVersion) && VersionBox.Items.Contains(preferredVersion))
                VersionBox.SelectedItem = preferredVersion;
            else if (!string.IsNullOrWhiteSpace(_savedVersion) && VersionBox.Items.Contains(_savedVersion))
                VersionBox.SelectedItem = _savedVersion;
            else
            {
                var latestRelease = filtered.FirstOrDefault(x => x.Category == "Release");
                if (latestRelease is not null) VersionBox.SelectedItem = latestRelease.Name;
                else if (VersionBox.Items.Count > 0) VersionBox.SelectedIndex = 0;
            }
        }
        finally { _isFilteringVersions = false; }

        UpdateHomeVersionLabel();
        if (VersionBox.Items.Count == 0)
            StatusText.Text = "По выбранным фильтрам версии не найдены.";
        else
            StatusText.Text = $"Показано версий: {VersionBox.Items.Count} из {_versionCatalog.Count}.";
    }

    private void VersionBox_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (!_isFilteringVersions)
        {
            _selectedHomeBuild = null;
            UpdateHomeVersionLabel();
        }
    }

    private void UpdateHomeVersionLabel()
    {
        if (HomeSelectedVersionText is null) return;
        if (_selectedHomeBuild is not null)
        {
            HomeSelectedVersionText.Text =
                $"{_selectedHomeBuild.Name}  ·  Minecraft {_selectedHomeBuild.Version}";
            return;
        }

        var version = VersionBox.SelectedItem?.ToString();
        HomeSelectedVersionText.Text = string.IsNullOrWhiteSpace(version)
            ? "Версия не выбрана. Открой «Версии», чтобы добавить Minecraft."
            : "Выбрана версия Minecraft: " + version;
    }

    private void RefreshInstalledVersions()
    {
        if (InstalledVersionsList is null) return;

        var previouslySelectedBuildId = _selectedHomeBuild?.Id;
        var previouslySelectedVersion = _selectedHomeBuild is null
            ? (InstalledVersionsList.SelectedItem as HomeVersionEntry)?.Version
            : null;

        // A removed or no-longer-installed profile must never remain launchable
        // through a stale in-memory selection after the library refreshes.
        _selectedHomeBuild = null;
        InstalledVersionsList.Items.Clear();
        var versionsDirectory = Path.Combine(_gameDir, "versions");
        if (Directory.Exists(versionsDirectory))
        {
            foreach (var directory in Directory.GetDirectories(versionsDirectory)
                         .OrderByDescending(Directory.GetLastWriteTimeUtc))
            {
                var name = Path.GetFileName(directory);
                var json = Path.Combine(directory, name + ".json");
                var jar = Path.Combine(directory, name + ".jar");
                if (File.Exists(json) && File.Exists(jar))
                    InstalledVersionsList.Items.Add(new HomeVersionEntry(name, name, null));
            }
        }

        // Match Android's installed-instance library: include separate BOUNTY build profiles,
        // not only versions from the default .minecraft folder.
        try
        {
            var store = new WindowsBuildStore(ConfigFolder);
            foreach (var profile in store.Load()
                         .Where(store.IsInstalled)
                         .OrderByDescending(x => x.LastPlayed ?? x.CreatedAt))
            {
                InstalledVersionsList.Items.Add(new HomeVersionEntry(
                    $"{profile.Name}  ·  Minecraft {profile.Version}",
                    profile.Version,
                    profile));
            }
        }
        catch (Exception ex)
        {
            SaveDiagnostic("Home installed-build library", ex);
        }

        if (InstalledVersionsList.Items.Count == 0)
        {
            _selectedHomeBuild = null;
            InstalledVersionsList.Items.Add("Пока нет установленных версий Minecraft");
            return;
        }

        if (!string.IsNullOrWhiteSpace(previouslySelectedBuildId))
        {
            var matchingBuild = InstalledVersionsList.Items
                .OfType<HomeVersionEntry>()
                .FirstOrDefault(x => x.ManagedBuild?.Id == previouslySelectedBuildId);
            if (matchingBuild is not null)
                InstalledVersionsList.SelectedItem = matchingBuild;
        }
        else if (!string.IsNullOrWhiteSpace(previouslySelectedVersion))
        {
            var matchingVersion = InstalledVersionsList.Items
                .OfType<HomeVersionEntry>()
                .FirstOrDefault(x => x.ManagedBuild is null &&
                                     x.Version.Equals(previouslySelectedVersion, StringComparison.OrdinalIgnoreCase));
            if (matchingVersion is not null)
                InstalledVersionsList.SelectedItem = matchingVersion;
        }
    }

    private void InstalledVersionsList_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (InstalledVersionsList.SelectedItem is not HomeVersionEntry selectedEntry)
            return;

        _selectedHomeBuild = selectedEntry.ManagedBuild;
        if (_selectedHomeBuild is not null)
        {
            HomeSelectedVersionText.Text =
                $"{_selectedHomeBuild.Name}  ·  Minecraft {_selectedHomeBuild.Version}";
            StatusText.Text = $"{_selectedHomeBuild.Name} выбрана. Нажми «Играть» для запуска.";
            return;
        }

        if (_versionCatalog.Count == 0)
        {
            StatusText.Text = "Каталог Minecraft ещё загружается.";
            return;
        }

        VersionCategoryBox.SelectedIndex = 0;
        VersionSearchBox.Clear();
        ApplyVersionFilters(selectedEntry.Version);
        UpdateHomeVersionLabel();
    }

    private void OpenAccountsPage_Click(object sender, RoutedEventArgs e) => NavigateTo("accounts");
    private void OpenModsPage_Click(object sender, RoutedEventArgs e) => NavigateTo("mods");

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
            AuthButton.Content = "ВОЙТИ MICROSOFT";
            AccountStatusText.Text = "Режим: офлайн-профиль";
        }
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
            MessageBox.Show(ex.Message, "BOUNTY LAUNCHER — вход Microsoft",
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

        // A selected instance from the BOUNTY library must use its isolated game directory.
        if (_selectedHomeBuild is not null)
        {
            await LaunchManagedBuildAsync(_selectedHomeBuild);
            return;
        }

        var version = VersionBox.SelectedItem?.ToString();
        if (string.IsNullOrWhiteSpace(version) || _launcher is null)
        {
            MessageBox.Show("Сначала загрузи список версий Minecraft.", "BOUNTY LAUNCHER");
            return;
        }

        MSession session;
        if (AccountModeBox.SelectedIndex == 1)
        {
            if (_microsoftSession is null)
            {
                MessageBox.Show("Сначала войди через Microsoft. Нужен аккаунт с Minecraft: Java Edition.",
                    "BOUNTY LAUNCHER");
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
                    "BOUNTY LAUNCHER");
                return;
            }
            session = MSession.CreateOfflineSession(nick);
        }

        _busy = true;
        _installCts = new CancellationTokenSource();
        CancelDownloadButton.Visibility = Visibility.Visible;
        LaunchButton.IsEnabled = false;
        CancelDownloadButton.IsEnabled = true;
        RefreshButton.IsEnabled = false;
        AuthButton.IsEnabled = false;
        DownloadProgress.Value = 0;

        try
        {
            SaveSettings();
            StatusText.Text = $"Проверяем и устанавливаем Minecraft {version}...";
            _launcher.FileProgressChanged += Launcher_FileProgressChanged;
            await _launcher.InstallAsync(version, _installCts.Token);
            _installCts.Token.ThrowIfCancellationRequested();
            RefreshInstalledVersions();

            var graphics = BLMinecraftGraphicsOptions.Load(
                Path.Combine(ConfigFolder, "minecraft-graphics.json"), _gameDir);
            if (!graphics.WriteToOptions(_gameDir))
                throw new IOException("Не удалось применить графический профиль к Minecraft options.txt.");

            var sound = BLMinecraftSoundOptions.Load(Path.Combine(ConfigFolder, "minecraft-sound.json"));
            if (!sound.WriteToOptions(_gameDir))
                throw new IOException("Не удалось применить уровни звука Minecraft к options.txt.");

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
            _runningMinecraftProcess = process;
            try { _gameOverlay?.Close(); } catch { }
            var overlaySettingsPath = Path.Combine(ConfigFolder, "game-overlay.json");
            _gameOverlay = new GameOverlayWindow(
                process,
                version,
                _gameDir,
                overlaySettingsPath,
                () => Dispatcher.BeginInvoke(new Action(() =>
                {
                    Show();
                    Activate();
                })));
            _gameOverlay.Show();
            _gameOverlay.Start();
            process.EnableRaisingEvents = true;
            process.Exited += (_, _) => Dispatcher.BeginInvoke(new Action(() =>
            {
                SyncGraphicsSettingsFromGame(_gameDir);
                try { _gameOverlay?.Close(); } catch { }
                _gameOverlay = null;
                _runningMinecraftProcess = null;
            }));

            DownloadProgress.Value = 100;
            StatusText.Text = $"Bounty Launcher запустил Minecraft {version}. BL-Menu: Esc / P.";
        }
        catch (OperationCanceledException)
        {
            StatusText.Text = "Загрузка отменена. Уже скачанные файлы сохранены.";
            DownloadProgress.Value = 0;
        }
        catch (Exception ex)
        {
            StatusText.Text = "Не удалось запустить Minecraft.";
            MessageBox.Show(ex.ToString(), "BOUNTY LAUNCHER — ошибка запуска",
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
            CancelDownloadButton.Visibility = Visibility.Collapsed;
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
            MessageBox.Show(ex.Message, "BOUNTY LAUNCHER — скин",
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
        _skinRotation = new AxisAngleRotation3D(new Vector3D(0, 1, 0), _skinYaw);
        var rotation = new RotateTransform3D(_skinRotation, new Point3D(0, 1.15, 0));
        SkinViewport.Children.Add(new ModelVisual3D { Content = group, Transform = rotation });
        SetSkinCamera("front");
    }

    private void InitializeSkinViewer()
    {
        _skinRotateTimer.Interval = TimeSpan.FromMilliseconds(35);
        _skinRotateTimer.Tick += (_, _) =>
        {
            _skinYaw = (_skinYaw + 0.8) % 360.0;
            if (_skinRotation is not null) _skinRotation.Angle = _skinYaw;
        };

        SkinViewport.MouseLeftButtonDown += SkinViewport_MouseLeftButtonDown;
        SkinViewport.MouseLeftButtonUp += SkinViewport_MouseLeftButtonUp;
        SkinViewport.MouseMove += SkinViewport_MouseMove;
        SkinViewport.LostMouseCapture += (_, _) => _skinDragActive = false;
    }

    private void SkinRotate360Button_Click(object sender, RoutedEventArgs e)
    {
        if (_skinRotateTimer.IsEnabled)
        {
            _skinRotateTimer.Stop();
            SkinRotate360Button.Content = "360°";
        }
        else
        {
            _skinRotateTimer.Start();
            SkinRotate360Button.Content = "ОСТАНОВИТЬ";
        }
    }

    private void SkinFrontButton_Click(object sender, RoutedEventArgs e) => SetSkinCamera("front");
    private void SkinTopButton_Click(object sender, RoutedEventArgs e) => SetSkinCamera("top");
    private void SkinBottomButton_Click(object sender, RoutedEventArgs e) => SetSkinCamera("bottom");

    private void SetSkinCamera(string angle)
    {
        var camera = angle switch
        {
            "top" => new PerspectiveCamera(
                new Point3D(0, 7.5, 0.01),
                new Vector3D(0, -6.35, -0.01),
                new Vector3D(0, 0, -1), 42),
            "bottom" => new PerspectiveCamera(
                new Point3D(0, -5.2, 0.01),
                new Vector3D(0, 6.35, -0.01),
                new Vector3D(0, 0, 1), 42),
            _ => new PerspectiveCamera(
                new Point3D(0, 2.05, 6.2),
                new Vector3D(0, -0.9, -6.2),
                new Vector3D(0, 1, 0), 36)
        };
        SkinViewport.Camera = camera;
    }

    private void SkinViewport_MouseLeftButtonDown(object sender, MouseButtonEventArgs e)
    {
        _skinRotateTimer.Stop();
        SkinRotate360Button.Content = "360°";
        _skinDragActive = true;
        _skinDragPoint = e.GetPosition(SkinViewport);
        SkinViewport.CaptureMouse();
        e.Handled = true;
    }

    private void SkinViewport_MouseLeftButtonUp(object sender, MouseButtonEventArgs e)
    {
        if (!_skinDragActive) return;
        _skinDragActive = false;
        SkinViewport.ReleaseMouseCapture();
        e.Handled = true;
    }

    private void SkinViewport_MouseMove(object sender, MouseEventArgs e)
    {
        if (!_skinDragActive || _skinRotation is null) return;
        var point = e.GetPosition(SkinViewport);
        _skinYaw = (_skinYaw + (point.X - _skinDragPoint.X) * 0.75 + 360.0) % 360.0;
        _skinRotation.Angle = _skinYaw;
        _skinDragPoint = point;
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
        OpenWindowsDirectory(_gameDir);
    }

    private void RefreshWindowsPaths()
    {
        try
        {
            Directory.CreateDirectory(_gameDir);
            Directory.CreateDirectory(ConfigFolder);
            GameFolderPathText.Text = _gameDir;
            ScreenshotsFolderPathText.Text = Path.Combine(_gameDir, "screenshots");
            LogsFolderPathText.Text = Path.Combine(_gameDir, "logs");
            ClientFolderPathText.Text = ConfigFolder;
            ClientDataLocationText.Text = ConfigFolder;
        }
        catch (Exception ex)
        {
            StatusText.Text = "Не удалось подготовить папки Windows: " + ex.Message;
        }
    }

    private static void OpenWindowsDirectory(string folder)
    {
        Directory.CreateDirectory(folder);
        Process.Start(new ProcessStartInfo
        {
            FileName = "explorer.exe",
            Arguments = "\"" + folder + "\"",
            UseShellExecute = true
        });
    }

    private void OpenWindowsFolderButton_Click(object sender, RoutedEventArgs e)
    {
        var tag = (sender as FrameworkElement)?.Tag?.ToString() ?? "game";
        var folder = tag switch
        {
            "screenshots" => Path.Combine(_gameDir, "screenshots"),
            "logs" => Path.Combine(_gameDir, "logs"),
            "mods" => Path.Combine(_gameDir, "mods"),
            "resourcepacks" => Path.Combine(_gameDir, "resourcepacks"),
            "client" => ConfigFolder,
            _ => _gameDir
        };
        try { OpenWindowsDirectory(folder); }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "Bounty Launcher — файлы", MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private void NavigateButton_Click(object sender, RoutedEventArgs e)
    {
        var page = (sender as FrameworkElement)?.Tag?.ToString() ?? "home";
        NavigateTo(page);
    }

    private void ToggleNavigationMenu_Click(object sender, RoutedEventArgs e)
    {
        NavMenuPanel.Visibility = NavMenuPanel.Visibility == Visibility.Visible
            ? Visibility.Collapsed : Visibility.Visible;
    }

    private void NavigateMenuItem_Click(object sender, RoutedEventArgs e)
    {
        var page = (sender as FrameworkElement)?.Tag?.ToString() ?? "home";
        NavMenuPanel.Visibility = Visibility.Collapsed;
        NavigateTo(page);
    }

    private void NavigateTo(string page)
    {
        page = page switch
        {
            "account" => "accounts",
            "controls" => "gui_editor",
            "graphics" => "stretch",
            _ => page
        };

        PageHome.Visibility = page == "home" ? Visibility.Visible : Visibility.Collapsed;
        PageVersions.Visibility = page == "versions" ? Visibility.Visible : Visibility.Collapsed;
        PageAccount.Visibility = page == "accounts" ? Visibility.Visible : Visibility.Collapsed;
        PageControls.Visibility = page == "gui_editor" ? Visibility.Visible : Visibility.Collapsed;
        PageGraphics.Visibility = page == "stretch" ? Visibility.Visible : Visibility.Collapsed;
        PageFiles.Visibility = page == "files" ? Visibility.Visible : Visibility.Collapsed;
        PageSettings.Visibility = page == "settings" ? Visibility.Visible : Visibility.Collapsed;
        PageFps.Visibility = page == "fps" ? Visibility.Visible : Visibility.Collapsed;
        PageFeatures.Visibility = page == "features" ? Visibility.Visible : Visibility.Collapsed;
        PageMods.Visibility = page == "mods" ? Visibility.Visible : Visibility.Collapsed;
        PageCrosshair.Visibility = page == "crosshair" ? Visibility.Visible : Visibility.Collapsed;
        PageAbout.Visibility = page == "about" ? Visibility.Visible : Visibility.Collapsed;

        (PageTitleText.Text, PageSubtitleText.Text) = page switch
        {
            "versions" => ("Версии", "Каталог Minecraft Java Edition, фильтры Release / Snapshot / Beta / Alpha и отдельные сборки."),
            "accounts" => ("Аккаунты", "Офлайн-профиль, вход Microsoft и предпросмотр скина Minecraft."),
            "gui_editor" => ("Управление", "Физическая клавиатура и мышь, назначение клавиш Minecraft и BL-MENU."),
            "stretch" => ("Растяг", "Режим окна Minecraft, пресеты соотношения сторон и GPU Scaling."),
            "fps" => ("FPS", "Профили производительности и графические параметры Minecraft."),
            "features" => ("BL-Features", "Встроенные индикаторы Keyboard / Mouse и CPU, Photo Mode и статистика."),
            "mods" => ("Моды и текстурпаки", "В этой ПК-сборке клиент работает с чистым Minecraft без сторонних дополнений."),
            "crosshair" => ("Прицел", "Раздел сохранён в навигации Android 1.0.53; дополнительные HUD в этой версии ПК отключены."),
            "files" => ("Файлы ПК", "Папки игры и Bounty Launcher в Windows."),
            "settings" => ("Настройки", "Параметры запуска, выделение оперативной памяти и расположение данных."),
            "about" => ("О клиенте", "Bounty Launcher 1.0.55 для Windows x64 — адаптивная версия для ноутбуков и ПК."),
            _ => ("Главная", "Bounty Launcher — адаптация Android 1.0.53 под Windows, мышь и клавиатуру.")
        };
        if (page == "files" || page == "settings") RefreshWindowsPaths();
        ApplyUiSettings();
        AnimateActivePage(page);
    }

    private void OpenVersionsPage_Click(object sender, RoutedEventArgs e) => NavigateTo("versions");
    private void OpenControlsPage_Click(object sender, RoutedEventArgs e) => NavigateTo("gui_editor");
    private void OpenFilesPage_Click(object sender, RoutedEventArgs e) => NavigateTo("files");

    private async void CheckWindowsUpdateButton_Click(object sender, RoutedEventArgs e)
    {
        if (_checkingWindowsUpdate) return;

        _checkingWindowsUpdate = true;
        CheckWindowsUpdateButton.IsEnabled = false;
        GetWindowsUpdateButton.Visibility = Visibility.Collapsed;
        WindowsUpdateStatusText.Text = "Проверяем официальный список Windows-релизов Bounty Launcher...";
        try
        {
            using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(15) };
            http.DefaultRequestHeaders.UserAgent.ParseAdd("BountyLauncher-Windows/1.0.55");
            http.DefaultRequestHeaders.Accept.ParseAdd("application/vnd.github+json");
            var payload = await http.GetStringAsync(
                "https://api.github.com/repos/black1011f-bot/BOUNTY-LAUNCHER/releases?per_page=30");
            using var document = JsonDocument.Parse(payload);
            var candidates = new List<WindowsReleaseCandidate>();

            foreach (var release in document.RootElement.EnumerateArray())
            {
                if (release.TryGetProperty("draft", out var draft) && draft.GetBoolean()) continue;
                if (release.TryGetProperty("prerelease", out var prerelease) && prerelease.GetBoolean()) continue;
                var tag = release.TryGetProperty("tag_name", out var tagElement)
                    ? tagElement.GetString() ?? ""
                    : "";
                if (!tag.Contains("windows", StringComparison.OrdinalIgnoreCase)) continue;

                var match = Regex.Match(tag, @"^v?(\d+\.\d+\.\d+)", RegexOptions.IgnoreCase);
                if (!match.Success || !Version.TryParse(match.Groups[1].Value, out var version)) continue;

                var pageUrl = release.TryGetProperty("html_url", out var pageElement)
                    ? pageElement.GetString() ?? ""
                    : "";
                if (string.IsNullOrWhiteSpace(pageUrl)) continue;

                string? setupUrl = null;
                if (release.TryGetProperty("assets", out var assets) && assets.ValueKind == JsonValueKind.Array)
                {
                    foreach (var asset in assets.EnumerateArray())
                    {
                        var name = asset.TryGetProperty("name", out var nameElement)
                            ? nameElement.GetString() ?? ""
                            : "";
                        if (!name.StartsWith("Bounty-Launcher-Setup-", StringComparison.OrdinalIgnoreCase) ||
                            !name.EndsWith(".exe", StringComparison.OrdinalIgnoreCase)) continue;
                        setupUrl = asset.TryGetProperty("browser_download_url", out var urlElement)
                            ? urlElement.GetString()
                            : null;
                        break;
                    }
                }

                candidates.Add(new WindowsReleaseCandidate(version, tag, pageUrl, setupUrl));
            }

            var latest = candidates.OrderByDescending(x => x.Version).FirstOrDefault();
            if (latest is null)
            {
                WindowsUpdateStatusText.Text = "Не удалось найти опубликованный стабильный Windows-релиз.";
                return;
            }

            var assemblyVersion = typeof(MainWindow).Assembly.GetName().Version ?? new Version(1, 0, 53);
            var currentVersion = new Version(assemblyVersion.Major, assemblyVersion.Minor,
                Math.Max(0, assemblyVersion.Build));
            if (latest.Version > currentVersion)
            {
                _windowsUpdateTargetUrl = latest.SetupUrl ?? latest.PageUrl;
                GetWindowsUpdateButton.Content = latest.SetupUrl is null
                    ? "ОТКРЫТЬ СТРАНИЦУ РЕЛИЗА"
                    : "СКАЧАТЬ SETUP";
                GetWindowsUpdateButton.Visibility = Visibility.Visible;
                WindowsUpdateStatusText.Text =
                    $"Доступна Windows-версия {latest.Version}. Установи обновление вручную; текущий клиент останется без изменений до установки.";
            }
            else
            {
                _windowsUpdateTargetUrl = null;
                WindowsUpdateStatusText.Text =
                    $"Обновлений нет. Последний опубликованный Windows-релиз: {latest.Version}.";
            }
        }
        catch (Exception ex)
        {
            WindowsUpdateStatusText.Text = "Проверка обновлений не удалась: " + ex.Message;
            SaveDiagnostic("Windows update check", ex);
        }
        finally
        {
            _checkingWindowsUpdate = false;
            CheckWindowsUpdateButton.IsEnabled = true;
        }
    }

    private void GetWindowsUpdateButton_Click(object sender, RoutedEventArgs e)
    {
        var url = _windowsUpdateTargetUrl;
        if (string.IsNullOrWhiteSpace(url) ||
            !Uri.TryCreate(url, UriKind.Absolute, out var uri) ||
            (uri.Scheme != Uri.UriSchemeHttps && uri.Scheme != Uri.UriSchemeHttp))
        {
            WindowsUpdateStatusText.Text = "Ссылка на Windows-релиз недоступна. Проверь обновления ещё раз.";
            return;
        }

        try
        {
            Process.Start(new ProcessStartInfo { FileName = uri.AbsoluteUri, UseShellExecute = true });
        }
        catch (Exception ex)
        {
            WindowsUpdateStatusText.Text = "Не удалось открыть ссылку на обновление: " + ex.Message;
            SaveDiagnostic("Open Windows update", ex);
        }
    }

    private void ShowFirstRunGuideIfNeeded()
    {
        if (_firstRunGuideCompleted) return;
        ShowFirstRunGuide();
    }

    private void ReplayFirstRunGuideButton_Click(object sender, RoutedEventArgs e)
    {
        ShowFirstRunGuide();
    }

    private void ShowFirstRunGuide()
    {
        try
        {
            var guide = new WindowsFirstRunGuideWindow { Owner = this };
            guide.ShowDialog();
        }
        finally
        {
            // Completing or skipping the guide both dismiss it for future launches.
            _firstRunGuideCompleted = true;
            SaveSettings();
        }
    }

    private void AppearanceSlider_ValueChanged(object sender, RoutedPropertyChangedEventArgs<double> e)
    {
        if (!IsLoaded) return;
        UiScaleValueText.Text = $"Масштаб интерфейса: {(int)Math.Round(UiScaleSlider.Value)}%";
        PanelOpacityValueText.Text = $"Непрозрачность панелей: {(int)Math.Round(PanelOpacitySlider.Value)}%";
        HomeDimValueText.Text = $"Затемнение главного экрана: {(int)Math.Round(HomeDimSlider.Value)}%";
        ApplyUiSettings();
    }

    private void AppearanceToggle_Changed(object sender, RoutedEventArgs e)
    {
        if (IsLoaded) ApplyUiSettings();
    }

    private void SaveAppearanceSettingsButton_Click(object sender, RoutedEventArgs e)
    {
        SaveSettings();
        StatusText.Text = "Настройки оформления сохранены.";
    }

    private void QueueResponsiveLayout()
    {
        if (!IsLoaded || _responsiveLayoutPending) return;
        _responsiveLayoutPending = true;
        Dispatcher.BeginInvoke(new Action(() =>
        {
            _responsiveLayoutPending = false;
            ApplyResponsiveLayout();
            ApplyUiSettings();
        }), DispatcherPriority.Loaded);
    }

    private void ApplyResponsiveLayout()
    {
        if (!IsLoaded || HomeContentGrid is null) return;
        var width = ActualWidth;
        var height = ActualHeight;
        var compact = width < 1040;
        var narrow = width < 760;

        VersionFiltersGrid.Columns = compact ? 1 : 2;
        ControlsFeatureGrid.Columns = compact ? 1 : 2;
        PageDeviceBadge.Visibility = width < 900 ? Visibility.Collapsed : Visibility.Visible;
        HeaderAccountButton.Visibility = width < 820 ? Visibility.Collapsed : Visibility.Visible;
        HeaderPlatformBadge.Visibility = width < 940 ? Visibility.Collapsed : Visibility.Visible;
        HeaderVersionText.Visibility = width < 1080 ? Visibility.Collapsed : Visibility.Visible;
        PageSubtitleText.Visibility = width < 900 || height < 590 ? Visibility.Collapsed : Visibility.Visible;
        MainPageHeader.Margin = compact ? new Thickness(18, 15, 18, 9) : new Thickness(32, 25, 32, 14);
        ClientPagesRoot.Margin = compact ? new Thickness(14, 0, 14, 18) : new Thickness(32, 0, 32, 28);
        NavMenuPanel.Width = Math.Clamp(width - 24, 240, 310);
        NavMenuPanel.MaxHeight = Math.Clamp(height - 112, 220, 710);
        NavMenuPanel.Margin = compact ? new Thickness(0, 6, 10, 0) : new Thickness(0, 8, 22, 0);

        HomeContentGrid.Margin = compact ? new Thickness(12, 12, 12, 16) : new Thickness(22, 18, 22, 18);
        if (compact)
        {
            HomeContentGrid.ColumnDefinitions[0].Width = new GridLength(1, GridUnitType.Star);
            HomeContentGrid.ColumnDefinitions[1].Width = new GridLength(0);
            HomeContentGrid.RowDefinitions[0].Height = GridLength.Auto;
            HomeContentGrid.RowDefinitions[1].Height = GridLength.Auto;
            Grid.SetColumn(HomeInstalledPanel, 0);
            Grid.SetRow(HomeInstalledPanel, 0);
            Grid.SetColumn(HomeActionsPanel, 0);
            Grid.SetRow(HomeActionsPanel, 1);
            HomeInstalledPanel.Width = double.NaN;
            HomeInstalledPanel.MaxWidth = 680;
            HomeInstalledPanel.HorizontalAlignment = HorizontalAlignment.Stretch;
            HomeInstalledPanel.Margin = new Thickness(0, 0, 0, 16);
            HomeActionsPanel.HorizontalAlignment = HorizontalAlignment.Stretch;
            HomeActionsPanel.MaxWidth = 680;
            HomeActionsPanel.Margin = new Thickness(0, 0, 0, 4);
            HomeBrandText.TextAlignment = TextAlignment.Left;
        }
        else
        {
            HomeContentGrid.ColumnDefinitions[0].Width = new GridLength(0.95, GridUnitType.Star);
            HomeContentGrid.ColumnDefinitions[1].Width = new GridLength(1.05, GridUnitType.Star);
            HomeContentGrid.RowDefinitions[0].Height = new GridLength(1, GridUnitType.Star);
            HomeContentGrid.RowDefinitions[1].Height = GridLength.Auto;
            Grid.SetColumn(HomeInstalledPanel, 1);
            Grid.SetRow(HomeInstalledPanel, 0);
            Grid.SetColumn(HomeActionsPanel, 0);
            Grid.SetRow(HomeActionsPanel, 1);
            HomeInstalledPanel.Width = 560;
            HomeInstalledPanel.MaxWidth = 560;
            HomeInstalledPanel.HorizontalAlignment = HorizontalAlignment.Right;
            HomeInstalledPanel.Margin = new Thickness(0, 14, 10, 0);
            HomeActionsPanel.HorizontalAlignment = HorizontalAlignment.Left;
            HomeActionsPanel.MaxWidth = 560;
            HomeActionsPanel.Margin = new Thickness(0, 0, 10, 8);
            HomeBrandText.TextAlignment = TextAlignment.Right;
        }

        InstalledVersionsList.Height = Math.Clamp((height - 420) * 0.52, 120, 250);
        if (narrow)
        {
            HomeActionButtons.Orientation = Orientation.Vertical;
            LaunchButton.Width = double.NaN;
            HomeModsButton.Width = double.NaN;
            LaunchButton.HorizontalAlignment = HorizontalAlignment.Stretch;
            HomeModsButton.HorizontalAlignment = HorizontalAlignment.Stretch;
            LaunchButton.Margin = new Thickness(0, 0, 0, 8);
            HomeModsButton.Margin = new Thickness(0);
        }
        else
        {
            HomeActionButtons.Orientation = Orientation.Horizontal;
            LaunchButton.Width = 180;
            HomeModsButton.Width = 205;
            LaunchButton.HorizontalAlignment = HorizontalAlignment.Left;
            HomeModsButton.HorizontalAlignment = HorizontalAlignment.Left;
            LaunchButton.Margin = new Thickness(0, 0, 9, 0);
            HomeModsButton.Margin = new Thickness(0);
        }

        AccountLayoutGrid.RowDefinitions.Clear();
        AccountLayoutGrid.ColumnDefinitions.Clear();
        if (compact)
        {
            AccountLayoutGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            AccountLayoutGrid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            AccountLayoutGrid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            Grid.SetColumn(AccountProfilePanel, 0);
            Grid.SetRow(AccountProfilePanel, 0);
            Grid.SetColumn(AccountSkinPanel, 0);
            Grid.SetRow(AccountSkinPanel, 1);
            AccountProfilePanel.Margin = new Thickness(0, 0, 0, 12);
            AccountSkinPanel.Margin = new Thickness(0);
        }
        else
        {
            AccountLayoutGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            AccountLayoutGrid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            Grid.SetColumn(AccountProfilePanel, 0);
            Grid.SetRow(AccountProfilePanel, 0);
            Grid.SetColumn(AccountSkinPanel, 1);
            Grid.SetRow(AccountSkinPanel, 0);
            AccountProfilePanel.Margin = new Thickness(0, 0, 9, 0);
            AccountSkinPanel.Margin = new Thickness(9, 0, 0, 0);
        }
    }

    private void ApplyUiSettings()
    {
        if (ClientPagesRoot is null) return;
        var userScale = Math.Clamp(UiScaleSlider.Value, 80, 130) / 100.0;
        var viewportWidth = MainContentScrollViewer.ActualWidth > 0 ? MainContentScrollViewer.ActualWidth : Math.Max(360, ActualWidth - 80);
        var fitScale = Math.Clamp((viewportWidth - 34) / 940.0, 0.66, 1.30);
        var scale = Math.Min(userScale, fitScale);
        ClientPagesRoot.LayoutTransform = new ScaleTransform(scale, scale);

        // The home scrim is intentionally fully opaque so its slider represents a
        // predictable percentage rather than multiplying a pre-alpha background.
        HomeDimScrim.Opacity = Math.Clamp(HomeDimSlider.Value, 0, 90) / 100.0;

        var panelOpacity = Math.Clamp(PanelOpacitySlider.Value, 45, 100) / 100.0;
        var outlines = OutlineCardsCheckBox.IsChecked == true;
        foreach (var border in GetVisualDescendants(ClientPagesRoot).OfType<Border>())
        {
            if (!_originalPanelBackgrounds.ContainsKey(border))
                _originalPanelBackgrounds[border] = border.Background;
            if (!_originalBorderBrushes.ContainsKey(border))
                _originalBorderBrushes[border] = border.BorderBrush;

            var originalBackground = _originalPanelBackgrounds[border];
            border.Background = originalBackground is null || ReferenceEquals(border, HomeDimScrim)
                ? originalBackground
                : WithOpacity(originalBackground, panelOpacity);

            border.BorderBrush = outlines
                ? _originalBorderBrushes[border]
                : Brushes.Transparent;
        }
    }

    private static Brush WithOpacity(Brush brush, double opacity)
    {
        var clone = (Brush)brush.Clone();
        clone.Opacity = Math.Clamp(opacity, 0.0, 1.0);
        return clone;
    }

    private static IEnumerable<DependencyObject> GetVisualDescendants(DependencyObject root)
    {
        var count = VisualTreeHelper.GetChildrenCount(root);
        for (var i = 0; i < count; i++)
        {
            var child = VisualTreeHelper.GetChild(root, i);
            yield return child;
            foreach (var nested in GetVisualDescendants(child))
                yield return nested;
        }
    }

    private void AnimateActivePage(string page)
    {
        FrameworkElement? activePage = page switch
        {
            "home" => PageHome,
            "versions" => PageVersions,
            "accounts" => PageAccount,
            "gui_editor" => PageControls,
            "stretch" => PageGraphics,
            "files" => PageFiles,
            "settings" => PageSettings,
            "fps" => PageFps,
            "features" => PageFeatures,
            "mods" => PageMods,
            "crosshair" => PageCrosshair,
            "about" => PageAbout,
            _ => PageHome
        };

        if (activePage is null) return;
        activePage.BeginAnimation(UIElement.OpacityProperty, null);
        if (UiAnimationsCheckBox.IsChecked != true)
        {
            activePage.Opacity = 1;
            return;
        }

        activePage.Opacity = 0;
        activePage.BeginAnimation(UIElement.OpacityProperty,
            new DoubleAnimation(0, 1, TimeSpan.FromMilliseconds(170))
            {
                EasingFunction = new CubicEase { EasingMode = EasingMode.EaseOut }
            });
    }

    private void LoadFeatureSettings()
    {
        try
        {
            var path = Path.Combine(ConfigFolder, "game-overlay.json");
            var settings = GameOverlayWindow.LoadSettings(path);
            KeyboardHudCheck.IsChecked = settings.ShowKeyboard;
            MouseHudCheck.IsChecked = settings.ShowMouse;
            CpuHudCheck.IsChecked = settings.ShowCpu;
            KeyboardHudXSlider.Value = settings.KeysXPercent;
            KeyboardHudYSlider.Value = settings.KeysYPercent;
            MouseHudXSlider.Value = settings.MouseXPercent;
            MouseHudYSlider.Value = settings.MouseYPercent;
            CpuHudXSlider.Value = settings.CpuXPercent;
            CpuHudYSlider.Value = settings.CpuYPercent;
            HudScaleSlider.Value = settings.HudScalePercent;
            HudOpacitySlider.Value = settings.HudOpacityPercent;
            FeatureStatusText.Text = "Настройки HUD загружены.";
        }
        catch (Exception ex)
        {
            FeatureStatusText.Text = "Не удалось загрузить настройки HUD: " + ex.Message;
        }
    }

    private void SaveFeatureSettingsButton_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            var path = Path.Combine(ConfigFolder, "game-overlay.json");
            var settings = GameOverlayWindow.LoadSettings(path);

            settings.ShowKeyboard = KeyboardHudCheck.IsChecked == true;
            settings.ShowMouse = MouseHudCheck.IsChecked == true;
            settings.ShowKeyboardMouse = settings.ShowKeyboard || settings.ShowMouse;
            settings.ShowCpu = CpuHudCheck.IsChecked == true;
            settings.KeysXPercent = (int)Math.Round(KeyboardHudXSlider.Value);
            settings.KeysYPercent = (int)Math.Round(KeyboardHudYSlider.Value);
            settings.MouseXPercent = (int)Math.Round(MouseHudXSlider.Value);
            settings.MouseYPercent = (int)Math.Round(MouseHudYSlider.Value);
            settings.CpuXPercent = (int)Math.Round(CpuHudXSlider.Value);
            settings.CpuYPercent = (int)Math.Round(CpuHudYSlider.Value);
            settings.HudScalePercent = (int)Math.Round(HudScaleSlider.Value);
            settings.HudOpacityPercent = (int)Math.Round(HudOpacitySlider.Value);
            Directory.CreateDirectory(ConfigFolder);
            File.WriteAllText(path, JsonSerializer.Serialize(settings, new JsonSerializerOptions { WriteIndented = true }));
            FeatureStatusText.Text = "Готово. Новые настройки HUD применятся при следующем запуске Minecraft.";
            StatusText.Text = "Настройки BL-Features сохранены.";
        }
        catch (Exception ex)
        {
            FeatureStatusText.Text = "Ошибка сохранения HUD: " + ex.Message;
            SaveDiagnostic("BL-Features settings", ex);
        }
    }

    private void SaveStretchPresetButton_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            var preset = (StretchPresetBox.SelectedItem as ComboBoxItem)?.Content?.ToString()
                         ?? "Растянуть на весь экран";
            GameOverlayWindow.SaveDefaultPreset(Path.Combine(ConfigFolder, "game-overlay.json"), preset);
            StatusText.Text = "Пресет окна сохранён. Он применится при следующем запуске Minecraft.";
            SaveSettings();
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "Bounty Launcher — графика", MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private void EnableGpuStretchButton_Click(object sender, RoutedEventArgs e)
    {
        SetGpuStretchEnabled(true);
        GpuStretchStatusText.Text = GetGpuStretchStatusText();
    }

    private void DisableGpuStretchButton_Click(object sender, RoutedEventArgs e)
    {
        SetGpuStretchEnabled(false);
        GpuStretchStatusText.Text = GetGpuStretchStatusText();
    }

    private void SyncGraphicsSettingsFromGame(string gameDirectory)
    {
        try
        {
            var current = BLMinecraftGraphicsOptions.ReadOptions(gameDirectory);
            if (current is null) return;
            current.Save(Path.Combine(ConfigFolder, "minecraft-graphics.json"));
        }
        catch (Exception ex)
        {
            SaveDiagnostic("Sync Minecraft graphics settings", ex);
        }
    }

    private void SaveDiagnostic(string source, Exception error)
    {
        try
        {
            var logPath = Path.Combine(ConfigFolder, "logs", "windows-client.log");
            Directory.CreateDirectory(Path.GetDirectoryName(logPath)!);
            File.AppendAllText(
                logPath,
                $"[{DateTime.Now:yyyy-MM-dd HH:mm:ss}] {source}{Environment.NewLine}{error}{Environment.NewLine}{Environment.NewLine}",
                new UTF8Encoding(false));
        }
        catch
        {
            // Diagnostics must not interrupt game launch or display configuration.
        }
    }

    private void MainWindow_Closed(object? sender, EventArgs e)
    {
        _skinRotateTimer.Stop();
        try { SkinViewport.ReleaseMouseCapture(); } catch { }
        try { _gameOverlay?.Close(); } catch { }
        try
        {
            if (_runningMinecraftProcess is not null && !_runningMinecraftProcess.HasExited)
                _runningMinecraftProcess.Dispose();
        }
        catch { }
        _gameOverlay = null;
        _runningMinecraftProcess = null;
    }
}