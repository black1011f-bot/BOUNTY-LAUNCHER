using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Shapes;
using System.Windows.Threading;

namespace BountyLauncher;

internal sealed class GameOverlaySettings
{
    public bool ShowKeystrokes { get; set; } = true;
    public bool ShowCpu { get; set; } = true;
    public bool CrosshairEnabled { get; set; } = true;
    public string CrosshairStyle { get; set; } = "Крест";
    public int CrosshairSize { get; set; } = 18;
    public int CrosshairThickness { get; set; } = 2;
    public int CrosshairGap { get; set; } = 4;
    public int CrosshairOpacity { get; set; } = 100;
    public string MenuHotkey { get; set; } = "P";
    public string KeyForward { get; set; } = "W";
    public string KeyLeft { get; set; } = "A";
    public string KeyBackward { get; set; } = "S";
    public string KeyRight { get; set; } = "D";
    public string KeyJump { get; set; } = "Space";
    public string KeySneak { get; set; } = "LeftShift";
    public string KeySprint { get; set; } = "LeftCtrl";
    public string StretchMode { get; set; } = "Сохранять пропорции";
    public string StretchAspect { get; set; } = "16:9";
    public int StretchWidth { get; set; } = 1920;
    public int StretchHeight { get; set; } = 1080;
    public bool KeepAspectRatio { get; set; } = true;
    public bool BorderlessFullscreen { get; set; }
    public bool CapturePauseOnMinimize { get; set; } = true;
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
    private const int WmMouseWheel = 0x020A;
    private const int VkEscape = 0x1B;
    private const uint LlkhfInjected = 0x00000010;
    private const uint InputKeyboard = 1;
    private const uint KeyeventfKeyup = 0x0002;
    private const int VkXButton1 = 0x05;
    private const int VkXButton2 = 0x06;
    private const int WheelUpToken = 0x10001;
    private const int WheelDownToken = 0x10002;
    private const long WsExTransparent = 0x00000020L;
    private const long WsExToolWindow = 0x00000080L;
    private const long WsExLayered = 0x00080000L;
    private const long WsExNoActivate = 0x08000000L;
    private const long WsCaption = 0x00C00000L;
    private const long WsThickFrame = 0x00040000L;
    private const long WsSysMenu = 0x00080000L;
    private const long WsMinimizeBox = 0x00020000L;
    private const long WsMaximizeBox = 0x00010000L;
    private static readonly IntPtr HwndTopmost = new(-1);
    private const uint SwpNoActivate = 0x0010;
    private const uint SwpShowWindow = 0x0040;
    private const uint SwpFrameChanged = 0x0020;
    private const uint SwpNoZOrder = 0x0004;
    private const uint MonitorDefaultToNearest = 2;

    private readonly int _processId;
    private readonly string _gameVersion;
    private GameOverlaySettings _settings;
    private readonly Action _openLauncher;
    private readonly Action _openGameFolder;
    private readonly DispatcherTimer _timer;
    private readonly Grid _root = new();
    private readonly Border _keysPanel;
    private readonly Border _cpuPanel;
    private readonly Border _menuPanel;
    private readonly Border _menuBackdrop;
    private Canvas _crosshairCanvas;
    private readonly TextBlock _cpuText;
    private Button? _keysToggleButton;
    private Button? _cpuToggleButton;
    private Button? _crosshairToggleButton;
    private readonly Dictionary<string, Border> _keyCaps = new(StringComparer.Ordinal);
    private readonly Dictionary<string, TextBlock> _keyLabels = new(StringComparer.Ordinal);
    private readonly Dictionary<string, string> _keyBindings = new(StringComparer.Ordinal);
    private readonly Dictionary<int, Border> _mouseCaps = new();
    private readonly Dictionary<int, TextBlock> _mouseLabels = new();
    private readonly HashSet<int> _pressedVirtualKeys = new();
    private int _lastMenuWidth;
    private int _lastMenuHeight;
    private TextBlock? _pressedKeysText;
    private readonly StackPanel _menuContent = new();
    private readonly HashSet<int> _suppressedKeys = new();
    private LowLevelKeyboardProc? _keyboardHookProc;
    private LowLevelMouseProc? _mouseHookProc;
    private IntPtr _keyboardHook;
    private IntPtr _mouseHook;
    private DateTime _wheelUpUntil = DateTime.MinValue;
    private DateTime _wheelDownUntil = DateTime.MinValue;

    private Process? _gameProcess;
    private IntPtr _gameHwnd;
    private IntPtr _overlayHwnd;
    private IntPtr _gameMonitor;
    private int _lastMonitorWidth;
    private int _lastMonitorHeight;
    private bool _menuOpen;
    private bool _lastHotkeyDown;
    private bool _resumeRecordingAfterMenuClose;
    private bool _resumeRecordingAfterMinimize;
    private string _currentMenuPage = "home";
    private readonly GameRecordingService _recordingService;
    private readonly GameStreamingService _streamingService;
    private readonly Func<GameRecordingSettings> _getRecordingSettings;
    private readonly Func<GameStreamingSettings> _getStreamingSettings;
    private readonly Action<string> _reportRecordingError;
    private bool _stretchApplied;
    private DateTime _lastCpuSample = DateTime.MinValue;
    private DateTime _lastCpuSampleBeforeUpdate = DateTime.MinValue;
    private TimeSpan _lastProcessCpu;
    private bool _hasCpuSample;

    private readonly Action<GameOverlaySettings> _persistSettings;

    public GameOverlayWindow(
        int processId,
        string gameVersion,
        GameOverlaySettings settings,
        Action openLauncher,
        Action openGameFolder,
        Action<GameOverlaySettings> persistSettings,
        GameRecordingService recordingService,
        GameStreamingService streamingService,
        Func<GameRecordingSettings> getRecordingSettings,
        Func<GameStreamingSettings> getStreamingSettings,
        Action<string> reportRecordingError)
    {
        _processId = processId;
        _gameVersion = gameVersion;
        _settings = settings;
        _openLauncher = openLauncher;
        _openGameFolder = openGameFolder;
        _persistSettings = persistSettings;
        _recordingService = recordingService;
        _streamingService = streamingService;
        _getRecordingSettings = getRecordingSettings;
        _getStreamingSettings = getStreamingSettings;
        _reportRecordingError = reportRecordingError;
        _recordingService.StateChanged += RecordingService_StateChanged;
        _streamingService.StateChanged += StreamingService_StateChanged;

        Title = "BL-Launcher Game Overlay";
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

        _crosshairCanvas = BuildCrosshair();
        _root.Children.Add(_crosshairCanvas);

        _keysPanel = BuildKeysPanel();
        _keysPanel.Visibility = _settings.ShowKeystrokes ? Visibility.Visible : Visibility.Collapsed;
        _root.Children.Add(_keysPanel);

        _cpuText = new TextBlock
        {
            Text = "CPU 0%",
            Foreground = Brushes.White,
            FontSize = 17,
            FontWeight = FontWeights.Bold,
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center
        };
        _cpuPanel = new Border
        {
            Background = new SolidColorBrush(Color.FromArgb(224, 13, 17, 22)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(74, 84, 98)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(10),
            Padding = new Thickness(16, 10, 16, 10),
            Margin = new Thickness(18),
            HorizontalAlignment = HorizontalAlignment.Right,
            VerticalAlignment = VerticalAlignment.Top,
            Child = _cpuText
        };
        _cpuPanel.Visibility = _settings.ShowCpu ? Visibility.Visible : Visibility.Collapsed;
        _root.Children.Add(_cpuPanel);

        _menuBackdrop = new Border
        {
            Background = new SolidColorBrush(Color.FromArgb(244, 7, 9, 13)),
            Visibility = Visibility.Collapsed
        };
        _root.Children.Add(_menuBackdrop);

        _menuPanel = BuildMenuPanel();
        _menuPanel.Visibility = Visibility.Collapsed;
        _root.Children.Add(_menuPanel);

        SourceInitialized += (_, _) =>
        {
            _overlayHwnd = new WindowInteropHelper(this).Handle;
            SetClickThrough(true);
        };

        _timer = new DispatcherTimer(DispatcherPriority.Render)
        {
            Interval = TimeSpan.FromMilliseconds(60)
        };
        _timer.Tick += (_, _) => Tick();
    }

    public void Start()
    {
        _keyboardHookProc = KeyboardHookCallback;
        _mouseHookProc = MouseHookCallback;
        var module = GetModuleHandle(null);
        _keyboardHook = SetWindowsHookEx(WhKeyboardLl, _keyboardHookProc, module, 0);
        _mouseHook = SetWindowsHookEx(WhMouseLl, _mouseHookProc, module, 0);
        _timer.Start();
    }

    public void UpdateSettings(GameOverlaySettings settings)
    {
        if (Dispatcher.HasShutdownStarted || Dispatcher.HasShutdownFinished)
            return;

        Dispatcher.BeginInvoke(new Action(() =>
        {
            if (_timer is null || !_timer.IsEnabled)
                return;

            _settings = settings;
            _stretchApplied = false;
            _keysPanel.Visibility = settings.ShowKeystrokes ? Visibility.Visible : Visibility.Collapsed;
            _cpuPanel.Visibility = settings.ShowCpu ? Visibility.Visible : Visibility.Collapsed;
            if (!settings.ShowKeystrokes)
            {
                _pressedVirtualKeys.Clear();
                if (_pressedKeysText is not null) _pressedKeysText.Text = "—";
            }

            _keyBindings["forward"] = settings.KeyForward;
            _keyBindings["left"] = settings.KeyLeft;
            _keyBindings["backward"] = settings.KeyBackward;
            _keyBindings["right"] = settings.KeyRight;
            _keyBindings["jump"] = settings.KeyJump;
            _keyBindings["sneak"] = settings.KeySneak;
            _keyBindings["sprint"] = settings.KeySprint;
            foreach (var binding in _keyBindings)
                _keyLabels[binding.Key].Text = FormatKey(binding.Value);

            var index = _root.Children.IndexOf(_crosshairCanvas);
            var newCrosshair = BuildCrosshair();
            if (index >= 0)
            {
                _root.Children.RemoveAt(index);
                _root.Children.Insert(index, newCrosshair);
            }
            _crosshairCanvas = newCrosshair;
            UpdateMenuToggleLabels();
        }));
    }

    private Border BuildKeysPanel()
    {
        var outer = new StackPanel();
        outer.Children.Add(new TextBlock
        {
            Text = "KEYBOARD  /  MOUSE",
            Foreground = new SolidColorBrush(Color.FromRgb(174, 184, 197)),
            FontSize = 9,
            FontWeight = FontWeights.Bold,
            Margin = new Thickness(0, 0, 0, 8)
        });

        var grid = new Grid { Width = 162, Height = 111 };
        for (var i = 0; i < 3; i++)
        {
            grid.RowDefinitions.Add(new RowDefinition { Height = new GridLength(35) });
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(54) });
        }

