using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Threading;

namespace BountyLauncher;

internal sealed class GameOverlaySettings
{
    // ShowKeyboardMouse is retained only to migrate existing 1.0.53 Windows settings.
    public bool ShowKeyboardMouse { get; set; } = true;
    public bool ShowKeyboard { get; set; } = true;
    public bool ShowMouse { get; set; } = true;
    public bool ShowCpu { get; set; } = true;
    public string MenuHotkey { get; set; } = "P";
    public string StretchPreset { get; set; } = "Растянуть на весь экран";
    public int StretchWidth { get; set; } = 1920;
    public int StretchHeight { get; set; } = 1080;
    public string StretchAspect { get; set; } = "16:9";
    public bool BorderlessFullscreen { get; set; } = true;
    public int HudLayout { get; set; } = 0;
    public int KeysXPercent { get; set; } = 3;
    public int KeysYPercent { get; set; } = 72;
    public int MouseXPercent { get; set; } = 3;
    public int MouseYPercent { get; set; } = 47;
    public int CpuXPercent { get; set; } = 76;
    public int CpuYPercent { get; set; } = 3;
    public int HudScalePercent { get; set; } = 100;
    public int HudOpacityPercent { get; set; } = 92;
}

internal sealed class GameOverlayWindow : Window
{
    private const int GwlExStyle = -20;
    private const int GwlStyle = -16;
    private const int WhKeyboardLl = 13;
    private const int WhMouseLl = 14;
    private const int WmKeyDown = 0x0100;
    private const int WmSysKeyDown = 0x0104;
    private const int WmKeyUp = 0x0101;
    private const int WmSysKeyUp = 0x0105;
    private const int WmLButtonDown = 0x0201;
    private const int WmLButtonUp = 0x0202;
    private const int WmRButtonDown = 0x0204;
    private const int WmRButtonUp = 0x0205;
    private const int WmMButtonDown = 0x0207;
    private const int WmMButtonUp = 0x0208;
    private const int WmMouseWheel = 0x020A;
    private const int WmXButtonDown = 0x020B;
    private const int WmXButtonUp = 0x020C;
    private const int VkEscape = 0x1B;
    private const int VkP = 0x50;
    private const int VkF11 = 0x7A;
    private const uint LlkhfInjected = 0x10;
    private const uint LlmhfInjected = 0x01;
    private const uint WsExTransparent = 0x20;
    private const uint WsExToolWindow = 0x80;
    private const uint WsExLayered = 0x80000;
    private const uint WsExNoActivate = 0x08000000;
    private const long WsCaption = 0x00C00000L;
    private const long WsThickFrame = 0x00040000L;
    private const long WsSysMenu = 0x00080000L;
    private const long WsMinimizeBox = 0x00020000L;
    private const long WsMaximizeBox = 0x00010000L;
    private const uint SwpNoZOrder = 0x0004;
    private const uint SwpNoActivate = 0x0010;
    private const uint SwpFrameChanged = 0x0020;
    private const uint SwpShowWindow = 0x0040;
    private const uint MonitorDefaultToNearest = 2;
    private const int HtTransparent = -1;

    private readonly Process _gameProcess;
    private readonly string _gameVersion;
    private readonly string _gameDirectory;
    private readonly string _settingsPath;
    private readonly Action _openLauncher;
    private readonly GameOverlaySettings _settings;
    private readonly DispatcherTimer _timer;
    private readonly Grid _root = new();
    private readonly Border _keysPanel;
    private readonly Border _mousePanel;
    private readonly Border _cpuPanel;
    private readonly Grid _menuLayer;
    private readonly StackPanel _menuBody = new();
    private readonly TextBlock _cpuText;
    private readonly TextBlock _activeKeyText;
    private readonly Dictionary<int, Border> _keyCaps = new();
    private readonly Dictionary<int, Border> _mouseCaps = new();
    private readonly HashSet<int> _pressedVirtualKeys = new();
    private readonly HashSet<int> _suppressedKeys = new();
    private LowLevelKeyboardProc? _keyboardHookProc;
    private LowLevelMouseProc? _mouseHookProc;
    private IntPtr _keyboardHook;
    private IntPtr _mouseHook;
    private IntPtr _overlayHwnd;
    private IntPtr _gameHwnd;
    private int _lastHudLayoutWidth;
    private int _lastHudLayoutHeight;
    private TimeSpan _lastCpuTime;
    private DateTime _lastCpuSample = DateTime.MinValue;
    private DateTime _wheelUpUntil = DateTime.MinValue;
    private DateTime _wheelDownUntil = DateTime.MinValue;
    private DateTime _lastCpuUpdate = DateTime.MinValue;
    private bool _menuOpen;
    private bool _stretchApplied;
    private bool _waitingForHotkey;
    private bool _photoModeActive;
    private bool _sessionRecorded;
    private readonly DateTime _sessionStartedUtc = DateTime.UtcNow;
    private bool _disposed;

