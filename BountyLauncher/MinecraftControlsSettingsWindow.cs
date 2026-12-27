using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;

namespace BountyLauncher;

internal sealed class MinecraftControlsSettingsWindow : Window
{
    private readonly string _gameDirectory;
    private readonly Dictionary<string, string> _values;
    private readonly Dictionary<string, Button> _buttons = new(StringComparer.Ordinal);
    private string? _capturingId;
    private readonly TextBlock _status = new();

    public MinecraftControlsSettingsWindow(string gameDirectory)
    {
        _gameDirectory = gameDirectory;
        _values = BLMinecraftKeyBindings.Read(gameDirectory);
        Title = "Bounty Launcher — управление Minecraft";
        Width = 760;
        Height = 760;
        MinWidth = 640;
        MinHeight = 620;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        WindowsWindowSizing.FitToWorkArea(this, 760, 760, 540, 440);
        Background = Brush("#090B0E");
        Foreground = Brushes.White;
        FontFamily = new FontFamily("Segoe UI");
        PreviewKeyDown += CaptureKey;
        Content = BuildUi();
    }

    private UIElement BuildUi()
    {
        var root = new DockPanel { Margin = new Thickness(22) };
        var header = new StackPanel { Margin = new Thickness(0, 0, 0, 13) };
        header.Children.Add(new TextBlock { Text = "УПРАВЛЕНИЕ MINECRAFT", FontSize = 23, FontWeight = FontWeights.Bold });
        header.Children.Add(new TextBlock
        {
            Text = "Назначай клавиши прямо для выбранной сборки. Изменения попадут в options.txt Minecraft.",
            Foreground = Brush("#9AA5B2"), FontSize = 11, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 5, 0, 0)
        });
        DockPanel.SetDock(header, Dock.Top);
        root.Children.Add(header);

        var footer = new StackPanel { Margin = new Thickness(0, 12, 0, 0) };
        _status.Text = "Нажми «Назначить», затем нужную клавишу.";
        _status.Foreground = Brush("#AAB5C2");
        _status.FontSize = 10;
        _status.Margin = new Thickness(0, 0, 0, 10);
        footer.Children.Add(_status);
        var actions = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Right };
        var cancel = MakeButton("ЗАКРЫТЬ", false);
        cancel.Click += (_, _) => Close();
        var apply = MakeButton("СОХРАНИТЬ КЛАВИШИ", true);
        apply.Margin = new Thickness(8, 0, 0, 0);
        apply.Click += (_, _) => Save();
        actions.Children.Add(cancel);
        actions.Children.Add(apply);
        footer.Children.Add(actions);
        DockPanel.SetDock(footer, Dock.Bottom);
        root.Children.Add(footer);

        var list = new StackPanel();
        foreach (var binding in BLMinecraftKeyBindings.All)
        {
            var row = new Grid { Margin = new Thickness(0, 0, 0, 7) };
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(150) });
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(112) });
            var label = new TextBlock
            {
                Text = binding.Label,
                Foreground = Brushes.White,
                FontSize = 11,
                VerticalAlignment = VerticalAlignment.Center,
                Margin = new Thickness(10, 0, 6, 0)
            };
            row.Children.Add(label);
            var current = new TextBlock
            {
                Text = BLMinecraftKeyBindings.FriendlyName(_values.GetValueOrDefault(binding.Id, binding.DefaultValue)),
                Foreground = Brush("#D8DEE6"),
                FontSize = 10,
                VerticalAlignment = VerticalAlignment.Center,
                HorizontalAlignment = HorizontalAlignment.Center
            };
            Grid.SetColumn(current, 1);
            row.Children.Add(current);
            var button = MakeButton("НАЗНАЧИТЬ", false);
            button.Tag = binding.Id;
            button.Click += (_, _) => BeginCapture(binding.Id);
            Grid.SetColumn(button, 2);
            row.Children.Add(button);
            _buttons[binding.Id] = button;
            list.Children.Add(new Border
            {
                Background = Brush("#14181E"),
                BorderBrush = Brush("#2C333D"),
                BorderThickness = new Thickness(1),
                CornerRadius = new CornerRadius(8),
                Padding = new Thickness(7),
                Child = row
            });
            button.ToolTip = current;
        }

        var scroll = new ScrollViewer { VerticalScrollBarVisibility = ScrollBarVisibility.Auto, Content = list };
        root.Children.Add(scroll);
        return root;
    }

    private void BeginCapture(string id)
    {
        _capturingId = id;
        _status.Text = "Нажми клавишу для «" + BLMinecraftKeyBindings.All.First(x => x.Id == id).Label + "». Esc отменяет назначение.";
        foreach (var button in _buttons.Values) button.IsEnabled = false;
        if (_buttons.TryGetValue(id, out var selected))
        {
            selected.IsEnabled = true;
            selected.Content = "НАЖМИ КЛАВИШУ";
            Focus();
        }
    }

    private void CaptureKey(object sender, KeyEventArgs e)
    {
        if (_capturingId is null) return;
        e.Handled = true;
        var key = e.Key == Key.System ? e.SystemKey : e.Key;
        if (key == Key.Escape)
        {
            _capturingId = null;
            RefreshButtons();
            _status.Text = "Назначение отменено.";
            return;
        }
        if (key is Key.LeftAlt or Key.RightAlt or Key.LeftCtrl or Key.RightCtrl or Key.LeftShift or Key.RightShift or Key.LWin or Key.RWin)
            return;

        var value = BLMinecraftKeyBindings.KeyToMinecraft(key);
        if (string.IsNullOrWhiteSpace(value))
        {
            _status.Text = "Эту клавишу нельзя назначить в options.txt. Выбери другую.";
            return;
        }
        _values[_capturingId] = value;
        _capturingId = null;
        RefreshButtons();
        _status.Text = "Клавиша назначена. Нажми «Сохранить клавиши».";
    }

    private void RefreshButtons()
    {
        foreach (var binding in BLMinecraftKeyBindings.All)
        {
            if (!_buttons.TryGetValue(binding.Id, out var button)) continue;
            button.IsEnabled = true;
            button.Content = BLMinecraftKeyBindings.FriendlyName(_values.GetValueOrDefault(binding.Id, binding.DefaultValue));
            if (button.ToolTip is TextBlock current)
                current.Text = BLMinecraftKeyBindings.FriendlyName(_values.GetValueOrDefault(binding.Id, binding.DefaultValue));
        }
    }

    private void Save()
    {
        if (_capturingId is not null)
        {
            _status.Text = "Сначала закончи или отмени назначение клавиши.";
            return;
        }
        if (!BLMinecraftKeyBindings.Write(_gameDirectory, _values))
        {
            _status.Text = "Не удалось записать options.txt. Проверь доступ к папке сборки.";
            return;
        }
        _status.Text = "Управление сохранено. Minecraft прочитает новые клавиши при следующем запуске.";
    }

    private static Button MakeButton(string text, bool primary) => new()
    {
        Content = text,
        Height = 34,
        Padding = new Thickness(9, 6, 9, 6),
        Background = Brush(primary ? "#EEF1F4" : "#252C35"),
        Foreground = primary ? Brush("#101419") : Brushes.White,
        BorderThickness = new Thickness(0),
        FontSize = 9,
        FontWeight = FontWeights.Bold,
        Cursor = Cursors.Hand
    };

    private static SolidColorBrush Brush(string color) => new((Color)ColorConverter.ConvertFromString(color)!);
}