        AddKeyCap(grid, "forward", _settings.KeyForward, 0, 1);
        AddKeyCap(grid, "left", _settings.KeyLeft, 1, 0);
        AddKeyCap(grid, "backward", _settings.KeyBackward, 1, 1);
        AddKeyCap(grid, "right", _settings.KeyRight, 1, 2);
        AddKeyCap(grid, "jump", _settings.KeyJump, 2, 0);
        AddKeyCap(grid, "sneak", _settings.KeySneak, 2, 1);
        AddKeyCap(grid, "sprint", _settings.KeySprint, 2, 2);
        outer.Children.Add(grid);

        var mouse = new StackPanel
        {
            Orientation = Orientation.Horizontal,
            Margin = new Thickness(0, 8, 0, 0),
            HorizontalAlignment = HorizontalAlignment.Left
        };
        AddMouseCap(mouse, 0x01, "LMB");
        AddMouseCap(mouse, 0x02, "RMB");
        AddMouseCap(mouse, 0x04, "MMB");
        AddMouseCap(mouse, VkXButton1, "X1");
        AddMouseCap(mouse, VkXButton2, "X2");
        AddMouseCap(mouse, WheelUpToken, "WHEEL+");
        AddMouseCap(mouse, WheelDownToken, "WHEEL-");
        outer.Children.Add(mouse);

        var pressed = new StackPanel { Margin = new Thickness(0, 9, 0, 0) };
        pressed.Children.Add(new TextBlock
        {
            Text = "НАЖАТЫЕ КЛАВИШИ",
            Foreground = new SolidColorBrush(Color.FromRgb(133, 147, 164)),
            FontSize = 8,
            FontWeight = FontWeights.Bold
        });
        _pressedKeysText = new TextBlock
        {
            Text = "—",
            Foreground = Brushes.White,
            FontSize = 11,
            FontWeight = FontWeights.SemiBold,
            TextWrapping = TextWrapping.Wrap,
            MaxWidth = 210,
            Margin = new Thickness(0, 4, 0, 0)
        };
        pressed.Children.Add(_pressedKeysText);
        outer.Children.Add(pressed);

        return new Border
        {
            Background = new SolidColorBrush(Color.FromArgb(224, 13, 17, 22)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(56, 66, 80)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(12),
            Padding = new Thickness(13),
            Margin = new Thickness(18),
            HorizontalAlignment = HorizontalAlignment.Left,
            VerticalAlignment = VerticalAlignment.Bottom,
            Child = outer
        };
    }