    public GameOverlayWindow(
        Process gameProcess,
        string gameVersion,
        string gameDirectory,
        string settingsPath,
        Action openLauncher)
    {
        _gameProcess = gameProcess;
        _gameVersion = gameVersion;
        _gameDirectory = gameDirectory;
        _settingsPath = settingsPath;
        _openLauncher = openLauncher;
        _settings = LoadSettings(settingsPath);

        Title = "Bounty Launcher — Game Overlay";
        Width = 1280;
        Height = 720;
        WindowStyle = WindowStyle.None;
        ResizeMode = ResizeMode.NoResize;
        AllowsTransparency = true;
        Background = Brushes.Transparent;
        ShowActivated = false;
        ShowInTaskbar = false;
        Topmost = true;
        Content = _root;

        _keysPanel = BuildKeyboardPanel(out _activeKeyText);
        _keysPanel.Visibility = _settings.ShowKeyboard && !_photoModeActive
            ? Visibility.Visible : Visibility.Collapsed;
        _root.Children.Add(_keysPanel);

        _mousePanel = BuildMousePanel();
        _mousePanel.Visibility = _settings.ShowMouse && !_photoModeActive
            ? Visibility.Visible : Visibility.Collapsed;
        _root.Children.Add(_mousePanel);

        _cpuText = new TextBlock
        {
            Text = "CPU 0%",
            Foreground = Brushes.White,
            FontSize = 15,
            FontWeight = FontWeights.Bold,
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center
        };
        _cpuPanel = new Border
        {
            Background = new SolidColorBrush(Color.FromArgb(224, 13, 17, 22)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(74, 84, 98)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(9),
            Padding = new Thickness(14, 8, 14, 8),
            Margin = new Thickness(18),
            HorizontalAlignment = HorizontalAlignment.Right,
            VerticalAlignment = VerticalAlignment.Top,
            Child = _cpuText,
            IsHitTestVisible = false,
            Visibility = _settings.ShowCpu ? Visibility.Visible : Visibility.Collapsed
        };
        _root.Children.Add(_cpuPanel);

        _menuLayer = BuildMenuLayer();
        _menuLayer.Visibility = Visibility.Collapsed;
        _root.Children.Add(_menuLayer);

        SourceInitialized += (_, _) =>
        {
            _overlayHwnd = new WindowInteropHelper(this).Handle;
            SetClickThrough(true);
        };

        _timer = new DispatcherTimer(DispatcherPriority.Render)
        {
            Interval = TimeSpan.FromMilliseconds(80)
        };
        _timer.Tick += (_, _) => Tick();
        ApplyHudLayoutFromSettings();
        Closed += (_, _) => Cleanup();
    }

    public void Start()
    {
        if (_disposed) return;
        _keyboardHookProc = KeyboardHookCallback;
        _mouseHookProc = MouseHookCallback;
        var module = GetModuleHandle(null);
        _keyboardHook = SetWindowsHookEx(WhKeyboardLl, _keyboardHookProc, module, 0);
        _mouseHook = SetWindowsHookEx(WhMouseLl, _mouseHookProc, module, 0);
        _timer.Start();
    }

    public static void SaveDefaultPreset(string settingsPath, string preset)
    {
        var settings = LoadSettings(settingsPath);
        ApplyPreset(settings, preset);
        SaveSettings(settingsPath, settings);
    }

    internal static GameOverlaySettings LoadSettings(string path)
    {
        try
        {
            if (!File.Exists(path)) return new GameOverlaySettings();

            var json = File.ReadAllText(path);
            var settings = JsonSerializer.Deserialize<GameOverlaySettings>(json)
                           ?? new GameOverlaySettings();

            // Migrate old combined Keyboard/Mouse HUD switch without unexpectedly
            // enabling overlays that the user had explicitly disabled.
            using var document = JsonDocument.Parse(json);
            var root = document.RootElement;
            if (!root.TryGetProperty(nameof(GameOverlaySettings.ShowKeyboard), out _))
                settings.ShowKeyboard = settings.ShowKeyboardMouse;
            if (!root.TryGetProperty(nameof(GameOverlaySettings.ShowMouse), out _))
                settings.ShowMouse = settings.ShowKeyboardMouse;

            settings.ShowKeyboardMouse = settings.ShowKeyboard || settings.ShowMouse;
            return settings;
        }
        catch { return new GameOverlaySettings(); }
    }

    private static void SaveSettings(string path, GameOverlaySettings settings)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllText(path, JsonSerializer.Serialize(settings,
            new JsonSerializerOptions { WriteIndented = true }));
    }

    private void SaveSettings()
    {
        try
        {
            _settings.ShowKeyboardMouse = _settings.ShowKeyboard || _settings.ShowMouse;
            SaveSettings(_settingsPath, _settings);
        }
        catch { }
    }

    private static void ApplyPreset(GameOverlaySettings settings, string preset)
    {
        settings.StretchPreset = preset;
        switch (preset)
        {
            case "Окно 1920 × 1080 (16:9)":
                settings.StretchWidth = 1920; settings.StretchHeight = 1080;
                settings.StretchAspect = "16:9"; settings.BorderlessFullscreen = false; break;
            case "Окно 1600 × 900 (16:9)":
                settings.StretchWidth = 1600; settings.StretchHeight = 900;
                settings.StretchAspect = "16:9"; settings.BorderlessFullscreen = false; break;
            case "Окно 1920 × 1200 (16:10)":
                settings.StretchWidth = 1920; settings.StretchHeight = 1200;
                settings.StretchAspect = "16:10"; settings.BorderlessFullscreen = false; break;
            case "Окно 1440 × 1080 (4:3)":
                settings.StretchWidth = 1440; settings.StretchHeight = 1080;
                settings.StretchAspect = "4:3"; settings.BorderlessFullscreen = false; break;
            case "Сохранять пропорции":
                settings.StretchWidth = 1920; settings.StretchHeight = 1080;
                settings.StretchAspect = "16:9"; settings.BorderlessFullscreen = false; break;
            default:
                settings.StretchWidth = 1920; settings.StretchHeight = 1080;
                settings.StretchAspect = "16:9"; settings.BorderlessFullscreen = true; break;
        }
    }

