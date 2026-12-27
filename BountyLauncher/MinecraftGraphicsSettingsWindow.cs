using System;
using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;

namespace BountyLauncher;

internal sealed class MinecraftGraphicsSettingsWindow : Window
{
    private readonly string _gameDirectory;
    private readonly string _settingsFile;
    private BLMinecraftGraphicsOptions _config;
    private readonly TextBlock _status = new();
    private readonly Slider _render = new() { Minimum = 2, Maximum = 32, TickFrequency = 1, IsSnapToTickEnabled = true };
    private readonly Slider _simulation = new() { Minimum = 5, Maximum = 32, TickFrequency = 1, IsSnapToTickEnabled = true };
    private readonly Slider _fps = new() { Minimum = 30, Maximum = 260, TickFrequency = 1, IsSnapToTickEnabled = true };
    private readonly Slider _mipmap = new() { Minimum = 0, Maximum = 4, TickFrequency = 1, IsSnapToTickEnabled = true };
    private readonly Slider _entityDistance = new() { Minimum = 50, Maximum = 200, TickFrequency = 5, IsSnapToTickEnabled = true };
    private readonly Slider _biome = new() { Minimum = 0, Maximum = 7, TickFrequency = 1, IsSnapToTickEnabled = true };
    private readonly UniformGrid _profileButtons = new() { Columns = 4 };
    private readonly ComboBox _graphics = new();
    private readonly ComboBox _clouds = new();
    private readonly ComboBox _particles = new();
    private readonly CheckBox _lighting = new() { Content = "Мягкое освещение" };
    private readonly CheckBox _shadows = new() { Content = "Тени сущностей" };
    private readonly CheckBox _vsync = new() { Content = "Вертикальная синхронизация (VSync)" };

    public MinecraftGraphicsSettingsWindow(string gameDirectory, string clientDirectory)
    {
        _gameDirectory = gameDirectory;
        _settingsFile = Path.Combine(clientDirectory, "minecraft-graphics.json");
        _config = BLMinecraftGraphicsOptions.Load(_settingsFile, gameDirectory);

        Title = "Bounty Launcher — графика Minecraft";
        Width = 850;
        Height = 820;
        MinWidth = 720;
        MinHeight = 660;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        WindowsWindowSizing.FitToWorkArea(this, 850, 820, 560, 440);
        SizeChanged += (_, _) => ApplyResponsiveLayout();
        Background = Brush("#090B0E");
        Foreground = Brushes.White;
        FontFamily = new FontFamily("Segoe UI");
        Content = BuildUi();
        Loaded += (_, _) => ApplyResponsiveLayout();
        LoadControls();
    }

    private void ApplyResponsiveLayout()
    {
        _profileButtons.Columns = ActualWidth < 720 ? 2 : 4;
    }

    private UIElement BuildUi()
    {
        var root = new DockPanel { Margin = new Thickness(22) };
        var header = new StackPanel { Margin = new Thickness(0, 0, 0, 15) };
        header.Children.Add(new TextBlock { Text = "ГРАФИКА MINECRAFT", FontSize = 23, FontWeight = FontWeights.Bold });
        header.Children.Add(new TextBlock
        {
            Text = "Эти параметры записываются в options.txt выбранной сборки и применяются при следующем запуске игры.",
            Foreground = Brush("#9AA5B2"), FontSize = 11, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 5, 0, 0)
        });
        DockPanel.SetDock(header, Dock.Top);
        root.Children.Add(header);

