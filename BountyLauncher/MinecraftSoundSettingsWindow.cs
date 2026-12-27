using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;

namespace BountyLauncher;

internal sealed class BLMinecraftSoundOptions
{
    public int Master { get; set; } = 100;
    public int Music { get; set; } = 70;
    public int Weather { get; set; } = 70;
    public int Blocks { get; set; } = 85;
    public int Hostile { get; set; } = 80;
    public int Neutral { get; set; } = 80;
    public int Players { get; set; } = 80;
    public int Ambient { get; set; } = 75;
    public int Voice { get; set; } = 80;
    public int Records { get; set; } = 80;

    public static BLMinecraftSoundOptions Load(string path)
    {
        try
        {
            if (File.Exists(path))
            {
                var value = JsonSerializer.Deserialize<BLMinecraftSoundOptions>(File.ReadAllText(path));
                if (value is not null) return value.Sanitize();
            }
        }
        catch { }
        return new BLMinecraftSoundOptions();
    }

    public BLMinecraftSoundOptions Sanitize()
    {
        Master = Math.Clamp(Master, 0, 100);
        Music = Math.Clamp(Music, 0, 100);
        Weather = Math.Clamp(Weather, 0, 100);
        Blocks = Math.Clamp(Blocks, 0, 100);
        Hostile = Math.Clamp(Hostile, 0, 100);
        Neutral = Math.Clamp(Neutral, 0, 100);
        Players = Math.Clamp(Players, 0, 100);
        Ambient = Math.Clamp(Ambient, 0, 100);
        Voice = Math.Clamp(Voice, 0, 100);
        Records = Math.Clamp(Records, 0, 100);
        return this;
    }

    public void Save(string path)
    {
        var folder = Path.GetDirectoryName(path);
        if (!string.IsNullOrWhiteSpace(folder)) Directory.CreateDirectory(folder);
        var temp = path + ".tmp";
        File.WriteAllText(temp, JsonSerializer.Serialize(Sanitize(),
            new JsonSerializerOptions { WriteIndented = true }), new UTF8Encoding(false));
        File.Move(temp, path, true);
    }

    public bool WriteToOptions(string gameDirectory)
    {
        try
        {
            Directory.CreateDirectory(gameDirectory);
            var file = Path.Combine(gameDirectory, "options.txt");
            var values = new Dictionary<string, string>(StringComparer.Ordinal)
            {
                ["soundCategory_master"] = Format(Master),
                ["soundCategory_music"] = Format(Music),
                ["soundCategory_weather"] = Format(Weather),
                ["soundCategory_block"] = Format(Blocks),
                ["soundCategory_hostile"] = Format(Hostile),
                ["soundCategory_neutral"] = Format(Neutral),
                ["soundCategory_player"] = Format(Players),
                ["soundCategory_ambient"] = Format(Ambient),
                ["soundCategory_voice"] = Format(Voice),
                ["soundCategory_record"] = Format(Records)
            };

            var existing = File.Exists(file) ? File.ReadAllLines(file, Encoding.UTF8) : Array.Empty<string>();
            var written = new HashSet<string>(StringComparer.Ordinal);
            var output = existing.Select(line =>
            {
                var colon = line.IndexOf(':');
                if (colon <= 0) return line;
                var key = line[..colon].Trim();
                if (!values.TryGetValue(key, out var value)) return line;
                written.Add(key);
                return key + ":" + value;
            }).ToList();

            foreach (var item in values)
                if (written.Add(item.Key)) output.Add(item.Key + ":" + item.Value);

            var temp = file + ".bounty-sound.tmp";
            File.WriteAllText(temp, string.Join(Environment.NewLine, output) + Environment.NewLine,
                new UTF8Encoding(false));
            File.Move(temp, file, true);
            return new FileInfo(file).Length > 0;
        }
        catch { return false; }
    }

