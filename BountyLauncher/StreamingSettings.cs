using System;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using Microsoft.Win32;

namespace BountyLauncher;

public partial class MainWindow
{
    private GameStreamingSettings CreateGameStreamingSettings()
    {
        var streamKey = string.Empty;
        if (!string.IsNullOrWhiteSpace(_profile.StreamKeyProtected))
        {
            try
            {
                streamKey = Encoding.UTF8.GetString(ProtectedData.Unprotect(
                    Convert.FromBase64String(_profile.StreamKeyProtected),
                    null,
                    DataProtectionScope.CurrentUser));
            }
            catch (Exception ex)
            {
                SaveDiagnostic("Stream key decrypt", ex);
                _profile.StreamKeyProtected = string.Empty;
                SaveSettings();
            }
        }

        return new GameStreamingSettings(
            _profile.StreamFfmpegPath,
            _profile.StreamEndpoint,
            streamKey,
            CreateGameRecordingSettings());
    }

    private void ConfigureStreamingButton_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new Window
        {
            Title = "Настройка прямого эфира",
            Width = 620,
            Height = 440,
            Owner = this,
            WindowStartupLocation = WindowStartupLocation.CenterOwner,
            ResizeMode = ResizeMode.NoResize,
            WindowStyle = WindowStyle.ToolWindow,
            Background = new SolidColorBrush(Color.FromRgb(17, 21, 27)),
            Foreground = Brushes.White,
            ShowInTaskbar = false
        };

        var root = new StackPanel { Margin = new Thickness(22) };
        root.Children.Add(new TextBlock
        {
            Text = "НАСТРОЙКА RTMP / RTMPS",
            FontSize = 18,
            FontWeight = FontWeights.Bold,
            Foreground = Brushes.White
        });
        root.Children.Add(new TextBlock
        {
            Text = "Вставь адрес сервера и ключ трансляции из панели YouTube, Twitch или другого сервиса. Ключ шифруется Windows DPAPI и не записывается в открытом виде.",
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
            Foreground = new SolidColorBrush(Color.FromRgb(170, 180, 194)),
            Margin = new Thickness(0, 8, 0, 18)
        });

        root.Children.Add(new TextBlock
        {
            Text = "Адрес RTMP / RTMPS",
            FontWeight = FontWeights.SemiBold,
            Foreground = Brushes.White
        });
        var endpointBox = new TextBox
        {
            Text = _profile.StreamEndpoint,
            Height = 36,
            Padding = new Thickness(9, 6, 9, 6),
            Margin = new Thickness(0, 6, 0, 13),
            Background = new SolidColorBrush(Color.FromRgb(31, 39, 50)),
            Foreground = Brushes.White,
            BorderBrush = new SolidColorBrush(Color.FromRgb(65, 77, 94))
        };
        root.Children.Add(endpointBox);

        root.Children.Add(new TextBlock
        {
            Text = "Путь к ffmpeg.exe (можно оставить пустым, если FFmpeg есть в PATH)",
            FontWeight = FontWeights.SemiBold,
            Foreground = Brushes.White
        });
        var ffmpegRow = new Grid { Margin = new Thickness(0, 6, 0, 13) };
        ffmpegRow.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
        ffmpegRow.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
        var ffmpegBox = new TextBox
        {
            Text = _profile.StreamFfmpegPath,
            Height = 36,
            Padding = new Thickness(9, 6, 9, 6),
            Background = new SolidColorBrush(Color.FromRgb(31, 39, 50)),
            Foreground = Brushes.White,
            BorderBrush = new SolidColorBrush(Color.FromRgb(65, 77, 94))
        };
        ffmpegRow.Children.Add(ffmpegBox);
        var browse = new Button
        {
            Content = "ОБЗОР",
            Height = 36,
            Padding = new Thickness(12, 0, 12, 0),
            Margin = new Thickness(8, 0, 0, 0),
            Background = new SolidColorBrush(Color.FromRgb(43, 51, 63)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0)
        };
        browse.Click += (_, _) =>
        {
            var picker = new OpenFileDialog
            {
                Title = "Выбери ffmpeg.exe",
                Filter = "FFmpeg (ffmpeg.exe)|ffmpeg.exe|Приложения (*.exe)|*.exe",
                CheckFileExists = true,
                Multiselect = false
            };
            if (picker.ShowDialog(dialog) == true)
                ffmpegBox.Text = picker.FileName;
        };
        Grid.SetColumn(browse, 1);
        ffmpegRow.Children.Add(browse);
        root.Children.Add(ffmpegRow);