        var footer = new StackPanel { Margin = new Thickness(0, 13, 0, 0) };
        _status.Text = "Настройки синхронизируются с Minecraft options.txt.";
        _status.Foreground = Brush("#AAB5C2");
        _status.FontSize = 10;
        _status.Margin = new Thickness(0, 0, 0, 10);
        footer.Children.Add(_status);
        var buttons = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Right };
        var cancel = MakeButton("ЗАКРЫТЬ", false);
        cancel.Click += (_, _) => Close();
        var apply = MakeButton("ПРИМЕНИТЬ К MINECRAFT", true);
        apply.Margin = new Thickness(8, 0, 0, 0);
        apply.Click += (_, _) => SaveAndApply();
        buttons.Children.Add(cancel);
        buttons.Children.Add(apply);
        footer.Children.Add(buttons);
        DockPanel.SetDock(footer, Dock.Bottom);
        root.Children.Add(footer);

        var scroll = new ScrollViewer { VerticalScrollBarVisibility = ScrollBarVisibility.Auto, HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled };
        var body = new StackPanel();
        body.Children.Add(Card("ПРОФИЛИ ГРАФИКИ", BuildProfiles()));
        body.Children.Add(Card("ДАЛЬНОСТЬ МИРА", BuildWorldSettings()));
        body.Children.Add(Card("КАЧЕСТВО ИЗОБРАЖЕНИЯ", BuildImageSettings()));
        body.Children.Add(Card("ЭФФЕКТЫ И ДОПОЛНИТЕЛЬНО", BuildEffects()));
        scroll.Content = body;
        root.Children.Add(scroll);
        return root;
    }

    private UIElement BuildProfiles()
    {
        var row = _profileButtons;
        foreach (var pair in new[]
        {
            ("auto", "Авто"), ("performance", "Производительность"),
            ("balanced", "Баланс"), ("quality", "Качество")
        })
        {
            var button = MakeButton(pair.Item2, false);
            button.Margin = new Thickness(0, 0, 7, 0);
            button.Click += (_, _) =>
            {
                _config = BLMinecraftGraphicsOptions.CreateProfile(pair.Item1);
                LoadControls();
                _status.Text = "Выбран профиль: " + pair.Item2 + ". Нажми «Применить к Minecraft».";
            };
            row.Children.Add(button);
        }
        return row;
    }

    private UIElement BuildWorldSettings()
    {
        var panel = new StackPanel();
        AddSlider(panel, "Прорисовка чанков", _render, " чанков");
        AddSlider(panel, "Дальность симуляции", _simulation, " чанков");
        AddSlider(panel, "Лимит FPS", _fps, " FPS (260 — без ограничения)");
        return panel;
    }

    private UIElement BuildImageSettings()
    {
        var panel = new StackPanel();
        ConfigureCombo(_graphics, new[] { "Быстрая", "Детальная" });
        ConfigureCombo(_clouds, new[] { "Выкл.", "Быстрые", "Детальные" });
        ConfigureCombo(_particles, new[] { "Все", "Меньше", "Минимум" });
        AddCombo(panel, "Графика", _graphics);
        AddCombo(panel, "Облака", _clouds);
        AddCombo(panel, "Частицы", _particles);
        return panel;
    }

    private UIElement BuildEffects()
    {
        var panel = new StackPanel();
        _lighting.Margin = new Thickness(0, 5, 0, 7);
        _shadows.Margin = new Thickness(0, 5, 0, 7);
        _vsync.Margin = new Thickness(0, 5, 0, 7);
        panel.Children.Add(_lighting);
        panel.Children.Add(_shadows);
        panel.Children.Add(_vsync);
        AddSlider(panel, "Уровни MipMap", _mipmap, "");
        AddSlider(panel, "Дальность сущностей", _entityDistance, "%");
        AddSlider(panel, "Смешивание биомов", _biome, "");
        return panel;
    }

    private void LoadControls()
    {
        _render.Value = _config.RenderDistance;
        _simulation.Value = _config.SimulationDistance;
        _fps.Value = _config.FpsLimit;
        _mipmap.Value = _config.MipmapLevels;
        _entityDistance.Value = _config.EntityDistancePercent;
        _biome.Value = _config.BiomeBlendRadius;
        _graphics.SelectedIndex = _config.GraphicsPreset == "fancy" ? 1 : 0;
        _clouds.SelectedIndex = _config.Clouds switch { "off" => 0, "fast" => 1, _ => 2 };
        _particles.SelectedIndex = Math.Clamp(_config.Particles, 0, 2);
        _lighting.IsChecked = _config.SmoothLighting;
        _shadows.IsChecked = _config.EntityShadows;
        _vsync.IsChecked = _config.Vsync;
    }

    private void SaveAndApply()
    {
        try
        {
            _config.RenderDistance = (int)_render.Value;
            _config.SimulationDistance = (int)_simulation.Value;
            _config.FpsLimit = (int)_fps.Value;
            _config.MipmapLevels = (int)_mipmap.Value;
            _config.EntityDistancePercent = (int)_entityDistance.Value;
            _config.BiomeBlendRadius = (int)_biome.Value;
            _config.GraphicsPreset = _graphics.SelectedIndex == 1 ? "fancy" : "fast";
            _config.Clouds = _clouds.SelectedIndex switch { 0 => "off", 1 => "fast", _ => "fancy" };
            _config.Particles = Math.Clamp(_particles.SelectedIndex, 0, 2);
            _config.SmoothLighting = _lighting.IsChecked == true;
            _config.EntityShadows = _shadows.IsChecked == true;
            _config.Vsync = _vsync.IsChecked == true;
            _config.Preset = "custom";
            _config.Save(_settingsFile);
            if (!_config.WriteToOptions(_gameDirectory))
                throw new IOException("Не удалось записать параметры в options.txt. Проверь доступ к папке сборки.");
            _status.Text = "Настройки сохранены в клиенте и Minecraft options.txt. Перезапусти игру для применения.";
        }
        catch (Exception ex)
        {
            _status.Text = "Ошибка сохранения: " + ex.Message;
        }
    }

    private static void AddSlider(Panel panel, string title, Slider slider, string suffix)
    {
        var row = new StackPanel { Margin = new Thickness(0, 8, 0, 7) };
        var head = new DockPanel();
        var label = new TextBlock { Text = title, FontSize = 11, FontWeight = FontWeights.SemiBold, Foreground = Brushes.White };
        var value = new TextBlock { Text = "", FontSize = 10, Foreground = Brush("#AAB5C2"), HorizontalAlignment = HorizontalAlignment.Right };
        DockPanel.SetDock(value, Dock.Right);
        head.Children.Add(value);
        head.Children.Add(label);
        row.Children.Add(head);
        slider.Margin = new Thickness(0, 1, 0, 0);
        slider.ValueChanged += (_, _) =>
        {
            var n = (int)Math.Round(slider.Value);
            value.Text = n.ToString() + suffix;
        };
        row.Children.Add(slider);
        panel.Children.Add(row);
    }

    private static void AddCombo(Panel panel, string title, ComboBox combo)
    {
        var row = new DockPanel { Margin = new Thickness(0, 5, 0, 5) };
        row.Children.Add(new TextBlock { Text = title, Width = 180, Foreground = Brushes.White, FontSize = 11, VerticalAlignment = VerticalAlignment.Center });
        DockPanel.SetDock(combo, Dock.Right);
        combo.Width = 210;
        row.Children.Add(combo);
        panel.Children.Add(row);
    }

    private static void ConfigureCombo(ComboBox combo, string[] items)
    {
        combo.Items.Clear();
        foreach (var item in items) combo.Items.Add(item);
        combo.Height = 36;
        combo.Background = Brush("#202630");
        combo.Foreground = Brushes.White;
        combo.BorderBrush = Brush("#303946");
        combo.Padding = new Thickness(8, 5, 8, 5);
    }

    private static Border Card(string title, UIElement content)
    {
        var panel = new StackPanel();
        panel.Children.Add(new TextBlock { Text = title, Foreground = Brush("#AAB5C2"), FontSize = 10, FontWeight = FontWeights.Bold, Margin = new Thickness(0, 0, 0, 9) });
        panel.Children.Add(content);
        return new Border
        {
            Background = Brush("#14181E"), BorderBrush = Brush("#2C333D"),
            BorderThickness = new Thickness(1), CornerRadius = new CornerRadius(14),
            Padding = new Thickness(16), Margin = new Thickness(0, 0, 0, 10), Child = panel
        };
    }

    private static Button MakeButton(string text, bool primary) => new()
    {
        Content = text,
        Height = 39,
        Padding = new Thickness(12, 8, 12, 8),
        Background = Brush(primary ? "#EEF1F4" : "#252C35"),
        Foreground = primary ? Brush("#101419") : Brushes.White,
        BorderThickness = new Thickness(0),
        FontSize = 10,
        FontWeight = FontWeights.Bold,
        Cursor = System.Windows.Input.Cursors.Hand
    };

    private static SolidColorBrush Brush(string color) => new((Color)ColorConverter.ConvertFromString(color)!);
}
