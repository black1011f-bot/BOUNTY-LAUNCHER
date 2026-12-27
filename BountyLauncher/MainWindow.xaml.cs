using System;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Linq;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Imaging;
using System.Windows.Media.Media3D;
using Microsoft.Win32;
using CmlLib.Core;
using CmlLib.Core.Auth;
using CmlLib.Core.Auth.Microsoft;
using CmlLib.Core.ProcessBuilder;
using CmlLib.Core.ModLoaders.FabricMC;
using CmlLib.Core.ModLoaders.QuiltMC;

namespace BountyLauncher;

public partial class MainWindow : Window
{
    private MinecraftLauncher? _launcher;
    private JELoginHandler? _loginHandler;
    private MSession? _microsoftSession;
    private bool _busy;
    private CancellationTokenSource? _installCts;

    // Standard Windows Minecraft root and the currently selected game directory.
    private readonly string _minecraftRoot = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), ".minecraft");
    private string _gameDir = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), ".minecraft");
    private string ConfigFolder => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "BL-Launcher");
    private string SettingsFile => Path.Combine(ConfigFolder, "settings.json");
    private string SkinFile => Path.Combine(ConfigFolder, "skin.png");
    private string VideoFolder => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.MyVideos), "BL-Launcher");
    private GameOverlayWindow? _overlay;
    private GameRecordingService? _recordingService;
    private GameStreamingService? _streamingService;
    private string? _savedVersion;
    private LauncherSettings _profile = new();
    private readonly List<VersionEntry> _versionCatalog = new();
    private bool _isRebuildingVersionList;

    private sealed record VersionEntry(string Name, string Type, DateTimeOffset ReleaseTime);

    private sealed class LauncherSettings
    {
        public string Nickname { get; set; } = "Player";
        public string? Version { get; set; }
        public string? SelectedGameDirectory { get; set; }
        public Dictionary<string, string> InstanceVersions { get; set; } = new(StringComparer.OrdinalIgnoreCase);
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

        // Only keyboard/mouse input and system CPU are shown in the gameplay HUD.
        public bool KeystrokesHudEnabled { get; set; } = true;
        public bool CpuHudEnabled { get; set; } = true;
        public string MenuHotkey { get; set; } = "P";
        public string HudKeyForward { get; set; } = "W";
        public string HudKeyLeft { get; set; } = "A";
        public string HudKeyBackward { get; set; } = "S";
        public string HudKeyRight { get; set; } = "D";
        public string HudKeyJump { get; set; } = "Space";
        public string HudKeySneak { get; set; } = "LeftShift";
        public string HudKeySprint { get; set; } = "LeftCtrl";
        public bool KeyboardPanningEnabled { get; set; } = true;
        public bool ThermalProtectionEnabled { get; set; } = true;
        public bool SessionStatsEnabled { get; set; } = true;
        public bool CrosshairEnabled { get; set; } = true;
        public int CrosshairSize { get; set; } = 18;
        public int CrosshairThickness { get; set; } = 2;
        public int CrosshairGap { get; set; } = 4;
        public int CrosshairOpacity { get; set; } = 100;
        public string CrosshairStyle { get; set; } = "Крест";
        public bool SmoothUiAnimations { get; set; } = true;
        public bool PanelBorders { get; set; } = true;
        public int UiScalePercent { get; set; } = 100;
        public int PanelOpacityPercent { get; set; } = 100;
        public string Theme { get; set; } = "Тёмная";

        public string StretchMode { get; set; } = "Сохранять пропорции";
        public string StretchAspect { get; set; } = "16:9";
        public int StretchWidth { get; set; } = 1920;
        public int StretchHeight { get; set; } = 1080;
        public bool KeepAspectRatio { get; set; } = true;
        public bool BorderlessFullscreen { get; set; }
        public bool GpuScalingEnabled { get; set; }
        public bool ReplaceMinecraftPauseMenu { get; set; } = true;
        public string CaptureQuality { get; set; } = "720p";
        public string FfmpegPath { get; set; } = "";
        public string StreamServerUrl { get; set; } = "rtmp://a.rtmp.youtube.com/live2";
        public string StreamKeyProtected { get; set; } = "";
        public int StreamFramerate { get; set; } = 60;
        public string StreamEncoder { get; set; } = "libx264";
        public string StreamBitrate { get; set; } = "6000k";
        public bool StreamCaptureSystemAudio { get; set; } = true;
        public string CurseForgeApiKeyProtected { get; set; } = "";
        public int CaptureFps { get; set; } = 60;
        public bool CaptureHideHud { get; set; } = true;
        public bool CaptureSystemAudio { get; set; } = true;
        public bool CaptureMicrophone { get; set; }
        public bool CapturePauseOnMinimize { get; set; } = true;
        public bool StreamerModeEnabled { get; set; }
        public bool ExtraJvmArgsEnabled { get; set; }
        public string ExtraJvmArgs { get; set; } = "";
        public bool ShowCrashLogs { get; set; } = true;
        public bool AutomaticOptimization { get; set; } = true;
    }

    public MainWindow()
    {
        InitializeComponent();
        ShowPage("home");
        Directory.CreateDirectory(ConfigFolder);
        _loginHandler = JELoginHandlerBuilder.BuildDefault();
        LoadSettings();
        ApplyUiProfile();
        EnsureGameDirectories();
        RefreshHomeSummary();
        BuildSkinPreview(null);
        Loaded += async (_, _) => await InitializeLauncherAsync();
        Closed += (_, _) => _overlay?.Close();
    }


    private void SaveDiagnostic(string source, Exception error)
    {
        if (!_profile.ShowCrashLogs) return;
        try
        {
            var logPath = Path.Combine(_gameDir, "logs", "bl-launcher-errors.log");
            Directory.CreateDirectory(Path.GetDirectoryName(logPath)!);
            File.AppendAllText(logPath,
                $"[{DateTime.Now:yyyy-MM-dd HH:mm:ss}] {source}{Environment.NewLine}{error}{Environment.NewLine}{Environment.NewLine}",
                new UTF8Encoding(false));
        }
        catch
        {
            // Diagnostics must never interrupt the launcher.
        }
    }

    private void EnsureGameDirectories()
    {
        string[] folders =
        {
            "assets", "libraries", "versions", "mods", "resourcepacks", "shaderpacks",
            "saves", "screenshots", "logs", "crash-reports", "config", "datapacks",
            "server-resource-packs", "modpacks"
        };

        Directory.CreateDirectory(_minecraftRoot);
        Directory.CreateDirectory(Path.Combine(_minecraftRoot, "instances"));
        Directory.CreateDirectory(Path.Combine(_minecraftRoot, "modpacks"));
        Directory.CreateDirectory(_gameDir);
        foreach (var folder in folders)
            Directory.CreateDirectory(Path.Combine(_gameDir, folder));
        Directory.CreateDirectory(VideoFolder);
    }

    private GameRecordingSettings CreateGameRecordingSettings() => new(
        _profile.CaptureQuality,
        Math.Clamp(_profile.CaptureFps, 24, 120),
        _profile.CaptureSystemAudio,
        _profile.CaptureMicrophone);

    private GameOverlaySettings CreateOverlaySettings() => new()
    {
        ShowKeystrokes = _profile.KeystrokesHudEnabled,
        ShowCpu = _profile.CpuHudEnabled,
        CrosshairEnabled = _profile.CrosshairEnabled,
        CrosshairStyle = _profile.CrosshairStyle,
        CrosshairSize = _profile.CrosshairSize,
        CrosshairThickness = _profile.CrosshairThickness,
        CrosshairGap = _profile.CrosshairGap,
        CrosshairOpacity = _profile.CrosshairOpacity,
        MenuHotkey = _profile.MenuHotkey,
        KeyForward = _profile.HudKeyForward,
        KeyLeft = _profile.HudKeyLeft,
        KeyBackward = _profile.HudKeyBackward,
        KeyRight = _profile.HudKeyRight,
        KeyJump = _profile.HudKeyJump,
        KeySneak = _profile.HudKeySneak,
        KeySprint = _profile.HudKeySprint,
        StretchMode = _profile.StretchMode,
        StretchAspect = _profile.StretchAspect,
        StretchWidth = _profile.StretchWidth,
        StretchHeight = _profile.StretchHeight,
        KeepAspectRatio = _profile.KeepAspectRatio,
        BorderlessFullscreen = _profile.BorderlessFullscreen,
        CapturePauseOnMinimize = _profile.CapturePauseOnMinimize,
        GpuScalingEnabled = _profile.GpuScalingEnabled,
        ReplacePauseMenu = _profile.ReplaceMinecraftPauseMenu
    };

    private GameStreamingSettings CreateGameStreamingSettings() => new(
        _profile.FfmpegPath,
        _profile.StreamServerUrl,
        UnprotectSecret(_profile.StreamKeyProtected),
        Math.Clamp(_profile.StreamFramerate, 24, 120),
        _profile.StreamEncoder,
        _profile.StreamBitrate,
        _profile.StreamCaptureSystemAudio);

    private static string ProtectSecret(string? value)
    {
        if (string.IsNullOrWhiteSpace(value)) return string.Empty;
        var protectedBytes = ProtectedData.Protect(
            Encoding.UTF8.GetBytes(value.Trim()),
            optionalEntropy: null,
            scope: DataProtectionScope.CurrentUser);
        return Convert.ToBase64String(protectedBytes);
    }

    private static string UnprotectSecret(string? protectedValue)
    {
        if (string.IsNullOrWhiteSpace(protectedValue)) return string.Empty;
        try
        {
            var bytes = Convert.FromBase64String(protectedValue);
            return Encoding.UTF8.GetString(ProtectedData.Unprotect(
                bytes,
                optionalEntropy: null,
                scope: DataProtectionScope.CurrentUser));
        }
        catch
        {
            return string.Empty;
        }
    }

    private string GetCurseForgeApiKey() => UnprotectSecret(_profile.CurseForgeApiKeyProtected);

    private void SaveCurseForgeApiKey(string value)
    {
        if (string.IsNullOrWhiteSpace(value))
            throw new InvalidOperationException("Введи CurseForge API key.");
        _profile.CurseForgeApiKeyProtected = ProtectSecret(value);
        SaveSettings();
    }

    private void SaveStreamKey(string value)
    {
        _profile.StreamKeyProtected = ProtectSecret(value);
        SaveSettings();
    }

    private void PersistOverlaySettings(GameOverlaySettings settings)
    {
        _profile.KeystrokesHudEnabled = settings.ShowKeystrokes;
        _profile.CpuHudEnabled = settings.ShowCpu;
        _profile.CrosshairEnabled = settings.CrosshairEnabled;
        _profile.MenuHotkey = settings.MenuHotkey;
        _profile.HudKeyForward = settings.KeyForward;
        _profile.HudKeyLeft = settings.KeyLeft;
        _profile.HudKeyBackward = settings.KeyBackward;
        _profile.HudKeyRight = settings.KeyRight;
        _profile.HudKeyJump = settings.KeyJump;
        _profile.HudKeySneak = settings.KeySneak;
        _profile.HudKeySprint = settings.KeySprint;
        _profile.CrosshairStyle = settings.CrosshairStyle;
        _profile.CrosshairSize = settings.CrosshairSize;
        _profile.CrosshairThickness = settings.CrosshairThickness;
        _profile.CrosshairGap = settings.CrosshairGap;
        _profile.CrosshairOpacity = settings.CrosshairOpacity;
        _profile.StretchMode = settings.StretchMode;
        _profile.StretchAspect = settings.StretchAspect;
        _profile.StretchWidth = settings.StretchWidth;
        _profile.StretchHeight = settings.StretchHeight;
        _profile.KeepAspectRatio = settings.KeepAspectRatio;
        _profile.BorderlessFullscreen = settings.BorderlessFullscreen;
        _profile.GpuScalingEnabled = settings.GpuScalingEnabled;
        _profile.ReplaceMinecraftPauseMenu = settings.ReplacePauseMenu;
        SaveSettings();
    }

    private void ShowPage(string page)
    {
        PageHome.Visibility = page == "home" ? Visibility.Visible : Visibility.Collapsed;
        PageVersions.Visibility = page == "versions" ? Visibility.Visible : Visibility.Collapsed;
        PageAccounts.Visibility = page == "accounts" ? Visibility.Visible : Visibility.Collapsed;
        PageSkins.Visibility = page == "skins" ? Visibility.Visible : Visibility.Collapsed;
        PageSettings.Visibility = page == "settings" ? Visibility.Visible : Visibility.Collapsed;
        PagePerformance.Visibility = page == "performance" ? Visibility.Visible : Visibility.Collapsed;
        PageControls.Visibility = Visibility.Collapsed;
        PageAbout.Visibility = page == "about" ? Visibility.Visible : Visibility.Collapsed;

        var extraPages = new HashSet<string>(StringComparer.Ordinal)
        {
            "content", "features", "crosshair", "themes", "textures", "updates", "help",
            "stretch", "recording", "advanced", "controls"
        };
        var showExtra = extraPages.Contains(page);
        PageExtra.Visibility = showExtra ? Visibility.Visible : Visibility.Collapsed;
        if (showExtra)
        {
            ExtraPageContent.Children.Clear();
            ExtraPageContent.Children.Add(BuildExtraPage(page));
        }

        PageTitleText.Text = page switch
        {
            "versions" => "Версии",
            "accounts" => "Аккаунты",
            "skins" => "Скины",
            "settings" => "Настройки",
            "performance" => "Графика и FPS",
            "controls" => "Управление",
            "about" => "О лаунчере",
            "content" => "Игровые файлы",
            "features" => "BL-Features",
            "crosshair" => "Прицел",
            "themes" => "Темы",
            "textures" => "Визуальные ресурсы",
            "updates" => "Обновления",
            "help" => "Помощь",
            "stretch" => "Растяг",
            "recording" => "Запись экрана",
            "advanced" => "Дополнительно",
            _ => "Главная"
        };

        SetNavActive(page);
        AnimateActivePage(page);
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
            (NavPerformanceButton, "performance"),
            (NavControlsButton, "controls"),
            (NavSettingsButton, "settings"),
            (NavContentButton, "content"),
            (NavFeaturesButton, "features"),
            (NavCrosshairButton, "crosshair"),
            (NavThemesButton, "themes"),
            (NavTexturesButton, "textures"),
            (NavUpdatesButton, "updates"),
            (NavHelpButton, "help"),
            (NavStretchButton, "stretch"),
            (NavRecordingButton, "recording"),
            (NavAdvancedButton, "advanced"),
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

    private void NavContentButton_Click(object sender, RoutedEventArgs e) => ShowPage("content");
    private void NavFeaturesButton_Click(object sender, RoutedEventArgs e) => ShowPage("features");
    private void NavCrosshairButton_Click(object sender, RoutedEventArgs e) => ShowPage("crosshair");
    private void NavThemesButton_Click(object sender, RoutedEventArgs e) => ShowPage("themes");
    private void NavTexturesButton_Click(object sender, RoutedEventArgs e) => ShowPage("textures");
    private void NavUpdatesButton_Click(object sender, RoutedEventArgs e) => ShowPage("updates");
    private void NavHelpButton_Click(object sender, RoutedEventArgs e) => ShowPage("help");
    private void NavStretchButton_Click(object sender, RoutedEventArgs e) => ShowPage("stretch");
    private void NavRecordingButton_Click(object sender, RoutedEventArgs e) => ShowPage("recording");
    private void NavAdvancedButton_Click(object sender, RoutedEventArgs e) => ShowPage("advanced");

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
        if (IsLoaded && !_isRebuildingVersionList) SaveSettings();
    }

    private void VersionFilter_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (IsLoaded) ApplyVersionFilter();
    }

    private void VersionSearchBox_TextChanged(object sender, TextChangedEventArgs e)
    {
        if (IsLoaded) ApplyVersionFilter();
    }

    private void ApplyVersionFilter()
    {
        var selectedBeforeFilter = VersionBox.SelectedItem?.ToString() ?? _savedVersion;
        var filter = (VersionFilterBox.SelectedItem as ComboBoxItem)?.Content?.ToString() ?? "Все версии";
        var search = VersionSearchBox.Text?.Trim() ?? string.Empty;
        IEnumerable<VersionEntry> filtered = _versionCatalog.OrderByDescending(v => v.ReleaseTime);

        filtered = filter switch
        {
            "Релизы" => filtered.Where(v => v.Type.Equals("release", StringComparison.OrdinalIgnoreCase)),
            "Снапшоты" => filtered.Where(v => v.Type.Equals("snapshot", StringComparison.OrdinalIgnoreCase)),
            "Беты" => filtered.Where(v => v.Type.Equals("old_beta", StringComparison.OrdinalIgnoreCase)),
            "Альфы" => filtered.Where(v => v.Type.Equals("old_alpha", StringComparison.OrdinalIgnoreCase)),
            "Локальные" => filtered.Where(v =>
                v.Type.Equals("local", StringComparison.OrdinalIgnoreCase) ||
                v.Name.Contains("forge", StringComparison.OrdinalIgnoreCase) ||
                v.Name.Contains("fabric", StringComparison.OrdinalIgnoreCase) ||
                v.Name.Contains("quilt", StringComparison.OrdinalIgnoreCase) ||
                v.Name.Contains("neoforge", StringComparison.OrdinalIgnoreCase)),
            _ => filtered
        };

        if (!string.IsNullOrWhiteSpace(search))
            filtered = filtered.Where(v => v.Name.Contains(search, StringComparison.OrdinalIgnoreCase));

        var entries = filtered.ToList();
        _isRebuildingVersionList = true;
        try
        {
            VersionBox.Items.Clear();
            foreach (var entry in entries) VersionBox.Items.Add(entry.Name);
            if (!string.IsNullOrWhiteSpace(selectedBeforeFilter) && VersionBox.Items.Contains(selectedBeforeFilter))
                VersionBox.SelectedItem = selectedBeforeFilter;
            else if (VersionBox.Items.Count > 0)
                VersionBox.SelectedIndex = 0;
        }
        finally
        {
            _isRebuildingVersionList = false;
        }

        RefreshHomeSummary();
        StatusText.Text = $"Показано версий: {entries.Count} / {_versionCatalog.Count}.";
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
        values["fullscreen"] = "false"; // BL-Launcher manages windowed/borderless mode itself.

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
            _profile = settings;
            _profile.InstanceVersions ??= new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            if (!string.IsNullOrWhiteSpace(settings.SelectedGameDirectory))
            {
                try
                {
                    var requested = Path.GetFullPath(settings.SelectedGameDirectory);
                    var root = Path.GetFullPath(_minecraftRoot);
                    var rootPrefix = root.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar)
                        + Path.DirectorySeparatorChar;
                    if (string.Equals(requested, root, StringComparison.OrdinalIgnoreCase) ||
                        requested.StartsWith(rootPrefix, StringComparison.OrdinalIgnoreCase))
                    {
                        _gameDir = requested;
                    }
                }
                catch
                {
                    _gameDir = _minecraftRoot;
                }
            }

            NickBox.Text = settings.Nickname;
            _savedVersion = settings.Version;
            if (_profile.InstanceVersions.TryGetValue(_gameDir, out var savedInstanceVersion))
                _savedVersion = savedInstanceVersion;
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
            _profile.Nickname = NickBox.Text.Trim();
            var selectedVersion = VersionBox.SelectedItem?.ToString();
            var versionToSave = !string.IsNullOrWhiteSpace(selectedVersion)
                ? selectedVersion
                : _savedVersion;
            if (!string.IsNullOrWhiteSpace(versionToSave))
            {
                _profile.Version = versionToSave;
                _profile.InstanceVersions[_gameDir] = versionToSave;
            }
            _profile.SelectedGameDirectory = _gameDir;
            _profile.Ram = (RamBox.SelectedItem as ComboBoxItem)?.Content?.ToString() ?? "4096 MB";
            _profile.AccountMode = AccountModeBox.SelectedIndex;
            _profile.RenderDistance = SelectedNumber(RenderDistanceBox, 8);
            _profile.SimulationDistance = SelectedNumber(SimulationDistanceBox, 6);
            _profile.FpsLimit = SelectedValue(FpsLimitBox) == "Без ограничений" ? 260 : SelectedNumber(FpsLimitBox, 60);
            _profile.GraphicsPreset = SelectedValue(GraphicsPresetBox) == "Красивая" ? "fancy" : "fast";
            _profile.Clouds = SelectedValue(CloudsBox) switch { "Выключены" => "off", "Красивые" => "fancy", _ => "fast" };
            _profile.Particles = SelectedValue(ParticlesBox) switch { "Минимум" => "minimal", "Уменьшенные" => "decreased", _ => "all" };
            _profile.SmoothLighting = SmoothLightingCheck.IsChecked == true;
            _profile.EntityShadows = EntityShadowsCheck.IsChecked == true;
            _profile.VSync = VSyncCheck.IsChecked == true;
            File.WriteAllText(SettingsFile,
                JsonSerializer.Serialize(_profile, new JsonSerializerOptions { WriteIndented = true }));
        }
        catch (Exception ex)
        {
            StatusText.Text = "Не удалось сохранить настройки: " + ex.Message;
        }
    }

    private StackPanel BuildExtraPage(string page)
    {
        var root = new StackPanel { Margin = new Thickness(0, 0, 10, 4) };
        switch (page)
        {
            case "controls":
                AddPageHeader(root, "КЛАВИАТУРА И МЫШЬ", "Управление", "Назначения клавиш напрямую записываются в options.txt Minecraft Java и используются игрой при следующем запуске.");
                var movement = AddPageCard(root, "Передвижение", "Кликни по текущей клавише и нажми новую.");
                AddMinecraftControlRow(movement, "Вперёд", "key_key.forward", "key.keyboard.w");
                AddMinecraftControlRow(movement, "Назад", "key_key.back", "key.keyboard.s");
                AddMinecraftControlRow(movement, "Влево", "key_key.left", "key.keyboard.a");
                AddMinecraftControlRow(movement, "Вправо", "key_key.right", "key.keyboard.d");
                AddMinecraftControlRow(movement, "Прыжок", "key_key.jump", "key.keyboard.space");
                AddMinecraftControlRow(movement, "Присесть", "key_key.sneak", "key.keyboard.left.shift");
                AddMinecraftControlRow(movement, "Бег", "key_key.sprint", "key.keyboard.left.control");

                var gameplay = AddPageCard(root, "Действия", "Изменения применяются к самой игре, а не только к индикатору клавиш.");
                AddMinecraftControlRow(gameplay, "Инвентарь", "key_key.inventory", "key.keyboard.e");
                AddMinecraftControlRow(gameplay, "Выбросить предмет", "key_key.drop", "key.keyboard.q");
                AddMinecraftControlRow(gameplay, "Чат", "key_key.chat", "key.keyboard.t");
                AddMinecraftControlRow(gameplay, "Список игроков", "key_key.playerlist", "key.keyboard.tab");
                AddMinecraftControlRow(gameplay, "Скриншот", "key_key.screenshot", "key.keyboard.f2");
                AddMinecraftControlRow(gameplay, "Сменить вид", "key_key.togglePerspective", "key.keyboard.f5");
                AddMinecraftControlRow(gameplay, "Сменить руку", "key_key.swapOffhand", "key.keyboard.f");
                for (var slot = 1; slot <= 9; slot++)
                    AddMinecraftControlRow(gameplay, "Слот " + slot, "key_key.hotbar." + slot, "key.keyboard." + slot);
                AddMinecraftMouseControlRow(gameplay, "Взять блок (пипетка)", "key_key.pickItem", "key.mouse.middle");
                AddMinecraftMouseControlRow(gameplay, "Атака / разрушение", "key_key.attack", "key.mouse.left");
                AddMinecraftMouseControlRow(gameplay, "Использовать / поставить", "key_key.use", "key.mouse.right");

                var controlTools = AddPageCard(root, "Управление профилем", "Восстановление стандартных назначений и ручное редактирование файла.");
                AddButtonRow(controlTools, "Сбросить клавиши на стандартные", "СБРОСИТЬ", ResetGameControls);
                AddDivider(controlTools);
                AddButtonRow(controlTools, "Открыть options.txt", "ОТКРЫТЬ", () => OpenOptionsFileButton_Click(this, new RoutedEventArgs()));
                AddPageNote(root, "Назначения хранятся в options.txt активного Windows-профиля Minecraft. Для обычной игры это %APPDATA%\\.minecraft, для импортированной сборки — отдельная папка instances.");
                break;

            case "stretch":
                AddPageHeader(root, "ЭКРАН И МАСШТАБ", "Растяг", "Выбор режима изображения Minecraft для мониторов с разным разрешением и соотношением сторон.");
                var stretch = AddPageCard(root, "Режим отображения", "Параметры применяются к реальному окну Minecraft при запуске игры.");
                AddChoiceRow(stretch, "Режим растягивания", "Выбери поведение изображения на экране.", new[] { "Сохранять пропорции", "Растянуть на весь экран", "По центру без растягивания" }, _profile.StretchMode, value => UpdateProfile(s => s.StretchMode = value));
                AddDivider(stretch);
                AddChoiceRow(stretch, "Соотношение сторон", "Базовый формат целевого изображения.", new[] { "16:9", "16:10", "4:3", "21:9", "Свободное" }, _profile.StretchAspect, value => UpdateProfile(s => s.StretchAspect = value));
                AddSliderRow(stretch, "Ширина окна", "Целевая ширина в пикселях. Диапазон 800–7680.", 800, 7680, _profile.StretchWidth, value => UpdateProfile(s => s.StretchWidth = value), " px");
                AddSliderRow(stretch, "Высота окна", "Целевая высота в пикселях. Диапазон 600–4320.", 600, 4320, _profile.StretchHeight, value => UpdateProfile(s => s.StretchHeight = value), " px");
                AddToggleRow(stretch, "Сохранять соотношение сторон", "Не допускать геометрического искажения изображения.", _profile.KeepAspectRatio, value => UpdateProfile(s => s.KeepAspectRatio = value));
                AddToggleRow(stretch, "GPU-масштабирование", "Переключать монитор на выбранный режим вывода, чтобы видеодрайвер масштабировал изображение. Поддержка зависит от монитора и настроек драйвера.", _profile.GpuScalingEnabled, value => UpdateProfile(s => s.GpuScalingEnabled = value));
                AddDivider(stretch);
                AddToggleRow(stretch, "Оконный режим без рамки", "Подготовить запуск в borderless fullscreen.", _profile.BorderlessFullscreen, value => UpdateProfile(s => s.BorderlessFullscreen = value));
                AddPageNote(root, "BL-Launcher проверяет, поддерживается ли выбранное разрешение монитором, временно переключает режим вывода Windows и возвращает исходный режим после закрытия игры. Фактический режим Full-screen/Aspect ratio задаётся драйвером NVIDIA, AMD или Intel; включи нужное правило масштабирования в панели видеокарты.");
                break;

            case "recording":
                AddPageHeader(root, "ЗАПИСЬ В ИГРЕ", "Запись экрана", "Записывай именно окно Minecraft. Управление записью доступно из BL-Menu во время игры.");
                var capture = AddPageCard(root, "ПАРАМЕТРЫ ВИДЕО", "Параметры применяются к следующей записи Minecraft.");
                AddChoiceRow(capture, "Разрешение записи", "Выходное разрешение видеофайла.", new[] { "540p", "720p", "1080p", "1440p" }, _profile.CaptureQuality, value => UpdateProfile(s => s.CaptureQuality = value));
                AddSliderRow(capture, "Частота кадров", "Целевая частота кадров ролика.", 24, 120, _profile.CaptureFps, value => UpdateProfile(s => s.CaptureFps = value), " FPS");
                AddDivider(capture);
                AddToggleRow(capture, "Звук игры и системы", "Записывать звук, который воспроизводит Windows.", _profile.CaptureSystemAudio, value => UpdateProfile(s => s.CaptureSystemAudio = value));
                AddToggleRow(capture, "Микрофон", "Добавлять голос с устройства записи Windows.", _profile.CaptureMicrophone, value => UpdateProfile(s => s.CaptureMicrophone = value));
                AddToggleRow(capture, "Пауза при сворачивании", "Приостанавливать видео, пока окно Minecraft свёрнуто.", _profile.CapturePauseOnMinimize, value => UpdateProfile(s => s.CapturePauseOnMinimize = value));
                var files = AddPageCard(root, "ФАЙЛЫ ЗАПИСИ И ДОСТУП", "Готовые MP4 сохраняются в папку Видео\\BL-Launcher.");
                AddButtonRow(files, "Открыть папку записей", "ОТКРЫТЬ", () => OpenFolder(VideoFolder));
                AddButtonRow(files, "Разрешение микрофона Windows", "НАСТРОИТЬ", OpenMicrophonePrivacySettings);
                AddPageNote(root, "Во время игры открой BL-Menu → «Запись экрана» → «Начать запись». BL-Launcher захватывает только окно Minecraft, создаёт MP4 и использует аппаратное H.264-кодирование, если оно доступно.");

                var stream = AddPageCard(root, "ПРЯМОЙ ЭФИР RTMP", "Запуск трансляции из BL-Menu во время игры. Для захвата окна нужен ffmpeg.exe со входами gdigrab и, при включённом звуке, wasapi.");
                var ffmpegLabel = new TextBlock { Text = "ПУТЬ К FFMPEG.EXE", Foreground = new SolidColorBrush(Color.FromRgb(145, 157, 173)), FontSize = 9, FontWeight = FontWeights.Bold, Margin = new Thickness(0, 8, 0, 5) };
                stream.Children.Add(ffmpegLabel);
                var ffmpegBox = new TextBox { Text = _profile.FfmpegPath, Height = 38, Margin = new Thickness(0, 0, 0, 7) };
                ffmpegBox.LostFocus += (_, _) => UpdateProfile(s => s.FfmpegPath = ffmpegBox.Text.Trim().Trim('"'));
                stream.Children.Add(ffmpegBox);
                AddButtonRow(stream, "Выбрать ffmpeg.exe", "ОБЗОР", () =>
                {
                    var dialog = new OpenFileDialog { Title = "Выбери ffmpeg.exe", Filter = "FFmpeg (ffmpeg.exe)|ffmpeg.exe|Программы (*.exe)|*.exe", CheckFileExists = true };
                    if (dialog.ShowDialog(this) == true)
                    {
                        ffmpegBox.Text = dialog.FileName;
                        UpdateProfile(s => s.FfmpegPath = dialog.FileName);
                    }
                });

                var serverLabel = new TextBlock { Text = "RTMP-СЕРВЕР", Foreground = new SolidColorBrush(Color.FromRgb(145, 157, 173)), FontSize = 9, FontWeight = FontWeights.Bold, Margin = new Thickness(0, 12, 0, 5) };
                stream.Children.Add(serverLabel);
                var serverBox = new TextBox { Text = _profile.StreamServerUrl, Height = 38, Margin = new Thickness(0, 0, 0, 8) };
                serverBox.LostFocus += (_, _) => UpdateProfile(s => s.StreamServerUrl = serverBox.Text.Trim());
                stream.Children.Add(serverBox);

                var keyLabel = new TextBlock { Text = "КЛЮЧ ТРАНСЛЯЦИИ", Foreground = new SolidColorBrush(Color.FromRgb(145, 157, 173)), FontSize = 9, FontWeight = FontWeights.Bold, Margin = new Thickness(0, 5, 0, 5) };
                stream.Children.Add(keyLabel);
                var streamKeyBox = new PasswordBox { Height = 38, Padding = new Thickness(11, 7, 11, 7), Background = new SolidColorBrush(Color.FromRgb(32, 38, 48)), Foreground = Brushes.White, BorderBrush = new SolidColorBrush(Color.FromRgb(48, 57, 70)), BorderThickness = new Thickness(1), Margin = new Thickness(0, 0, 0, 7) };
                stream.Children.Add(streamKeyBox);
                var streamKeyStatus = new TextBlock { Text = string.IsNullOrWhiteSpace(_profile.StreamKeyProtected) ? "Ключ ещё не сохранён." : "Ключ сохранён в зашифрованном виде для текущего пользователя Windows.", Foreground = new SolidColorBrush(Color.FromRgb(145, 157, 173)), FontSize = 10, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 0, 0, 8) };
                stream.Children.Add(streamKeyStatus);
                AddButtonRow(stream, "Сохранить ключ трансляции", "СОХРАНИТЬ", () =>
                {
                    if (string.IsNullOrWhiteSpace(streamKeyBox.Password))
                    {
                        MessageBox.Show("Введи ключ трансляции перед сохранением.", "BL-Launcher", MessageBoxButton.OK, MessageBoxImage.Information);
                        return;
                    }
                    SaveStreamKey(streamKeyBox.Password);
                    streamKeyBox.Clear();
                    streamKeyStatus.Text = "Ключ сохранён в зашифрованном виде для текущего пользователя Windows.";
                });
                AddChoiceRow(stream, "Кодировщик видео", "Аппаратные варианты доступны только при поддержке FFmpeg и драйвера видеокарты.", new[] { "libx264", "h264_nvenc", "h264_amf", "h264_qsv" }, _profile.StreamEncoder, value => UpdateProfile(s => s.StreamEncoder = value));
                AddChoiceRow(stream, "Битрейт видео", "Ориентировочная пропускная способность эфира.", new[] { "4500k", "6000k", "8000k", "12000k" }, _profile.StreamBitrate, value => UpdateProfile(s => s.StreamBitrate = value));
                AddSliderRow(stream, "FPS трансляции", "Частота кадров прямого эфира.", 24, 120, _profile.StreamFramerate, value => UpdateProfile(s => s.StreamFramerate = value), " FPS");
                AddToggleRow(stream, "Звук системы", "Передавать системный звук через WASAPI loopback. Нужна сборка FFmpeg с поддержкой wasapi.", _profile.StreamCaptureSystemAudio, value => UpdateProfile(s => s.StreamCaptureSystemAudio = value));
                AddPageNote(root, "Трансляция запускается из BL-Menu → «Трансляция». Используй RTMP/RTMPS-адрес сервера и ключ, полученные у своей платформы. Ключ хранится через Windows DPAPI; FFmpeg запускается отдельно и не включается в EXE лаунчера.");
                break;

            case "advanced":
                AddPageHeader(root, "РАСШИРЕННЫЕ ПАРАМЕТРЫ", "Дополнительно", "Системные параметры и диагностика BL-Launcher.");
                var jvm = AddPageCard(root, "Java Virtual Machine", "Дополнительные аргументы JVM передаются игре при запуске. Используй только параметры, в назначении которых уверен.");
                AddToggleRow(jvm, "Включить дополнительные JVM-аргументы", "Передавать строку ниже в команду запуска.", _profile.ExtraJvmArgsEnabled, value => UpdateProfile(s => s.ExtraJvmArgsEnabled = value));
                var argsBox = new TextBox
                {
                    Text = _profile.ExtraJvmArgs,
                    Height = 82,
                    AcceptsReturn = true,
                    TextWrapping = TextWrapping.Wrap,
                    VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
                    Margin = new Thickness(0, 9, 0, 4)
                };
                argsBox.TextChanged += (_, _) => { if (IsLoaded) UpdateProfile(s => s.ExtraJvmArgs = argsBox.Text); };
                jvm.Children.Add(argsBox);
                var diagnostic = AddPageCard(root, "Диагностика", "Настройки журналов и запуска.");
                AddToggleRow(diagnostic, "Показывать сведения о сбоях", "Сохранять и показывать сообщения об ошибках запуска.", _profile.ShowCrashLogs, value => UpdateProfile(s => s.ShowCrashLogs = value));
                AddDivider(diagnostic);
                AddToggleRow(diagnostic, "Автоприменение графики", "Автоматически записывать выбранные параметры графики в options.txt перед запуском Minecraft.", _profile.AutomaticOptimization, value => UpdateProfile(s => s.AutomaticOptimization = value));
                AddDivider(diagnostic);
                AddButtonRow(diagnostic, "Открыть папку журналов", "ОТКРЫТЬ", () => OpenFolder(Path.Combine(_gameDir, "logs")));
                AddPageNote(root, "Пользовательские JVM-аргументы добавляются к стандартным параметрам запуска. При включённом журнале ошибок подробности сбоев сохраняются в logs\\bl-launcher-errors.log.");
                break;

            case "features":
                AddPageHeader(root, "ИГРОВЫЕ ИНДИКАТОРЫ", "HUD и BL-Menu", "На экране игры остаются только клавиатура/мышь и загрузка CPU. BL-Menu вызывается назначенной клавишей.");
                var hud = AddPageCard(root, "HUD во время игры", "Без CPS, Network HUD и дополнительных экранных кнопок.");
                AddToggleRow(hud, "Клавиатура и мышь", "Показывать нажатия назначенных клавиш, ЛКМ, ПКМ и колесо мыши.", _profile.KeystrokesHudEnabled, value => UpdateProfile(s => s.KeystrokesHudEnabled = value));
                AddDivider(hud);
                AddToggleRow(hud, "CPU", "Показывать загрузку процессора, которую использует процесс Minecraft.", _profile.CpuHudEnabled, value => UpdateProfile(s => s.CpuHudEnabled = value));

                var menu = AddPageCard(root, "BL-Menu", "Отдельной кнопки вызова на экране нет. Меню открывается горячей клавишей во время игры.");
                AddKeyBindingRow(menu, "Клавиша BL-Menu", "По умолчанию P. Назначь любую другую клавишу.", s => s.MenuHotkey, (s, v) => s.MenuHotkey = v);
                AddToggleRow(menu, "Заменять меню паузы Minecraft (Esc)", "Перехватывать Esc в игровом окне и открывать BL-Menu вместо стандартного экрана паузы Minecraft.", _profile.ReplaceMinecraftPauseMenu, value => UpdateProfile(s => s.ReplaceMinecraftPauseMenu = value));

                var keys = AddPageCard(root, "Клавиши Keystrokes HUD", "Измени физические клавиши, которые отображаются в игровом оверлее.");
                AddKeyBindingRow(keys, "Вперёд", "Клавиша движения вперёд.", s => s.HudKeyForward, (s, v) => s.HudKeyForward = v);
                AddKeyBindingRow(keys, "Влево", "Клавиша движения влево.", s => s.HudKeyLeft, (s, v) => s.HudKeyLeft = v);
                AddKeyBindingRow(keys, "Назад", "Клавиша движения назад.", s => s.HudKeyBackward, (s, v) => s.HudKeyBackward = v);
                AddKeyBindingRow(keys, "Вправо", "Клавиша движения вправо.", s => s.HudKeyRight, (s, v) => s.HudKeyRight = v);
                AddKeyBindingRow(keys, "Прыжок", "Клавиша прыжка.", s => s.HudKeyJump, (s, v) => s.HudKeyJump = v);
                AddKeyBindingRow(keys, "Присесть", "Клавиша приседания.", s => s.HudKeySneak, (s, v) => s.HudKeySneak = v);
                AddKeyBindingRow(keys, "Бег", "Клавиша бега.", s => s.HudKeySprint, (s, v) => s.HudKeySprint = v);
                AddPageNote(root, "BL-Menu и HUD работают поверх отдельного окна Minecraft. Оверлей появляется, когда окно игры активно; для совместимости используйте оконный или borderless-режим.");
                break;

            case "crosshair":
                AddPageHeader(root, "ИГРОВОЙ ИНТЕРФЕЙС", "Прицел", "Настройка прицела поверх игрового мира Minecraft.");
                var crosshair = AddPageCard(root, "Основные параметры", "Настройки сохраняются отдельно от графики.");
                AddToggleRow(crosshair, "Показывать прицел", "Включать прицел во время игры.", _profile.CrosshairEnabled, value => UpdateProfile(s => s.CrosshairEnabled = value));
                AddDivider(crosshair);
                AddChoiceRow(crosshair, "Тип прицела", "Форма центрального маркера.", new[] { "Крест", "Точка", "Круг", "Квадрат" }, _profile.CrosshairStyle, value => UpdateProfile(s => s.CrosshairStyle = value));
                AddSliderRow(crosshair, "Размер", "Размер маркера.", 8, 64, _profile.CrosshairSize, value => UpdateProfile(s => s.CrosshairSize = value), " px");
                AddSliderRow(crosshair, "Толщина", "Толщина линий.", 1, 8, _profile.CrosshairThickness, value => UpdateProfile(s => s.CrosshairThickness = value), " px");
                AddSliderRow(crosshair, "Зазор", "Расстояние между линиями и центром.", 0, 24, _profile.CrosshairGap, value => UpdateProfile(s => s.CrosshairGap = value), " px");
                AddSliderRow(crosshair, "Прозрачность", "Непрозрачность прицела.", 10, 100, _profile.CrosshairOpacity, value => UpdateProfile(s => s.CrosshairOpacity = value), "%");
                AddPageNote(root, "Прицел отрисовывается отдельным Windows-оверлеем поверх активного окна Minecraft. Для отображения поверх игры используется оконный или borderless-режим.");
                break;

            case "themes":
                AddPageHeader(root, "ОФОРМЛЕНИЕ КЛИЕНТА", "Темы", "Внешний вид BL-Launcher на Windows.");
                var theme = AddPageCard(root, "Цветовая схема", "Базовая палитра остаётся тёмной, чёрно-белой и графитовой.");
                AddChoiceRow(theme, "Тема", "Профиль оформления.", new[] { "Тёмная", "Высокий контраст" }, _profile.Theme, value => UpdateProfile(s => s.Theme = value));
                AddToggleRow(theme, "Плавные анимации", "Переходы между разделами и окнами.", _profile.SmoothUiAnimations, value => UpdateProfile(s => s.SmoothUiAnimations = value));
                AddDivider(theme);
                AddToggleRow(theme, "Контуры карточек", "Тонкие границы вокруг панелей.", _profile.PanelBorders, value => UpdateProfile(s => s.PanelBorders = value));
                var scale = AddPageCard(root, "Масштаб и прозрачность", "Масштаб интерфейса и прозрачность карточек сохраняются в профиле клиента.");
                AddSliderRow(scale, "Масштаб интерфейса", "Процент от базового размера.", 80, 150, _profile.UiScalePercent, value => UpdateProfile(s => s.UiScalePercent = value), "%");
                AddSliderRow(scale, "Непрозрачность панелей", "Непрозрачность карточек.", 60, 100, _profile.PanelOpacityPercent, value => UpdateProfile(s => s.PanelOpacityPercent = value), "%");
                break;

            case "textures":
                AddPageHeader(root, "ВСТРОЕННЫЕ ВИЗУАЛЫ", "Визуальные ресурсы", "Внутренние элементы интерфейса BL-Launcher.");
                var visual = AddPageCard(root, "Папки игровых ресурсов", "Windows-версия использует стандартные каталоги Minecraft Java.");
                AddInfoRow(visual, "Resource Packs", Path.Combine(_gameDir, "resourcepacks"));
                AddDivider(visual);
                AddInfoRow(visual, "Shader Packs", Path.Combine(_gameDir, "shaderpacks"));
                AddDivider(visual);
                AddInfoRow(visual, "Моды", Path.Combine(_gameDir, "mods"));
                AddDivider(visual);
                AddInfoRow(visual, "Модпаки", Path.Combine(_gameDir, "modpacks"));
                AddPageNote(root, "Файлы модов и ресурсов хранятся в стандартных Windows-каталогах активного профиля Minecraft.");
                break;

            case "content":
                AddPageHeader(root, "ФАЙЛЫ WINDOWS", "Игровые файлы", "Стандартная папка Minecraft Java для Windows и отдельная папка видео BL-Launcher.");
                var paths = AddPageCard(root, "Игровые файлы Windows", "Активный профиль: " + _gameDir);
                AddButtonRow(paths, "Папка активного игрового профиля", "ОТКРЫТЬ", () => OpenFolder(_gameDir));
                AddDivider(paths);
                AddButtonRow(paths, "Общая папка Minecraft (.minecraft)", "ОТКРЫТЬ", () => OpenFolder(_minecraftRoot));
                AddDivider(paths);
                AddButtonRow(paths, "Установленные версии", "ОТКРЫТЬ", () => OpenFolder(Path.Combine(_gameDir, "versions")));
                AddDivider(paths);
                AddButtonRow(paths, "Моды", "ОТКРЫТЬ", () => OpenFolder(Path.Combine(_gameDir, "mods")));
                AddDivider(paths);
                AddButtonRow(paths, "Текстурпаки / Resource Packs", "ОТКРЫТЬ", () => OpenFolder(Path.Combine(_gameDir, "resourcepacks")));
                AddDivider(paths);
                AddButtonRow(paths, "Шейдерпаки", "ОТКРЫТЬ", () => OpenFolder(Path.Combine(_gameDir, "shaderpacks")));
                AddDivider(paths);
                AddButtonRow(paths, "Модпаки", "ОТКРЫТЬ", () => OpenFolder(Path.Combine(_gameDir, "modpacks")));
                AddDivider(paths);
                AddButtonRow(paths, "Миры", "ОТКРЫТЬ", () => OpenFolder(Path.Combine(_gameDir, "saves")));
                AddDivider(paths);
                AddButtonRow(paths, "Скриншоты", "ОТКРЫТЬ", () => OpenFolder(Path.Combine(_gameDir, "screenshots")));
                AddDivider(paths);
                AddButtonRow(paths, "Журналы", "ОТКРЫТЬ", () => OpenFolder(Path.Combine(_gameDir, "logs")));
                AddDivider(paths);
                AddButtonRow(paths, "Библиотеки Minecraft", "ОТКРЫТЬ", () => OpenFolder(Path.Combine(_gameDir, "libraries")));
                AddDivider(paths);
                AddButtonRow(paths, "Видео BL-Launcher", "ОТКРЫТЬ", () => OpenFolder(VideoFolder));
                AddButtonRow(paths, "Выбрать и запустить видео", "ОТКРЫТЬ", () => PlayVideoButton_Click(this, new RoutedEventArgs()));
                AddDivider(paths);
                AddButtonRow(paths, "Добавить мод (.jar)", "ДОБАВИТЬ", () => AddMinecraftFile("mods", "Файлы модов (*.jar)|*.jar", "Выбери Java-мод"));
                AddButtonRow(paths, "Добавить текстурпак (.zip)", "ДОБАВИТЬ", () => AddMinecraftFile("resourcepacks", "Пак ресурсов (*.zip)|*.zip", "Выбери текстурпак"));
                AddButtonRow(paths, "Добавить шейдерпак (.zip)", "ДОБАВИТЬ", () => AddMinecraftFile("shaderpacks", "Шейдерпак (*.zip)|*.zip", "Выбери шейдерпак"));
                AddButtonRow(paths, "Сохранить архив модпака", "ДОБАВИТЬ", () => AddMinecraftFile("modpacks", "Модпаки (*.zip;*.mrpack)|*.zip;*.mrpack", "Выбери архив модпака"));
                AddButtonRow(paths, "Импортировать Modrinth (.mrpack)", "ИМПОРТ", () => ImportModrinthPackButton_Click(this, new RoutedEventArgs()));

                var curseForge = AddPageCard(root, "CURSEFORGE", "Поиск Minecraft-модпаков и установка ZIP-архивов CurseForge. Нужен собственный API key из Console CurseForge.");
                var curseKeyStatus = new TextBlock
                {
                    Text = string.IsNullOrWhiteSpace(_profile.CurseForgeApiKeyProtected)
                        ? "API key не сохранён."
                        : "API key сохранён в зашифрованном виде для текущего пользователя Windows.",
                    Foreground = new SolidColorBrush(Color.FromRgb(145, 157, 173)),
                    FontSize = 10,
                    TextWrapping = TextWrapping.Wrap,
                    Margin = new Thickness(0, 0, 0, 8)
                };
                curseForge.Children.Add(curseKeyStatus);
                var curseKeyBox = new PasswordBox
                {
                    Height = 38,
                    Padding = new Thickness(11, 7, 11, 7),
                    Background = new SolidColorBrush(Color.FromRgb(32, 38, 48)),
                    Foreground = Brushes.White,
                    BorderBrush = new SolidColorBrush(Color.FromRgb(48, 57, 70)),
                    BorderThickness = new Thickness(1),
                    Margin = new Thickness(0, 0, 0, 7)
                };
                curseForge.Children.Add(curseKeyBox);
                AddButtonRow(curseForge, "Сохранить CurseForge API key", "СОХРАНИТЬ", () =>
                {
                    try
                    {
                        SaveCurseForgeApiKey(curseKeyBox.Password);
                        curseKeyBox.Clear();
                        curseKeyStatus.Text = "API key сохранён в зашифрованном виде для текущего пользователя Windows.";
                    }
                    catch (Exception ex)
                    {
                        MessageBox.Show(ex.Message, "BL-Launcher — CurseForge", MessageBoxButton.OK, MessageBoxImage.Warning);
                    }
                });
                AddButtonRow(curseForge, "Открыть Console CurseForge", "ОТКРЫТЬ", () => OpenExternalUrl("https://console.curseforge.com/"));
                var curseSearchBox = new TextBox { Height = 38, Margin = new Thickness(0, 12, 0, 7), ToolTip = "Название модпака CurseForge" };
                curseForge.Children.Add(curseSearchBox);
                var curseResults = new StackPanel();
                var curseSearchButton = new Button
                {
                    Content = "ПОИСК МОДПАКОВ",
                    Height = 38,
                    Margin = new Thickness(0, 0, 0, 8),
                    Padding = new Thickness(15, 0, 15, 0),
                    HorizontalAlignment = HorizontalAlignment.Stretch,
                    Background = new SolidColorBrush(Color.FromRgb(43, 51, 63)),
                    Foreground = Brushes.White,
                    BorderThickness = new Thickness(0),
                    FontWeight = FontWeights.SemiBold,
                    Cursor = Cursors.Hand
                };
                curseSearchButton.Click += async (_, _) => await SearchCurseForgeModpacksAsync(curseSearchBox.Text, curseResults);
                curseForge.Children.Add(curseSearchButton);
                curseForge.Children.Add(curseResults);
                AddButtonRow(curseForge, "Импортировать архив CurseForge (.zip)", "ИМПОРТ", () => ImportCurseForgePackButton_Click(this, new RoutedEventArgs()));

                var instances = AddPageCard(root, "Профили Minecraft", "Импортированные Modrinth- и CurseForge-паки хранятся отдельно в папках instances. Переключение меняет активную папку игры.");
                AddButtonRow(instances, "Обычная папка Minecraft", "ВЫБРАТЬ", UseDefaultGameDirectory);
                AddButtonRow(instances, "Создать чистый профиль Vanilla", "СОЗДАТЬ", () => CreateVanillaProfileButton_Click(this, new RoutedEventArgs()));
                IEnumerable<string> instanceDirectories = Directory.Exists(Path.Combine(_minecraftRoot, "instances"))
                    ? Directory.GetDirectories(Path.Combine(_minecraftRoot, "instances")).OrderBy(Path.GetFileName)
                    : Enumerable.Empty<string>();
                foreach (var instanceDir in instanceDirectories)
                    AddInstanceProfileRow(instances, instanceDir);

                var loaders = AddPageCard(root, "Загрузчики модов", "Установи загрузчик для выбранной версии Minecraft Java. Затем добавляй совместимые .jar-файлы в папку mods.");
                AddButtonRow(loaders, "Установить Fabric", "УСТАНОВИТЬ", () => InstallFabricButton_Click(this, new RoutedEventArgs()));
                AddDivider(loaders);
                AddButtonRow(loaders, "Установить Quilt", "УСТАНОВИТЬ", () => InstallQuiltButton_Click(this, new RoutedEventArgs()));
                AddDivider(loaders);
                AddButtonRow(loaders, "Установить Forge", "УСТАНОВИТЬ", () => InstallForgeButton_Click(this, new RoutedEventArgs()));
                AddDivider(loaders);
                AddButtonRow(loaders, "Установить NeoForge", "УСТАНОВИТЬ", () => InstallNeoForgeButton_Click(this, new RoutedEventArgs()));
                AddPageNote(root, "Поддерживаются Vanilla, Fabric, Quilt, Forge и NeoForge. Для Forge и NeoForge BL-Launcher скачивает и запускает официальный Java-инсталлятор. Моды должны соответствовать версии Minecraft и выбранному загрузчику.");

                var local = AddPageCard(root, "Данные BL-Launcher", "Настройки приложения и скин находятся отдельно от игровых данных.");
                AddButtonRow(local, "Настройки и данные клиента", "ОТКРЫТЬ", () => OpenFolder(ConfigFolder));
                AddPageNote(root, "Обычные данные Minecraft находятся в %APPDATA%\\.minecraft, а импортированные сборки — в её папке instances. Видео запускаются во встроенном окне BL-Launcher; доступные форматы зависят от кодеков Windows.");
                break;

            case "updates":
                AddPageHeader(root, "ВЕРСИЯ И ОБНОВЛЕНИЯ", "Обновления", "Информация о текущей Windows-сборке.");
                var update = AddPageCard(root, "Текущая версия", "Windows-версия BL-Launcher для Minecraft Java Edition.");
                AddInfoRow(update, "Продукт", "BL-Launcher");
                AddDivider(update);
                AddInfoRow(update, "Платформа", "Windows 10 / 11 x64");
                AddDivider(update);
                AddButtonRow(update, "Открыть страницу релизов", "ОТКРЫТЬ", () => OpenExternalUrl("https://github.com/black1011f-bot/BOUNTY-LAUNCHER/releases"));
                AddPageNote(root, "Автоматическая проверка обновлений будет добавлена отдельным системным этапом. Сейчас доступна страница релизов проекта.");
                break;

            case "help":
                AddPageHeader(root, "СПРАВОЧНЫЙ ЦЕНТР", "Помощь", "Пояснения по запуску Minecraft Java Edition.");
                var account = AddPageCard(root, "Аккаунты", "Для серверов с онлайн-аутентификацией требуется Microsoft-аккаунт с лицензией Minecraft: Java Edition.");
                AddInfoRow(account, "Microsoft", "Используй аккаунт, которому принадлежит Java Edition.");
                AddDivider(account);
                AddInfoRow(account, "Офлайн-профиль", "Подходит для одиночной игры и серверов, допускающих офлайн-вход.");
                var launch = AddPageCard(root, "Первый запуск", "Для загрузки игровых библиотек, ресурсов и Java потребуется интернет.");
                AddInfoRow(launch, "Версия", "Выбери нужную версию в разделе «Версии».");
                AddDivider(launch);
                AddInfoRow(launch, "Память", "Не выделяй игре всю доступную оперативную память.");
                AddDivider(launch);
                AddButtonRow(launch, "Открыть папку игрового клиента", "ОТКРЫТЬ", () => OpenFolder(_gameDir));
                break;
        }
        return root;
    }

    private void AddPageHeader(Panel root, string eyebrow, string title, string subtitle)
    {
        root.Children.Add(new TextBlock
        {
            Text = eyebrow,
            Foreground = new SolidColorBrush(Color.FromRgb(128, 141, 158)),
            FontSize = 9,
            FontWeight = FontWeights.Bold,
            Margin = new Thickness(2, 0, 0, 8)
        });
        root.Children.Add(new TextBlock
        {
            Text = title,
            Foreground = Brushes.White,
            FontSize = 28,
            FontWeight = FontWeights.Bold,
            Margin = new Thickness(0, 0, 0, 6)
        });
        root.Children.Add(new TextBlock
        {
            Text = subtitle,
            Foreground = new SolidColorBrush(Color.FromRgb(170, 180, 194)),
            FontSize = 12,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 0, 0, 20)
        });
    }

    private StackPanel AddPageCard(Panel root, string title, string description)
    {
        var body = new StackPanel { Margin = new Thickness(18, 15, 18, 15) };
        body.Children.Add(new TextBlock { Text = title, Foreground = Brushes.White, FontSize = 14, FontWeight = FontWeights.SemiBold });
        if (!string.IsNullOrWhiteSpace(description))
            body.Children.Add(new TextBlock { Text = description, Foreground = new SolidColorBrush(Color.FromRgb(145, 157, 173)), FontSize = 10, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 5, 0, 11) });
        var panelOpacity = (byte)(Math.Clamp(_profile.PanelOpacityPercent, 60, 100) * 255 / 100);
        var highContrast = string.Equals(_profile.Theme, "Высокий контраст", StringComparison.Ordinal);
        root.Children.Add(new Border
        {
            Background = highContrast
                ? new SolidColorBrush(Color.FromArgb(panelOpacity, 0, 0, 0))
                : new SolidColorBrush(Color.FromArgb(panelOpacity, 21, 26, 33)),
            BorderBrush = highContrast
                ? Brushes.White
                : new SolidColorBrush(Color.FromArgb((byte)Math.Min(255, panelOpacity + 30), 37, 45, 56)),
            BorderThickness = _profile.PanelBorders ? new Thickness(1) : new Thickness(0),
            CornerRadius = new CornerRadius(14),
            Margin = new Thickness(0, 0, 0, 12),
            Child = body
        });
        return body;
    }

    private void AddToggleRow(Panel host, string title, string description, bool value, Action<bool> changed)
    {
        var grid = new Grid { Margin = new Thickness(0, 5, 0, 5) };
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        var text = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
        text.Children.Add(new TextBlock { Text = title, Foreground = Brushes.White, FontSize = 12, FontWeight = FontWeights.SemiBold });
        text.Children.Add(new TextBlock { Text = description, Foreground = new SolidColorBrush(Color.FromRgb(145, 157, 173)), FontSize = 10, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 3, 10, 0) });
        grid.Children.Add(text);
        var check = new CheckBox { IsChecked = value, Foreground = Brushes.White, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(12, 0, 0, 0) };
        check.Checked += (_, _) => changed(true);
        check.Unchecked += (_, _) => changed(false);
        Grid.SetColumn(check, 1);
        grid.Children.Add(check);
        host.Children.Add(grid);
    }

    private void AddChoiceRow(Panel host, string title, string description, string[] options, string selected, Action<string> changed)
    {
        var grid = new Grid { Margin = new Thickness(0, 7, 0, 7) };
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(220) });
        var text = new StackPanel();
        text.Children.Add(new TextBlock { Text = title, Foreground = Brushes.White, FontSize = 12, FontWeight = FontWeights.SemiBold });
        text.Children.Add(new TextBlock { Text = description, Foreground = new SolidColorBrush(Color.FromRgb(145, 157, 173)), FontSize = 10, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 3, 10, 0) });
        grid.Children.Add(text);
        var combo = new ComboBox { Height = 36, Margin = new Thickness(12, 0, 0, 0), VerticalAlignment = VerticalAlignment.Center };
        foreach (var option in options) combo.Items.Add(option);
        combo.SelectedItem = options.Contains(selected) ? selected : options[0];
        combo.SelectionChanged += (_, _) => { if (combo.SelectedItem is string choice) changed(choice); };
        Grid.SetColumn(combo, 1);
        grid.Children.Add(combo);
        host.Children.Add(grid);
    }

    private void AddSliderRow(Panel host, string title, string description, int min, int max, int value, Action<int> changed, string suffix = "")
    {
        var panel = new StackPanel { Margin = new Thickness(0, 7, 0, 7) };
        var header = new Grid();
        header.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        header.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        header.Children.Add(new TextBlock { Text = title, Foreground = Brushes.White, FontSize = 12, FontWeight = FontWeights.SemiBold });
        var valueText = new TextBlock { Text = value + suffix, Foreground = new SolidColorBrush(Color.FromRgb(220, 226, 235)), FontSize = 11, FontWeight = FontWeights.SemiBold };
        Grid.SetColumn(valueText, 1);
        header.Children.Add(valueText);
        panel.Children.Add(header);
        panel.Children.Add(new TextBlock { Text = description, Foreground = new SolidColorBrush(Color.FromRgb(145, 157, 173)), FontSize = 10, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 3, 0, 3) });
        var slider = new Slider { Minimum = min, Maximum = max, Value = Math.Clamp(value, min, max), TickFrequency = Math.Max(1, (max - min) / 20), IsSnapToTickEnabled = false, Margin = new Thickness(0, 2, 0, 0) };
        slider.ValueChanged += (_, _) => { var current = (int)Math.Round(slider.Value); valueText.Text = current + suffix; changed(current); };
        panel.Children.Add(slider);
        host.Children.Add(panel);
    }

    private void SyncHudKeyFromMinecraftOption(string optionKey, string minecraftKey)
    {
        var hudKey = MinecraftKeyToWpfKey(minecraftKey);
        if (string.IsNullOrWhiteSpace(hudKey)) return;

        Action<LauncherSettings>? apply = optionKey switch
        {
            "key_key.forward" => s => s.HudKeyForward = hudKey,
            "key_key.back" => s => s.HudKeyBackward = hudKey,
            "key_key.left" => s => s.HudKeyLeft = hudKey,
            "key_key.right" => s => s.HudKeyRight = hudKey,
            "key_key.jump" => s => s.HudKeyJump = hudKey,
            "key_key.sneak" => s => s.HudKeySneak = hudKey,
            "key_key.sprint" => s => s.HudKeySprint = hudKey,
            _ => null
        };
        if (apply is not null) UpdateProfile(apply);
    }

    private static string? MinecraftKeyToWpfKey(string key)
    {
        if (!key.StartsWith("key.keyboard.", StringComparison.OrdinalIgnoreCase))
            return null;

        var value = key["key.keyboard.".Length..].ToLowerInvariant();
        var aliases = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            ["left.shift"] = "LeftShift", ["right.shift"] = "RightShift",
            ["left.control"] = "LeftCtrl", ["right.control"] = "RightCtrl",
            ["left.alt"] = "LeftAlt", ["right.alt"] = "RightAlt",
            ["space"] = "Space", ["enter"] = "Return", ["escape"] = "Escape",
            ["backspace"] = "Back", ["tab"] = "Tab", ["page.up"] = "Prior",
            ["page.down"] = "Next", ["caps.lock"] = "Capital",
            ["left"] = "Left", ["right"] = "Right", ["up"] = "Up", ["down"] = "Down",
            ["grave.accent"] = "Oem3", ["left.bracket"] = "Oem4",
            ["right.bracket"] = "Oem6", ["backslash"] = "Oem5",
            ["semicolon"] = "Oem1", ["apostrophe"] = "Oem7",
            ["comma"] = "OemComma", ["period"] = "OemPeriod",
            ["slash"] = "Oem2", ["minus"] = "OemMinus", ["equal"] = "OemPlus"
        };
        if (aliases.TryGetValue(value, out var mapped)) return mapped;
        if (value.Length == 1 && char.IsDigit(value[0]))
            return "D" + value;
        if (value.StartsWith("keypad.", StringComparison.Ordinal))
        {
            var keypad = value["keypad.".Length..];
            if (keypad.Length == 1 && char.IsDigit(keypad[0]))
                return "NumPad" + keypad;
            var keypadAliases = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
            {
                ["add"] = "Add", ["subtract"] = "Subtract", ["multiply"] = "Multiply",
                ["divide"] = "Divide", ["decimal"] = "Decimal", ["enter"] = "Return",
                ["equal"] = "OemPlus"
            };
            if (keypadAliases.TryGetValue(keypad, out var keypadAlias))
                return keypadAlias;
        }
        if (value.Length == 1) return value.ToUpperInvariant();
        if (value.Length >= 2 && value[0] == 'f' &&
            int.TryParse(value[1..], out var functionKey) &&
            functionKey >= 1 && functionKey <= 24)
            return value.ToUpperInvariant();
        return null;
    }

    private void AddMinecraftControlRow(Panel host, string title, string optionKey, string defaultValue)
    {
        var grid = new Grid { Margin = new Thickness(0, 7, 0, 7) };
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

        grid.Children.Add(new TextBlock
        {
            Text = title,
            Foreground = Brushes.White,
            FontSize = 12,
            FontWeight = FontWeights.SemiBold,
            VerticalAlignment = VerticalAlignment.Center
        });

        var current = ReadGameOption(optionKey, defaultValue);
        var button = new Button
        {
            Content = FormatMinecraftKey(current),
            MinWidth = 118,
            Height = 36,
            Padding = new Thickness(12, 0, 12, 0),
            Background = new SolidColorBrush(Color.FromRgb(43, 50, 61)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0),
            FontWeight = FontWeights.Bold,
            Cursor = System.Windows.Input.Cursors.Hand
        };
        Grid.SetColumn(button, 1);
        button.Click += (_, _) =>
        {
            var captured = CaptureKeyBinding(title);
            if (string.IsNullOrWhiteSpace(captured)) return;
            var minecraftKey = ToMinecraftKeyName(captured);
            if (minecraftKey is null)
            {
                MessageBox.Show("Эта клавиша не поддерживается Minecraft. Выбери обычную клавишу, F1–F12, стрелку или модификатор.",
                    "BL-Launcher — управление", MessageBoxButton.OK, MessageBoxImage.Information);
                return;
            }

            try
            {
                WriteGameOption(optionKey, minecraftKey);
                SyncHudKeyFromMinecraftOption(optionKey, minecraftKey);
                button.Content = FormatMinecraftKey(minecraftKey);
                StatusText.Text = $"Назначение «{title}» сохранено. Minecraft и Keystrokes HUD используют одну клавишу.";
            }
            catch (Exception ex)
            {
                MessageBox.Show(ex.Message, "BL-Launcher — управление",
                    MessageBoxButton.OK, MessageBoxImage.Warning);
            }
        };
        grid.Children.Add(button);
        host.Children.Add(grid);
        AddDivider(host);
    }

    private void AddMinecraftMouseControlRow(Panel host, string title, string optionKey, string defaultValue)
    {
        var grid = new Grid { Margin = new Thickness(0, 7, 0, 7) };
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        grid.Children.Add(new TextBlock
        {
            Text = title,
            Foreground = Brushes.White,
            FontSize = 12,
            FontWeight = FontWeights.SemiBold,
            VerticalAlignment = VerticalAlignment.Center
        });

        var button = new Button
        {
            Content = FormatMinecraftKey(ReadGameOption(optionKey, defaultValue)),
            MinWidth = 118,
            Height = 36,
            Padding = new Thickness(12, 0, 12, 0),
            Background = new SolidColorBrush(Color.FromRgb(43, 50, 61)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0),
            FontWeight = FontWeights.Bold,
            Cursor = System.Windows.Input.Cursors.Hand
        };
        Grid.SetColumn(button, 1);
        button.Click += (_, _) =>
        {
            var captured = CaptureMouseBinding(title);
            if (string.IsNullOrWhiteSpace(captured)) return;
            try
            {
                WriteGameOption(optionKey, captured);
                button.Content = FormatMinecraftKey(captured);
                StatusText.Text = $"Назначение мыши «{title}» сохранено.";
            }
            catch (Exception ex)
            {
                MessageBox.Show(ex.Message, "BL-Launcher — управление",
                    MessageBoxButton.OK, MessageBoxImage.Warning);
            }
        };
        grid.Children.Add(button);
        host.Children.Add(grid);
        AddDivider(host);
    }

    private string? CaptureMouseBinding(string title)
    {
        string? captured = null;
        var dialog = new Window
        {
            Title = "Назначение кнопки мыши",
            Width = 390,
            Height = 160,
            Owner = this,
            WindowStartupLocation = WindowStartupLocation.CenterOwner,
            WindowStyle = WindowStyle.ToolWindow,
            ResizeMode = ResizeMode.NoResize,
            Background = new SolidColorBrush(Color.FromRgb(17, 21, 27)),
            Foreground = Brushes.White,
            ShowInTaskbar = false
        };
        var panel = new Border
        {
            Background = new SolidColorBrush(Color.FromRgb(17, 21, 27)),
            Padding = new Thickness(20),
            Child = new StackPanel
            {
                VerticalAlignment = VerticalAlignment.Center,
                Children =
                {
                    new TextBlock
                    {
                        Text = title,
                        FontSize = 15,
                        FontWeight = FontWeights.Bold,
                        Foreground = Brushes.White,
                        HorizontalAlignment = HorizontalAlignment.Center
                    },
                    new TextBlock
                    {
                        Text = "Нажми нужную кнопку мыши. ESC — отмена.",
                        FontSize = 12,
                        Foreground = new SolidColorBrush(Color.FromRgb(170, 180, 194)),
                        Margin = new Thickness(0, 12, 0, 0),
                        HorizontalAlignment = HorizontalAlignment.Center
                    }
                }
            }
        };
        dialog.Content = panel;
        dialog.PreviewMouseDown += (_, e) =>
        {
            e.Handled = true;
            captured = e.ChangedButton switch
            {
                MouseButton.Left => "key.mouse.left",
                MouseButton.Right => "key.mouse.right",
                MouseButton.Middle => "key.mouse.middle",
                MouseButton.XButton1 => "key.mouse.4",
                MouseButton.XButton2 => "key.mouse.5",
                _ => null
            };
            if (captured is null) return;
            dialog.DialogResult = true;
        };
        dialog.PreviewKeyDown += (_, e) =>
        {
            if (e.Key != Key.Escape) return;
            e.Handled = true;
            dialog.DialogResult = false;
        };
        dialog.ShowDialog();
        return captured;
    }

    private void ResetGameControls()
    {
        var defaults = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            ["key_key.forward"] = "key.keyboard.w",
            ["key_key.back"] = "key.keyboard.s",
            ["key_key.left"] = "key.keyboard.a",
            ["key_key.right"] = "key.keyboard.d",
            ["key_key.jump"] = "key.keyboard.space",
            ["key_key.sneak"] = "key.keyboard.left.shift",
            ["key_key.sprint"] = "key.keyboard.left.control",
            ["key_key.inventory"] = "key.keyboard.e",
            ["key_key.drop"] = "key.keyboard.q",
            ["key_key.chat"] = "key.keyboard.t",
            ["key_key.playerlist"] = "key.keyboard.tab",
            ["key_key.screenshot"] = "key.keyboard.f2",
            ["key_key.togglePerspective"] = "key.keyboard.f5",
            ["key_key.swapOffhand"] = "key.keyboard.f",
            ["key_key.pickItem"] = "key.mouse.middle",
            ["key_key.attack"] = "key.mouse.left",
            ["key_key.use"] = "key.mouse.right"
        };
        for (var slot = 1; slot <= 9; slot++)
            defaults["key_key.hotbar." + slot] = "key.keyboard." + slot;

        try
        {
            foreach (var item in defaults)
                WriteGameOption(item.Key, item.Value);
            UpdateProfile(s =>
            {
                s.HudKeyForward = "W";
                s.HudKeyBackward = "S";
                s.HudKeyLeft = "A";
                s.HudKeyRight = "D";
                s.HudKeyJump = "Space";
                s.HudKeySneak = "LeftShift";
                s.HudKeySprint = "LeftCtrl";
            });
            ShowPage("controls");
            StatusText.Text = "Стандартные назначения клавиш восстановлены.";
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "BL-Launcher — управление",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private string ReadGameOption(string optionKey, string defaultValue)
    {
        var path = Path.Combine(_gameDir, "options.txt");
        if (!File.Exists(path)) return defaultValue;

        foreach (var line in File.ReadLines(path))
        {
            var split = line.IndexOf(':');
            if (split > 0 && string.Equals(line[..split], optionKey, StringComparison.Ordinal))
                return line[(split + 1)..];
        }
        return defaultValue;
    }

    private void WriteGameOption(string optionKey, string value)
    {
        EnsureGameDirectories();
        var path = Path.Combine(_gameDir, "options.txt");
        var values = new Dictionary<string, string>(StringComparer.Ordinal);
        if (File.Exists(path))
        {
            foreach (var line in File.ReadAllLines(path))
            {
                var split = line.IndexOf(':');
                if (split > 0)
                    values[line[..split]] = line[(split + 1)..];
            }
        }
        values[optionKey] = value;
        File.WriteAllLines(path, values.Select(pair => pair.Key + ":" + pair.Value), new UTF8Encoding(false));
    }

    private static string? ToMinecraftKeyName(string key)
    {
        var lower = key.ToLowerInvariant();
        var aliases = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            ["return"] = "enter", ["escape"] = "escape", ["back"] = "backspace",
            ["prior"] = "page.up", ["next"] = "page.down", ["capital"] = "caps.lock",
            ["oem1"] = "semicolon", ["oemcomma"] = "comma", ["oemperiod"] = "period",
            ["oem2"] = "slash", ["oem3"] = "grave.accent", ["oem4"] = "left.bracket",
            ["oem5"] = "backslash", ["oem6"] = "right.bracket", ["oem7"] = "apostrophe",
            ["oemminus"] = "minus", ["oemplus"] = "equal", ["leftshift"] = "left.shift",
            ["rightshift"] = "right.shift", ["leftctrl"] = "left.control", ["rightctrl"] = "right.control",
            ["leftalt"] = "left.alt", ["rightalt"] = "right.alt", ["space"] = "space",
            ["tab"] = "tab", ["delete"] = "delete", ["insert"] = "insert",
            ["home"] = "home", ["end"] = "end", ["left"] = "left", ["right"] = "right",
            ["up"] = "up", ["down"] = "down", ["pause"] = "pause",
            ["printscreen"] = "print.screen", ["numlock"] = "num.lock",
            ["scroll"] = "scroll.lock"
        };
        if (aliases.TryGetValue(lower, out var mapped))
            return "key.keyboard." + mapped;

        if (lower.Length == 2 && lower[0] == 'd' && char.IsDigit(lower[1]))
            return "key.keyboard." + lower[1];

        if (lower.Length == 1 && char.IsLetterOrDigit(lower[0]))
            return "key.keyboard." + lower;

        if (lower.Length >= 2 && lower[0] == 'f' &&
            int.TryParse(lower[1..], out var functionKey) &&
            functionKey >= 1 && functionKey <= 25)
            return "key.keyboard." + lower;

        if (lower.StartsWith("numpad", StringComparison.Ordinal) &&
            int.TryParse(lower[6..], out var numpad) && numpad >= 0 && numpad <= 9)
            return "key.keyboard.keypad." + numpad;

        var keypadNames = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            ["add"] = "add", ["subtract"] = "subtract", ["multiply"] = "multiply",
            ["divide"] = "divide", ["decimal"] = "decimal"
        };
        if (keypadNames.TryGetValue(lower, out var keypadName))
            return "key.keyboard.keypad." + keypadName;

        return null;
    }

    private static string FormatMinecraftKey(string key)
    {
        if (key.StartsWith("key.mouse.", StringComparison.Ordinal))
            return key["key.mouse.".Length..].Replace('.', ' ').ToUpperInvariant();
        if (key.StartsWith("key.keyboard.", StringComparison.Ordinal))
            return key["key.keyboard.".Length..].Replace('.', ' ').ToUpperInvariant();
        return key.ToUpperInvariant();
    }

    private void AddKeyBindingRow(Panel host, string title, string description,
        Func<LauncherSettings, string> getValue, Action<LauncherSettings, string> setValue)
    {
        var grid = new Grid { Margin = new Thickness(0, 7, 0, 7) };
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

        var text = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
        text.Children.Add(new TextBlock
        {
            Text = title,
            Foreground = Brushes.White,
            FontSize = 12,
            FontWeight = FontWeights.SemiBold
        });
        text.Children.Add(new TextBlock
        {
            Text = description,
            Foreground = new SolidColorBrush(Color.FromRgb(154, 164, 178)),
            FontSize = 10,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 3, 10, 0)
        });
        grid.Children.Add(text);

        var button = new Button
        {
            Content = getValue(_profile).ToUpperInvariant(),
            MinWidth = 100,
            Height = 38,
            Padding = new Thickness(14, 0, 14, 0),
            Background = new SolidColorBrush(Color.FromRgb(43, 50, 61)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0),
            FontWeight = FontWeights.Bold,
            Cursor = System.Windows.Input.Cursors.Hand
        };
        Grid.SetColumn(button, 1);
        button.Click += (_, _) =>
        {
            var captured = CaptureKeyBinding(title);
            if (string.IsNullOrWhiteSpace(captured)) return;
            UpdateProfile(s => setValue(s, captured));
            button.Content = captured.ToUpperInvariant();
        };
        grid.Children.Add(button);
        host.Children.Add(grid);
        AddDivider(host);
    }

    private string? CaptureKeyBinding(string title)
    {
        string? captured = null;
        var dialog = new Window
        {
            Title = "Назначение клавиши",
            Width = 390,
            Height = 160,
            Owner = this,
            WindowStartupLocation = WindowStartupLocation.CenterOwner,
            WindowStyle = WindowStyle.ToolWindow,
            ResizeMode = ResizeMode.NoResize,
            Background = new SolidColorBrush(Color.FromRgb(17, 21, 27)),
            Foreground = Brushes.White,
            ShowInTaskbar = false
        };
        var panel = new StackPanel { Margin = new Thickness(22), VerticalAlignment = VerticalAlignment.Center, Focusable = true };
        panel.Children.Add(new TextBlock
        {
            Text = title,
            FontSize = 15,
            FontWeight = FontWeights.Bold,
            Foreground = Brushes.White,
            HorizontalAlignment = HorizontalAlignment.Center
        });
        panel.Children.Add(new TextBlock
        {
            Text = "Нажми нужную клавишу. ESC — отмена.",
            FontSize = 12,
            Foreground = new SolidColorBrush(Color.FromRgb(170, 180, 194)),
            Margin = new Thickness(0, 12, 0, 0),
            HorizontalAlignment = HorizontalAlignment.Center
        });
        dialog.Content = panel;
        dialog.PreviewKeyDown += (_, e) =>
        {
            e.Handled = true;
            if (e.Key == Key.Escape)
            {
                dialog.DialogResult = false;
                    return;
            }

            var key = e.Key == Key.System ? e.SystemKey : e.Key;
            if (key == Key.None) return;
            captured = key.ToString();
            dialog.DialogResult = true;
        };
        dialog.Loaded += (_, _) =>
        {
            dialog.Activate();
            dialog.Focus();
            Keyboard.Focus(panel);
        };
        dialog.ShowDialog();
        return captured;
    }

    private async void InstallFabricButton_Click(object sender, RoutedEventArgs e)
    {
        await InstallModLoaderAsync("Fabric");
    }

    private async void InstallQuiltButton_Click(object sender, RoutedEventArgs e)
    {
        await InstallModLoaderAsync("Quilt");
    }

    private async void InstallForgeButton_Click(object sender, RoutedEventArgs e)
    {
        await InstallModLoaderAsync("Forge");
    }

    private async void InstallNeoForgeButton_Click(object sender, RoutedEventArgs e)
    {
        await InstallModLoaderAsync("NeoForge");
    }

    private async Task InstallModLoaderAsync(string loaderName)
    {
        if (_busy) return;

        var gameVersion = VersionBox.SelectedItem?.ToString();
        if (string.IsNullOrWhiteSpace(gameVersion))
        {
            MessageBox.Show("Сначала выбери обычную версию Minecraft в разделе «Версии».",
                "BL-Launcher — загрузчик модов", MessageBoxButton.OK, MessageBoxImage.Information);
            return;
        }

        _busy = true;
        _installCts = new CancellationTokenSource();
        LaunchButton.IsEnabled = false;
        CancelDownloadButton.IsEnabled = true;
        RefreshButton.IsEnabled = false;
        AuthButton.IsEnabled = false;
        DownloadProgress.Value = 0;

        var installedVersion = string.Empty;
        try
        {
            _launcher ??= new MinecraftLauncher(new MinecraftPath(_gameDir));
            EnsureGameDirectories();
            using var http = new HttpClient { Timeout = TimeSpan.FromMinutes(2) };

            StatusText.Text = $"Устанавливаем {loaderName} для Minecraft {gameVersion}...";
            if (loaderName == "Fabric")
            {
                var installer = new FabricInstaller(http);
                installedVersion = await installer.Install(gameVersion, _launcher.MinecraftPath);
            }
            else if (loaderName == "Quilt")
            {
                var installer = new QuiltInstaller(http);
                installedVersion = await installer.Install(gameVersion, _launcher.MinecraftPath);
            }
            else if (loaderName == "Forge")
            {
                var forgeVersion = await ResolveForgeVersionAsync(http, gameVersion, _installCts.Token);
                installedVersion = await InstallModLoaderFromInstallerJarAsync(
                    _launcher, http, _gameDir, gameVersion, "forge", forgeVersion, _installCts.Token);
            }
            else if (loaderName == "NeoForge")
            {
                var neoForgeVersion = await ResolveNeoForgeVersionAsync(http, gameVersion, _installCts.Token);
                installedVersion = await InstallModLoaderFromInstallerJarAsync(
                    _launcher, http, _gameDir, gameVersion, "neoforge", neoForgeVersion, _installCts.Token);
            }
            else
            {
                throw new NotSupportedException("Этот загрузчик пока не поддерживается.");
            }

            _installCts.Token.ThrowIfCancellationRequested();
            _launcher.FileProgressChanged += Launcher_FileProgressChanged;
            _launcher.ByteProgressChanged += Launcher_ByteProgressChanged;
            StatusText.Text = $"Скачиваем игровые библиотеки для {loaderName}...";
            await _launcher.InstallAsync(installedVersion, _installCts.Token);
            _installCts.Token.ThrowIfCancellationRequested();

            _savedVersion = installedVersion;
            _profile.InstanceVersions[_gameDir] = installedVersion;
            _profile.Version = installedVersion;
            _profile.SelectedGameDirectory = _gameDir;
            SaveSettings();
            StatusText.Text = $"{loaderName} установлен. Обновляем список профилей...";
        }
        catch (OperationCanceledException)
        {
            StatusText.Text = $"Установка {loaderName} отменена.";
            DownloadProgress.Value = 0;
        }
        catch (Exception ex)
        {
            SaveDiagnostic($"Install {loaderName}", ex);
            StatusText.Text = $"Не удалось установить {loaderName}.";
            MessageBox.Show(ex.ToString(), "BL-Launcher — загрузчик модов",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
        finally
        {
            if (_launcher is not null)
            {
                _launcher.FileProgressChanged -= Launcher_FileProgressChanged;
                _launcher.ByteProgressChanged -= Launcher_ByteProgressChanged;
            }
            _installCts?.Dispose();
            _installCts = null;
            LaunchButton.IsEnabled = true;
            CancelDownloadButton.IsEnabled = false;
            RefreshButton.IsEnabled = true;
            AuthButton.IsEnabled = true;
            _busy = false;
        }

        if (!string.IsNullOrWhiteSpace(installedVersion))
            await InitializeLauncherAsync();
    }

    private void ImportCurseForgePackButton_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFileDialog
        {
            Title = "Выбери ZIP-модпак CurseForge",
            Filter = "CurseForge Modpack (*.zip)|*.zip",
            Multiselect = false,
            CheckFileExists = true
        };
        if (dialog.ShowDialog(this) == true)
            _ = ImportCurseForgePackAsync(dialog.FileName);
    }

    private async Task SearchCurseForgeModpacksAsync(string searchText, StackPanel resultsHost)
    {
        resultsHost.Children.Clear();
        var key = GetCurseForgeApiKey();
        if (string.IsNullOrWhiteSpace(key))
        {
            MessageBox.Show("Сначала сохрани собственный CurseForge API key.", "BL-Launcher — CurseForge",
                MessageBoxButton.OK, MessageBoxImage.Information);
            return;
        }

        try
        {
            using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(45) };
            var api = new CurseForgeApiClient(http);
            var results = await api.SearchModpacksAsync(key, searchText, CancellationToken.None);
            if (results.Count == 0)
            {
                resultsHost.Children.Add(new TextBlock
                {
                    Text = "Модпаки не найдены.",
                    Foreground = new SolidColorBrush(Color.FromRgb(145, 157, 173)),
                    FontSize = 11,
                    Margin = new Thickness(0, 8, 0, 0)
                });
                return;
            }

            foreach (var hit in results)
            {
                var card = new Border
                {
                    Background = new SolidColorBrush(Color.FromRgb(25, 30, 38)),
                    BorderBrush = new SolidColorBrush(Color.FromRgb(48, 57, 70)),
                    BorderThickness = new Thickness(1),
                    CornerRadius = new CornerRadius(9),
                    Padding = new Thickness(11),
                    Margin = new Thickness(0, 5, 0, 5)
                };
                var body = new StackPanel();
                body.Children.Add(new TextBlock
                {
                    Text = hit.Name,
                    Foreground = Brushes.White,
                    FontSize = 12,
                    FontWeight = FontWeights.SemiBold,
                    TextWrapping = TextWrapping.Wrap
                });
                if (!string.IsNullOrWhiteSpace(hit.Summary))
                    body.Children.Add(new TextBlock
                    {
                        Text = hit.Summary,
                        Foreground = new SolidColorBrush(Color.FromRgb(145, 157, 173)),
                        FontSize = 10,
                        TextWrapping = TextWrapping.Wrap,
                        Margin = new Thickness(0, 4, 0, 7)
                    });
                var install = new Button
                {
                    Content = hit.LatestFileId > 0 ? "УСТАНОВИТЬ ПОСЛЕДНЮЮ ВЕРСИЮ" : "ПОСЛЕДНИЙ ZIP НЕ НАЙДЕН",
                    IsEnabled = hit.LatestFileId > 0,
                    Height = 34,
                    Padding = new Thickness(12, 0, 12, 0),
                    HorizontalAlignment = HorizontalAlignment.Left,
                    Background = new SolidColorBrush(Color.FromRgb(43, 51, 63)),
                    Foreground = Brushes.White,
                    BorderThickness = new Thickness(0),
                    FontSize = 10,
                    FontWeight = FontWeights.SemiBold,
                    Cursor = Cursors.Hand
                };
                install.Click += async (_, _) => await InstallCurseForgeLatestAsync(hit);
                body.Children.Add(install);
                card.Child = body;
                resultsHost.Children.Add(card);
            }
        }
        catch (Exception ex)
        {
            SaveDiagnostic("CurseForge search", ex);
            MessageBox.Show(ex.Message, "BL-Launcher — поиск CurseForge",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private async Task InstallCurseForgeLatestAsync(CurseForgeModpackSearchResult hit)
    {
        if (hit.LatestFileId <= 0)
            return;
        var apiKey = GetCurseForgeApiKey();
        if (string.IsNullOrWhiteSpace(apiKey))
            throw new InvalidOperationException("Сначала сохрани CurseForge API key.");

        var temporaryDirectory = Path.Combine(Path.GetTempPath(), "BL-Launcher", "CurseForge");
        Directory.CreateDirectory(temporaryDirectory);
        var archivePath = Path.Combine(temporaryDirectory, hit.Id + "-" + hit.LatestFileId + ".zip");
        try
        {
            using var http = new HttpClient { Timeout = TimeSpan.FromMinutes(5) };
            var api = new CurseForgeApiClient(http);
            var info = await api.GetFileInfoAsync(apiKey, hit.Id, hit.LatestFileId, CancellationToken.None);
            var url = await api.GetDownloadUrlAsync(apiKey, hit.Id, hit.LatestFileId, CancellationToken.None);
            StatusText.Text = "Скачиваем модпак CurseForge: " + hit.Name;
            await api.DownloadFileAsync(apiKey, url, archivePath, info, CancellationToken.None,
                (received, total) => Dispatcher.BeginInvoke(new Action(() =>
                {
                    var currentMb = received / (1024d * 1024d);
                    var totalMb = total > 0 ? total / (1024d * 1024d) : 0;
                    StatusText.Text = totalMb > 0
                        ? $"CurseForge: {currentMb:0.0} / {totalMb:0.0} МБ"
                        : $"CurseForge: {currentMb:0.0} МБ";
                })));
            await ImportCurseForgePackAsync(archivePath);
        }
        catch (Exception ex)
        {
            SaveDiagnostic("CurseForge latest pack download", ex);
            MessageBox.Show(ex.Message, "BL-Launcher — CurseForge", MessageBoxButton.OK, MessageBoxImage.Warning);
        }
        finally
        {
            try { if (File.Exists(archivePath)) File.Delete(archivePath); } catch { }
        }
    }

    private async Task ImportCurseForgePackAsync(string archivePath)
    {
        if (_busy) return;

        var apiKey = GetCurseForgeApiKey();
        if (string.IsNullOrWhiteSpace(apiKey))
        {
            MessageBox.Show("Для загрузки файлов CurseForge нужен собственный API key. Сохрани его в разделе «Игровые файлы».",
                "BL-Launcher — CurseForge", MessageBoxButton.OK, MessageBoxImage.Information);
            return;
        }

        var previousGameDirectory = _gameDir;
        var previousVersion = _savedVersion;
        var previousLauncher = _launcher;
        string? createdProfilePath = null;
        var importCompleted = false;

        _busy = true;
        _installCts = new CancellationTokenSource();
        LaunchButton.IsEnabled = false;
        CancelDownloadButton.IsEnabled = true;
        RefreshButton.IsEnabled = false;
        AuthButton.IsEnabled = false;
        DownloadProgress.Value = 0;

        try
        {
            EnsureGameDirectories();
            using var archive = ZipFile.OpenRead(archivePath);
            if (archive.Entries.Count > 50000)
                throw new InvalidDataException("В архиве слишком много элементов (лимит 50 000).");
            var manifestEntry = archive.GetEntry("manifest.json")
                ?? throw new InvalidDataException("В ZIP CurseForge отсутствует manifest.json.");
            using var manifestStream = manifestEntry.Open();
            using var manifest = await JsonDocument.ParseAsync(manifestStream, cancellationToken: _installCts.Token);
            var root = manifest.RootElement;

            var manifestVersion = root.TryGetProperty("manifestVersion", out var manifestVersionElement)
                ? manifestVersionElement.GetInt32()
                : 0;
            if (manifestVersion != 1)
                throw new NotSupportedException("Поддерживается формат CurseForge Minecraft Modpack manifestVersion 1.");

            var packName = root.TryGetProperty("name", out var nameElement)
                ? nameElement.GetString() ?? "CurseForge pack"
                : "CurseForge pack";
            var minecraft = root.GetProperty("minecraft");
            var gameVersion = minecraft.GetProperty("version").GetString();
            if (string.IsNullOrWhiteSpace(gameVersion) ||
                !Regex.IsMatch(gameVersion, "^[0-9A-Za-z._-]{1,64}$"))
                throw new InvalidDataException("Манифест CurseForge содержит недопустимую версию Minecraft.");

            string? loaderId = null;
            string? loaderVersion = null;
            if (minecraft.TryGetProperty("modLoaders", out var modLoaders) &&
                modLoaders.ValueKind == JsonValueKind.Array)
            {
                var loaders = modLoaders.EnumerateArray().ToList();
                var selectedLoader = loaders.FirstOrDefault(item =>
                    item.TryGetProperty("primary", out var primary) && primary.ValueKind == JsonValueKind.True);
                if (selectedLoader.ValueKind != JsonValueKind.Object && loaders.Count > 0)
                    selectedLoader = loaders[0];

                if (selectedLoader.ValueKind == JsonValueKind.Object &&
                    selectedLoader.TryGetProperty("id", out var idElement))
                {
                    var loaderSpec = idElement.GetString() ?? string.Empty;
                    var separator = loaderSpec.IndexOf('-');
                    if (separator <= 0 || separator == loaderSpec.Length - 1)
                        throw new InvalidDataException("Манифест CurseForge содержит некорректный загрузчик: " + loaderSpec);
                    loaderId = loaderSpec[..separator].ToLowerInvariant();
                    loaderVersion = loaderSpec[(separator + 1)..];
                    if (loaderId is not ("fabric" or "quilt" or "forge" or "neoforge"))
                        throw new NotSupportedException("Загрузчик CurseForge не поддерживается: " + loaderId);
                    if (!Regex.IsMatch(loaderVersion, "^[0-9A-Za-z._-]{1,64}$"))
                        throw new InvalidDataException("Манифест содержит недопустимую версию загрузчика.");
                }
            }

            var cleanName = Regex.Replace(packName, @"[^\p{L}\p{N} _.-]", "_").Trim(' ', '.');
            if (string.IsNullOrWhiteSpace(cleanName)) cleanName = "CurseForge pack";
            var instancesRoot = Path.Combine(_minecraftRoot, "instances");
            Directory.CreateDirectory(instancesRoot);
            var targetDir = Path.Combine(instancesRoot, cleanName);
            var suffix = 2;
            while (Directory.Exists(targetDir))
            {
                targetDir = Path.Combine(instancesRoot, cleanName + " (" + suffix + ")");
                suffix++;
            }
            Directory.CreateDirectory(targetDir);
            createdProfilePath = targetDir;

            var archiveTarget = Path.Combine(_minecraftRoot, "modpacks", Path.GetFileName(archivePath));
            if (File.Exists(archiveTarget))
                archiveTarget = Path.Combine(_minecraftRoot, "modpacks",
                    Path.GetFileNameWithoutExtension(archivePath) + " (" + DateTime.Now.ToString("yyyyMMdd-HHmmss") + ")" + Path.GetExtension(archivePath));
            File.Copy(archivePath, archiveTarget);

            var overrides = root.TryGetProperty("overrides", out var overridesElement)
                ? overridesElement.GetString() ?? "overrides"
                : "overrides";
            overrides = overrides.Trim().Trim('/');
            if (string.IsNullOrWhiteSpace(overrides) || overrides.Contains("..") || overrides.Contains(':') ||
                Path.IsPathRooted(overrides))
                throw new InvalidDataException("Манифест содержит небезопасный путь overrides.");
            ExtractPackOverrides(archive, overrides + "/", targetDir, _installCts.Token);

            var packFiles = root.GetProperty("files").EnumerateArray().ToList();
            if (packFiles.Count > 50000)
                throw new InvalidDataException("В модпаке слишком много файлов (лимит 50 000).");
            using var http = new HttpClient { Timeout = TimeSpan.FromMinutes(5) };
            http.DefaultRequestHeaders.UserAgent.ParseAdd("BL-Launcher/1.0");
            var api = new CurseForgeApiClient(http);
            long declaredBytes = 0;
            foreach (var item in packFiles)
            {
                if (item.TryGetProperty("required", out var required) && required.ValueKind == JsonValueKind.False)
                    continue;
                var projectId = item.GetProperty("projectID").GetInt32();
                var fileId = item.GetProperty("fileID").GetInt32();
                if (projectId <= 0 || fileId <= 0)
                    throw new InvalidDataException("Манифест CurseForge содержит недопустимые projectID/fileID.");
                var info = await api.GetFileInfoAsync(apiKey, projectId, fileId, _installCts.Token);
                declaredBytes = checked(declaredBytes + Math.Max(0, info.FileLength));
                if (declaredBytes > 20L * 1024 * 1024 * 1024)
                    throw new InvalidDataException("Общий размер файлов модпака превышает лимит 20 ГБ.");
            }

            long completed = 0;
            var requiredFiles = packFiles.Where(item =>
                !item.TryGetProperty("required", out var required) || required.ValueKind != JsonValueKind.False).ToList();
            foreach (var item in requiredFiles)
            {
                _installCts.Token.ThrowIfCancellationRequested();
                var projectId = item.GetProperty("projectID").GetInt32();
                var fileId = item.GetProperty("fileID").GetInt32();
                var info = await api.GetFileInfoAsync(apiKey, projectId, fileId, _installCts.Token);
                var fileName = Path.GetFileName(info.FileName);
                if (string.IsNullOrWhiteSpace(fileName) ||
                    !string.Equals(fileName, info.FileName, StringComparison.Ordinal) ||
                    fileName.Contains('/') || fileName.Contains('\\'))
                    throw new InvalidDataException("CurseForge вернул недопустимое имя файла.");
                var destination = GetSafePackPath(targetDir, Path.Combine("mods", fileName));
                var url = await api.GetDownloadUrlAsync(apiKey, projectId, fileId, _installCts.Token);
                await api.DownloadFileAsync(apiKey, url, destination, info, _installCts.Token,
                    (received, total) => Dispatcher.BeginInvoke(new Action(() =>
                    {
                        var currentMb = received / (1024d * 1024d);
                        var totalMb = total > 0 ? total / (1024d * 1024d) : 0;
                        StatusText.Text = totalMb > 0
                            ? $"CurseForge {fileName}: {currentMb:0.0} / {totalMb:0.0} МБ"
                            : $"CurseForge {fileName}: {currentMb:0.0} МБ";
                    })));
                completed++;
                DownloadProgress.Value = requiredFiles.Count == 0 ? 0 : completed * 100.0 / requiredFiles.Count;
                StatusText.Text = $"Модпак {packName}: файлы {completed}/{requiredFiles.Count}";
            }

            var packLauncher = new MinecraftLauncher(new MinecraftPath(targetDir));
            packLauncher.FileProgressChanged += Launcher_FileProgressChanged;
            packLauncher.ByteProgressChanged += Launcher_ByteProgressChanged;
            string launchVersion;
            try
            {
                StatusText.Text = $"Подготавливаем Minecraft {gameVersion}...";
                if (loaderId == "fabric")
                    launchVersion = await new FabricInstaller(http).Install(gameVersion, loaderVersion!, packLauncher.MinecraftPath);
                else if (loaderId == "quilt")
                    launchVersion = await new QuiltInstaller(http).Install(gameVersion, loaderVersion!, packLauncher.MinecraftPath);
                else if (loaderId is "forge" or "neoforge")
                    launchVersion = await InstallModLoaderFromInstallerJarAsync(
                        packLauncher, http, targetDir, gameVersion, loaderId, loaderVersion!, _installCts.Token);
                else
                    launchVersion = gameVersion;
                await packLauncher.InstallAsync(launchVersion, _installCts.Token);
            }
            finally
            {
                packLauncher.FileProgressChanged -= Launcher_FileProgressChanged;
                packLauncher.ByteProgressChanged -= Launcher_ByteProgressChanged;
            }

            _launcher = packLauncher;
            _gameDir = targetDir;
            _savedVersion = launchVersion;
            _profile.SelectedGameDirectory = targetDir;
            _profile.Version = launchVersion;
            _profile.InstanceVersions[targetDir] = launchVersion;
            SaveSettings();
            File.WriteAllText(
                Path.Combine(targetDir, "bl-launcher-instance.json"),
                JsonSerializer.Serialize(new
                {
                    name = packName,
                    minecraft = gameVersion,
                    loader = loaderId ?? "vanilla",
                    loaderVersion,
                    importedAtUtc = DateTimeOffset.UtcNow
                }, new JsonSerializerOptions { WriteIndented = true }),
                new UTF8Encoding(false));

            importCompleted = true;
            StatusText.Text = $"Модпак «{packName}» установлен. Профиль: {Path.GetFileName(targetDir)}.";
            DownloadProgress.Value = 100;
            await InitializeLauncherAsync();
            ShowPage("content");
        }
        catch (OperationCanceledException)
        {
            StatusText.Text = "Импорт CurseForge отменён. Уже загруженные файлы оставлены в папке профиля.";
            DownloadProgress.Value = 0;
        }
        catch (Exception ex)
        {
            SaveDiagnostic("CurseForge modpack import", ex);
            StatusText.Text = "Не удалось импортировать модпак CurseForge.";
            MessageBox.Show(ex.ToString(), "BL-Launcher — CurseForge",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
        finally
        {
            if (!importCompleted && !string.IsNullOrWhiteSpace(createdProfilePath))
            {
                try
                {
                    if (Directory.Exists(createdProfilePath))
                        Directory.Delete(createdProfilePath, true);
                    _launcher = previousLauncher ?? new MinecraftLauncher(new MinecraftPath(previousGameDirectory));
                    _gameDir = previousGameDirectory;
                    _savedVersion = previousVersion;
                    _profile.SelectedGameDirectory = previousGameDirectory;
                    _profile.Version = previousVersion;
                    SaveSettings();
                }
                catch (Exception cleanupError)
                {
                    SaveDiagnostic("CurseForge profile cleanup", cleanupError);
                }
            }

            _installCts?.Dispose();
            _installCts = null;
            LaunchButton.IsEnabled = true;
            CancelDownloadButton.IsEnabled = false;
            RefreshButton.IsEnabled = true;
            AuthButton.IsEnabled = true;
            _busy = false;
        }
    }

    private async void ImportModrinthPackButton_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFileDialog
        {
            Title = "Выбери Modrinth-модпак",
            Filter = "Modrinth Modpack (*.mrpack)|*.mrpack",
            Multiselect = false,
            CheckFileExists = true
        };
        if (dialog.ShowDialog(this) != true) return;
        await ImportModrinthPackAsync(dialog.FileName);
    }

    private async Task ImportModrinthPackAsync(string archivePath)
    {
        if (_busy) return;

        var previousGameDirectory = _gameDir;
        var previousVersion = _savedVersion;
        var previousLauncher = _launcher;
        string? createdProfilePath = null;
        var importCompleted = false;

        _busy = true;
        _installCts = new CancellationTokenSource();
        LaunchButton.IsEnabled = false;
        CancelDownloadButton.IsEnabled = true;
        RefreshButton.IsEnabled = false;
        AuthButton.IsEnabled = false;
        DownloadProgress.Value = 0;

        try
        {
            EnsureGameDirectories();
            using var archive = ZipFile.OpenRead(archivePath);
            if (archive.Entries.Count > 50000)
                throw new InvalidDataException("В архиве слишком много элементов (лимит 50 000).");
            var manifestEntry = archive.GetEntry("modrinth.index.json")
                ?? throw new InvalidDataException("В архиве отсутствует modrinth.index.json. Это не поддерживаемый Modrinth .mrpack.");
            using var manifestStream = manifestEntry.Open();
            using var manifest = await JsonDocument.ParseAsync(manifestStream, cancellationToken: _installCts.Token);
            var root = manifest.RootElement;

            var packName = root.TryGetProperty("name", out var nameElement)
                ? nameElement.GetString() ?? "Modrinth pack"
                : "Modrinth pack";
            var gameVersion = root.GetProperty("dependencies").GetProperty("minecraft").GetString();
            if (string.IsNullOrWhiteSpace(gameVersion) ||
                !Regex.IsMatch(gameVersion, "^[0-9A-Za-z._-]{1,64}$"))
                throw new InvalidDataException("В манифесте указана недопустимая версия Minecraft.");

            var dependencies = root.GetProperty("dependencies");
            var fabricVersion = dependencies.TryGetProperty("fabric-loader", out var fabricElement)
                ? fabricElement.GetString()
                : null;
            var quiltVersion = dependencies.TryGetProperty("quilt-loader", out var quiltElement)
                ? quiltElement.GetString()
                : null;
            var forgeVersion = dependencies.TryGetProperty("forge", out var forgeElement)
                ? forgeElement.GetString()
                : null;
            var neoForgeVersion = dependencies.TryGetProperty("neoforge", out var neoElement)
                ? neoElement.GetString()
                : null;
            var loaderCount = new[] { fabricVersion, quiltVersion, forgeVersion, neoForgeVersion }
                .Count(v => !string.IsNullOrWhiteSpace(v));
            if (loaderCount > 1)
                throw new InvalidDataException("Модпак содержит несколько загрузчиков. BL-Launcher не будет смешивать их в одном профиле.");

            var loaderVersionValue = fabricVersion ?? quiltVersion ?? forgeVersion ?? neoForgeVersion;
            if (!string.IsNullOrWhiteSpace(loaderVersionValue) &&
                !Regex.IsMatch(loaderVersionValue, "^[0-9A-Za-z._-]{1,64}$"))
                throw new InvalidDataException("Манифест содержит недопустимую версию загрузчика.");

            var cleanName = Regex.Replace(packName, @"[^\p{L}\p{N} _.-]", "_").Trim(' ', '.');
            if (string.IsNullOrWhiteSpace(cleanName)) cleanName = "Modrinth pack";
            var instancesRoot = Path.Combine(_minecraftRoot, "instances");
            Directory.CreateDirectory(instancesRoot);
            var targetDir = Path.Combine(instancesRoot, cleanName);
            var suffix = 2;
            while (Directory.Exists(targetDir))
            {
                targetDir = Path.Combine(instancesRoot, cleanName + " (" + suffix + ")");
                suffix++;
            }
            Directory.CreateDirectory(targetDir);
            createdProfilePath = targetDir;

            var archiveTarget = Path.Combine(_minecraftRoot, "modpacks", Path.GetFileName(archivePath));
            if (File.Exists(archiveTarget))
                archiveTarget = Path.Combine(_minecraftRoot, "modpacks",
                    Path.GetFileNameWithoutExtension(archivePath) + " (" + DateTime.Now.ToString("yyyyMMdd-HHmmss") + ")" + Path.GetExtension(archivePath));
            File.Copy(archivePath, archiveTarget);

            ExtractPackOverrides(archive, "overrides/", targetDir, _installCts.Token);
            ExtractPackOverrides(archive, "client-overrides/", targetDir, _installCts.Token);

            var files = root.GetProperty("files");
            var packFiles = files.EnumerateArray().ToList();
            if (packFiles.Count > 50000)
                throw new InvalidDataException("В модпаке слишком много файлов (лимит 50 000).");
            long declaredBytes = 0;
            foreach (var packFile in packFiles)
            {
                if (packFile.TryGetProperty("fileSize", out var declaredSize) &&
                    declaredSize.TryGetInt64(out var size) && size > 0)
                    declaredBytes = checked(declaredBytes + size);
            }
            if (declaredBytes > 20L * 1024 * 1024 * 1024)
                throw new InvalidDataException("Общий размер файлов модпака превышает лимит 20 ГБ.");
            using var http = new HttpClient { Timeout = TimeSpan.FromMinutes(3) };
            http.DefaultRequestHeaders.UserAgent.ParseAdd("BL-Launcher/1.0");
            var completed = 0;
            foreach (var item in packFiles)
            {
                _installCts.Token.ThrowIfCancellationRequested();
                if (item.TryGetProperty("env", out var env) &&
                    env.TryGetProperty("client", out var clientEnv) &&
                    string.Equals(clientEnv.GetString(), "unsupported", StringComparison.OrdinalIgnoreCase))
                {
                    completed++;
                    continue;
                }

                var relativePath = item.GetProperty("path").GetString();
                if (string.IsNullOrWhiteSpace(relativePath))
                    throw new InvalidDataException("Манифест содержит пустой путь файла.");
                var destination = GetSafePackPath(targetDir, relativePath);
                var downloadList = item.GetProperty("downloads").EnumerateArray().Select(v => v.GetString())
                    .Where(v => !string.IsNullOrWhiteSpace(v)).Cast<string>().ToList();
                if (downloadList.Count == 0)
                    throw new InvalidDataException("Для файла " + relativePath + " отсутствует ссылка для загрузки.");
                foreach (var downloadUrl in downloadList)
                {
                    if (!Uri.TryCreate(downloadUrl, UriKind.Absolute, out var downloadUri) ||
                        !string.Equals(downloadUri.Scheme, Uri.UriSchemeHttps, StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("Модпак содержит небезопасную ссылку загрузки: " + relativePath);
                }

                long? expectedSize = item.TryGetProperty("fileSize", out var sizeElement) &&
                    sizeElement.TryGetInt64(out var parsedSize) && parsedSize >= 0
                    ? parsedSize
                    : null;
                var expectedHash = item.TryGetProperty("hashes", out var hashes) &&
                    hashes.TryGetProperty("sha1", out var sha1Element)
                    ? sha1Element.GetString()
                    : null;

                await DownloadModrinthFileAsync(
                    http,
                    downloadList,
                    destination,
                    expectedSize,
                    expectedHash,
                    _installCts.Token,
                    (downloaded, total) =>
                    {
                        var downloadedMb = downloaded / (1024d * 1024d);
                        var totalMb = total > 0 ? total / (1024d * 1024d) : 0;
                        StatusText.Text = totalMb > 0
                            ? $"Загрузка {Path.GetFileName(relativePath)}: {downloadedMb:0.0} / {totalMb:0.0} МБ"
                            : $"Загрузка {Path.GetFileName(relativePath)}: {downloadedMb:0.0} МБ";
                    });
                completed++;
                DownloadProgress.Value = packFiles.Count == 0 ? 0 : completed * 100.0 / packFiles.Count;
                StatusText.Text = $"Модпак {packName}: файлы {completed}/{packFiles.Count}";
            }

            var packLauncher = new MinecraftLauncher(new MinecraftPath(targetDir));
            packLauncher.FileProgressChanged += Launcher_FileProgressChanged;
            packLauncher.ByteProgressChanged += Launcher_ByteProgressChanged;
            string launchVersion;
            try
            {
                StatusText.Text = $"Подготавливаем Minecraft {gameVersion}...";
                if (!string.IsNullOrWhiteSpace(fabricVersion))
                    launchVersion = await new FabricInstaller(http).Install(gameVersion, fabricVersion, packLauncher.MinecraftPath);
                else if (!string.IsNullOrWhiteSpace(quiltVersion))
                    launchVersion = await new QuiltInstaller(http).Install(gameVersion, quiltVersion, packLauncher.MinecraftPath);
                else if (!string.IsNullOrWhiteSpace(forgeVersion))
                    launchVersion = await InstallModLoaderFromInstallerJarAsync(
                        packLauncher, http, targetDir, gameVersion, "forge", forgeVersion, _installCts.Token);
                else if (!string.IsNullOrWhiteSpace(neoForgeVersion))
                    launchVersion = await InstallModLoaderFromInstallerJarAsync(
                        packLauncher, http, targetDir, gameVersion, "neoforge", neoForgeVersion, _installCts.Token);
                else
                    launchVersion = gameVersion;

                await packLauncher.InstallAsync(launchVersion, _installCts.Token);
            }
            finally
            {
                packLauncher.FileProgressChanged -= Launcher_FileProgressChanged;
                packLauncher.ByteProgressChanged -= Launcher_ByteProgressChanged;
            }

            _launcher = packLauncher;
            _gameDir = targetDir;
            _savedVersion = launchVersion;
            _profile.SelectedGameDirectory = targetDir;
            _profile.Version = launchVersion;
            _profile.InstanceVersions[targetDir] = launchVersion;
            _savedVersion = launchVersion;
            VersionBox.SelectedIndex = -1;
            SaveSettings();
            File.WriteAllText(
                Path.Combine(targetDir, "bl-launcher-instance.json"),
                JsonSerializer.Serialize(new
                {
                    name = packName,
                    minecraft = gameVersion,
                    loader = !string.IsNullOrWhiteSpace(fabricVersion) ? "fabric" :
                             !string.IsNullOrWhiteSpace(quiltVersion) ? "quilt" :
                             !string.IsNullOrWhiteSpace(forgeVersion) ? "forge" :
                             !string.IsNullOrWhiteSpace(neoForgeVersion) ? "neoforge" : "vanilla",
                    loaderVersion = fabricVersion ?? quiltVersion ?? forgeVersion ?? neoForgeVersion,
                    importedAtUtc = DateTimeOffset.UtcNow
                }, new JsonSerializerOptions { WriteIndented = true }),
                new UTF8Encoding(false));
            importCompleted = true;
            StatusText.Text = $"Модпак «{packName}» установлен. Профиль: {Path.GetFileName(targetDir)}.";
            DownloadProgress.Value = 100;
            await InitializeLauncherAsync();
            ShowPage("content");
        }
        catch (OperationCanceledException)
        {
            StatusText.Text = "Импорт модпака отменён. Уже загруженные файлы оставлены в папке профиля.";
            DownloadProgress.Value = 0;
        }
        catch (Exception ex)
        {
            SaveDiagnostic("Modpack import", ex);
            StatusText.Text = "Не удалось импортировать модпак.";
            MessageBox.Show(ex.ToString(), "BL-Launcher — импорт модпака",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
        finally
        {
            if (!importCompleted && !string.IsNullOrWhiteSpace(createdProfilePath))
            {
                try
                {
                    if (Directory.Exists(createdProfilePath))
                        Directory.Delete(createdProfilePath, true);
                    _launcher = previousLauncher ?? new MinecraftLauncher(new MinecraftPath(previousGameDirectory));
                    _gameDir = previousGameDirectory;
                    _savedVersion = previousVersion;
                    _profile.SelectedGameDirectory = previousGameDirectory;
                    _profile.Version = previousVersion;
                    SaveSettings();
                }
                catch (Exception cleanupError)
                {
                    SaveDiagnostic("Modpack profile cleanup", cleanupError);
                }
            }

            _installCts?.Dispose();
            _installCts = null;
            LaunchButton.IsEnabled = true;
            CancelDownloadButton.IsEnabled = false;
            RefreshButton.IsEnabled = true;
            AuthButton.IsEnabled = true;
            _busy = false;
        }
    }

    private static async Task<string> ResolveForgeVersionAsync(
        HttpClient http,
        string minecraftVersion,
        CancellationToken token)
    {
        const string promotionsUrl = "https://files.minecraftforge.net/net/minecraftforge/forge/promotions_slim.json";
        using var response = await http.GetAsync(promotionsUrl, token);
        response.EnsureSuccessStatusCode();
        using var document = JsonDocument.Parse(await response.Content.ReadAsStringAsync(token));
        var promotions = document.RootElement.GetProperty("promos");
        string? selected = null;

        if (promotions.TryGetProperty(minecraftVersion + "-recommended", out var recommended))
            selected = recommended.GetString();
        if (string.IsNullOrWhiteSpace(selected) &&
            promotions.TryGetProperty(minecraftVersion + "-latest", out var latest))
            selected = latest.GetString();

        if (string.IsNullOrWhiteSpace(selected))
            throw new NotSupportedException("На официальном сайте Forge не найден установщик для Minecraft " + minecraftVersion + ".");
        return selected;
    }

    private static async Task<string> ResolveNeoForgeVersionAsync(
        HttpClient http,
        string minecraftVersion,
        CancellationToken token)
    {
        var segments = minecraftVersion.Split('.');
        if (segments.Length < 3 || !int.TryParse(segments[1], out var minor) ||
            !int.TryParse(segments[2], out var patch))
            throw new NotSupportedException("Не удалось определить ветку Minecraft для NeoForge: " + minecraftVersion);

        var prefix = minor + "." + patch + ".";
        const string metadataUrl = "https://maven.neoforged.net/releases/net/neoforged/neoforge/maven-metadata.xml";
        using var response = await http.GetAsync(metadataUrl, token);
        response.EnsureSuccessStatusCode();
        var xml = await response.Content.ReadAsStringAsync(token);
        var document = System.Xml.Linq.XDocument.Parse(xml);
        var versions = document.Descendants("version")
            .Select(element => element.Value.Trim())
            .Where(value => value.StartsWith(prefix, StringComparison.Ordinal))
            .Select(value => new { Name = value, Parsed = Version.TryParse(value, out var parsed) ? parsed : null })
            .Where(item => item.Parsed is not null)
            .OrderByDescending(item => item.Parsed)
            .ToList();

        if (versions.Count == 0)
            throw new NotSupportedException("В Maven NeoForge не найдена версия для Minecraft " + minecraftVersion + ".");
        return versions[0].Name;
    }

    private async Task<string> InstallModLoaderFromInstallerJarAsync(
        MinecraftLauncher packLauncher,
        HttpClient http,
        string targetDirectory,
        string minecraftVersion,
        string loaderId,
        string loaderVersion,
        CancellationToken token)
    {
        token.ThrowIfCancellationRequested();

        await packLauncher.InstallAsync(minecraftVersion, token);
        var vanillaMetadata = await packLauncher.GetVersionAsync(minecraftVersion, token);
        var javaPath = packLauncher.GetJavaPath(vanillaMetadata) ?? packLauncher.GetDefaultJavaPath();
        if (string.IsNullOrWhiteSpace(javaPath) || !File.Exists(javaPath))
            throw new FileNotFoundException("Не удалось найти Java для установки " + loaderId + ".");

        string installerFileName;
        string installerUrl;
        if (loaderId.Equals("forge", StringComparison.OrdinalIgnoreCase))
        {
            var forgeVersionPart = loaderVersion.Contains('-')
                ? loaderVersion[(loaderVersion.LastIndexOf('-') + 1)..]
                : loaderVersion;
            var forgeArtifactVersion = minecraftVersion + "-" + forgeVersionPart;
            installerFileName = "forge-" + forgeArtifactVersion + "-installer.jar";
            installerUrl = "https://maven.minecraftforge.net/net/minecraftforge/forge/" +
                           forgeArtifactVersion + "/" + installerFileName;
        }
        else if (loaderId.Equals("neoforge", StringComparison.OrdinalIgnoreCase))
        {
            installerFileName = "neoforge-" + loaderVersion + "-installer.jar";
            installerUrl = "https://maven.neoforged.net/releases/net/neoforged/neoforge/" +
                           loaderVersion + "/" + installerFileName;
        }
        else
        {
            throw new NotSupportedException("Неизвестный загрузчик: " + loaderId);
        }

        var installerCache = Path.Combine(targetDirectory, "bl-launcher-cache");
        Directory.CreateDirectory(installerCache);
        var installerPath = Path.Combine(installerCache, installerFileName);
        try
        {
            StatusText.Text = $"Скачиваем установщик {loaderId} {loaderVersion}...";
            await DownloadModrinthFileAsync(
                http,
                new[] { installerUrl },
                installerPath,
                null,
                null,
                token,
                (downloaded, total) =>
                {
                    var currentMb = downloaded / (1024d * 1024d);
                    var totalMb = total > 0 ? total / (1024d * 1024d) : 0;
                    StatusText.Text = totalMb > 0
                        ? $"Установщик {loaderId}: {currentMb:0.0} / {totalMb:0.0} МБ"
                        : $"Установщик {loaderId}: {currentMb:0.0} МБ";
                });

            var startInfo = new System.Diagnostics.ProcessStartInfo(javaPath)
            {
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                WorkingDirectory = targetDirectory
            };
            startInfo.ArgumentList.Add("-jar");
            startInfo.ArgumentList.Add(installerPath);
            startInfo.ArgumentList.Add("--installClient");
            startInfo.ArgumentList.Add(targetDirectory);

            using var installerProcess = new System.Diagnostics.Process
            {
                StartInfo = startInfo,
                EnableRaisingEvents = true
            };
            var lastOutput = new Queue<string>();
            void TrackOutput(string? line)
            {
                if (string.IsNullOrWhiteSpace(line)) return;
                lock (lastOutput)
                {
                    lastOutput.Enqueue(line);
                    while (lastOutput.Count > 12) lastOutput.Dequeue();
                }
                Dispatcher.BeginInvoke(new Action(() =>
                    StatusText.Text = $"{loaderId}: {(line.Length > 120 ? line[..120] : line)}"));
            }

            installerProcess.OutputDataReceived += (_, args) => TrackOutput(args.Data);
            installerProcess.ErrorDataReceived += (_, args) => TrackOutput(args.Data);
            if (!installerProcess.Start())
                throw new InvalidOperationException("Не удалось запустить Java-установщик " + loaderId + ".");

            installerProcess.BeginOutputReadLine();
            installerProcess.BeginErrorReadLine();
            using var cancellation = token.Register(() =>
            {
                try
                {
                    if (!installerProcess.HasExited)
                        installerProcess.Kill(true);
                }
                catch { }
            });

            await installerProcess.WaitForExitAsync(token);
            token.ThrowIfCancellationRequested();
            if (installerProcess.ExitCode != 0)
            {
                string output;
                lock (lastOutput) output = string.Join(Environment.NewLine, lastOutput);
                throw new InvalidOperationException(
                    $"{loaderId} installer завершился с кодом {installerProcess.ExitCode}.{Environment.NewLine}{output}");
            }

            var installedVersions = await packLauncher.GetAllVersionsAsync(token);
            var expectedLoaderName = loaderId.Equals("forge", StringComparison.OrdinalIgnoreCase)
                ? "forge"
                : "neoforge";
            var candidate = installedVersions
                .Where(v => v.Name.Contains(minecraftVersion, StringComparison.OrdinalIgnoreCase) &&
                            v.Name.Contains(expectedLoaderName, StringComparison.OrdinalIgnoreCase))
                .OrderByDescending(v => v.Name.Contains(loaderVersion, StringComparison.OrdinalIgnoreCase))
                .ThenByDescending(v => v.ReleaseTime)
                .FirstOrDefault();

            if (candidate is null)
                throw new InvalidDataException(
                    $"Установщик завершился, но профиль {loaderId} для Minecraft {minecraftVersion} не появился в versions.");

            return candidate.Name;
        }
        finally
        {
            try
            {
                if (File.Exists(installerPath)) File.Delete(installerPath);
                if (Directory.Exists(installerCache) && !Directory.EnumerateFileSystemEntries(installerCache).Any())
                    Directory.Delete(installerCache);
            }
            catch { }
        }
    }

    private static async Task DownloadModrinthFileAsync(
        HttpClient http,
        IReadOnlyList<string> urls,
        string destination,
        long? expectedSize,
        string? expectedSha1,
        CancellationToken token,
        Action<long, long> progress)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(destination)!);
        var temporaryPath = destination + ".part";
        Exception? lastError = null;

        foreach (var url in urls)
        {
            token.ThrowIfCancellationRequested();
            try
            {
                using var response = await http.GetAsync(
                    url,
                    HttpCompletionOption.ResponseHeadersRead,
                    token);
                response.EnsureSuccessStatusCode();

                var totalBytes = response.Content.Headers.ContentLength ?? expectedSize ?? 0;
                using var source = await response.Content.ReadAsStreamAsync(token);
                long downloadedBytes = 0;
                string actualSha1;

                await using (var target = new FileStream(
                    temporaryPath,
                    FileMode.Create,
                    FileAccess.Write,
                    FileShare.None,
                    65536,
                    FileOptions.Asynchronous | FileOptions.SequentialScan))
                using (var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA1))
                {
                    var buffer = new byte[65536];
                    int read;
                    while ((read = await source.ReadAsync(buffer.AsMemory(0, buffer.Length), token)) > 0)
                    {
                        hash.AppendData(buffer, 0, read);
                        await target.WriteAsync(buffer.AsMemory(0, read), token);
                        downloadedBytes += read;
                        progress(downloadedBytes, totalBytes);
                    }
                    await target.FlushAsync(token);
                    actualSha1 = Convert.ToHexString(hash.GetHashAndReset()).ToLowerInvariant();
                }

                if (expectedSize.HasValue && downloadedBytes != expectedSize.Value)
                    throw new InvalidDataException("Размер файла не совпадает с манифестом.");

                if (!string.IsNullOrWhiteSpace(expectedSha1) &&
                    !string.Equals(actualSha1, expectedSha1, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("Проверка SHA-1 не пройдена.");

                File.Move(temporaryPath, destination, true);
                return;
            }
            catch (OperationCanceledException)
            {
                if (File.Exists(temporaryPath)) File.Delete(temporaryPath);
                throw;
            }
            catch (Exception ex)
            {
                if (File.Exists(temporaryPath)) File.Delete(temporaryPath);
                lastError = ex;
            }
        }

        throw new IOException("Не удалось скачать или проверить модпак-файл.", lastError);
    }

    private static string GetSafePackPath(string root, string relativePath)
    {
        if (relativePath.Contains(':') || relativePath.Contains('\0'))
            throw new InvalidDataException("Модпак содержит недопустимый путь файла.");
        var normalized = relativePath.Replace('/', Path.DirectorySeparatorChar)
            .Replace('\\', Path.DirectorySeparatorChar);
        if (Path.IsPathRooted(normalized))
            throw new InvalidDataException("Модпак содержит абсолютный путь.");

        var rootFull = Path.GetFullPath(root).TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
        var full = Path.GetFullPath(Path.Combine(rootFull, normalized));
        if (!full.StartsWith(rootFull, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("Модпак содержит путь за пределами папки профиля.");
        return full;
    }

    private static void ExtractPackOverrides(ZipArchive archive, string prefix, string targetDir, CancellationToken token)
    {
        const long maxOverrideBytes = 20L * 1024 * 1024 * 1024;
        var entries = archive.Entries.Where(e => e.FullName.StartsWith(prefix, StringComparison.Ordinal)).ToList();
        long declaredTotal = 0;
        foreach (var entry in entries)
        {
            if (entry.Length > maxOverrideBytes - declaredTotal)
                throw new InvalidDataException("Overrides модпака превышают лимит 20 ГБ.");
            declaredTotal += entry.Length;
            if (!string.IsNullOrWhiteSpace(entry.Name))
                _ = GetSafePackPath(targetDir, entry.FullName[prefix.Length..]);
        }

        foreach (var entry in entries)
        {
            token.ThrowIfCancellationRequested();
            var relative = entry.FullName[prefix.Length..];
            if (string.IsNullOrWhiteSpace(relative) || entry.FullName.EndsWith('/'))
                continue;
            var destination = GetSafePackPath(targetDir, relative);
            Directory.CreateDirectory(Path.GetDirectoryName(destination)!);
            using var source = entry.Open();
            using var output = File.Create(destination);
            source.CopyTo(output);
        }
    }

    private string? PromptProfileName()
    {
        string? value = null;
        var dialog = new Window
        {
            Title = "Новый профиль Minecraft",
            Width = 430,
            Height = 210,
            Owner = this,
            WindowStartupLocation = WindowStartupLocation.CenterOwner,
            ResizeMode = ResizeMode.NoResize,
            WindowStyle = WindowStyle.ToolWindow,
            Background = new SolidColorBrush(Color.FromRgb(17, 21, 27)),
            Foreground = Brushes.White,
            ShowInTaskbar = false
        };
        var body = new StackPanel { Margin = new Thickness(22) };
        body.Children.Add(new TextBlock
        {
            Text = "Название профиля",
            FontSize = 17,
            FontWeight = FontWeights.Bold,
            Foreground = Brushes.White
        });
        var nameBox = new TextBox
        {
            Text = "Мой Minecraft",
            Margin = new Thickness(0, 12, 0, 12),
            Height = 42
        };
        body.Children.Add(nameBox);
        var actions = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Right };
        var cancel = new Button
        {
            Content = "ОТМЕНА",
            MinWidth = 100,
            Height = 36,
            Margin = new Thickness(0, 0, 8, 0),
            Background = new SolidColorBrush(Color.FromRgb(38, 45, 55)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0)
        };
        cancel.Click += (_, _) => dialog.DialogResult = false;
        var create = new Button
        {
            Content = "СОЗДАТЬ",
            MinWidth = 100,
            Height = 36,
            Background = Brushes.White,
            Foreground = new SolidColorBrush(Color.FromRgb(12, 15, 20)),
            BorderThickness = new Thickness(0),
            FontWeight = FontWeights.Bold
        };
        create.Click += (_, _) =>
        {
            value = nameBox.Text.Trim();
            dialog.DialogResult = true;
        };
        actions.Children.Add(cancel);
        actions.Children.Add(create);
        body.Children.Add(actions);
        dialog.Content = body;
        dialog.Loaded += (_, _) =>
        {
            nameBox.Focus();
            nameBox.SelectAll();
        };
        dialog.ShowDialog();
        return value;
    }

    private void CreateVanillaProfileButton_Click(object sender, RoutedEventArgs e)
    {
        if (_busy)
        {
            StatusText.Text = "Дождись завершения текущей загрузки.";
            return;
        }

        var requestedName = PromptProfileName();
        if (string.IsNullOrWhiteSpace(requestedName)) return;

        var safeName = Regex.Replace(requestedName, @"[^\p{L}\p{N} _.-]", "_").Trim(' ', '.');
        if (string.IsNullOrWhiteSpace(safeName))
        {
            MessageBox.Show("Укажи название, которое содержит хотя бы одну букву или цифру.",
                "BL-Launcher — профиль", MessageBoxButton.OK, MessageBoxImage.Information);
            return;
        }

        var versionsRoot = Path.Combine(_minecraftRoot, "instances");
        Directory.CreateDirectory(versionsRoot);
        var target = Path.Combine(versionsRoot, safeName);
        if (Directory.Exists(target))
        {
            MessageBox.Show("Профиль с таким названием уже существует. Выбери другое название.",
                "BL-Launcher — профиль", MessageBoxButton.OK, MessageBoxImage.Information);
            return;
        }

        var previousGameDirectory = _gameDir;
        var previousVersion = _savedVersion;
        var previousLauncher = _launcher;

        try
        {
            Directory.CreateDirectory(target);
            _gameDir = target;
            _launcher = new MinecraftLauncher(new MinecraftPath(target));
            _savedVersion = VersionBox.SelectedItem?.ToString() ?? _savedVersion;
            if (string.IsNullOrWhiteSpace(_savedVersion))
                _savedVersion = _versionCatalog
                    .Where(v => v.Type.Equals("release", StringComparison.OrdinalIgnoreCase))
                    .OrderByDescending(v => v.ReleaseTime)
                    .Select(v => v.Name)
                    .FirstOrDefault();

            _profile.SelectedGameDirectory = target;
            _profile.Version = _savedVersion;
            if (!string.IsNullOrWhiteSpace(_savedVersion))
                _profile.InstanceVersions[target] = _savedVersion;

            EnsureGameDirectories();
            File.WriteAllText(
                Path.Combine(target, "bl-launcher-instance.json"),
                JsonSerializer.Serialize(new
                {
                    name = safeName,
                    minecraft = _savedVersion,
                    loader = "vanilla",
                    createdAtUtc = DateTimeOffset.UtcNow
                }, new JsonSerializerOptions { WriteIndented = true }),
                new UTF8Encoding(false));
            SaveSettings();
            _ = InitializeLauncherAsync();
            ShowPage("home");
            StatusText.Text = $"Профиль «{safeName}» создан. Игровые файлы будут установлены при первом запуске.";
        }
        catch (Exception ex)
        {
            try { if (Directory.Exists(target)) Directory.Delete(target, true); } catch { }
            _profile.InstanceVersions.Remove(target);
            _gameDir = previousGameDirectory;
            _savedVersion = previousVersion;
            _launcher = previousLauncher ?? new MinecraftLauncher(new MinecraftPath(previousGameDirectory));
            _profile.SelectedGameDirectory = previousGameDirectory;
            _profile.Version = previousVersion;
            SaveSettings();
            MessageBox.Show(ex.Message, "BL-Launcher — создание профиля",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private void AddInstanceProfileRow(Panel host, string directory)
    {
        var name = Path.GetFileName(directory);
        var version = _profile.InstanceVersions.TryGetValue(directory, out var savedVersion)
            ? savedVersion
            : "Версия не выбрана";
        var loader = "Vanilla";
        var metadataPath = Path.Combine(directory, "bl-launcher-instance.json");
        try
        {
            if (File.Exists(metadataPath))
            {
                using var document = JsonDocument.Parse(File.ReadAllText(metadataPath));
                var root = document.RootElement;
                if (root.TryGetProperty("name", out var nameElement))
                    name = nameElement.GetString() ?? name;
                if (root.TryGetProperty("minecraft", out var versionElement))
                    version = versionElement.GetString() ?? version;
                if (root.TryGetProperty("loader", out var loaderElement))
                    loader = loaderElement.GetString() ?? loader;
            }
        }
        catch
        {
            // A damaged optional profile label must not block opening the game directory.
        }

        var grid = new Grid { Margin = new Thickness(0, 7, 0, 7) };
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

        var info = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
        info.Children.Add(new TextBlock
        {
            Text = name,
            Foreground = Brushes.White,
            FontSize = 12,
            FontWeight = FontWeights.SemiBold
        });
        info.Children.Add(new TextBlock
        {
            Text = $"Minecraft {version} • {loader}" + (string.Equals(
                Path.GetFullPath(directory), Path.GetFullPath(_gameDir), StringComparison.OrdinalIgnoreCase)
                ? " • АКТИВНЫЙ"
                : string.Empty),
            Foreground = new SolidColorBrush(Color.FromRgb(145, 157, 173)),
            FontSize = 10,
            Margin = new Thickness(0, 3, 10, 0)
        });
        grid.Children.Add(info);

        var selectButton = new Button
        {
            Content = "ВЫБРАТЬ",
            Height = 34,
            MinWidth = 94,
            Margin = new Thickness(5, 0, 5, 0),
            Padding = new Thickness(10, 0, 10, 0),
            Background = new SolidColorBrush(Color.FromRgb(42, 50, 62)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0),
            FontSize = 9,
            FontWeight = FontWeights.Bold
        };
        selectButton.Click += (_, _) => SwitchGameDirectory(directory);
        Grid.SetColumn(selectButton, 1);
        grid.Children.Add(selectButton);

        var deleteButton = new Button
        {
            Content = "УДАЛИТЬ",
            Height = 34,
            MinWidth = 86,
            Margin = new Thickness(5, 0, 0, 0),
            Padding = new Thickness(10, 0, 10, 0),
            Background = new SolidColorBrush(Color.FromRgb(71, 37, 42)),
            Foreground = new SolidColorBrush(Color.FromRgb(255, 215, 218)),
            BorderThickness = new Thickness(0),
            FontSize = 9,
            FontWeight = FontWeights.Bold
        };
        deleteButton.Click += (_, _) => DeleteGameProfile(directory);
        Grid.SetColumn(deleteButton, 2);
        grid.Children.Add(deleteButton);

        host.Children.Add(grid);
        AddDivider(host);
    }

    private void DeleteGameProfile(string directory)
    {
        if (_busy)
        {
            StatusText.Text = "Нельзя удалять профиль во время установки или загрузки.";
            return;
        }

        try
        {
            var full = Path.GetFullPath(directory);
            var active = Path.GetFullPath(_gameDir);
            if (string.Equals(full, active, StringComparison.OrdinalIgnoreCase))
            {
                MessageBox.Show("Нельзя удалить активный профиль. Сначала переключись на другой профиль Minecraft.",
                    "BL-Launcher — профили", MessageBoxButton.OK, MessageBoxImage.Information);
                return;
            }

            var instancesRoot = Path.GetFullPath(Path.Combine(_minecraftRoot, "instances"))
                .TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
            if (!full.StartsWith(instancesRoot, StringComparison.OrdinalIgnoreCase) || !Directory.Exists(full))
                throw new InvalidOperationException("Можно удалять только отдельные профили из папки instances.");

            var confirm = MessageBox.Show(
                $"Удалить профиль «{Path.GetFileName(full)}» вместе со всеми его файлами, мирами и модами?\n\nЭто действие нельзя отменить.",
                "BL-Launcher — удаление профиля",
                MessageBoxButton.YesNo,
                MessageBoxImage.Warning);
            if (confirm != MessageBoxResult.Yes) return;

            Directory.Delete(full, true);
            _profile.InstanceVersions.Remove(full);
            SaveSettings();
            ShowPage("content");
            StatusText.Text = "Профиль удалён: " + Path.GetFileName(full);
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "BL-Launcher — удаление профиля",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private void SwitchGameDirectory(string directory)
    {
        if (_busy)
        {
            StatusText.Text = "Нельзя переключить профиль во время установки или загрузки.";
            return;
        }

        try
        {
            var full = Path.GetFullPath(directory);
            var instancesRoot = Path.GetFullPath(Path.Combine(_minecraftRoot, "instances"))
                .TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
            if (!full.StartsWith(instancesRoot, StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("Папка не является профилем BL-Launcher.");

            _gameDir = full;
            _launcher = null;
            _savedVersion = _profile.InstanceVersions.TryGetValue(full, out var savedVersion)
                ? savedVersion
                : null;
            _profile.Version = _savedVersion;
            VersionBox.SelectedIndex = -1;
            _profile.SelectedGameDirectory = full;
            SaveSettings();
            EnsureGameDirectories();
            _ = InitializeLauncherAsync();
            ShowPage("home");
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "BL-Launcher — профили",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private void UseDefaultGameDirectory()
    {
        if (_busy)
        {
            StatusText.Text = "Нельзя переключить профиль во время установки или загрузки.";
            return;
        }

        _gameDir = _minecraftRoot;
        _launcher = null;
        _savedVersion = _profile.InstanceVersions.TryGetValue(_gameDir, out var savedVersion)
            ? savedVersion
            : null;
        _profile.Version = _savedVersion;
        VersionBox.SelectedIndex = -1;
        _profile.SelectedGameDirectory = _gameDir;
        SaveSettings();
        EnsureGameDirectories();
        _ = InitializeLauncherAsync();
        ShowPage("home");
    }

    private void AddMinecraftFile(string folder, string filter, string title)
    {
        if (_busy)
        {
            StatusText.Text = "Нельзя изменять игровые файлы во время установки или загрузки.";
            return;
        }

        var dialog = new OpenFileDialog
        {
            Title = title,
            Filter = filter + "|Все файлы|*.*",
            Multiselect = true,
            CheckFileExists = true
        };
        if (dialog.ShowDialog(this) != true) return;

        try
        {
            var targetFolder = Path.Combine(_gameDir, folder);
            Directory.CreateDirectory(targetFolder);
            var copied = 0;
            foreach (var sourcePath in dialog.FileNames)
            {
                var fileName = Path.GetFileName(sourcePath);
                var extension = Path.GetExtension(fileName);
                var baseName = Path.GetFileNameWithoutExtension(fileName);
                var destination = Path.Combine(targetFolder, fileName);
                var copyIndex = 1;
                while (File.Exists(destination))
                {
                    destination = Path.Combine(targetFolder, baseName + " (" + copyIndex + ")" + extension);
                    copyIndex++;
                }

                File.Copy(sourcePath, destination);
                copied++;
            }
            StatusText.Text = $"Скопировано файлов: {copied} → {folder}";
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "BL-Launcher — игровые файлы",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private void OpenMicrophonePrivacySettings()
    {
        try
        {
            System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo
            {
                FileName = "ms-settings:privacy-microphone",
                UseShellExecute = true
            });
        }
        catch (Exception ex)
        {
            MessageBox.Show("Не удалось открыть параметры доступа к микрофону Windows.\n\n" + ex.Message,
                "BL-Launcher — запись", MessageBoxButton.OK, MessageBoxImage.Information);
        }
    }

    private void PlayVideoButton_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFileDialog
        {
            Title = "Выбери видео для воспроизведения",
            Filter = "Видеофайлы|*.mp4;*.mkv;*.avi;*.mov;*.wmv;*.webm;*.m4v|Все файлы|*.*",
            Multiselect = false,
            CheckFileExists = true
        };
        if (dialog.ShowDialog(this) != true) return;

        try
        {
            var player = new VideoPlayerWindow(dialog.FileName)
            {
                Owner = this
            };
            player.Show();
            StatusText.Text = "Видео запущено в окне BL-Launcher.";
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "BL-Launcher — видео",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private void AddDivider(Panel host)
    {
        host.Children.Add(new Border { Height = 1, Background = new SolidColorBrush(Color.FromRgb(39, 47, 58)), Margin = new Thickness(0, 6, 0, 6) });
    }

    private void AddInfoRow(Panel host, string title, string description)
    {
        var row = new StackPanel { Margin = new Thickness(0, 5, 0, 5) };
        row.Children.Add(new TextBlock { Text = title, Foreground = Brushes.White, FontSize = 11, FontWeight = FontWeights.SemiBold });
        row.Children.Add(new TextBlock { Text = description, Foreground = new SolidColorBrush(Color.FromRgb(145, 157, 173)), FontSize = 10, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 3, 0, 0) });
        host.Children.Add(row);
    }

    private void AddButtonRow(Panel host, string title, string buttonText, Action action)
    {
        var grid = new Grid { Margin = new Thickness(0, 6, 0, 6) };
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        grid.Children.Add(new TextBlock { Text = title, Foreground = Brushes.White, FontSize = 11, VerticalAlignment = VerticalAlignment.Center });
        var button = new Button { Content = buttonText, Height = 34, MinWidth = 100, Padding = new Thickness(12, 0, 12, 0), Background = new SolidColorBrush(Color.FromRgb(42, 50, 62)), Foreground = Brushes.White, BorderThickness = new Thickness(0), Cursor = System.Windows.Input.Cursors.Hand };
        button.Click += (_, _) => action();
        Grid.SetColumn(button, 1);
        grid.Children.Add(button);
        host.Children.Add(grid);
    }

    private void AddPageNote(Panel root, string note)
    {
        root.Children.Add(new Border
        {
            Background = new SolidColorBrush(Color.FromRgb(16, 21, 27)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(37, 45, 56)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(10),
            Padding = new Thickness(14),
            Margin = new Thickness(0, 3, 0, 12),
            Child = new TextBlock { Text = note, Foreground = new SolidColorBrush(Color.FromRgb(158, 170, 185)), FontSize = 10, TextWrapping = TextWrapping.Wrap }
        });
    }

    private void UpdateProfile(Action<LauncherSettings> update)
    {
        update(_profile);
        ApplyUiProfile();
        _overlay?.UpdateSettings(CreateOverlaySettings());
        SaveSettings();
    }

    private void ApplyUiProfile()
    {
        if (MainContentRoot is not null)
        {
            var scale = Math.Clamp(_profile.UiScalePercent, 80, 150) / 100.0;
            MainContentRoot.LayoutTransform = new ScaleTransform(scale, scale);
        }
    }

    private void AnimateActivePage(string page)
    {
        FrameworkElement activePage = page switch
        {
            "home" => PageHome,
            "versions" => PageVersions,
            "accounts" => PageAccounts,
            "skins" => PageSkins,
            "settings" => PageSettings,
            "performance" => PagePerformance,
            "about" => PageAbout,
            "controls" or "content" or "features" or "crosshair" or "themes" or "textures" or
                "updates" or "help" or "stretch" or "recording" or "advanced" => PageExtra,
            _ => PageHome
        };

        if (!_profile.SmoothUiAnimations)
        {
            activePage.BeginAnimation(UIElement.OpacityProperty, null);
            activePage.Opacity = 1;
            return;
        }

        activePage.BeginAnimation(UIElement.OpacityProperty, null);
        activePage.Opacity = 0;
        activePage.BeginAnimation(
            UIElement.OpacityProperty,
            new DoubleAnimation(0, 1, TimeSpan.FromMilliseconds(150))
            {
                EasingFunction = new QuadraticEase { EasingMode = EasingMode.EaseOut }
            });
    }

    private void OpenFolder(string path)
    {
        try
        {
            Directory.CreateDirectory(path);
            System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo { FileName = "explorer.exe", Arguments = "\"" + path + "\"", UseShellExecute = true });
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "BL-Launcher", MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private void OpenExternalUrl(string url)
    {
        try
        {
            System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo { FileName = url, UseShellExecute = true });
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "BL-Launcher", MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private async Task InitializeLauncherAsync()
    {
        RefreshButton.IsEnabled = false;
        try
        {
            EnsureGameDirectories();
            StatusText.Text = "Получаем официальный каталог версий Minecraft...";
            _launcher ??= new MinecraftLauncher(new MinecraftPath(_gameDir));
            var versions = await _launcher.GetAllVersionsAsync();
            _versionCatalog.Clear();
            _versionCatalog.AddRange(versions.Select(v =>
                new VersionEntry(v.Name, v.Type ?? "local", v.ReleaseTime)));

            if (string.IsNullOrWhiteSpace(_savedVersion))
            {
                _savedVersion = _versionCatalog
                    .Where(v => v.Type.Equals("release", StringComparison.OrdinalIgnoreCase))
                    .OrderByDescending(v => v.ReleaseTime)
                    .Select(v => v.Name)
                    .FirstOrDefault();
            }

            ApplyVersionFilter();
            StatusText.Text = $"Каталог загружен. Всего версий: {_versionCatalog.Count}.";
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

            var authenticatedUuid = _microsoftSession.UUID;
            if (!string.IsNullOrWhiteSpace(authenticatedUuid))
                await TryLoadOfficialSkinAsync(authenticatedUuid);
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

    private (int Width, int Height) GetGameStartupResolution()
    {
        var dpi = VisualTreeHelper.GetDpi(this);
        var screenWidth = Math.Max(800, (int)Math.Round(SystemParameters.PrimaryScreenWidth * dpi.DpiScaleX));
        var screenHeight = Math.Max(600, (int)Math.Round(SystemParameters.PrimaryScreenHeight * dpi.DpiScaleY));
        var borderless = _profile.BorderlessFullscreen ||
                         string.Equals(_profile.StretchMode, "Растянуть на весь экран", StringComparison.Ordinal);
        if (borderless) return (screenWidth, screenHeight);

        var workWidth = Math.Max(800, (int)Math.Round(SystemParameters.WorkArea.Width * dpi.DpiScaleX));
        var workHeight = Math.Max(600, (int)Math.Round(SystemParameters.WorkArea.Height * dpi.DpiScaleY));
        var width = Math.Clamp(_profile.StretchWidth, 800, workWidth);
        var height = Math.Clamp(_profile.StretchHeight, 600, workHeight);
        var preserveRatio = _profile.KeepAspectRatio ||
                            string.Equals(_profile.StretchMode, "Сохранять пропорции", StringComparison.Ordinal) ||
                            string.Equals(_profile.StretchMode, "По центру без растягивания", StringComparison.Ordinal);
        if (preserveRatio)
        {
            var ratio = width / (double)height;
            var parts = (_profile.StretchAspect ?? "16:9").Split(':');
            if (parts.Length == 2 &&
                double.TryParse(parts[0], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var aspectWidth) &&
                double.TryParse(parts[1], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var aspectHeight) &&
                aspectWidth > 0 && aspectHeight > 0)
                ratio = aspectWidth / aspectHeight;

            if (width / (double)height > ratio)
                width = Math.Max(800, (int)Math.Round(height * ratio));
            else
                height = Math.Max(600, (int)Math.Round(width / ratio));
        }

        return (width, height);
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
            EnsureGameDirectories();
            SaveSettings();
            if (_profile.AutomaticOptimization)
                ApplyGameOptions();
            StatusText.Text = $"Проверяем и устанавливаем Minecraft {version}...";
            _launcher.FileProgressChanged += Launcher_FileProgressChanged;
            _launcher.ByteProgressChanged += Launcher_ByteProgressChanged;
            await _launcher.InstallAsync(version, _installCts.Token);
            _installCts.Token.ThrowIfCancellationRequested();

            var ramText = (RamBox.SelectedItem as ComboBoxItem)?.Content?.ToString() ?? "4096 MB";
            var ram = int.Parse(ramText.Split(' ')[0]);
            var jvmArguments = MLaunchOption.DefaultExtraJvmArguments.AsEnumerable();
            if (_profile.ExtraJvmArgsEnabled && !string.IsNullOrWhiteSpace(_profile.ExtraJvmArgs))
            {
                jvmArguments = jvmArguments.Append(MArgument.FromCommandLine(_profile.ExtraJvmArgs));
            }

            var gameResolution = GetGameStartupResolution();
            var options = new MLaunchOption
            {
                Session = session,
                MaximumRamMb = ram,
                ScreenWidth = gameResolution.Width,
                ScreenHeight = gameResolution.Height,
                FullScreen = false,
                ExtraJvmArguments = jvmArguments
            };

            StatusText.Text = "Подготавливаем запуск Minecraft...";
            var process = await _launcher.BuildProcessAsync(version, options);
            _overlay?.Close();
            _streamingService?.Dispose();
            process.Start();
            _recordingService = new GameRecordingService(VideoFolder);
            _streamingService = new GameStreamingService();
            _overlay = new GameOverlayWindow(
                process.Id,
                version,
                CreateOverlaySettings(),
                () =>
                {
                    Dispatcher.BeginInvoke(new Action(() =>
                    {
                        WindowState = WindowState.Normal;
                        Show();
                        Activate();
                    }));
                },
                () => OpenFolder(_gameDir),
                settings =>
                {
                    Dispatcher.BeginInvoke(new Action(() => PersistOverlaySettings(settings)));
                },
                _recordingService,
                CreateGameRecordingSettings,
                _streamingService,
                CreateGameStreamingSettings,
                message => Dispatcher.BeginInvoke(new Action(() =>
                    MessageBox.Show(message, "BL-Launcher — запись экрана", MessageBoxButton.OK, MessageBoxImage.Warning))));
            _overlay.Start();

            DownloadProgress.Value = 100;
            StatusText.Text = $"Minecraft {version} запущен. BL-Menu: {_profile.MenuHotkey}.";
            WindowState = WindowState.Minimized;
        }
        catch (OperationCanceledException)
        {
            StatusText.Text = "Загрузка отменена. Уже скачанные файлы сохранены.";
            DownloadProgress.Value = 0;
        }
        catch (Exception ex)
        {
            SaveDiagnostic("Minecraft launch", ex);
            StatusText.Text = "Не удалось запустить Minecraft.";
            MessageBox.Show(ex.ToString(), "BL-Launcher — ошибка запуска",
                MessageBoxButton.OK, MessageBoxImage.Error);
        }
        finally
        {
            if (_launcher is not null)
            {
                _launcher.FileProgressChanged -= Launcher_FileProgressChanged;
                _launcher.ByteProgressChanged -= Launcher_ByteProgressChanged;
            }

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
            if (e.TotalTasks > 0 && DownloadProgress.Value <= 0)
                DownloadProgress.Value = e.ProgressedTasks * 100.0 / e.TotalTasks;
        });
    }

    private void Launcher_ByteProgressChanged(object? sender,
        CmlLib.Core.ByteProgress e)
    {
        Dispatcher.Invoke(() =>
        {
            const double megabyte = 1024d * 1024d;
            var downloaded = e.ProgressedBytes / megabyte;
            var total = e.TotalBytes / megabyte;
            if (e.TotalBytes > 0)
            {
                DownloadProgress.Value = Math.Clamp(
                    e.ProgressedBytes * 100.0 / e.TotalBytes, 0, 100);
                StatusText.Text = $"Загрузка Minecraft: {downloaded:0.0} / {total:0.0} МБ";
            }
            else
            {
                StatusText.Text = $"Загружено: {downloaded:0.0} МБ";
            }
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
            EnsureGameDirectories();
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