    private Border BuildKeyboardPanel(out TextBlock activeKeys)
    {
        var root = new StackPanel();
        root.Children.Add(new TextBlock
        {
            Text = "KEYBOARD",
            Foreground = new SolidColorBrush(Color.FromRgb(177, 188, 201)),
            FontSize = 9,
            FontWeight = FontWeights.Bold,
            Margin = new Thickness(0, 0, 0, 8)
        });

        var keys = new Grid { Width = 174, Height = 92 };
        for (var i = 0; i < 3; i++)
        {
            keys.RowDefinitions.Add(new RowDefinition { Height = new GridLength(29) });
            keys.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(58) });
        }
        AddKeyCap(keys, 0x57, "W", 0, 1);
        AddKeyCap(keys, 0x41, "A", 1, 0);
        AddKeyCap(keys, 0x53, "S", 1, 1);
        AddKeyCap(keys, 0x44, "D", 1, 2);
        root.Children.Add(keys);

        var lower = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 5, 0, 0) };
        AddSmallKey(lower, 0x20, "SPACE", 72);
        AddSmallKey(lower, 0x10, "SHIFT", 60);
        AddSmallKey(lower, 0x11, "CTRL", 52);
        root.Children.Add(lower);

        activeKeys = new TextBlock
        {
            Text = "ОЖИДАНИЕ ВВОДА",
            Foreground = new SolidColorBrush(Color.FromRgb(157, 170, 185)),
            FontSize = 8,
            Margin = new Thickness(0, 7, 0, 0)
        };
        root.Children.Add(activeKeys);

        return CreateHudPanel(root);
    }

    private Border BuildMousePanel()
    {
        var root = new StackPanel();
        root.Children.Add(new TextBlock
        {
            Text = "MOUSE",
            Foreground = new SolidColorBrush(Color.FromRgb(177, 188, 201)),
            FontSize = 9,
            FontWeight = FontWeights.Bold,
            Margin = new Thickness(0, 0, 0, 8)
        });

        var mouse = new StackPanel { Orientation = Orientation.Horizontal };
        AddMouseCap(mouse, 0x01, "ЛКМ", 42);
        AddMouseCap(mouse, 0x02, "ПКМ", 42);
        AddMouseCap(mouse, 0x04, "СКМ", 42);
        AddMouseCap(mouse, 0x05, "X1", 34);
        AddMouseCap(mouse, 0x06, "X2", 34);
        AddMouseCap(mouse, 0x105, "W+", 34);
        AddMouseCap(mouse, 0x106, "W-", 34);
        root.Children.Add(mouse);

        return CreateHudPanel(root);
    }

    private static Border CreateHudPanel(UIElement content)
    {
        return new Border
        {
            Background = new SolidColorBrush(Color.FromArgb(226, 11, 15, 20)),
            BorderBrush = new SolidColorBrush(Color.FromArgb(170, 89, 103, 120)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(10),
            Padding = new Thickness(11),
            Margin = new Thickness(18),
            HorizontalAlignment = HorizontalAlignment.Left,
            VerticalAlignment = VerticalAlignment.Bottom,
            Child = content,
            IsHitTestVisible = false
        };
    }

    private void AddKeyCap(Grid grid, int vk, string label, int row, int column)
    {
        var text = new TextBlock
        {
            Text = label,
            Foreground = Brushes.White,
            FontWeight = FontWeights.Bold,
            FontSize = 11,
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center
        };
        var border = new Border
        {
            Background = new SolidColorBrush(Color.FromArgb(220, 37, 45, 55)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(80, 94, 111)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(6),
            Margin = new Thickness(2),
            Child = text
        };
        Grid.SetRow(border, row);
        Grid.SetColumn(border, column);
        grid.Children.Add(border);
        _keyCaps[vk] = border;
    }

    private void AddSmallKey(Panel panel, int vk, string label, double width)
    {
        var text = new TextBlock
        {
            Text = label,
            Foreground = Brushes.White,
            FontWeight = FontWeights.Bold,
            FontSize = 8,
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center
        };
        var border = new Border
        {
            Width = width,
            Height = 23,
            Background = new SolidColorBrush(Color.FromArgb(220, 37, 45, 55)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(80, 94, 111)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(5),
            Margin = new Thickness(2, 0, 2, 0),
            Child = text
        };
        panel.Children.Add(border);
        _keyCaps[vk] = border;
    }

    private void AddMouseCap(Panel panel, int vk, string label, double width)
    {
        var text = new TextBlock
        {
            Text = label,
            Foreground = Brushes.White,
            FontWeight = FontWeights.Bold,
            FontSize = 8,
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center
        };
        var border = new Border
        {
            Width = width,
            Height = 23,
            Background = new SolidColorBrush(Color.FromArgb(220, 37, 45, 55)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(80, 94, 111)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(5),
            Margin = new Thickness(2, 0, 2, 0),
            Child = text
        };
        panel.Children.Add(border);
        _mouseCaps[vk] = border;
    }

    private Grid BuildMenuLayer()
    {
        var layer = new Grid { Background = new SolidColorBrush(Color.FromArgb(226, 5, 7, 10)) };
        var panel = new Border
        {
            Width = 520,
            MaxHeight = 720,
            Background = new SolidColorBrush(Color.FromRgb(18, 22, 28)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(90, 103, 119)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(18),
            Padding = new Thickness(18),
            Margin = new Thickness(0, 14, 14, 14),
            HorizontalAlignment = HorizontalAlignment.Right,
            VerticalAlignment = VerticalAlignment.Center
        };
        var shell = new Grid();
        shell.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
        shell.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
        shell.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
        shell.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });

        var header = new Grid { Margin = new Thickness(0, 0, 0, 15) };
        header.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        header.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        var headerText = new StackPanel();
        headerText.Children.Add(new TextBlock { Text = "BL-MENU", FontSize = 22, FontWeight = FontWeights.Bold, Foreground = Brushes.White });
        headerText.Children.Add(new TextBlock { Text = "Bounty Launcher  •  " + _gameVersion, FontSize = 9, Foreground = new SolidColorBrush(Color.FromRgb(146, 159, 175)), Margin = new Thickness(1, 4, 0, 0) });
        header.Children.Add(headerText);
        var close = MenuButton("ПРОДОЛЖИТЬ ИГРУ", () => CloseMenu());
        close.Width = 165;
        Grid.SetColumn(close, 1);
        header.Children.Add(close);
        shell.Children.Add(header);

        var nav = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 0, 0, 14) };
        nav.Children.Add(MenuButton("Главная", () => ShowMenuPage("home")));
        nav.Children.Add(MenuButton("Управление", () => ShowMenuPage("controls")));
        nav.Children.Add(MenuButton("Экран", () => ShowMenuPage("display")));
        nav.Children.Add(MenuButton("Запись", () => ShowMenuPage("record")));
        nav.Children.Add(MenuButton("Ещё", () => ShowMenuPage("more")));
        Grid.SetRow(nav, 1);
        shell.Children.Add(nav);

        var scroll = new ScrollViewer
        {
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled,
            Content = _menuBody
        };
        Grid.SetRow(scroll, 2);
        shell.Children.Add(scroll);

        var footer = new TextBlock
        {
            Text = "Esc — закрыть меню    •    P — открыть / закрыть BL-MENU",
            Foreground = new SolidColorBrush(Color.FromRgb(128, 141, 156)),
            FontSize = 9,
            Margin = new Thickness(0, 13, 0, 0)
        };
        Grid.SetRow(footer, 3);
        shell.Children.Add(footer);

        panel.Child = shell;
        layer.Children.Add(panel);
        layer.MouseDown += (_, e) =>
        {
            if (ReferenceEquals(e.OriginalSource, layer))
            {
                CloseMenu();
                e.Handled = true;
            }
        };
        ShowMenuPage("home");
        return layer;
    }

    private static Button MenuButton(string label, Action click)
    {
        var button = new Button
        {
            Content = label,
            Background = new SolidColorBrush(Color.FromRgb(40, 48, 59)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0),
            Padding = new Thickness(12, 9, 12, 9),
            Margin = new Thickness(0, 0, 7, 0),
            FontSize = 12,
            FontWeight = FontWeights.SemiBold,
            Cursor = Cursors.Hand
        };
        button.Click += (_, _) => click();
        return button;
    }

    private void AddMenuHeading(string title, string description)
    {
        _menuBody.Children.Add(new TextBlock
        {
            Text = title,
            Foreground = Brushes.White,
            FontSize = 18,
            FontWeight = FontWeights.Bold,
            Margin = new Thickness(0, 1, 0, 6)
        });
        _menuBody.Children.Add(new TextBlock
        {
            Text = description,
            Foreground = new SolidColorBrush(Color.FromRgb(160, 173, 188)),
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 0, 0, 13)
        });
    }

    private void AddMenuAction(string title, string description, Action action)
    {
        var card = new Border
        {
            Background = new SolidColorBrush(Color.FromRgb(28, 34, 42)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(51, 61, 73)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(9),
            Padding = new Thickness(12),
            Margin = new Thickness(0, 0, 0, 8)
        };
        var grid = new Grid();
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        var text = new StackPanel();
        text.Children.Add(new TextBlock { Text = title, Foreground = Brushes.White, FontSize = 12, FontWeight = FontWeights.Bold });
        text.Children.Add(new TextBlock { Text = description, Foreground = new SolidColorBrush(Color.FromRgb(181, 191, 203)), FontSize = 10, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 5, 8, 0) });
        grid.Children.Add(text);
        var button = MenuButton("ОТКРЫТЬ", action);
        button.VerticalAlignment = VerticalAlignment.Center;
        Grid.SetColumn(button, 1);
        grid.Children.Add(button);
        card.Child = grid;
        _menuBody.Children.Add(card);
    }

    private void AddMenuToggle(string title, string description, bool enabled, Action toggle)
    {
        AddMenuAction(title, description, () =>
        {
            toggle();
            SaveSettings();
            ShowMenuPage("controls");
        });
        if (_menuBody.Children[_menuBody.Children.Count - 1] is Border border &&
            border.Child is Grid grid && grid.Children.OfType<Button>().FirstOrDefault() is Button button)
        {
            button.Content = enabled ? "ВКЛЮЧЕНО" : "ВЫКЛЮЧЕНО";
        }
    }

    private void ShowMenuPage(string page)
    {
        _menuBody.Children.Clear();
        if (page == "home")
        {
            AddMenuHeading("Игровая сессия", "BL-MENU для Windows: управление Minecraft с клавиатуры и мыши.");
            AddMenuAction("ПРОДОЛЖИТЬ ИГРУ", "Вернуться в Minecraft.", () => CloseMenu());
            AddMenuAction("УПРАВЛЕНИЕ", "Клавиши, горячая клавиша меню и три HUD-индикатора.", () => ShowMenuPage("controls"));
            AddMenuAction("ЭКРАН И РАСТЯГИВАНИЕ", "Полноэкранный режим, соотношение сторон и настройки графики.", () => ShowMenuPage("display"));
            AddMenuAction("ЗАПИСЬ И СКРИНШОТЫ", "Встроенная запись Windows Game Bar и скриншоты Minecraft.", () => ShowMenuPage("record"));
            AddMenuAction("ЕЩЁ", "Текущий сеанс, файлы игры, журналы и выход.", () => ShowMenuPage("more"));
        }
        else if (page == "controls")
        {
            AddMenuHeading("Управление", "Три независимых индикатора Windows: клавиатура, мышь и процессор.");
            AddMenuToggle("KEYBOARD HUD", "Отдельный индикатор WASD, Space, Shift, Ctrl и физических клавиш.",
                _settings.ShowKeyboard, () =>
                {
                    _settings.ShowKeyboard = !_settings.ShowKeyboard;
                    _keysPanel.Visibility = _settings.ShowKeyboard && !_photoModeActive
                        ? Visibility.Visible : Visibility.Collapsed;
                });
            AddMenuToggle("MOUSE HUD", "Отдельный индикатор ЛКМ, ПКМ, средней кнопки, боковых кнопок и колёсика.",
                _settings.ShowMouse, () =>
                {
                    _settings.ShowMouse = !_settings.ShowMouse;
                    _mousePanel.Visibility = _settings.ShowMouse && !_photoModeActive
                        ? Visibility.Visible : Visibility.Collapsed;
                });
            AddMenuToggle("CPU HUD", "Показывать загрузку процессора и использование памяти Minecraft.",
                _settings.ShowCpu, () =>
                {
                    _settings.ShowCpu = !_settings.ShowCpu;
                    _cpuPanel.Visibility = _settings.ShowCpu && !_photoModeActive ? Visibility.Visible : Visibility.Collapsed;
                });
            AddMenuToggle("PHOTO MODE", "Скрывает HUD Minecraft клавишей F1 и временно убирает клиентские индикаторы.",
                _photoModeActive, TogglePhotoMode);
            AddMenuAction("ГОРЯЧАЯ КЛАВИША BL-MENU", "Сейчас: " + _settings.MenuHotkey + ". Нажми кнопку и затем выбери клавишу.",
                BeginHotkeyCapture);
            AddMenuAction("КЛАВИШИ MINECRAFT", "Открыть редактор назначений движения, прыжка, бега, инвентаря и действий.",
                () =>
                {
                    var window = new MinecraftControlsSettingsWindow(_gameDirectory) { Owner = this };
                    window.ShowDialog();
                });
            AddMenuAction("РАСПОЛОЖЕНИЕ HUD", "Переключить расположение Keyboard / Mouse и CPU по углам экрана.",
                CycleHudLayout);
        }
        else if (page == "display")
        {
            AddMenuHeading("Экран и растягивание", "Режим окна применяется к Minecraft прямо во время сеанса. Качество графики сохраняется в options.txt.");
            foreach (var preset in new[]
            {
                "Растянуть на весь экран",
                "Сохранять пропорции",
                "Окно 1920 × 1080 (16:9)",
                "Окно 1600 × 900 (16:9)",
                "Окно 1920 × 1200 (16:10)",
                "Окно 1440 × 1080 (4:3)"
            })
            {
                var selected = string.Equals(preset, _settings.StretchPreset, StringComparison.Ordinal);
                AddMenuAction((selected ? "✓  " : "") + preset,
                    "Изменить размер и стиль окна Minecraft в текущей сессии.", () =>
                    {
                        ApplyPreset(_settings, preset);
                        _stretchApplied = false;
                        SaveSettings();
                        ApplyStretchProfile();
                        ShowMenuPage("display");
                    });
            }
            AddMenuAction("НАСТРОЙКИ ГРАФИКИ MINECRAFT",
                "Прорисовка, симуляция, FPS, графика, облака, частицы, mipmap и VSync.",
                () =>
                {
                    var window = new MinecraftGraphicsSettingsWindow(_gameDirectory,
                        Path.GetDirectoryName(_settingsPath) ?? _gameDirectory) { Owner = this };
                    window.ShowDialog();
                });
        }
        else if (page == "record")
        {
            AddMenuHeading("Запись и скриншоты", "Используются штатные средства Windows и Minecraft. Дополнительные моды или плагины не устанавливаются.");
            AddMenuAction("НАЧАТЬ / ОСТАНОВИТЬ ЗАПИСЬ", "Горячая клавиша Xbox Game Bar: Win + Alt + R. Требуется включённая Game Bar.",
                SendGameBarRecordHotkey);
            AddMenuAction("СДЕЛАТЬ СКРИНШОТ", "Передать Minecraft штатную клавишу F2.", () =>
            {
                CloseMenu(false);
                SendKeyToGame(0x71);
            });
            AddMenuAction("ПАПКА СО СКРИНШОТАМИ", Path.Combine(_gameDirectory, "screenshots"),
                () => OpenFolder(Path.Combine(_gameDirectory, "screenshots")));
        }
        else
        {
            var elapsed = DateTime.UtcNow - _sessionStartedUtc;
            AddMenuHeading("Ещё", "Текущая сессия: " + elapsed.ToString(@"hh\:mm\:ss") + ". История сеансов сохраняется локально.");
            AddMenuAction("ПАПКА MINECRAFT", _gameDirectory, () => OpenFolder(_gameDirectory));
            AddMenuAction("ЖУРНАЛ ИГРЫ", "Открыть логи и crash-reports текущей сборки.", () =>
            {
                OpenFolder(Path.Combine(_gameDirectory, "logs"));
            });
            AddMenuAction("ПАПКА НАСТРОЕК Bounty Launcher", Path.GetDirectoryName(_settingsPath) ?? _gameDirectory,
                () => OpenFolder(Path.GetDirectoryName(_settingsPath) ?? _gameDirectory));
            AddMenuAction("ОТКРЫТЬ Bounty Launcher", "Вернуться к разделам клиента и библиотеке сборок.", () =>
            {
                CloseMenu();
                _openLauncher();
            });
            AddMenuAction("ЗАВЕРШИТЬ ИГРУ", "Закрыть текущий процесс Minecraft Java Edition.", () =>
            {
                CloseMenu(false);
                try { if (!_gameProcess.HasExited) _gameProcess.CloseMainWindow(); } catch { }
            });
        }
    }

    private void BeginHotkeyCapture()
    {
        _waitingForHotkey = true;
        AddMenuHeading("Назначение клавиши", "Нажми любую клавишу, кроме Esc и системных клавиш. Текущая привязка: " + _settings.MenuHotkey);
        AddMenuAction("ОЖИДАНИЕ КЛАВИШИ", "Нажми клавишу на физической клавиатуре. Esc отменяет назначение.",
            () => { _waitingForHotkey = false; ShowMenuPage("controls"); });
    }

    private void ApplyHudLayoutFromSettings()
    {
        _settings.KeysXPercent = Math.Clamp(_settings.KeysXPercent, 0, 90);
        _settings.KeysYPercent = Math.Clamp(_settings.KeysYPercent, 0, 90);
        _settings.MouseXPercent = Math.Clamp(_settings.MouseXPercent, 0, 90);
        _settings.MouseYPercent = Math.Clamp(_settings.MouseYPercent, 0, 90);
        _settings.CpuXPercent = Math.Clamp(_settings.CpuXPercent, 0, 90);
        _settings.CpuYPercent = Math.Clamp(_settings.CpuYPercent, 0, 90);
        _settings.HudScalePercent = Math.Clamp(_settings.HudScalePercent, 60, 160);
        _settings.HudOpacityPercent = Math.Clamp(_settings.HudOpacityPercent, 25, 100);

        ApplyHudPanelPosition(_keysPanel, _settings.KeysXPercent, _settings.KeysYPercent);
        ApplyHudPanelPosition(_mousePanel, _settings.MouseXPercent, _settings.MouseYPercent);
        ApplyHudPanelPosition(_cpuPanel, _settings.CpuXPercent, _settings.CpuYPercent);
    }

    private void ApplyHudPanelPosition(Border panel, int xPercent, int yPercent)
    {
        panel.HorizontalAlignment = HorizontalAlignment.Left;
        panel.VerticalAlignment = VerticalAlignment.Top;
        panel.RenderTransformOrigin = new Point(0, 0);

        var scale = _settings.HudScalePercent / 100.0;
        var opacity = _settings.HudOpacityPercent / 100.0;
        panel.RenderTransform = new ScaleTransform(scale, scale);
        panel.Opacity = opacity;

        var overlayWidth = Math.Max(1, ActualWidth > 0 ? ActualWidth : Width);
        var overlayHeight = Math.Max(1, ActualHeight > 0 ? ActualHeight : Height);
        var panelWidth = panel.ActualWidth > 0 ? panel.ActualWidth : panel.DesiredSize.Width;
        var panelHeight = panel.ActualHeight > 0 ? panel.ActualHeight : panel.DesiredSize.Height;
        var maxLeft = Math.Max(0, overlayWidth - panelWidth * scale - 14);
        var maxTop = Math.Max(0, overlayHeight - panelHeight * scale - 14);
        var left = maxLeft * Math.Clamp(xPercent, 0, 90) / 90.0;
        var top = maxTop * Math.Clamp(yPercent, 0, 90) / 90.0;
        panel.Margin = new Thickness(left, top, 0, 0);
    }

    private void CycleHudLayout()
    {
        _settings.HudLayout = (_settings.HudLayout + 1) % 4;
        switch (_settings.HudLayout)
        {
            case 0:
                _settings.KeysXPercent = 3; _settings.KeysYPercent = 72;
                _settings.MouseXPercent = 3; _settings.MouseYPercent = 47;
                _settings.CpuXPercent = 76; _settings.CpuYPercent = 3;
                break;
            case 1:
                _settings.KeysXPercent = 3; _settings.KeysYPercent = 3;
                _settings.MouseXPercent = 3; _settings.MouseYPercent = 28;
                _settings.CpuXPercent = 76; _settings.CpuYPercent = 72;
                break;
            case 2:
                _settings.KeysXPercent = 76; _settings.KeysYPercent = 3;
                _settings.MouseXPercent = 76; _settings.MouseYPercent = 28;
                _settings.CpuXPercent = 3; _settings.CpuYPercent = 72;
                break;
            default:
                _settings.KeysXPercent = 76; _settings.KeysYPercent = 72;
                _settings.MouseXPercent = 76; _settings.MouseYPercent = 47;
                _settings.CpuXPercent = 3; _settings.CpuYPercent = 3;
                break;
        }
        ApplyHudLayoutFromSettings();
        SaveSettings();
        ShowMenuPage("controls");
    }

    private void TogglePhotoMode()
    {
        _photoModeActive = !_photoModeActive;
        _keysPanel.Visibility = !_photoModeActive && _settings.ShowKeyboard
            ? Visibility.Visible : Visibility.Collapsed;
        _mousePanel.Visibility = !_photoModeActive && _settings.ShowMouse
            ? Visibility.Visible : Visibility.Collapsed;
        _cpuPanel.Visibility = !_photoModeActive && _settings.ShowCpu
            ? Visibility.Visible : Visibility.Collapsed;
        SetForegroundWindow(_gameHwnd);
        SendKeyToGame(0x70); // Minecraft F1 toggles the in-game HUD.
        if (_menuOpen) SetForegroundWindow(_overlayHwnd);
    }

    private void SendGameBarRecordHotkey()
    {
        CloseMenu(false);
        if (_gameHwnd != IntPtr.Zero) SetForegroundWindow(_gameHwnd);
        var inputs = new[]
        {
            KeyInput(0x5B, false), KeyInput(0x12, false), KeyInput(0x52, false),
            KeyInput(0x52, true), KeyInput(0x12, true), KeyInput(0x5B, true)
        };
        _ = SendInput((uint)inputs.Length, inputs, Marshal.SizeOf<INPUT>());
    }

    private void SendKeyToGame(ushort key)
    {
        if (_gameHwnd == IntPtr.Zero) return;
        try
        {
            SetForegroundWindow(_gameHwnd);
            var inputs = new[] { KeyInput(key, false), KeyInput(key, true) };
            _ = SendInput((uint)inputs.Length, inputs, Marshal.SizeOf<INPUT>());
        }
        catch { }
    }

    private static INPUT KeyInput(ushort key, bool keyUp)
    {
        return new INPUT
        {
            Type = 1,
            Data = new INPUTUNION
            {
                Keyboard = new KEYBDINPUT
                {
                    VirtualKey = key,
                    Flags = keyUp ? 0x0002u : 0u
                }
            }
        };
    }

    private void RecordSessionStats()
    {
        if (_sessionRecorded) return;
        _sessionRecorded = true;
        try
        {
            var file = Path.Combine(Path.GetDirectoryName(_settingsPath) ?? _gameDirectory, "session-stats.json");
            var stats = new SessionStats();
            if (File.Exists(file))
                stats = JsonSerializer.Deserialize<SessionStats>(File.ReadAllText(file)) ?? new SessionStats();
            var seconds = Math.Max(0, (DateTime.UtcNow - _sessionStartedUtc).TotalSeconds);
            stats.TotalSessions++;
            stats.TotalSeconds += seconds;
            stats.LastSessionSeconds = seconds;
            stats.LastPlayedUtc = DateTime.UtcNow;
            Directory.CreateDirectory(Path.GetDirectoryName(file)!);
            File.WriteAllText(file, JsonSerializer.Serialize(stats, new JsonSerializerOptions { WriteIndented = true }));
        }
        catch { }
    }

    private sealed class SessionStats
    {
        public int TotalSessions { get; set; }
        public double TotalSeconds { get; set; }
        public double LastSessionSeconds { get; set; }
        public DateTime? LastPlayedUtc { get; set; }
    }

    private void OpenFolder(string path)
    {
        try
        {
            Directory.CreateDirectory(path);
            Process.Start(new ProcessStartInfo
            {
                FileName = "explorer.exe",
                Arguments = "\"" + path + "\"",
                UseShellExecute = true
            });
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "Bounty Launcher — файлы ПК",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private void OpenMenu()
    {
        if (_menuOpen || _gameHwnd == IntPtr.Zero) return;
        _menuOpen = true;
        _menuLayer.Visibility = Visibility.Visible;
        SetClickThrough(false);
        SetForegroundWindow(_gameHwnd);
        SendEscapeToGame();
        Show();
        Activate();
        SetForegroundWindow(_overlayHwnd);
        ShowMenuPage("home");
    }

    private void CloseMenu(bool resumeGame = true)
    {
        if (!_menuOpen) return;
        _menuOpen = false;
        _menuLayer.Visibility = Visibility.Collapsed;
        SetClickThrough(true);
        if (resumeGame && _gameHwnd != IntPtr.Zero)
        {
            SetForegroundWindow(_gameHwnd);
            SendEscapeToGame();
        }
    }

    private void SendEscapeToGame()
    {
        if (_gameHwnd == IntPtr.Zero) return;
        var inputs = new[]
        {
            new INPUT { Type = 1, Data = new INPUTUNION { Keyboard = new KEYBDINPUT { VirtualKey = VkEscape } } },
            new INPUT { Type = 1, Data = new INPUTUNION { Keyboard = new KEYBDINPUT { VirtualKey = VkEscape, Flags = 0x0002 } } }
        };
        _ = SendInput((uint)inputs.Length, inputs, Marshal.SizeOf<INPUT>());
    }

    private void Tick()
    {
        if (_disposed) return;
        try
        {
            _gameProcess.Refresh();
            if (_gameProcess.HasExited)
            {
                Close();
                return;
            }

            var gameWindow = _gameProcess.MainWindowHandle;
            if (gameWindow == IntPtr.Zero)
            {
                if (IsVisible && !_menuOpen) Hide();
                return;
            }

            if (_gameHwnd != gameWindow)
            {
                _gameHwnd = gameWindow;
                _stretchApplied = false;
                Show();
            }

            if (!_stretchApplied)
            {
                ApplyStretchProfile();
                _stretchApplied = true;
            }

            if (!GetClientRect(_gameHwnd, out var client))
                return;
            var topLeft = new POINT { X = client.Left, Y = client.Top };
            ClientToScreen(_gameHwnd, ref topLeft);
            var width = Math.Max(1, client.Right - client.Left);
            var height = Math.Max(1, client.Bottom - client.Top);

            if (Math.Abs(Left - topLeft.X) > 1 || Math.Abs(Top - topLeft.Y) > 1 ||
                Math.Abs(Width - width) > 1 || Math.Abs(Height - height) > 1)
            {
                Left = topLeft.X;
                Top = topLeft.Y;
                Width = width;
                Height = height;
                SetWindowPos(_overlayHwnd, new IntPtr(-1), topLeft.X, topLeft.Y, width, height,
                    SwpNoActivate | SwpShowWindow);
            }

            if (_lastHudLayoutWidth != width || _lastHudLayoutHeight != height)
            {
                _lastHudLayoutWidth = width;
                _lastHudLayoutHeight = height;
                ApplyHudLayoutFromSettings();
            }

            var foreground = GetForegroundWindow();
            var gameFocused = foreground == _gameHwnd;
            if (!_menuOpen)
            {
                if (gameFocused)
                {
                    if (!IsVisible) Show();
                    if (_overlayHwnd != IntPtr.Zero) SetWindowPos(_overlayHwnd, new IntPtr(-1), topLeft.X, topLeft.Y, width, height, SwpNoActivate | SwpShowWindow);
                }
                else if (IsVisible)
                {
                    Hide();
                }
            }

            if (DateTime.UtcNow - _lastCpuUpdate >= TimeSpan.FromSeconds(1))
            {
                UpdateCpuText();
                _lastCpuUpdate = DateTime.UtcNow;
            }

            UpdateKeyboardDisplay();
            UpdateMouseDisplay();
        }
        catch
        {
            // An overlay error must never interrupt the Minecraft process.
        }
    }

    private void UpdateCpuText()
    {
        try
        {
            var now = DateTime.UtcNow;
            var cpuNow = _gameProcess.TotalProcessorTime;
            if (_lastCpuSample != DateTime.MinValue)
            {
                var elapsed = (now - _lastCpuSample).TotalMilliseconds;
                var used = (cpuNow - _lastCpuTime).TotalMilliseconds;
                var percent = elapsed <= 0 ? 0 : used / elapsed / Math.Max(1, Environment.ProcessorCount) * 100.0;
                var cpuLabel = Math.Clamp(percent, 0, 100).ToString("0");
                var memoryMb = Math.Max(0, _gameProcess.WorkingSet64 / (1024 * 1024));
                _cpuText.Text = "CPU  " + cpuLabel + "%  •  RAM  " + memoryMb.ToString("N0") + " MB";
            }
            _lastCpuSample = now;
            _lastCpuTime = cpuNow;
        }
        catch { _cpuText.Text = "CPU  —"; }
    }

    private void UpdateKeyboardDisplay()
    {
        foreach (var item in _keyCaps)
        {
            var pressed = item.Key == 0x10
                ? _pressedVirtualKeys.Contains(0x10) || _pressedVirtualKeys.Contains(0xA0) || _pressedVirtualKeys.Contains(0xA1)
                : item.Key == 0x11
                    ? _pressedVirtualKeys.Contains(0x11) || _pressedVirtualKeys.Contains(0xA2) || _pressedVirtualKeys.Contains(0xA3)
                    : _pressedVirtualKeys.Contains(item.Key);
            item.Value.Background = new SolidColorBrush(pressed
                ? Color.FromArgb(248, 220, 228, 236)
                : Color.FromArgb(220, 37, 45, 55));
            if (item.Value.Child is TextBlock label)
                label.Foreground = pressed ? new SolidColorBrush(Color.FromRgb(16, 20, 25)) : Brushes.White;
        }

        var names = _pressedVirtualKeys
            .Select(KeyInterop.KeyFromVirtualKey)
            .Where(k => k != Key.None && k is not Key.LWin and not Key.RWin)
            .Select(k => k.ToString().ToUpperInvariant())
            .Distinct()
            .Take(5)
            .ToArray();
        _activeKeyText.Text = names.Length == 0 ? "ОЖИДАНИЕ ВВОДА" : string.Join("  ", names);
    }

    private void UpdateMouseDisplay()
    {
        foreach (var item in _mouseCaps)
        {
            var pressed = item.Key switch
            {
                0x105 => DateTime.UtcNow < _wheelUpUntil,
                0x106 => DateTime.UtcNow < _wheelDownUntil,
                _ => _pressedVirtualKeys.Contains(item.Key)
            };
            item.Value.Background = new SolidColorBrush(pressed
                ? Color.FromArgb(248, 220, 228, 236)
                : Color.FromArgb(220, 37, 45, 55));
            if (item.Value.Child is TextBlock label)
                label.Foreground = pressed ? new SolidColorBrush(Color.FromRgb(16, 20, 25)) : Brushes.White;
        }
    }

    private void ApplyStretchProfile()
    {
        if (_gameHwnd == IntPtr.Zero) return;
        var monitor = MonitorFromWindow(_gameHwnd, MonitorDefaultToNearest);
        var info = new MONITORINFO { Size = Marshal.SizeOf<MONITORINFO>() };
        if (monitor == IntPtr.Zero || !GetMonitorInfo(monitor, ref info)) return;

        var fullScreen = _settings.BorderlessFullscreen ||
                         string.Equals(_settings.StretchPreset, "Растянуть на весь экран", StringComparison.Ordinal);
        var bounds = fullScreen ? info.Monitor : info.Work;
        var left = bounds.Left;
        var top = bounds.Top;
        var availableWidth = Math.Max(800, bounds.Right - bounds.Left);
        var availableHeight = Math.Max(600, bounds.Bottom - bounds.Top);

        var clientWidth = fullScreen ? availableWidth : Math.Clamp(_settings.StretchWidth, 800, availableWidth);
        var clientHeight = fullScreen ? availableHeight : Math.Clamp(_settings.StretchHeight, 600, availableHeight);

        if (!fullScreen)
        {
            var ratio = GetAspectRatio();
            if (clientWidth / (double)clientHeight > ratio)
                clientWidth = Math.Max(800, (int)Math.Round(clientHeight * ratio));
            else
                clientHeight = Math.Max(600, (int)Math.Round(clientWidth / ratio));
        }

        var style = GetWindowLongPtr(_gameHwnd, GwlStyle).ToInt64();
        var extendedStyle = unchecked((uint)GetWindowLongPtr(_gameHwnd, GwlExStyle).ToInt64());
        if (fullScreen)
            style &= ~(WsCaption | WsThickFrame | WsSysMenu | WsMinimizeBox | WsMaximizeBox);
        else
            style |= WsCaption | WsThickFrame | WsSysMenu | WsMinimizeBox | WsMaximizeBox;

        SetWindowLongPtr(_gameHwnd, GwlStyle, new IntPtr(style));
        var x = left;
        var y = top;
        var outerWidth = clientWidth;
        var outerHeight = clientHeight;

        if (!fullScreen)
        {
            var rect = new RECT { Left = 0, Top = 0, Right = clientWidth, Bottom = clientHeight };
            if (AdjustWindowRectEx(ref rect, unchecked((uint)style), false, extendedStyle))
            {
                outerWidth = Math.Max(1, rect.Right - rect.Left);
                outerHeight = Math.Max(1, rect.Bottom - rect.Top);
            }
            x = left + Math.Max(0, (availableWidth - outerWidth) / 2);
            y = top + Math.Max(0, (availableHeight - outerHeight) / 2);
        }

        SetWindowPos(_gameHwnd, IntPtr.Zero, x, y, outerWidth, outerHeight,
            SwpNoZOrder | SwpNoActivate | SwpFrameChanged | SwpShowWindow);
    }

    private double GetAspectRatio()
    {
        var parts = (_settings.StretchAspect ?? "16:9").Split(':');
        if (parts.Length == 2 &&
            double.TryParse(parts[0], out var w) &&
            double.TryParse(parts[1], out var h) && w > 0 && h > 0)
            return w / h;
        return Math.Max(1, _settings.StretchWidth) / (double)Math.Max(1, _settings.StretchHeight);
    }

    private void SetClickThrough(bool clickThrough)
    {
        if (_overlayHwnd == IntPtr.Zero) return;
        var style = GetWindowLongPtr(_overlayHwnd, GwlExStyle).ToInt64();
        style |= WsExLayered | WsExToolWindow;
        if (clickThrough) style |= WsExTransparent | WsExNoActivate;
        else style &= ~(WsExTransparent | WsExNoActivate);
        SetWindowLongPtr(_overlayHwnd, GwlExStyle, new IntPtr(style));
    }

    private IntPtr KeyboardHookCallback(int code, IntPtr wParam, IntPtr lParam)
    {
        try
        {
            if (code >= 0)
            {
                var message = wParam.ToInt32();
                var isDown = message == WmKeyDown || message == WmSysKeyDown;
                var isUp = message == WmKeyUp || message == WmSysKeyUp;
                if (isDown || isUp)
                {
                    var data = Marshal.PtrToStructure<KBDLLHOOKSTRUCT>(lParam);
                    if ((data.Flags & LlkhfInjected) != 0)
                        return CallNextHookEx(_keyboardHook, code, wParam, lParam);
                    var vk = (int)data.VirtualKey;
                    var foreground = GetForegroundWindow();
                    var gameHasFocus = foreground == _gameHwnd;
                    var overlayHasFocus = _overlayHwnd != IntPtr.Zero && foreground == _overlayHwnd;

                    if (_suppressedKeys.Contains(vk))
                    {
                        if (isUp) _suppressedKeys.Remove(vk);
                        return new IntPtr(1);
                    }

                    if (_waitingForHotkey && _menuOpen && overlayHasFocus && isDown)
                    {
                        if (vk == VkEscape)
                        {
                            _waitingForHotkey = false;
                            _suppressedKeys.Add(vk);
                            Dispatcher.BeginInvoke(new Action(() => ShowMenuPage("controls")));
                            return new IntPtr(1);
                        }
                        var captured = KeyInterop.KeyFromVirtualKey(vk);
                        if (captured != Key.None && captured is not Key.LWin and not Key.RWin and
                            not Key.LeftAlt and not Key.RightAlt and not Key.LeftCtrl and not Key.RightCtrl and
                            not Key.LeftShift and not Key.RightShift)
                        {
                            _settings.MenuHotkey = captured.ToString();
                            _waitingForHotkey = false;
                            _suppressedKeys.Add(vk);
                            SaveSettings();
                            Dispatcher.BeginInvoke(new Action(() => ShowMenuPage("controls")));
                            return new IntPtr(1);
                        }
                    }

                    if (gameHasFocus || (_menuOpen && overlayHasFocus))
                    {
                        if (isDown) _pressedVirtualKeys.Add(vk);
                        else _pressedVirtualKeys.Remove(vk);
                    }

                    if (isDown && gameHasFocus &&
                        (vk == VkEscape || vk == GetMenuVirtualKey() || vk == VkF11))
                    {
                        _suppressedKeys.Add(vk);
                        Dispatcher.BeginInvoke(new Action(() =>
                        {
                            if (vk == VkF11) ToggleFullscreenMode();
                            else if (_menuOpen) CloseMenu();
                            else OpenMenu();
                        }));
                        return new IntPtr(1);
                    }

                    if (isDown && _menuOpen && overlayHasFocus &&
                        (vk == VkEscape || vk == GetMenuVirtualKey()))
                    {
                        _suppressedKeys.Add(vk);
                        Dispatcher.BeginInvoke(new Action(() => CloseMenu()));
                        return new IntPtr(1);
                    }
                }
            }
        }
        catch
        {
            // A failed HUD callback must not swallow normal keyboard input.
        }
        return CallNextHookEx(_keyboardHook, code, wParam, lParam);
    }

    private int GetMenuVirtualKey()
    {
        if (Enum.TryParse<Key>(_settings.MenuHotkey, true, out var key) && key != Key.None)
            return KeyInterop.VirtualKeyFromKey(key);
        return VkP;
    }

    private IntPtr MouseHookCallback(int code, IntPtr wParam, IntPtr lParam)
    {
        try
        {
            if (code >= 0)
            {
                var message = wParam.ToInt32();
                var data = Marshal.PtrToStructure<MSLLHOOKSTRUCT>(lParam);
                if ((data.Flags & LlmhfInjected) != 0)
                    return CallNextHookEx(_mouseHook, code, wParam, lParam);
                var foreground = GetForegroundWindow();
                if (foreground != _gameHwnd && !(_menuOpen && foreground == _overlayHwnd))
                    return CallNextHookEx(_mouseHook, code, wParam, lParam);

                var key = message switch
                {
                    WmLButtonDown => (int?)0x01,
                    WmLButtonUp => (int?)0x01,
                    WmRButtonDown => 0x02,
                    WmRButtonUp => 0x02,
                    WmMButtonDown => 0x04,
                    WmMButtonUp => 0x04,
                    WmXButtonDown => ((data.MouseData >> 16) & 0xFFFF) == 1 ? 0x05 : 0x06,
                    WmXButtonUp => ((data.MouseData >> 16) & 0xFFFF) == 1 ? 0x05 : 0x06,
                    _ => null
                };

                if (key.HasValue)
                {
                    var down = message == WmLButtonDown || message == WmRButtonDown ||
                               message == WmMButtonDown || message == WmXButtonDown;
                    if (down) _pressedVirtualKeys.Add(key.Value);
                    else _pressedVirtualKeys.Remove(key.Value);
                }
                else if (message == WmMouseWheel)
                {
                    var delta = unchecked((short)(data.MouseData >> 16));
                    if (delta > 0) _wheelUpUntil = DateTime.UtcNow.AddMilliseconds(170);
                    else if (delta < 0) _wheelDownUntil = DateTime.UtcNow.AddMilliseconds(170);
                }
            }
        }
        catch { }
        return CallNextHookEx(_mouseHook, code, wParam, lParam);
    }

    private void ToggleFullscreenMode()
    {
        if (_settings.BorderlessFullscreen)
        {
            ApplyPreset(_settings, "Сохранять пропорции");
        }
        else
        {
            ApplyPreset(_settings, "Растянуть на весь экран");
        }
        _stretchApplied = false;
        ApplyStretchProfile();
        _stretchApplied = true;
        SaveSettings();
    }

    private void Cleanup()
    {
        if (_disposed) return;
        RecordSessionStats();
        _disposed = true;
        _timer.Stop();
        if (_keyboardHook != IntPtr.Zero)
        {
            try { UnhookWindowsHookEx(_keyboardHook); } catch { }
            _keyboardHook = IntPtr.Zero;
        }
        if (_mouseHook != IntPtr.Zero)
        {
            try { UnhookWindowsHookEx(_mouseHook); } catch { }
            _mouseHook = IntPtr.Zero;
        }
    }

    private delegate IntPtr LowLevelKeyboardProc(int code, IntPtr wParam, IntPtr lParam);
    private delegate IntPtr LowLevelMouseProc(int code, IntPtr wParam, IntPtr lParam);

    [StructLayout(LayoutKind.Sequential)]
    private struct KBDLLHOOKSTRUCT
    {
        public uint VirtualKey;
        public uint ScanCode;
        public uint Flags;
        public uint Time;
        public UIntPtr ExtraInfo;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct POINT { public int X; public int Y; }

    [StructLayout(LayoutKind.Sequential)]
    private struct MSLLHOOKSTRUCT
    {
        public POINT Point;
        public uint MouseData;
        public uint Flags;
        public uint Time;
        public UIntPtr ExtraInfo;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct KEYBDINPUT
    {
        public ushort VirtualKey;
        public ushort ScanCode;
        public uint Flags;
        public uint Time;
        public UIntPtr ExtraInfo;
    }

    [StructLayout(LayoutKind.Explicit)]
    private struct INPUTUNION
    {
        [FieldOffset(0)] public KEYBDINPUT Keyboard;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct INPUT { public uint Type; public INPUTUNION Data; }

    [StructLayout(LayoutKind.Sequential)]
    private struct RECT { public int Left, Top, Right, Bottom; }

    [StructLayout(LayoutKind.Sequential)]
    private struct MONITORINFO
    {
        public int Size;
        public RECT Monitor;
        public RECT Work;
        public uint Flags;
    }

    [DllImport("user32.dll", SetLastError = true)]
    private static extern IntPtr SetWindowsHookEx(int idHook, Delegate callback, IntPtr module, uint threadId);
    [DllImport("user32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool UnhookWindowsHookEx(IntPtr hook);
    [DllImport("user32.dll")]
    private static extern IntPtr CallNextHookEx(IntPtr hook, int code, IntPtr wParam, IntPtr lParam);
    [DllImport("kernel32.dll", CharSet = CharSet.Auto)]
    private static extern IntPtr GetModuleHandle(string? moduleName);
    [DllImport("user32.dll")]
    private static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool SetForegroundWindow(IntPtr hwnd);
    [DllImport("user32.dll", EntryPoint = "GetWindowLongPtrW", SetLastError = true)]
    private static extern IntPtr GetWindowLongPtr(IntPtr hwnd, int index);
    [DllImport("user32.dll", EntryPoint = "SetWindowLongPtrW", SetLastError = true)]
    private static extern IntPtr SetWindowLongPtr(IntPtr hwnd, int index, IntPtr value);
    [DllImport("user32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool SetWindowPos(IntPtr hwnd, IntPtr insertAfter, int x, int y, int width, int height, uint flags);
    [DllImport("user32.dll")]
    private static extern IntPtr MonitorFromWindow(IntPtr hwnd, uint flags);
    [DllImport("user32.dll", CharSet = CharSet.Auto)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GetMonitorInfo(IntPtr monitor, ref MONITORINFO info);
    [DllImport("user32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool AdjustWindowRectEx(ref RECT rect, uint style, [MarshalAs(UnmanagedType.Bool)] bool menu, uint exStyle);
    [DllImport("user32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GetClientRect(IntPtr hwnd, out RECT rect);
    [DllImport("user32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool ClientToScreen(IntPtr hwnd, ref POINT point);
    [DllImport("user32.dll", SetLastError = true)]
    private static extern uint SendInput(uint count, INPUT[] inputs, int size);
}