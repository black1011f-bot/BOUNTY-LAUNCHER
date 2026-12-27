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
}

internal sealed class GameOverlayWindow : Window
{
    private const int GwlExStyle = -20;
    private const int GwlStyle = -16;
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
    private GameOverlaySettings _settings;
    private readonly Action _openLauncher;
    private readonly Action _openGameFolder;
    private readonly DispatcherTimer _timer;
    private readonly Grid _root = new();
    private readonly Border _keysPanel;
    private readonly Border _cpuPanel;
    private readonly Border _menuPanel;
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

    private Process? _gameProcess;
    private IntPtr _gameHwnd;
    private IntPtr _overlayHwnd;
    private bool _menuOpen;
    private bool _lastHotkeyDown;
    private bool _stretchApplied;
    private DateTime _lastCpuSample = DateTime.MinValue;
    private DateTime _lastCpuSampleBeforeUpdate = DateTime.MinValue;
    private TimeSpan _lastProcessCpu;
    private bool _hasCpuSample;

    public GameOverlayWindow(int processId, GameOverlaySettings settings, Action openLauncher, Action openGameFolder)
    {
        _processId = processId;
        _settings = settings;
        _openLauncher = openLauncher;
        _openGameFolder = openGameFolder;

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

    public void Start() => _timer.Start();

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
        AddMouseCap(mouse, 0x05, "X1");
        AddMouseCap(mouse, 0x06, "X2");
        outer.Children.Add(mouse);

        return new Border
        {
            Background = new SolidColorBrush(Color.FromArgb(224, 13, 17, 22)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(56, 66, 80)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(12),
            Padding = new Thickness(13),
            Margin = new Thickness(18),
            HorizontalAlignment = HorizontalAlignment.Left,
            VerticalAlignment = VerticalAlignment.Top,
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
        var body = new StackPanel { Width = 320 };
        body.Children.Add(new TextBlock
        {
            Text = "BL-MENU",
            Foreground = Brushes.White,
            FontSize = 24,
            FontWeight = FontWeights.Bold,
            HorizontalAlignment = HorizontalAlignment.Center
        });
        body.Children.Add(new TextBlock
        {
            Text = "Меню клиента для Windows",
            Foreground = new SolidColorBrush(Color.FromRgb(172, 181, 194)),
            FontSize = 11,
            HorizontalAlignment = HorizontalAlignment.Center,
            Margin = new Thickness(0, 4, 0, 18)
        });
        body.Children.Add(CreateMenuButton("ПРОДОЛЖИТЬ ИГРУ", CloseMenu));
        _keysToggleButton = CreateMenuButton("", ToggleKeyboardMouseHud);
        body.Children.Add(_keysToggleButton);
        _cpuToggleButton = CreateMenuButton("", ToggleCpuHud);
        body.Children.Add(_cpuToggleButton);
        _crosshairToggleButton = CreateMenuButton("", ToggleCrosshair);
        body.Children.Add(_crosshairToggleButton);
        UpdateMenuToggleLabels();
        body.Children.Add(CreateMenuButton("ОТКРЫТЬ BL-LAUNCHER", () =>
        {
            CloseMenu();
            _openLauncher();
        }));
        body.Children.Add(CreateMenuButton("ОТКРЫТЬ ПАПКУ MINECRAFT", () =>
        {
            CloseMenu();
            _openGameFolder();
        }));
        body.Children.Add(CreateMenuButton("ЗАКРЫТЬ MINECRAFT", () =>
        {
            CloseMenu();
            try { _gameProcess?.CloseMainWindow(); } catch { }
        }));
        body.Children.Add(new TextBlock
        {
            Text = "Меню вызывается назначенной клавишей в разделе BL-Features.",
            Foreground = new SolidColorBrush(Color.FromRgb(135, 146, 161)),
            FontSize = 10,
            TextWrapping = TextWrapping.Wrap,
            TextAlignment = TextAlignment.Center,
            Margin = new Thickness(0, 12, 0, 0)
        });

        return new Border
        {
            Background = new SolidColorBrush(Color.FromArgb(246, 15, 19, 25)),
            BorderBrush = new SolidColorBrush(Color.FromRgb(95, 107, 124)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(16),
            Padding = new Thickness(24),
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center,
            Child = body
        };
    }

    private void ToggleKeyboardMouseHud()
    {
        _settings.ShowKeystrokes = !_settings.ShowKeystrokes;
        _keysPanel.Visibility = _settings.ShowKeystrokes ? Visibility.Visible : Visibility.Collapsed;
        UpdateMenuToggleLabels();
    }

    private void ToggleCpuHud()
    {
        _settings.ShowCpu = !_settings.ShowCpu;
        _cpuPanel.Visibility = _settings.ShowCpu ? Visibility.Visible : Visibility.Collapsed;
        UpdateMenuToggleLabels();
    }

    private void ToggleCrosshair()
    {
        _settings.CrosshairEnabled = !_settings.CrosshairEnabled;
        _crosshairCanvas.Visibility = _settings.CrosshairEnabled ? Visibility.Visible : Visibility.Collapsed;
        UpdateMenuToggleLabels();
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
            Background = new SolidColorBrush(Color.FromRgb(43, 51, 63)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0),
            FontWeight = FontWeights.Bold,
            FontSize = 11,
            Cursor = System.Windows.Input.Cursors.Hand
        };
        button.Click += (_, _) => action();
        return button;
    }

    private Canvas BuildCrosshair()
    {
        var canvas = new Canvas
        {
            Width = 68,
            Height = 68,
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center,
            IsHitTestVisible = false,
            Opacity = Math.Clamp(_settings.CrosshairOpacity, 10, 100) / 100.0,
            Visibility = _settings.CrosshairEnabled ? Visibility.Visible : Visibility.Collapsed
        };

        var size = Math.Clamp(_settings.CrosshairSize, 8, 64);
        var thickness = Math.Clamp(_settings.CrosshairThickness, 1, 8);
        var gap = Math.Clamp(_settings.CrosshairGap, 0, 24);
        var center = 34.0;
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
                _stretchApplied = false;
            }

            var foreground = GetForegroundWindow();
            var gameIsForeground = foreground == _gameHwnd;
            var overlayIsForeground = _overlayHwnd != IntPtr.Zero && foreground == _overlayHwnd;

            if (!_menuOpen && !gameIsForeground)
            {
                if (IsVisible) Hide();
                _lastHotkeyDown = false;
                return;
            }

            if (_menuOpen && !gameIsForeground && !overlayIsForeground)
            {
                CloseMenu();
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

            if (GetWindowRect(_gameHwnd, out var gameRect))
            {
                SetWindowPos(
                    _overlayHwnd,
                    HwndTopmost,
                    gameRect.Left,
                    gameRect.Top,
                    Math.Max(1, gameRect.Right - gameRect.Left),
                    Math.Max(1, gameRect.Bottom - gameRect.Top),
                    SwpNoActivate | SwpShowWindow);
            }

            SetClickThrough(!_menuOpen);

            var hotkeyDown = gameIsForeground && IsKeyDown(_settings.MenuHotkey);
            if (hotkeyDown && !_lastHotkeyDown && !_menuOpen)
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

    private void OpenMenu()
    {
        _menuOpen = true;
        _menuPanel.Visibility = Visibility.Visible;
        SetClickThrough(false);
        if (_overlayHwnd != IntPtr.Zero)
            SetForegroundWindow(_overlayHwnd);
    }

    private void CloseMenu()
    {
        _menuOpen = false;
        _menuPanel.Visibility = Visibility.Collapsed;
        SetClickThrough(true);
        if (_gameHwnd != IntPtr.Zero)
            SetForegroundWindow(_gameHwnd);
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
                var active = IsVirtualKeyDown(item.Key);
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

        var left = info.Monitor.Left;
        var top = info.Monitor.Top;
        var monitorWidth = Math.Max(800, info.Monitor.Right - info.Monitor.Left);
        var monitorHeight = Math.Max(600, info.Monitor.Bottom - info.Monitor.Top);
        var fullScreen = _settings.BorderlessFullscreen ||
                         string.Equals(_settings.StretchMode, "Растянуть на весь экран", StringComparison.Ordinal);

        int width;
        int height;
        int x;
        int y;

        {
            var style = GetWindowLongPtr(_gameHwnd, GwlStyle).ToInt64();
            if (fullScreen)
                style &= ~(WsCaption | WsThickFrame | WsSysMenu | WsMinimizeBox | WsMaximizeBox);
            else
                style |= WsCaption | WsThickFrame | WsSysMenu | WsMinimizeBox | WsMaximizeBox;
            SetWindowLongPtr(_gameHwnd, GwlStyle, new IntPtr(style));
        }

        if (fullScreen)
        {
            width = monitorWidth;
            height = monitorHeight;
            x = left;
            y = top;
        }
        else
        {
            width = Math.Clamp(_settings.StretchWidth, 800, monitorWidth);
            height = Math.Clamp(_settings.StretchHeight, 600, monitorHeight);
            if (_settings.KeepAspectRatio &&
                string.Equals(_settings.StretchMode, "Сохранять пропорции", StringComparison.Ordinal))
            {
                var ratio = GetAspectRatio();
                if (width / (double)height > ratio)
                    width = (int)Math.Round(height * ratio);
                else
                    height = (int)Math.Round(width / ratio);
            }
            x = left + (monitorWidth - width) / 2;
            y = top + (monitorHeight - height) / 2;
        }

        SetWindowPos(_gameHwnd, IntPtr.Zero, x, y, width, height,
            SwpNoZOrder | SwpFrameChanged | SwpShowWindow);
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
        try { _gameProcess?.Dispose(); } catch { }
        base.OnClosed(e);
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
    private static extern IntPtr GetForegroundWindow();

    [DllImport("user32.dll")]
    private static extern bool SetForegroundWindow(IntPtr handle);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool GetWindowRect(IntPtr handle, out RECT rect);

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