    private static string Format(int value) =>
        (Math.Clamp(value, 0, 100) / 100.0).ToString("0.00", CultureInfo.InvariantCulture);
}

internal sealed class MinecraftSoundSettingsWindow : Window
{
    private readonly string _gameDirectory;
    private readonly string _settingsFile;
    private readonly BLMinecraftSoundOptions _settings;
    private readonly Dictionary<string, Slider> _sliders = new(StringComparer.Ordinal);
    private readonly TextBlock _status = new();

    public MinecraftSoundSettingsWindow(string gameDirectory, string clientDirectory)
    {
        _gameDirectory = gameDirectory;
        _settingsFile = Path.Combine(clientDirectory, "minecraft-sound.json");
        _settings = BLMinecraftSoundOptions.Load(_settingsFile);

        Title = "Bounty Launcher — звук Minecraft";
        Width = 760;
        Height = 820;
        MinWidth = 640;
        MinHeight = 620;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        WindowsWindowSizing.FitToWorkArea(this, 760, 820, 540, 440);
        Background = Brush("#090B0E");
        Foreground = Brushes.White;
        FontFamily = new FontFamily("Segoe UI");
        Content = BuildUi();
        LoadControls();
    }

    private UIElement BuildUi()
    {
        var root = new DockPanel { Margin = new Thickness(22) };
        var header = new StackPanel { Margin = new Thickness(0, 0, 0, 16) };
        header.Children.Add(new TextBlock
        {
            Text = "ЗВУК MINECRAFT",
            FontSize = 23,
            FontWeight = FontWeights.Bold,
            Foreground = Brushes.White
        });
        header.Children.Add(new TextBlock
        {
            Text = "Раздельная громкость категорий Minecraft Java. Настройки применяются к каждой сборке перед запуском.",
            Foreground = Brush("#9AA5B2"),
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 5, 0, 0)
        });
        DockPanel.SetDock(header, Dock.Top);
        root.Children.Add(header);

        var footer = new StackPanel { Margin = new Thickness(0, 14, 0, 0) };
        _status.Text = "Настройки сохраняются отдельно от игровых профилей и применяются при следующем запуске.";
        _status.Foreground = Brush("#AAB5C2");
        _status.FontSize = 10;
        _status.TextWrapping = TextWrapping.Wrap;
        _status.Margin = new Thickness(0, 0, 0, 10);
        footer.Children.Add(_status);

