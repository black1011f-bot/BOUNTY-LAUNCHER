using System;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;

namespace BountyLauncher;

internal sealed class WindowsFirstRunGuideWindow : Window
{
    private sealed record GuidePage(string Counter, string Title, string Body);

    private static readonly GuidePage[] Pages =
    {
        new("01 / 06", "Bounty Launcher ДЛЯ WINDOWS",
            "Это настольная версия клиента Minecraft Java Edition. Все разделы доступны через меню слева; здесь используются обычные окна Windows, мышь и клавиатура."),
        new("02 / 06", "АККАУНТЫ",
            "Для официального доступа к Minecraft Java Edition войди через Microsoft-аккаунт с купленной игрой. Офлайн-профиль работает только там, где такой способ входа разрешён сервером."),
        new("03 / 06", "ВЕРСИИ И СБОРКИ",
            "Открой «Версии», выбери Release, Snapshot, Beta или Alpha. Можно создавать отдельные сборки, устанавливать их, переименовывать, удалять и запускать. У каждой сборки своя папка данных."),
        new("04 / 06", "УПРАВЛЕНИЕ И BL-MENU",
            "Назначай клавиши Minecraft в разделе «Управление». Во время игры открой BL-MENU клавишей Esc или P и настрой доступные страницы. Все действия рассчитаны на физическую клавиатуру и мышь."),
        new("05 / 06", "ГРАФИКА, ЗВУК И HUD",
            "Графические и звуковые параметры применяются к выбранной сборке. В игре доступны три независимых индикатора: Keyboard HUD, Mouse HUD и CPU HUD. Их можно включать, перемещать, менять размер и прозрачность."),
        new("06 / 06", "ДОПОЛНЕНИЯ",
            "Раздел «Моды и текстурпаки» оставлен справочным. Клиент не устанавливает сторонние моды, ресурс-паки или дополнительные игровые файлы. Мобильные сенсорные раскладки и Android-специфичные настройки на Windows не используются.")
    };

    private readonly TextBlock _counter = new();
    private readonly ProgressBar _progress = new();
    private readonly TextBlock _title = new();
    private readonly TextBlock _body = new();
    private readonly Button _backButton;
    private readonly Button _nextButton;
    private int _pageIndex;