        root.Children.Add(new TextBlock
        {
            Text = "Ключ трансляции",
            FontWeight = FontWeights.SemiBold,
            Foreground = Brushes.White
        });
        var keyBox = new PasswordBox
        {
            Height = 36,
            Padding = new Thickness(9, 6, 9, 6),
            Margin = new Thickness(0, 6, 0, 0),
            Background = new SolidColorBrush(Color.FromRgb(31, 39, 50)),
            Foreground = Brushes.White,
            BorderBrush = new SolidColorBrush(Color.FromRgb(65, 77, 94))
        };
        root.Children.Add(keyBox);
        root.Children.Add(new TextBlock
        {
            Text = "Оставь поле пустым, чтобы не менять сохранённый ключ. Кнопка ниже удалит текущий ключ.",
            FontSize = 10,
            TextWrapping = TextWrapping.Wrap,
            Foreground = new SolidColorBrush(Color.FromRgb(153, 165, 181)),
            Margin = new Thickness(0, 6, 0, 0)
        });

        var buttons = new StackPanel
        {
            Orientation = Orientation.Horizontal,
            HorizontalAlignment = HorizontalAlignment.Right,
            Margin = new Thickness(0, 22, 0, 0)
        };
        var ffmpegHelp = new Button
        {
            Content = "FFMPEG",
            Height = 36,
            Padding = new Thickness(12, 0, 12, 0),
            Margin = new Thickness(0, 0, 8, 0),
            Background = new SolidColorBrush(Color.FromRgb(43, 51, 63)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0)
        };
        ffmpegHelp.Click += (_, _) =>
        {
            try
            {
                System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(
                    "https://ffmpeg.org/download.html") { UseShellExecute = true });
            }
            catch (Exception ex)
            {
                MessageBox.Show(ex.Message, "BL-Launcher", MessageBoxButton.OK, MessageBoxImage.Warning);
            }
        };
        buttons.Children.Add(ffmpegHelp);

        var clearKey = new Button
        {
            Content = "УДАЛИТЬ КЛЮЧ",
            Height = 36,
            Padding = new Thickness(12, 0, 12, 0),
            Margin = new Thickness(0, 0, 8, 0),
            Background = new SolidColorBrush(Color.FromRgb(43, 51, 63)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0)
        };
        clearKey.Click += (_, _) =>
        {
            _profile.StreamKeyProtected = string.Empty;
            SaveSettings();
            keyBox.Clear();
            MessageBox.Show("Сохранённый ключ трансляции удалён.", "BL-Launcher",
                MessageBoxButton.OK, MessageBoxImage.Information);
        };
        buttons.Children.Add(clearKey);

        var cancel = new Button
        {
            Content = "ОТМЕНА",
            Height = 36,
            Padding = new Thickness(12, 0, 12, 0),
            Margin = new Thickness(0, 0, 8, 0),
            Background = new SolidColorBrush(Color.FromRgb(43, 51, 63)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0)
        };
        cancel.Click += (_, _) => dialog.DialogResult = false;
        buttons.Children.Add(cancel);

        var save = new Button
        {
            Content = "СОХРАНИТЬ",
            Height = 36,
            Padding = new Thickness(14, 0, 14, 0),
            Background = new SolidColorBrush(Color.FromRgb(235, 239, 244)),
            Foreground = new SolidColorBrush(Color.FromRgb(17, 21, 27)),
            BorderThickness = new Thickness(0),
            FontWeight = FontWeights.Bold
        };
        save.Click += (_, _) =>
        {
            var endpoint = endpointBox.Text.Trim();
            if (!Uri.TryCreate(endpoint, UriKind.Absolute, out var uri) ||
                (uri.Scheme != "rtmp" && uri.Scheme != "rtmps") ||
                !string.IsNullOrWhiteSpace(uri.Query) ||
                !string.IsNullOrWhiteSpace(uri.Fragment))
            {
                MessageBox.Show("Укажи адрес RTMP или RTMPS без ключа трансляции.",
                    "BL-Launcher", MessageBoxButton.OK, MessageBoxImage.Information);
                return;
            }

            var ffmpegPath = ffmpegBox.Text.Trim();
            if (!string.IsNullOrWhiteSpace(ffmpegPath) && !File.Exists(ffmpegPath))
            {
                MessageBox.Show("Файл ffmpeg.exe по указанному пути не найден.",
                    "BL-Launcher", MessageBoxButton.OK, MessageBoxImage.Warning);
                return;
            }

            if (!string.IsNullOrWhiteSpace(keyBox.Password))
            {
                var protectedBytes = ProtectedData.Protect(
                    Encoding.UTF8.GetBytes(keyBox.Password.Trim()),
                    null,
                    DataProtectionScope.CurrentUser);
                _profile.StreamKeyProtected = Convert.ToBase64String(protectedBytes);
            }

            _profile.StreamEndpoint = endpoint;
            _profile.StreamFfmpegPath = ffmpegPath;
            SaveSettings();
            dialog.DialogResult = true;
        };
        buttons.Children.Add(save);
        root.Children.Add(buttons);
        dialog.Content = root;

        if (dialog.ShowDialog() == true)
            StatusText.Text = "Настройки прямого эфира сохранены.";
    }
}