        var buttons = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Right };
        var close = MakeButton("ЗАКРЫТЬ", false);
        close.Click += (_, _) => Close();
        var apply = MakeButton("СОХРАНИТЬ И ПРИМЕНИТЬ", true);
        apply.Margin = new Thickness(8, 0, 0, 0);
        apply.Click += (_, _) => SaveAndApply();
        buttons.Children.Add(close);
        buttons.Children.Add(apply);
        footer.Children.Add(buttons);
        DockPanel.SetDock(footer, Dock.Bottom);
        root.Children.Add(footer);

        var scroll = new ScrollViewer
        {
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled
        };
        var body = new StackPanel();
        body.Children.Add(AddCategory("Общая громкость", "Master", _settings.Master));
        body.Children.Add(AddCategory("Музыка", "Music", _settings.Music));
        body.Children.Add(AddCategory("Погода", "Weather", _settings.Weather));
        body.Children.Add(AddCategory("Блоки и окружение", "Blocks", _settings.Blocks));
        body.Children.Add(AddCategory("Враждебные существа", "Hostile", _settings.Hostile));
        body.Children.Add(AddCategory("Мирные существа", "Neutral", _settings.Neutral));
        body.Children.Add(AddCategory("Игроки", "Players", _settings.Players));
        body.Children.Add(AddCategory("Окружение", "Ambient", _settings.Ambient));
        body.Children.Add(AddCategory("Голос", "Voice", _settings.Voice));
        body.Children.Add(AddCategory("Музыкальные пластинки", "Records", _settings.Records));
        scroll.Content = body;
        root.Children.Add(scroll);
        return root;
    }

    private UIElement AddCategory(string title, string key, int initialValue)
    {
        var card = new Border
        {
            Background = Brush("#14181E"),
            BorderBrush = Brush("#2C333D"),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(11),
            Padding = new Thickness(14),
            Margin = new Thickness(0, 0, 0, 8)
        };
        var stack = new StackPanel();
        var header = new DockPanel();
        var label = new TextBlock
        {
            Text = title,
            Foreground = Brushes.White,
            FontSize = 12,
            FontWeight = FontWeights.SemiBold
        };
        var value = new TextBlock
        {
            Text = initialValue + "%",
            Foreground = Brush("#AAB5C2"),
            FontSize = 11,
            HorizontalAlignment = HorizontalAlignment.Right
        };
        DockPanel.SetDock(value, Dock.Right);
        header.Children.Add(value);
        header.Children.Add(label);
        stack.Children.Add(header);

        var slider = new Slider
        {
            Minimum = 0,
            Maximum = 100,
            Value = initialValue,
            TickFrequency = 5,
            IsSnapToTickEnabled = false,
            Margin = new Thickness(0, 4, 0, 0)
        };
        slider.ValueChanged += (_, e) => value.Text = ((int)Math.Round(e.NewValue)) + "%";
        _sliders[key] = slider;
        stack.Children.Add(slider);
        card.Child = stack;
        return card;
    }

    private void LoadControls()
    {
        _sliders["Master"].Value = _settings.Master;
        _sliders["Music"].Value = _settings.Music;
        _sliders["Weather"].Value = _settings.Weather;
        _sliders["Blocks"].Value = _settings.Blocks;
        _sliders["Hostile"].Value = _settings.Hostile;
        _sliders["Neutral"].Value = _settings.Neutral;
        _sliders["Players"].Value = _settings.Players;
        _sliders["Ambient"].Value = _settings.Ambient;
        _sliders["Voice"].Value = _settings.Voice;
        _sliders["Records"].Value = _settings.Records;
    }

    private void SaveAndApply()
    {
        _settings.Master = (int)Math.Round(_sliders["Master"].Value);
        _settings.Music = (int)Math.Round(_sliders["Music"].Value);
        _settings.Weather = (int)Math.Round(_sliders["Weather"].Value);
        _settings.Blocks = (int)Math.Round(_sliders["Blocks"].Value);
        _settings.Hostile = (int)Math.Round(_sliders["Hostile"].Value);
        _settings.Neutral = (int)Math.Round(_sliders["Neutral"].Value);
        _settings.Players = (int)Math.Round(_sliders["Players"].Value);
        _settings.Ambient = (int)Math.Round(_sliders["Ambient"].Value);
        _settings.Voice = (int)Math.Round(_sliders["Voice"].Value);
        _settings.Records = (int)Math.Round(_sliders["Records"].Value);

        try
        {
            _settings.Save(_settingsFile);
            if (!_settings.WriteToOptions(_gameDirectory))
                throw new IOException("Не удалось записать уровни звука в Minecraft options.txt.");
            _status.Text = "Уровни звука сохранены. Они будут применяться к выбранной сборке перед каждым запуском.";
        }
        catch (Exception ex)
        {
            _status.Text = "Ошибка сохранения звука: " + ex.Message;
        }
    }

    private static Button MakeButton(string text, bool primary) => new()
    {
        Content = text,
        Height = 39,
        Padding = new Thickness(14, 8, 14, 8),
        Background = Brush(primary ? "#EEF1F4" : "#252C35"),
        Foreground = primary ? Brush("#101419") : Brushes.White,
        BorderThickness = new Thickness(0),
        FontSize = 10,
        FontWeight = FontWeights.Bold,
        Cursor = Cursors.Hand
    };

    private static SolidColorBrush Brush(string color) =>
        new((Color)ColorConverter.ConvertFromString(color)!);
}