    public WindowsFirstRunGuideWindow()
    {
        Title = "Bounty Launcher — первое знакомство";
        Width = 780;
        Height = 520;
        MinWidth = 540;
        MinHeight = 380;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        WindowsWindowSizing.FitToWorkArea(this, 780, 520, 540, 380);
        ResizeMode = ResizeMode.CanResize;
        Background = Brush("#080B0F");
        Foreground = Brushes.White;
        FontFamily = new FontFamily("Segoe UI");
        ShowInTaskbar = false;

        var root = new Grid { Margin = new Thickness(30) };
        root.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
        root.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
        root.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
        root.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });

        var heading = new Grid { Margin = new Thickness(0, 0, 0, 17) };
        heading.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        heading.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        var headingStack = new StackPanel();
        headingStack.Children.Add(new TextBlock
        {
            Text = "ПЕРВОЕ ЗНАКОМСТВО",
            Foreground = Brush("#9AA5B2"),
            FontSize = 10,
            FontWeight = FontWeights.Bold
        });
        headingStack.Children.Add(new TextBlock
        {
            Text = "Настрой Bounty Launcher под себя",
            Foreground = Brushes.White,
            FontSize = 19,
            FontWeight = FontWeights.SemiBold,
            Margin = new Thickness(0, 5, 0, 0)
        });
        heading.Children.Add(headingStack);
        _counter.HorizontalAlignment = HorizontalAlignment.Right;
        _counter.VerticalAlignment = VerticalAlignment.Center;
        _counter.Foreground = Brush("#AAB5C2");
        _counter.FontSize = 12;
        Grid.SetColumn(_counter, 1);
        heading.Children.Add(_counter);
        root.Children.Add(heading);

        _progress.Minimum = 0;
        _progress.Maximum = Pages.Length;
        _progress.Height = 4;
        _progress.Margin = new Thickness(0, 0, 0, 26);
        _progress.Foreground = Brushes.White;
        _progress.Background = Brush("#303741");
        Grid.SetRow(_progress, 1);
        root.Children.Add(_progress);

        var pagePanel = new Border
        {
            Background = Brush("#141920"),
            BorderBrush = Brush("#303944"),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(17),
            Padding = new Thickness(26),
            Margin = new Thickness(0, 0, 0, 22)
        };
        var pageStack = new StackPanel
        {
            VerticalAlignment = VerticalAlignment.Center,
            MaxWidth = 650
        };
        _title.Foreground = Brushes.White;
        _title.FontSize = 26;
        _title.FontWeight = FontWeights.ExtraBold;
        _title.TextWrapping = TextWrapping.Wrap;
        pageStack.Children.Add(_title);
        _body.Foreground = Brush("#D0D7E0");
        _body.FontSize = 14;
        _body.LineHeight = 22;
        _body.TextWrapping = TextWrapping.Wrap;
        _body.Margin = new Thickness(0, 15, 0, 0);
        pageStack.Children.Add(_body);
        pagePanel.Child = pageStack;
        var pageScroll = new ScrollViewer
        {
            VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled,
            Content = pagePanel
        };
        Grid.SetRow(pageScroll, 2);
        root.Children.Add(pageScroll);

        var footer = new DockPanel { LastChildFill = false };
        var skipButton = CreateButton("ПРОПУСТИТЬ", false);
        skipButton.Click += (_, _) => Close();
        DockPanel.SetDock(skipButton, Dock.Left);
        footer.Children.Add(skipButton);

        var right = new StackPanel
        {
            Orientation = Orientation.Horizontal,
            HorizontalAlignment = HorizontalAlignment.Right
        };
        _backButton = CreateButton("НАЗАД", false);
        _backButton.Margin = new Thickness(0, 0, 8, 0);
        _backButton.Click += (_, _) => SetPage(_pageIndex - 1);
        _nextButton = CreateButton("ПРОДОЛЖИТЬ", true);
        _nextButton.Click += (_, _) =>
        {
            if (_pageIndex == Pages.Length - 1) Close();
            else SetPage(_pageIndex + 1);
        };
        right.Children.Add(_backButton);
        right.Children.Add(_nextButton);
        DockPanel.SetDock(right, Dock.Right);
        footer.Children.Add(right);
        Grid.SetRow(footer, 3);
        root.Children.Add(footer);

        Content = root;
        SetPage(0);
        PreviewKeyDown += (_, e) =>
        {
            if (e.Key == Key.Escape) { Close(); e.Handled = true; }
            else if (e.Key == Key.Left && _pageIndex > 0) { SetPage(_pageIndex - 1); e.Handled = true; }
            else if (e.Key == Key.Right && _pageIndex < Pages.Length - 1) { SetPage(_pageIndex + 1); e.Handled = true; }
        };
    }

    private void SetPage(int index)
    {
        _pageIndex = Math.Clamp(index, 0, Pages.Length - 1);
        var page = Pages[_pageIndex];
        _counter.Text = page.Counter;
        _title.Text = page.Title;
        _body.Text = page.Body;
        _progress.Value = _pageIndex + 1;
        _backButton.Visibility = _pageIndex == 0 ? Visibility.Collapsed : Visibility.Visible;
        _nextButton.Content = _pageIndex == Pages.Length - 1 ? "ЗАВЕРШИТЬ" : "ПРОДОЛЖИТЬ";
    }

    private static Button CreateButton(string label, bool primary) => new()
    {
        Content = label,
        Height = 42,
        MinWidth = 108,
        Padding = new Thickness(16, 8, 16, 8),
        Background = Brush(primary ? "#F1F3F5" : "#20262E"),
        Foreground = primary ? Brush("#0A0D11") : Brushes.White,
        BorderBrush = primary ? Brushes.Transparent : Brush("#586371"),
        BorderThickness = new Thickness(1),
        FontSize = 10,
        FontWeight = FontWeights.Bold,
        Cursor = Cursors.Hand
    };

    private static SolidColorBrush Brush(string color) =>
        new((Color)ColorConverter.ConvertFromString(color)!);
}
