using System;
using System.Diagnostics;
using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Threading;
using Microsoft.Win32;

namespace BountyLauncher;

internal sealed class VideoPlayerWindow : Window
{
    private readonly string _sourceFilePath;
    private readonly MediaElement _media;
    private readonly Slider _timeline = null!;
    private readonly TextBlock _timeLabel;
    private readonly Button _playButton = null!;
    private readonly DispatcherTimer _timer;
    private bool _isSeeking;
    private bool _isPlaying;

    public VideoPlayerWindow(string filePath)
    {
        if (!File.Exists(filePath))
            throw new FileNotFoundException("Видео не найдено.", filePath);
        _sourceFilePath = Path.GetFullPath(filePath);

        Title = "BL-Launcher — видеоплеер";
        Width = 1120;
        Height = 720;
        MinWidth = 720;
        MinHeight = 480;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        Background = new SolidColorBrush(Color.FromRgb(8, 10, 13));
        Foreground = Brushes.White;
        FontFamily = new FontFamily("Segoe UI");

        var root = new Grid { Margin = new Thickness(18) };
        root.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
        root.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
        root.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });

        var title = new TextBlock
        {
            Text = Path.GetFileName(filePath),
            FontSize = 14,
            FontWeight = FontWeights.SemiBold,
            Foreground = Brushes.White,
            Margin = new Thickness(2, 0, 0, 13),
            TextTrimming = TextTrimming.CharacterEllipsis
        };
        root.Children.Add(title);

        _media = new MediaElement
        {
            Source = new Uri(Path.GetFullPath(filePath)),
            LoadedBehavior = MediaState.Manual,
            UnloadedBehavior = MediaState.Stop,
            Stretch = Stretch.Uniform,
            Volume = 0.8,
            ScrubbingEnabled = true
        };
        _media.MediaOpened += (_, _) =>
        {
            if (_media.NaturalDuration.HasTimeSpan)
            {
                _timeline.Maximum = Math.Max(1, _media.NaturalDuration.TimeSpan.TotalSeconds);
                UpdateTimeLabel();
                _media.Play();
                _isPlaying = true;
                _playButton.Content = "ПАУЗА";
            }
        };
        _media.MediaEnded += (_, _) =>
        {
            _media.Stop();
            _isPlaying = false;
            _playButton.Content = "ВОСПРОИЗВЕСТИ";
        };
        _media.MediaFailed += (_, e) =>
        {
            _isPlaying = false;
            _playButton.Content = "ВОСПРОИЗВЕСТИ";
            var fallback = MessageBox.Show(
                "Встроенный проигрыватель Windows не поддерживает этот формат или кодек.\n\nОткрыть файл в системном проигрывателе по умолчанию?\n\n" +
                e.ErrorException?.Message,
                "BL-Launcher — видео",
                MessageBoxButton.YesNo,
                MessageBoxImage.Question);
            if (fallback == MessageBoxResult.Yes)
            {
                try
                {
                    Process.Start(new ProcessStartInfo
                    {
                        FileName = _sourceFilePath,
                        UseShellExecute = true
                    });
                    Close();
                }
                catch (Exception ex)
                {
                    MessageBox.Show(ex.Message, "BL-Launcher — запуск видео",
                        MessageBoxButton.OK, MessageBoxImage.Warning);
                }
            }
        };

        var videoFrame = new Border
        {
            Background = Brushes.Black,
            BorderBrush = new SolidColorBrush(Color.FromRgb(38, 45, 55)),
            BorderThickness = new Thickness(1),
            CornerRadius = new CornerRadius(10),
            ClipToBounds = true,
            Child = _media
        };
        Grid.SetRow(videoFrame, 1);
        root.Children.Add(videoFrame);

        var controls = new StackPanel
        {
            Margin = new Thickness(0, 14, 0, 0)
        };

        _timeline = new Slider
        {
            Minimum = 0,
            Maximum = 1,
            Value = 0,
            Height = 24,
            IsMoveToPointEnabled = true
        };
        _timeline.PreviewMouseLeftButtonDown += (_, _) => _isSeeking = true;
        _timeline.PreviewMouseLeftButtonUp += (_, _) =>
        {
            SeekToSlider();
            _isSeeking = false;
        };
        _timeline.KeyUp += (_, _) => SeekToSlider();
        _timeline.ValueChanged += (_, _) => UpdateTimeLabel();
        controls.Children.Add(_timeline);

        var row = new Grid { Margin = new Thickness(0, 5, 0, 0) };
        row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        row.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });

        _playButton = MakeButton("ПАУЗА", (_, _) => TogglePlayback());
        row.Children.Add(_playButton);

        var stopButton = MakeButton("СТОП", (_, _) =>
        {
            _media.Stop();
            _isPlaying = false;
            _playButton.Content = "ВОСПРОИЗВЕСТИ";
        });
        Grid.SetColumn(stopButton, 1);
        row.Children.Add(stopButton);

        _timeLabel = new TextBlock
        {
            Text = "00:00 / 00:00",
            Foreground = new SolidColorBrush(Color.FromRgb(182, 191, 203)),
            FontSize = 11,
            VerticalAlignment = VerticalAlignment.Center,
            Margin = new Thickness(14, 0, 0, 0)
        };
        Grid.SetColumn(_timeLabel, 2);
        row.Children.Add(_timeLabel);

        var volumeLabel = new TextBlock
        {
            Text = "ГРОМКОСТЬ",
            Foreground = new SolidColorBrush(Color.FromRgb(160, 170, 183)),
            FontSize = 9,
            VerticalAlignment = VerticalAlignment.Center,
            Margin = new Thickness(10, 0, 8, 0)
        };
        Grid.SetColumn(volumeLabel, 3);
        row.Children.Add(volumeLabel);

        var volume = new Slider
        {
            Minimum = 0,
            Maximum = 1,
            Value = 0.8,
            Width = 110,
            VerticalAlignment = VerticalAlignment.Center
        };
        volume.ValueChanged += (_, _) => _media.Volume = volume.Value;
        Grid.SetColumn(volume, 4);
        row.Children.Add(volume);

        controls.Children.Add(row);
        Grid.SetRow(controls, 2);
        root.Children.Add(controls);
        Content = root;

        _timer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(250) };
        _timer.Tick += (_, _) =>
        {
            if (!_isSeeking && _media.NaturalDuration.HasTimeSpan)
                _timeline.Value = Math.Clamp(_media.Position.TotalSeconds, 0, _timeline.Maximum);
            UpdateTimeLabel();
        };
        _timer.Start();

        Loaded += (_, _) =>
        {
            _media.Play();
            _isPlaying = true;
            _playButton.Content = "ПАУЗА";
        };
        Closed += (_, _) =>
        {
            _timer.Stop();
            _media.Stop();
        };
    }

    private static Button MakeButton(string content, RoutedEventHandler click)
    {
        var button = new Button
        {
            Content = content,
            Height = 38,
            MinWidth = 92,
            Margin = new Thickness(0, 0, 8, 0),
            Padding = new Thickness(12, 0, 12, 0),
            Background = new SolidColorBrush(Color.FromRgb(43, 51, 63)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0),
            FontSize = 10,
            FontWeight = FontWeights.Bold,
            Cursor = Cursors.Hand
        };
        button.Click += click;
        return button;
    }

    private void TogglePlayback()
    {
        if (_isPlaying)
        {
            _media.Pause();
            _isPlaying = false;
            _playButton.Content = "ВОСПРОИЗВЕСТИ";
        }
        else
        {
            _media.Play();
            _isPlaying = true;
            _playButton.Content = "ПАУЗА";
        }
    }

    private void SeekToSlider()
    {
        try
        {
            _media.Position = TimeSpan.FromSeconds(_timeline.Value);
        }
        catch
        {
            // The media source may not have completed opening yet.
        }
    }

    private void UpdateTimeLabel()
    {
        var current = TimeSpan.FromSeconds(Math.Max(0, _timeline.Value));
        var total = _media.NaturalDuration.HasTimeSpan
            ? _media.NaturalDuration.TimeSpan
            : TimeSpan.Zero;
        _timeLabel.Text = $"{FormatTime(current)} / {FormatTime(total)}";
    }

    private static string FormatTime(TimeSpan time) =>
        time.TotalHours >= 1 ? time.ToString(@"h\:mm\:ss") : time.ToString(@"m\:ss");
}