    private void AddKeyCap(Grid grid, string id, string key, int row, int column)
    {
        var label = new TextBlock
        {
            Text = FormatKey(key),
            Foreground = Brushes.White,
            FontWeight = FontWeights.Bold,
            FontSize = 10,
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center,
            TextTrimming = TextTrimming.CharacterEllipsis
        };
        var border = new Border
        {
            Background = new SolidColorBrush(Color.FromRgb(31, 39, 50)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(75, 87, 104)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(6),
            Margin = new Thickness(2),
            Child = label
        };
        Grid.SetRow(border, row);
        Grid.SetColumn(border, column);
        grid.Children.Add(border);
        _keyCaps[id] = border;
        _keyLabels[id] = label;
        _keyBindings[id] = key;
    }

    private void AddMouseCap(Panel panel, int virtualKey, string label)
    {
        var text = new TextBlock
        {
            Text = label,
            Foreground = Brushes.White,
            FontSize = 9,
            FontWeight = FontWeights.Bold,
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center
        };
        var border = new Border
        {
            Width = 49,
            Height = 27,
            Margin = new Thickness(0, 0, 5, 0),
            Background = new SolidColorBrush(Color.FromRgb(31, 39, 50)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(75, 87, 104)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(6),
            Child = text
        };
        panel.Children.Add(border);
        _mouseCaps[virtualKey] = border;
        _mouseLabels[virtualKey] = text;
    }

    private Border BuildMenuPanel()
    {
        var panelWidth = Math.Min(940, Math.Max(780, SystemParameters.PrimaryScreenWidth * 0.78));
        var panelHeight = Math.Min(620, Math.Max(480, SystemParameters.PrimaryScreenHeight * 0.82));
        var shell = new Grid
        {
            Width = panelWidth,
            Height = panelHeight
        };
        shell.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(216) });
        shell.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        shell.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });

        var sidebar = new Border
        {
            Background = new SolidColorBrush(Color.FromRgb(14, 18, 24)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(42, 50, 62)),
            BorderThickness = new Thickness(0, 0, 1, 0),
            CornerRadius = new CornerRadius(15, 0, 0, 15),
            Padding = new Thickness(18, 22, 14, 18)
        };
        var nav = new StackPanel();
        nav.Children.Add(new TextBlock
        {
            Text = "BL-MENU",
            Foreground = Brushes.White,
            FontSize = 23,
            FontWeight = FontWeights.Bold,
            Margin = new Thickness(2, 0, 0, 4)
        });
        nav.Children.Add(new TextBlock
        {
            Text = "PC GAME OVERLAY",
            Foreground = new SolidColorBrush(Color.FromRgb(123, 136, 153)),
            FontSize = 9,
            FontWeight = FontWeights.Bold,
            Margin = new Thickness(3, 0, 0, 28)
        });
        nav.Children.Add(CreateMenuNavButton("Главная", () => ShowMenuPage("home")));
        nav.Children.Add(CreateMenuNavButton("Управление", () => ShowMenuPage("hud")));
        nav.Children.Add(CreateMenuNavButton("Окно игры", () => ShowMenuPage("display")));
        nav.Children.Add(CreateMenuNavButton("Запись экрана", () => ShowMenuPage("recording")));
        nav.Children.Add(CreateMenuNavButton("Прямой эфир", () => ShowMenuPage("streaming")));
        nav.Children.Add(new Border
        {
            Height = 1,
            Background = new SolidColorBrush(Color.FromRgb(42, 50, 62)),
            Margin = new Thickness(4, 18, 8, 15)
        });
        nav.Children.Add(CreateMenuNavButton("Ещё", () => ShowMenuPage("session")));
        sidebar.Child = nav;
        shell.Children.Add(sidebar);

        var right = new Grid { Margin = new Thickness(25, 21, 25, 22) };
        right.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
        right.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
        right.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });

        var header = new Grid { Margin = new Thickness(0, 0, 0, 16) };
        header.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        header.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        var headerText = new StackPanel();
        headerText.Children.Add(new TextBlock
        {
            Text = "Игровое пространство",
            Foreground = Brushes.White,
            FontSize = 21,
            FontWeight = FontWeights.Bold
        });
        headerText.Children.Add(new TextBlock
        {
            Text = "BL-Launcher управляет игровыми индикаторами и окном Minecraft.",
            Foreground = new SolidColorBrush(Color.FromRgb(153, 165, 181)),
            FontSize = 10,
            Margin = new Thickness(1, 4, 0, 0)
        });
        header.Children.Add(headerText);
        var closeButton = CreateMenuButton("×", () => CloseMenu());
        closeButton.Width = 42;
        closeButton.Height = 38;
        closeButton.FontSize = 22;
        closeButton.Margin = new Thickness(12, 0, 0, 0);
        closeButton.Padding = new Thickness(0);
        Grid.SetColumn(closeButton, 1);
        header.Children.Add(closeButton);
        right.Children.Add(header);
        _menuContent.Margin = new Thickness(0);
        var menuScrollViewer = new ScrollViewer
        {
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled,
            Content = _menuContent
        };
        Grid.SetRow(menuScrollViewer, 1);
        right.Children.Add(menuScrollViewer);
        Grid.SetColumn(right, 1);
        Grid.SetRow(right, 0);
        shell.Children.Add(right);

        ShowMenuPage("home");
        return new Border
        {
            Width = panelWidth,
            Height = panelHeight,
            Background = new SolidColorBrush(Color.FromArgb(250, 13, 17, 23)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(76, 89, 106)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(16),
            ClipToBounds = true,
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center,
            Child = shell
        };
    }

    private Button CreateMenuNavButton(string label, Action action)
    {
        var button = new Button
        {
            Content = label,
            Height = 42,
            Margin = new Thickness(0, 3, 0, 3),
            Padding = new Thickness(13, 0, 10, 0),
            HorizontalContentAlignment = HorizontalAlignment.Left,
            Background = new SolidColorBrush(Color.FromRgb(26, 32, 41)),
            Foreground = new SolidColorBrush(Color.FromRgb(213, 220, 230)),
            BorderThickness = new Thickness(0),
            FontSize = 11,
            FontWeight = FontWeights.SemiBold,
            Cursor = System.Windows.Input.Cursors.Hand
        };
        button.Click += (_, _) => action();
        return button;
    }

    private void ShowMenuPage(string page)
    {
        _currentMenuPage = page;
        _menuContent.Children.Clear();

        if (page == "home")
        {
            AddMenuHeading("Текущая сессия", "Minecraft Java Edition запущен в отдельном окне Windows.");
            var session = AddMenuCard("ИГРА");
            session.Children.Add(new TextBlock
            {
                Text = string.IsNullOrWhiteSpace(_gameVersion) ? "Minecraft Java Edition" : "Minecraft " + _gameVersion,
                Foreground = Brushes.White,
                FontSize = 19,
                FontWeight = FontWeights.Bold
            });
            session.Children.Add(new TextBlock
            {
                Text = "Окно: " + (_settings.BorderlessFullscreen || _settings.StretchMode == "Растянуть на весь экран" ? "Без рамки" : "Оконный режим"),
                Foreground = new SolidColorBrush(Color.FromRgb(158, 171, 188)),
                FontSize = 11,
                Margin = new Thickness(0, 7, 0, 0)
            });
            var actions = AddMenuCard("БЫСТРЫЕ ДЕЙСТВИЯ");
            AddMenuAction(actions, "ПРОДОЛЖИТЬ ИГРУ", "Вернуться в активное окно Minecraft.", () => CloseMenu());
            AddMenuAction(actions, "УПРАВЛЕНИЕ И HUD", "Клавиатура, мышь, CPU и прицел.", () => ShowMenuPage("hud"));
            AddMenuAction(actions, "BL-LAUNCHER", "Открыть настройки и остальные разделы клиента.", () =>
            {
                CloseMenu(false);
                _openLauncher();
            });
            AddMenuAction(actions, "ЗАВЕРШИТЬ ИГРУ", "Закрыть запущенный процесс Minecraft.", () =>
            {
                CloseMenu(false);
                try
                {
                    if (_gameProcess is not null && !_gameProcess.HasExited)
                        _gameProcess.CloseMainWindow();
                }
                catch { }
            });
        }
        else if (page == "hud")
        {
            AddMenuHeading("Управление и HUD", "Игровые индикаторы, прицел и переход к настройкам управления.");
            var toggles = AddMenuCard("ИНДИКАТОРЫ");
            _keysToggleButton = CreateMenuButton("", ToggleKeyboardMouseHud);
            _cpuToggleButton = CreateMenuButton("", ToggleCpuHud);
            _crosshairToggleButton = CreateMenuButton("", ToggleCrosshair);
            toggles.Children.Add(_keysToggleButton);
            toggles.Children.Add(_cpuToggleButton);
            toggles.Children.Add(_crosshairToggleButton);
            UpdateMenuToggleLabels();
            var info = AddMenuCard("РАСПОЛОЖЕНИЕ");
            info.Children.Add(new TextBlock
            {
                Text = "Клавиатура и мышь — снизу слева. CPU — сверху справа. Прицел — по центру игрового окна.",
                Foreground = new SolidColorBrush(Color.FromRgb(164, 176, 191)),
                FontSize = 11,
                TextWrapping = TextWrapping.Wrap
            });
            AddMenuAction(info, "ИЗМЕНИТЬ НАЗНАЧЕНИЯ", "Открыть расширенные параметры BL-Launcher.", () =>
            {
                CloseMenu(false);
                _openLauncher();
            });
        }
        else if (page == "display")
        {
            AddMenuHeading("Окно Minecraft", "Меняй разрешение и формат без выхода из игры. Новые размеры применяются к текущему окну.");
            var display = AddMenuCard("ТЕКУЩИЕ ПАРАМЕТРЫ");
            AddMenuInfo(display, "Режим", _settings.BorderlessFullscreen ? "Borderless fullscreen" : _settings.StretchMode);
            AddMenuInfo(display, "Соотношение", _settings.StretchAspect);
            AddMenuInfo(display, "Целевой размер", _settings.StretchWidth + " × " + _settings.StretchHeight);
            AddMenuInfo(display, "Сохранять пропорции", _settings.KeepAspectRatio ? "Да" : "Нет");

            var presets = AddMenuCard("ПРЕСЕТЫ РАЗРЕШЕНИЯ");
            AddMenuAction(presets, "1920 × 1080", "16:9 • Full HD", () => ApplyDisplayPreset(1920, 1080, "16:9"));
            AddMenuAction(presets, "1600 × 900", "16:9 • HD+", () => ApplyDisplayPreset(1600, 900, "16:9"));
            AddMenuAction(presets, "1280 × 720", "16:9 • HD", () => ApplyDisplayPreset(1280, 720, "16:9"));
            AddMenuAction(presets, "1920 × 1200", "16:10 • WUXGA", () => ApplyDisplayPreset(1920, 1200, "16:10"));
            AddMenuAction(presets, "1440 × 1080", "4:3", () => ApplyDisplayPreset(1440, 1080, "4:3"));
            var modes = AddMenuCard("РЕЖИМ ОКНА");
            var borderlessButton = CreateMenuButton(
                _settings.BorderlessFullscreen ? "ВЫКЛЮЧИТЬ BORDERLESS" : "ВКЛЮЧИТЬ BORDERLESS",
                ToggleBorderlessMode);
            modes.Children.Add(borderlessButton);
            modes.Children.Add(new TextBlock
            {
                Text = "Borderless использует доступную область монитора без рамки. Оконные пресеты ограничиваются текущим экраном.",
                Foreground = new SolidColorBrush(Color.FromRgb(153, 165, 181)),
                FontSize = 10,
                TextWrapping = TextWrapping.Wrap,
                Margin = new Thickness(0, 9, 0, 0)
            });
            AddMenuAction(modes, "ОТКРЫТЬ ВСЕ ПАРАМЕТРЫ", "Дополнительные пропорции и размеры в BL-Launcher.", () =>
            {
                CloseMenu(false);
                _openLauncher();
            });
        }
        else if (page == "recording")
        {
            AddMenuHeading("Запись экрана", "Запись игрового окна Minecraft в MP4. Меню и HUD BL-Launcher не попадают в видеозапись.");
            var capture = AddMenuCard("СОСТОЯНИЕ ЗАПИСИ");
            var stateText = new TextBlock
            {
                Text = _recordingService.StatusText,
                Foreground = _recordingService.IsRecording
                    ? new SolidColorBrush(Color.FromRgb(145, 220, 167))
                    : new SolidColorBrush(Color.FromRgb(174, 184, 197)),
                FontSize = 12,
                FontWeight = FontWeights.SemiBold,
                TextWrapping = TextWrapping.Wrap,
                Margin = new Thickness(0, 0, 0, 10)
            };
            capture.Children.Add(stateText);
            if (_recordingService.IsStopping)
            {
                capture.Children.Add(new TextBlock
                {
                    Text = "Файл MP4 сохраняется. Кнопка новой записи появится после завершения сохранения.",
                    Foreground = new SolidColorBrush(Color.FromRgb(174, 184, 197)),
                    FontSize = 10,
                    TextWrapping = TextWrapping.Wrap
                });
            }
            else if (_streamingService.IsStreaming)
            {
                capture.Children.Add(new TextBlock
                {
                    Text = "Сначала останови прямой эфир. Одновременная запись и трансляция пока не поддерживаются.",
                    Foreground = new SolidColorBrush(Color.FromRgb(230, 190, 130)),
                    FontSize = 10,
                    TextWrapping = TextWrapping.Wrap
                });
            }
            else if (_recordingService.IsRecording || _recordingService.IsPaused || _recordingService.IsStarting)
            {
                AddMenuAction(capture, "ОСТАНОВИТЬ И СОХРАНИТЬ", "Завершить текущий ролик и сохранить MP4.", () =>
                {
                    _resumeRecordingAfterMenuClose = false;
                    _resumeRecordingAfterMinimize = false;
                    _recordingService.Stop();
                    ShowMenuPage("recording");
                });
            }
            else
            {
                AddMenuAction(capture, "НАЧАТЬ ЗАПИСЬ", "Записывать текущее окно Minecraft.", () =>
                {
                    CloseMenu();
                    try
                    {
                        _recordingService.Start(_gameHwnd, _gameVersion, _getRecordingSettings());
                    }
                    catch (Exception ex)
                    {
                        _reportRecordingError(ex.Message);
                    }
                });
            }
            AddMenuAction(capture, "ОТКРЫТЬ ПАПКУ ЗАПИСЕЙ", "Посмотреть готовые MP4-файлы.", _recordingService.OpenOutputFolder);
            AddMenuAction(capture, "РАЗРЕШЕНИЯ МИКРОФОНА", "Открыть настройки конфиденциальности Windows.", OpenMicrophonePrivacySettings);
            capture.Children.Add(new TextBlock
            {
                Text = "При открытии BL-Menu активная запись приостанавливается. После закрытия меню запись продолжается автоматически, если ты не остановил её вручную.",
                Foreground = new SolidColorBrush(Color.FromRgb(153, 165, 181)),
                FontSize = 10,
                TextWrapping = TextWrapping.Wrap,
                Margin = new Thickness(0, 8, 0, 0)
            });
            if (!string.IsNullOrWhiteSpace(_recordingService.LastSavedPath))
                AddMenuInfo(capture, "Последний файл", System.IO.Path.GetFileName(_recordingService.LastSavedPath));
        }
        else if (page == "streaming")
        {
            AddMenuHeading("Прямой эфир", "Встроенный захват окна Minecraft и передача видеопотока на RTMP/RTMPS-сервер.");
            var live = AddMenuCard("СОСТОЯНИЕ ТРАНСЛЯЦИИ");
            live.Children.Add(new TextBlock
            {
                Text = _streamingService.StatusText,
                Foreground = _streamingService.IsStreaming
                    ? new SolidColorBrush(Color.FromRgb(145, 220, 167))
                    : new SolidColorBrush(Color.FromRgb(174, 184, 197)),
                FontSize = 12,
                FontWeight = FontWeights.SemiBold,
                TextWrapping = TextWrapping.Wrap,
                Margin = new Thickness(0, 0, 0, 10)
            });

            if (_streamingService.IsStreaming)
            {
                AddMenuAction(live, "ОСТАНОВИТЬ ЭФИР", "Завершить трансляцию и закрыть RTMP-подключение.",
                    () => _ = StopStreamingFromMenuAsync());
            }
            else
            {
                AddMenuAction(live, "НАЧАТЬ ПРЯМОЙ ЭФИР", "Открыть трансляцию с текущего игрового окна.",
                    StartStreamingFromMenu);
            }
            AddMenuAction(live, "НАСТРОИТЬ ТРАНСЛЯЦИЮ", "Адрес сервера, FFmpeg и ключ трансляции в BL-Launcher.", () =>
            {
                CloseMenu(false);
                _openLauncher();
            });
            live.Children.Add(new TextBlock
            {
                Text = "Нужен FFmpeg для Windows. Выбери ffmpeg.exe в настройках или добавь его в PATH. Ключ трансляции хранится в профиле Windows в зашифрованном виде.",
                Foreground = new SolidColorBrush(Color.FromRgb(153, 165, 181)),
                FontSize = 10,
                TextWrapping = TextWrapping.Wrap,
                Margin = new Thickness(0, 8, 0, 0)
            });
        }
        else
        {
            AddMenuHeading("Текущая сессия", "Управление текущим запуском Minecraft.");
            var session = AddMenuCard("СЕАНС");
            AddMenuAction(session, "ПАПКА MINECRAFT", "Открыть текущую папку игры.", _openGameFolder);
            AddMenuAction(session, "ОТКРЫТЬ BL-LAUNCHER", "Настройки клиента и профиля.", _openLauncher);
            AddMenuAction(session, "ЗАВЕРШИТЬ ИГРУ", "Закрыть Minecraft.", () =>
            {
                CloseMenu(false);
                try
                {
                    if (_gameProcess is not null && !_gameProcess.HasExited)
                        _gameProcess.CloseMainWindow();
                }
                catch { }
            });
        }
    }

    private void ApplyDisplayPreset(int width, int height, string aspect)
    {
        _settings.StretchWidth = width;
        _settings.StretchHeight = height;
        _settings.StretchAspect = aspect;
        _settings.StretchMode = "Сохранять пропорции";
        _settings.KeepAspectRatio = true;
        _settings.BorderlessFullscreen = false;
        _stretchApplied = false;
        _persistSettings(_settings);
        ShowMenuPage("display");
    }

    private void ToggleBorderlessMode()
    {
        _settings.BorderlessFullscreen = !_settings.BorderlessFullscreen;
        _settings.StretchMode = _settings.BorderlessFullscreen
            ? "Растянуть на весь экран"
            : "Сохранять пропорции";
        _stretchApplied = false;
        _persistSettings(_settings);
        ShowMenuPage("display");
    }

    private static void OpenMicrophonePrivacySettings()
    {
        try
        {
            Process.Start(new ProcessStartInfo
            {
                FileName = "ms-settings:privacy-microphone",
                UseShellExecute = true
            });
        }
        catch
        {
            // Windows privacy settings may be unavailable on restricted devices.
        }
    }

    private void StartStreamingFromMenu()
    {
        if (_recordingService.IsRecording || _recordingService.IsPaused ||
            _recordingService.IsStarting || _resumeRecordingAfterMenuClose)
        {
            _reportRecordingError("Сначала останови текущую запись. Одновременная запись и трансляция пока не поддерживаются.");
            return;
        }

        var settings = _getStreamingSettings();
        CloseMenu();
        try
        {
            _streamingService.Start(_gameHwnd, _gameVersion, settings);
        }
        catch (Exception ex)
        {
            _reportRecordingError(ex.Message);
        }
    }

    private async Task StopStreamingFromMenuAsync()
    {
        try
        {
            await _streamingService.StopAsync();
        }
        catch (Exception ex)
        {
            _reportRecordingError(ex.Message);
        }

        if (_menuOpen && _currentMenuPage == "streaming")
            ShowMenuPage("streaming");
    }

    private void StreamingService_StateChanged(object? sender, EventArgs e)
    {
        if (Dispatcher.HasShutdownStarted || Dispatcher.HasShutdownFinished)
            return;

        if (!Dispatcher.CheckAccess())
        {
            Dispatcher.BeginInvoke(new Action(() => StreamingService_StateChanged(sender, e)));
            return;
        }

        if (_menuOpen && _currentMenuPage == "streaming")
            ShowMenuPage("streaming");
    }

    private void RecordingService_StateChanged(object? sender, EventArgs e)
    {
        if (Dispatcher.HasShutdownStarted || Dispatcher.HasShutdownFinished) return;
        Dispatcher.BeginInvoke(new Action(() =>
        {
            if (_menuOpen && _currentMenuPage == "recording")
                ShowMenuPage("recording");
        }));
    }

    private void AddMenuHeading(string title, string description)
    {
        _menuContent.Children.Add(new TextBlock
        {
            Text = title,
            Foreground = Brushes.White,
            FontSize = 24,
            FontWeight = FontWeights.Bold,
            Margin = new Thickness(0, 0, 0, 4)
        });
        _menuContent.Children.Add(new TextBlock
        {
            Text = description,
            Foreground = new SolidColorBrush(Color.FromRgb(153, 165, 181)),
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(1, 0, 0, 18)
        });
    }

    private StackPanel AddMenuCard(string title)
    {
        var content = new StackPanel { Margin = new Thickness(17, 14, 17, 14) };
        content.Children.Add(new TextBlock
        {
            Text = title,
            Foreground = new SolidColorBrush(Color.FromRgb(129, 143, 160)),
            FontSize = 9,
            FontWeight = FontWeights.Bold,
            Margin = new Thickness(0, 0, 0, 11)
        });
        _menuContent.Children.Add(new Border
        {
            Background = new SolidColorBrush(Color.FromRgb(21, 27, 35)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(45, 54, 66)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(12),
            Margin = new Thickness(0, 0, 0, 13),
            Child = content
        });
        return content;
    }

    private void AddMenuAction(Panel host, string title, string description, Action action)
    {
        var grid = new Grid { Margin = new Thickness(0, 5, 0, 5) };
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        var info = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
        info.Children.Add(new TextBlock
        {
            Text = title,
            Foreground = Brushes.White,
            FontSize = 11,
            FontWeight = FontWeights.Bold
        });
        info.Children.Add(new TextBlock
        {
            Text = description,
            Foreground = new SolidColorBrush(Color.FromRgb(150, 162, 178)),
            FontSize = 10,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 3, 12, 0)
        });
        grid.Children.Add(info);
        var button = CreateMenuButton("ОТКРЫТЬ", action);
        button.MinWidth = 100;
        Grid.SetColumn(button, 1);
        grid.Children.Add(button);
        host.Children.Add(grid);
        host.Children.Add(new Border
        {
            Height = 1,
            Background = new SolidColorBrush(Color.FromRgb(43, 52, 64)),
            Margin = new Thickness(0, 8, 0, 4)
        });
    }

    private void AddMenuInfo(Panel host, string label, string value)
    {
        var row = new Grid { Margin = new Thickness(0, 6, 0, 6) };
        row.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        row.Children.Add(new TextBlock { Text = label, Foreground = new SolidColorBrush(Color.FromRgb(157, 169, 184)), FontSize = 11 });
        var valueText = new TextBlock { Text = value, Foreground = Brushes.White, FontSize = 11, FontWeight = FontWeights.SemiBold };
        Grid.SetColumn(valueText, 1);
        row.Children.Add(valueText);
        host.Children.Add(row);
    }

    private void ToggleKeyboardMouseHud()
    {
        _settings.ShowKeystrokes = !_settings.ShowKeystrokes;
        _keysPanel.Visibility = _settings.ShowKeystrokes ? Visibility.Visible : Visibility.Collapsed;
        UpdateMenuToggleLabels();
        _persistSettings(_settings);
    }

    private void ToggleCpuHud()
    {
        _settings.ShowCpu = !_settings.ShowCpu;
        _cpuPanel.Visibility = _settings.ShowCpu ? Visibility.Visible : Visibility.Collapsed;
        UpdateMenuToggleLabels();
        _persistSettings(_settings);
    }

    private void ToggleCrosshair()
    {
        _settings.CrosshairEnabled = !_settings.CrosshairEnabled;
        _crosshairCanvas.Visibility = _settings.CrosshairEnabled ? Visibility.Visible : Visibility.Collapsed;
        UpdateMenuToggleLabels();
        _persistSettings(_settings);
    }

    private void UpdateMenuToggleLabels()
    {
        if (_keysToggleButton is not null)
            _keysToggleButton.Content = "КЛАВИАТУРА / МЫШЬ: " + (_settings.ShowKeystrokes ? "ВКЛ" : "ВЫКЛ");
        if (_cpuToggleButton is not null)
            _cpuToggleButton.Content = "CPU: " + (_settings.ShowCpu ? "ВКЛ" : "ВЫКЛ");
        if (_crosshairToggleButton is not null)
            _crosshairToggleButton.Content = "ПРИЦЕЛ: " + (_settings.CrosshairEnabled ? "ВКЛ" : "ВЫКЛ");
    }

    private static Button CreateMenuButton(string text, Action action)
    {
        var button = new Button
        {
            Content = text,
            Height = 42,
            Margin = new Thickness(0, 5, 0, 5),
            Padding = new Thickness(14, 0, 14, 0),
            Background = new SolidColorBrush(Color.FromRgb(43, 51, 63)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0),
            FontWeight = FontWeights.Bold,
            FontSize = 10,
            HorizontalContentAlignment = HorizontalAlignment.Center,
            Cursor = System.Windows.Input.Cursors.Hand
        };
        button.Click += (_, _) => action();
        return button;
    }

    private Canvas BuildCrosshair()
    {
        var size = Math.Clamp(_settings.CrosshairSize, 8, 64);
        var thickness = Math.Clamp(_settings.CrosshairThickness, 1, 8);
        var gap = Math.Clamp(_settings.CrosshairGap, 0, 24);
        var canvasSize = Math.Max(68, size + gap * 2 + thickness + 4);
        var canvas = new Canvas
        {
            Width = canvasSize,
            Height = canvasSize,
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center,
            IsHitTestVisible = false,
            Opacity = Math.Clamp(_settings.CrosshairOpacity, 10, 100) / 100.0,
            Visibility = _settings.CrosshairEnabled ? Visibility.Visible : Visibility.Collapsed
        };

        var center = canvasSize / 2.0;
        var white = Brushes.White;

        if (_settings.CrosshairStyle == "Точка")
        {
            var dot = new Ellipse
            {
                Width = Math.Max(3, thickness + 1),
                Height = Math.Max(3, thickness + 1),
                Fill = white,
                Stroke = Brushes.Black,
                StrokeThickness = 1
            };
            Canvas.SetLeft(dot, center - dot.Width / 2);
            Canvas.SetTop(dot, center - dot.Height / 2);
            canvas.Children.Add(dot);
        }
        else if (_settings.CrosshairStyle == "Круг" || _settings.CrosshairStyle == "Квадрат")
        {
            Shape shape = _settings.CrosshairStyle == "Круг"
                ? new Ellipse()
                : new Rectangle();
            shape.Width = size;
            shape.Height = size;
            shape.Fill = Brushes.Transparent;
            shape.Stroke = white;
            shape.StrokeThickness = thickness;
            Canvas.SetLeft(shape, center - size / 2);
            Canvas.SetTop(shape, center - size / 2);
            canvas.Children.Add(shape);
        }
        else
        {
            AddCrosshairBar(canvas, center - thickness / 2, center - gap - size / 2, thickness, size / 2);
            AddCrosshairBar(canvas, center - thickness / 2, center + gap, thickness, size / 2);
            AddCrosshairBar(canvas, center - gap - size / 2, center - thickness / 2, size / 2, thickness);
            AddCrosshairBar(canvas, center + gap, center - thickness / 2, size / 2, thickness);
        }

        return canvas;
    }

    private static void AddCrosshairBar(Canvas canvas, double x, double y, double width, double height)
    {
        var border = new Border
        {
            Width = width,
            Height = height,
            Background = Brushes.White,
            BorderBrush = Brushes.Black,
            BorderThickness = new Thickness(0.7),
            CornerRadius = new CornerRadius(0.5)
        };
        Canvas.SetLeft(border, x);
        Canvas.SetTop(border, y);
        canvas.Children.Add(border);
    }

    private void Tick()
    {
        try
        {
            _gameProcess ??= Process.GetProcessById(_processId);
            _gameProcess.Refresh();
            if (_gameProcess.HasExited)
            {
                Close();
                return;
            }

            var handle = _gameProcess.MainWindowHandle;
            if (handle == IntPtr.Zero)
            {
                if (IsVisible) Hide();
                return;
            }

            if (handle != _gameHwnd)
            {
                _gameHwnd = handle;
                SetWindowText(_gameHwnd, $"BL-Launcher | Minecraft {_gameVersion}");
                _gameMonitor = IntPtr.Zero;
                _lastMonitorWidth = 0;
                _lastMonitorHeight = 0;
                _stretchApplied = false;
            }

            var currentMonitor = MonitorFromWindow(_gameHwnd, MonitorDefaultToNearest);
            var monitorInfo = new MONITORINFO { Size = Marshal.SizeOf<MONITORINFO>() };
            if (currentMonitor != IntPtr.Zero && GetMonitorInfo(currentMonitor, ref monitorInfo))
            {
                var monitorWidth = monitorInfo.Monitor.Right - monitorInfo.Monitor.Left;
                var monitorHeight = monitorInfo.Monitor.Bottom - monitorInfo.Monitor.Top;
                if (currentMonitor != _gameMonitor ||
                    monitorWidth != _lastMonitorWidth ||
                    monitorHeight != _lastMonitorHeight)
                {
                    _gameMonitor = currentMonitor;
                    _lastMonitorWidth = monitorWidth;
                    _lastMonitorHeight = monitorHeight;
                    _stretchApplied = false;
                }
            }

            var foreground = GetForegroundWindow();
            var gameIsForeground = foreground == _gameHwnd;
            var overlayIsForeground = _overlayHwnd != IntPtr.Zero && foreground == _overlayHwnd;

            // Handle minimize before the focus early-return, otherwise the recording pause is skipped.
            var gameMinimized = IsIconic(_gameHwnd);
            if (_settings.CapturePauseOnMinimize && gameMinimized && _recordingService.IsRecording)
            {
                _resumeRecordingAfterMinimize = true;
                _recordingService.Pause();
            }
            else if (_resumeRecordingAfterMinimize && !gameMinimized && !_menuOpen)
            {
                _resumeRecordingAfterMinimize = false;
                _recordingService.Resume();
            }

            if (!_menuOpen && !gameIsForeground)
            {
                _pressedVirtualKeys.Clear();
                UpdatePressedKeysDisplay();
                if (IsVisible) Hide();
                _lastHotkeyDown = false;
                return;
            }

            if (_menuOpen && !gameIsForeground && !overlayIsForeground)
            {
                CloseMenu(false);
                if (IsVisible) Hide();
                return;
            }

            if (!IsVisible) Show();
            if (_overlayHwnd == IntPtr.Zero)
                _overlayHwnd = new WindowInteropHelper(this).Handle;

            if (!_stretchApplied)
            {
                ApplyStretchProfile();
                _stretchApplied = true;
                return;
            }

            if (GetClientRect(_gameHwnd, out var gameClient))
            {
                var clientOrigin = new POINT { X = gameClient.Left, Y = gameClient.Top };
                if (ClientToScreen(_gameHwnd, ref clientOrigin))
                {
                    var clientWidth = Math.Max(1, gameClient.Right - gameClient.Left);
                    var clientHeight = Math.Max(1, gameClient.Bottom - gameClient.Top);
                    ResizeMenuToClient(clientWidth, clientHeight);
                    SetWindowPos(
                        _overlayHwnd,
                        HwndTopmost,
                        clientOrigin.X,
                        clientOrigin.Y,
                        clientWidth,
                        clientHeight,
                        SwpNoActivate | SwpShowWindow);
                }
            }

            SetClickThrough(!_menuOpen);

            var hotkeyDown = gameIsForeground && IsKeyDown(_settings.MenuHotkey);
            if (_keyboardHook == IntPtr.Zero && hotkeyDown && !_lastHotkeyDown && !_menuOpen)
                OpenMenu();
            _lastHotkeyDown = hotkeyDown;

            UpdateKeyStates();
            UpdateCpuText();
        }
        catch (ArgumentException)
        {
            Close();
        }
        catch
        {
            // Keep the game running if an overlay-only operation fails.
        }
    }

    private void ResizeMenuToClient(int clientWidth, int clientHeight)
    {
        if (clientWidth == _lastMenuWidth && clientHeight == _lastMenuHeight)
            return;

        _lastMenuWidth = clientWidth;
        _lastMenuHeight = clientHeight;
        var width = Math.Max(520, Math.Min(940, clientWidth - 48));
        var height = Math.Max(380, Math.Min(620, clientHeight - 48));
        _menuPanel.Width = width;
        _menuPanel.Height = height;
        if (_menuPanel.Child is Grid shell)
        {
            shell.Width = width;
            shell.Height = height;
        }
    }

    private void OpenMenu()
    {
        if (_menuOpen) return;

        // Pause Minecraft's own screen, then completely cover it with the BL-Menu surface.
        _resumeRecordingAfterMenuClose = _recordingService.IsRecording;
        if (_resumeRecordingAfterMenuClose)
            _recordingService.Pause();

        if (_gameHwnd != IntPtr.Zero)
        {
            SetForegroundWindow(_gameHwnd);
            SendEscapeToGame();
        }

        _menuOpen = true;
        ShowMenuPage("home");
        _menuBackdrop.Visibility = Visibility.Visible;
        _menuPanel.Visibility = Visibility.Visible;
        SetClickThrough(false);
        if (_overlayHwnd != IntPtr.Zero)
            SetForegroundWindow(_overlayHwnd);
    }

    private void CloseMenu(bool resumeGame = true)
    {
        if (!_menuOpen) return;
        _menuOpen = false;
        _menuPanel.Visibility = Visibility.Collapsed;
        _menuBackdrop.Visibility = Visibility.Collapsed;
        SetClickThrough(true);

        if (resumeGame && _gameHwnd != IntPtr.Zero)
        {
            SetForegroundWindow(_gameHwnd);
            SendEscapeToGame();
        }

        if (_resumeRecordingAfterMenuClose)
        {
            _resumeRecordingAfterMenuClose = false;
            if (_settings.CapturePauseOnMinimize && _gameHwnd != IntPtr.Zero && IsIconic(_gameHwnd))
                _resumeRecordingAfterMinimize = true;
            else
                _recordingService.Resume();
        }
    }

    private void SendEscapeToGame()
    {
        if (_gameHwnd == IntPtr.Zero) return;
        var inputs = new[]
        {
            new INPUT
            {
                Type = InputKeyboard,
                Data = new INPUTUNION { Keyboard = new KEYBDINPUT { VirtualKey = (ushort)VkEscape } }
            },
            new INPUT
            {
                Type = InputKeyboard,
                Data = new INPUTUNION { Keyboard = new KEYBDINPUT { VirtualKey = (ushort)VkEscape, Flags = KeyeventfKeyup } }
            }
        };
        _ = SendInput((uint)inputs.Length, inputs, Marshal.SizeOf<INPUT>());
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
                    var hookData = Marshal.PtrToStructure<KBDLLHOOKSTRUCT>(lParam);
                    if ((hookData.Flags & LlkhfInjected) != 0)
                        return CallNextHookEx(_keyboardHook, code, wParam, lParam);
                    var key = (int)hookData.VirtualKey;
                    if (_suppressedKeys.Contains(key))
                    {
                        if (isUp)
                        {
                            _suppressedKeys.Remove(key);
                            _pressedVirtualKeys.Remove(key);
                            UpdatePressedKeysDisplay();
                        }
                        return new IntPtr(1);
                    }

                    var foreground = GetForegroundWindow();
                    var gameHasFocus = foreground == _gameHwnd;
                    var overlayHasFocus = _overlayHwnd != IntPtr.Zero && foreground == _overlayHwnd;

                    if (gameHasFocus)
                    {
                        if (isDown)
                            _pressedVirtualKeys.Add(key);
                        else if (isUp)
                            _pressedVirtualKeys.Remove(key);
                        UpdatePressedKeysDisplay();
                    }
                    if (isDown && _menuOpen && key == VkEscape && (gameHasFocus || overlayHasFocus))
                    {
                        _suppressedKeys.Add(key);
                        Dispatcher.BeginInvoke(new Action(() => CloseMenu()));
                        return new IntPtr(1);
                    }

                    if (isDown && !_menuOpen && gameHasFocus &&
                        (key == VkEscape || key == GetMenuVirtualKey()))
                    {
                        _suppressedKeys.Add(key);
                        Dispatcher.BeginInvoke(new Action(OpenMenu));
                        return new IntPtr(1);
                    }
                }
            }
        }
        catch
        {
            // Never block system keyboard input because an overlay callback failed.
        }

        return CallNextHookEx(_keyboardHook, code, wParam, lParam);
    }

    private void UpdatePressedKeysDisplay()
    {
        if (_pressedKeysText is null || !_settings.ShowKeystrokes) return;

        var names = _pressedVirtualKeys
            .Select(vk => KeyInterop.KeyFromVirtualKey(vk))
            .Where(key => key != Key.None && !IsModifierOnlyKey(key))
            .Select(FormatPressedKey)
            .Distinct(StringComparer.Ordinal)
            .OrderBy(name => name, StringComparer.Ordinal)
            .ToList();

        _pressedKeysText.Text = names.Count == 0 ? "—" : string.Join("   ", names);
    }

    private static bool IsModifierOnlyKey(Key key) =>
        key is Key.LeftShift or Key.RightShift or Key.LeftCtrl or Key.RightCtrl or
            Key.LeftAlt or Key.RightAlt or Key.LWin or Key.RWin;

    private static string FormatPressedKey(Key key)
    {
        if (key >= Key.D0 && key <= Key.D9)
            return ((int)key - (int)Key.D0).ToString();
        if (key >= Key.NumPad0 && key <= Key.NumPad9)
            return "NUM " + ((int)key - (int)Key.NumPad0).ToString();

        return key switch
        {
        Key.Space => "SPACE",
        Key.Return => "ENTER",
        Key.Back => "BACK",
        Key.Tab => "TAB",
        Key.Prior => "PGUP",
        Key.Next => "PGDN",
        Key.LeftShift => "LSHIFT",
        Key.RightShift => "RSHIFT",
        Key.LeftCtrl => "LCTRL",
        Key.RightCtrl => "RCTRL",
        Key.LeftAlt => "LALT",
        Key.RightAlt => "RALT",
        Key.Oem1 => ";",
        Key.Oem2 => "/",
        Key.Oem3 => "`",
        Key.Oem4 => "[",
        Key.Oem5 => "\\",
        Key.Oem6 => "]",
        Key.Oem7 => "'",
        Key.OemComma => ",",
        Key.OemPeriod => ".",
        Key.OemMinus => "-",
        Key.OemPlus => "=",
        _ => key.ToString().ToUpperInvariant()
        };
    }

    private IntPtr MouseHookCallback(int code, IntPtr wParam, IntPtr lParam)
    {
        try
        {
            if (code >= 0 && wParam.ToInt32() == WmMouseWheel)
            {
                var data = Marshal.PtrToStructure<MSLLHOOKSTRUCT>(lParam);
                var delta = unchecked((short)(data.MouseData >> 16));
                if (delta > 0) _wheelUpUntil = DateTime.UtcNow.AddMilliseconds(180);
                else if (delta < 0) _wheelDownUntil = DateTime.UtcNow.AddMilliseconds(180);
            }
        }
        catch
        {
            // Mouse-wheel display is optional.
        }

        return CallNextHookEx(_mouseHook, code, wParam, lParam);
    }

    private int GetMenuVirtualKey()
    {
        if (string.IsNullOrWhiteSpace(_settings.MenuHotkey) ||
            !Enum.TryParse<Key>(_settings.MenuHotkey, true, out var key))
            return KeyInterop.VirtualKeyFromKey(Key.P);
        return KeyInterop.VirtualKeyFromKey(key);
    }

    private void SetClickThrough(bool enabled)
    {
        if (_overlayHwnd == IntPtr.Zero) return;
        var style = GetWindowLongPtr(_overlayHwnd, GwlExStyle).ToInt64();
        style |= WsExToolWindow | WsExLayered;
        if (enabled)
            style |= WsExTransparent | WsExNoActivate;
        else
            style &= ~(WsExTransparent | WsExNoActivate);
        SetWindowLongPtr(_overlayHwnd, GwlExStyle, new IntPtr(style));
    }

    private void UpdateKeyStates()
    {
        if (_settings.ShowKeystrokes)
        {
            foreach (var binding in _keyBindings)
            {
                var active = IsKeyDown(binding.Value);
                var cap = _keyCaps[binding.Key];
                cap.Background = active
                    ? new SolidColorBrush(Color.FromRgb(242, 245, 249))
                    : new SolidColorBrush(Color.FromRgb(31, 39, 50));
                _keyLabels[binding.Key].Foreground = active
                    ? new SolidColorBrush(Color.FromRgb(17, 21, 27))
                    : Brushes.White;
            }

            foreach (var item in _mouseCaps)
            {
                var active = item.Key switch
                {
                    WheelUpToken => DateTime.UtcNow <= _wheelUpUntil,
                    WheelDownToken => DateTime.UtcNow <= _wheelDownUntil,
                    _ => IsVirtualKeyDown(item.Key)
                };
                item.Value.Background = active
                    ? new SolidColorBrush(Color.FromRgb(242, 245, 249))
                    : new SolidColorBrush(Color.FromRgb(31, 39, 50));
                _mouseLabels[item.Key].Foreground = active
                    ? new SolidColorBrush(Color.FromRgb(17, 21, 27))
                    : Brushes.White;
            }
        }
    }

    private void UpdateCpuText()
    {
        if (!_settings.ShowCpu || _gameProcess is null ||
            DateTime.UtcNow - _lastCpuSample < TimeSpan.FromMilliseconds(700))
            return;

        var now = DateTime.UtcNow;
        _lastCpuSample = now;
        try
        {
            _gameProcess.Refresh();
            var processCpu = _gameProcess.TotalProcessorTime;
            if (_hasCpuSample)
            {
                var elapsed = Math.Max(1, (now - _lastCpuSampleBeforeUpdate).TotalMilliseconds);
                var cpuDelta = (processCpu - _lastProcessCpu).TotalMilliseconds;
                var usage = Math.Clamp(cpuDelta * 100.0 /
                    (elapsed * Math.Max(1, Environment.ProcessorCount)), 0, 100);
                _cpuText.Text = "CPU  " + usage.ToString("0") + "%";
            }

            _lastProcessCpu = processCpu;
            _lastCpuSampleBeforeUpdate = now;
            _hasCpuSample = true;
        }
        catch
        {
            _cpuText.Text = "CPU  —";
        }
    }

    private static bool IsKeyDown(string key)
    {
        if (string.IsNullOrWhiteSpace(key) || !Enum.TryParse<Key>(key, true, out var parsed))
        {
            return false;
        }

        var virtualKey = KeyInterop.VirtualKeyFromKey(parsed);
        return IsVirtualKeyDown(virtualKey);
    }

    private static bool IsVirtualKeyDown(int virtualKey) =>
        virtualKey != 0 && (GetAsyncKeyState(virtualKey) & 0x8000) != 0;

    private static string FormatKey(string key)
    {
        if (string.IsNullOrWhiteSpace(key)) return "?";
        if (key.Length == 2 && key[0] == 'D' && char.IsDigit(key[1]))
            return key[1].ToString();
        if (key.StartsWith("NumPad", StringComparison.OrdinalIgnoreCase))
            return "NUM " + key["NumPad".Length..];

        return key.ToUpperInvariant()
            .Replace("LEFTSHIFT", "L-SHIFT", StringComparison.Ordinal)
            .Replace("RIGHTSHIFT", "R-SHIFT", StringComparison.Ordinal)
            .Replace("LEFTCTRL", "L-CTRL", StringComparison.Ordinal)
            .Replace("RIGHTCTRL", "R-CTRL", StringComparison.Ordinal)
            .Replace("LEFTALT", "L-ALT", StringComparison.Ordinal)
            .Replace("RIGHTALT", "R-ALT", StringComparison.Ordinal);
    }

    private void ApplyStretchProfile()
    {
        var monitor = MonitorFromWindow(_gameHwnd, MonitorDefaultToNearest);
        var info = new MONITORINFO { Size = Marshal.SizeOf<MONITORINFO>() };
        if (monitor == IntPtr.Zero || !GetMonitorInfo(monitor, ref info))
            return;

        var fullScreen = _settings.BorderlessFullscreen ||
                         string.Equals(_settings.StretchMode, "Растянуть на весь экран", StringComparison.Ordinal);
        var bounds = fullScreen ? info.Monitor : info.Work;
        var left = bounds.Left;
        var top = bounds.Top;
        var availableWidth = Math.Max(800, bounds.Right - bounds.Left);
        var availableHeight = Math.Max(600, bounds.Bottom - bounds.Top);

        int clientWidth;
        int clientHeight;
        if (fullScreen)
        {
            clientWidth = availableWidth;
            clientHeight = availableHeight;
        }
        else
        {
            clientWidth = Math.Clamp(_settings.StretchWidth, 800, availableWidth);
            clientHeight = Math.Clamp(_settings.StretchHeight, 600, availableHeight);

            var preserveRatio = _settings.KeepAspectRatio ||
                                string.Equals(_settings.StretchMode, "Сохранять пропорции", StringComparison.Ordinal) ||
                                string.Equals(_settings.StretchMode, "По центру без растягивания", StringComparison.Ordinal);
            if (preserveRatio)
            {
                var ratio = GetAspectRatio();
                if (clientWidth / (double)clientHeight > ratio)
                    clientWidth = Math.Max(800, (int)Math.Round(clientHeight * ratio));
                else
                    clientHeight = Math.Max(600, (int)Math.Round(clientWidth / ratio));
            }
        }

        var style = GetWindowLongPtr(_gameHwnd, GwlStyle).ToInt64();
        var extendedStyle = GetWindowLongPtr(_gameHwnd, GwlExStyle).ToInt64();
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
            var clientRect = new RECT { Left = 0, Top = 0, Right = clientWidth, Bottom = clientHeight };
            if (AdjustWindowRectEx(ref clientRect, unchecked((uint)style), false, unchecked((uint)extendedStyle)))
            {
                outerWidth = Math.Max(1, clientRect.Right - clientRect.Left);
                outerHeight = Math.Max(1, clientRect.Bottom - clientRect.Top);
            }

            // Keep the entire native game frame inside the active monitor work area.
            if (outerWidth > availableWidth || outerHeight > availableHeight)
            {
                var scale = Math.Min(
                    availableWidth / (double)Math.Max(1, outerWidth),
                    availableHeight / (double)Math.Max(1, outerHeight));
                clientWidth = Math.Max(800, (int)Math.Floor(clientWidth * scale));
                clientHeight = Math.Max(600, (int)Math.Floor(clientHeight * scale));
                clientRect = new RECT { Left = 0, Top = 0, Right = clientWidth, Bottom = clientHeight };
                if (AdjustWindowRectEx(ref clientRect, unchecked((uint)style), false, unchecked((uint)extendedStyle)))
                {
                    outerWidth = clientRect.Right - clientRect.Left;
                    outerHeight = clientRect.Bottom - clientRect.Top;
                }
            }

            x = left + Math.Max(0, (availableWidth - outerWidth) / 2);
            y = top + Math.Max(0, (availableHeight - outerHeight) / 2);
        }

        SetWindowPos(
            _gameHwnd,
            IntPtr.Zero,
            x,
            y,
            outerWidth,
            outerHeight,
            SwpNoZOrder | SwpNoActivate | SwpFrameChanged | SwpShowWindow);
    }

    private double GetAspectRatio()
    {
        var parts = (_settings.StretchAspect ?? "16:9").Split(':');
        if (parts.Length == 2 &&
            double.TryParse(parts[0], out var w) &&
            double.TryParse(parts[1], out var h) && h > 0 && w > 0)
            return w / h;

        return Math.Max(1, _settings.StretchWidth) / (double)Math.Max(1, _settings.StretchHeight);
    }

    protected override void OnClosed(EventArgs e)
    {
        _timer.Stop();
        _recordingService.StateChanged -= RecordingService_StateChanged;
        _streamingService.StateChanged -= StreamingService_StateChanged;
        try { _recordingService.Stop(); } catch { }
        _ = _streamingService.StopAsync();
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
        try { _gameProcess?.Dispose(); } catch { }
        base.OnClosed(e);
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
    private struct POINT
    {
        public int X;
        public int Y;
    }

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

    [StructLayout(LayoutKind.Sequential)]
    private struct MOUSEINPUT
    {
        public int Dx;
        public int Dy;
        public uint MouseData;
        public uint Flags;
        public uint Time;
        public UIntPtr ExtraInfo;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct HARDWAREINPUT
    {
        public uint Message;
        public ushort ParamLow;
        public ushort ParamHigh;
    }

    [StructLayout(LayoutKind.Explicit)]
    private struct INPUTUNION
    {
        [FieldOffset(0)]
        public MOUSEINPUT Mouse;

        [FieldOffset(0)]
        public KEYBDINPUT Keyboard;

        [FieldOffset(0)]
        public HARDWAREINPUT Hardware;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct INPUT
    {
        public uint Type;
        public INPUTUNION Data;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct RECT
    {
        public int Left;
        public int Top;
        public int Right;
        public int Bottom;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct MONITORINFO
    {
        public int Size;
        public RECT Monitor;
        public RECT Work;
        public uint Flags;
    }

    [DllImport("user32.dll")]
    private static extern short GetAsyncKeyState(int virtualKey);

    [DllImport("user32.dll")]
    private static extern bool IsIconic(IntPtr handle);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern IntPtr SetWindowsHookEx(int hookId, LowLevelKeyboardProc callback, IntPtr module, uint threadId);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern IntPtr SetWindowsHookEx(int hookId, LowLevelMouseProc callback, IntPtr module, uint threadId);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool UnhookWindowsHookEx(IntPtr hook);

    [DllImport("user32.dll")]
    private static extern IntPtr CallNextHookEx(IntPtr hook, int code, IntPtr wParam, IntPtr lParam);

    [DllImport("kernel32.dll", CharSet = CharSet.Auto)]
    private static extern IntPtr GetModuleHandle(string? moduleName);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern uint SendInput(uint count, INPUT[] inputs, int size);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool AdjustWindowRectEx(ref RECT rect, uint style, bool hasMenu, uint extendedStyle);

    [DllImport("user32.dll")]
    private static extern IntPtr GetForegroundWindow();

    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool SetWindowText(IntPtr window, string title);

    [DllImport("user32.dll")]
    private static extern bool SetForegroundWindow(IntPtr handle);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool GetWindowRect(IntPtr handle, out RECT rect);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool GetClientRect(IntPtr handle, out RECT rect);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool ClientToScreen(IntPtr handle, ref POINT point);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool SetWindowPos(IntPtr handle, IntPtr insertAfter,
        int x, int y, int width, int height, uint flags);

    [DllImport("user32.dll", EntryPoint = "GetWindowLongPtrW", SetLastError = true)]
    private static extern IntPtr GetWindowLongPtr(IntPtr handle, int index);

    [DllImport("user32.dll", EntryPoint = "SetWindowLongPtrW", SetLastError = true)]
    private static extern IntPtr SetWindowLongPtr(IntPtr handle, int index, IntPtr value);

    [DllImport("user32.dll")]
    private static extern IntPtr MonitorFromWindow(IntPtr handle, uint flags);

    [DllImport("user32.dll", CharSet = CharSet.Auto)]
    private static extern bool GetMonitorInfo(IntPtr monitor, ref MONITORINFO info);

}
