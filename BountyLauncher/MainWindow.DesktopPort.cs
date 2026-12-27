using System;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using CmlLib.Core;
using CmlLib.Core.Auth;
using CmlLib.Core.ProcessBuilder;

namespace BountyLauncher;

public partial class MainWindow
{
    private void OpenBuildManagerButton_Click(object sender, RoutedEventArgs e)
    {
        var window = new WindowsBuildManagerWindow(ConfigFolder, _gameDir, LaunchManagedBuildAsync)
        {
            Owner = this
        };
        window.ShowDialog();
        RefreshInstalledVersions();
        UpdateHomeVersionLabel();
    }

    private void OpenGraphicsSettingsButton_Click(object sender, RoutedEventArgs e)
    {
        var window = new MinecraftGraphicsSettingsWindow(SelectedGameDirectory, ConfigFolder) { Owner = this };
        window.ShowDialog();
    }

    private void OpenSoundSettingsButton_Click(object sender, RoutedEventArgs e)
    {
        var window = new MinecraftSoundSettingsWindow(SelectedGameDirectory, ConfigFolder) { Owner = this };
        window.ShowDialog();
    }

    private void OpenKeyboardSettingsButton_Click(object sender, RoutedEventArgs e)
    {
        var window = new MinecraftControlsSettingsWindow(SelectedGameDirectory) { Owner = this };
        window.ShowDialog();
    }

    private async Task LaunchManagedBuildAsync(WindowsBuildProfile profile)
    {
        if (_busy) return;

        if (AccountModeBox.SelectedIndex == 1 && _microsoftSession is null)
        {
            MessageBox.Show("Сначала войди через Microsoft. Для серверов с онлайн-авторизацией нужна лицензия Minecraft: Java Edition.",
                "Bounty Launcher — аккаунт", MessageBoxButton.OK, MessageBoxImage.Information);
            return;
        }

        MSession session;
        if (_microsoftSession is not null && AccountModeBox.SelectedIndex == 1)
        {
            session = _microsoftSession;
        }
        else
        {
            var nick = NickBox.Text.Trim();
            if (nick.Length is < 3 or > 16 ||
                !System.Text.RegularExpressions.Regex.IsMatch(nick, "^[A-Za-z0-9_]{3,16}$"))
            {
                MessageBox.Show("Офлайн-ник должен содержать 3–16 латинских букв, цифр или символов _.",
                    "Bounty Launcher — профиль", MessageBoxButton.OK, MessageBoxImage.Warning);
                return;
            }
            session = MSession.CreateOfflineSession(nick);
        }

        _busy = true;
        LaunchButton.IsEnabled = false;
        CancelDownloadButton.IsEnabled = false;
        RefreshButton.IsEnabled = false;
        AuthButton.IsEnabled = false;
        DownloadProgress.Value = 0;
        try
        {
            StatusText.Text = $"Подготавливаем отдельную сборку «{profile.Name}»...";
            var launcher = new MinecraftLauncher(new MinecraftPath(profile.Directory));
            var graphics = BLMinecraftGraphicsOptions.Load(
                Path.Combine(ConfigFolder, "minecraft-graphics.json"), profile.Directory);
            if (!graphics.WriteToOptions(profile.Directory))
                throw new IOException("Не удалось применить графические параметры Minecraft к options.txt.");

            var sound = BLMinecraftSoundOptions.Load(Path.Combine(ConfigFolder, "minecraft-sound.json"));
            if (!sound.WriteToOptions(profile.Directory))
                throw new IOException("Не удалось применить уровни звука Minecraft к options.txt.");

            var ramText = (RamBox.SelectedItem as System.Windows.Controls.ComboBoxItem)?.Content?.ToString() ?? "4096 MB";
            var ram = int.TryParse(ramText.Split(' ')[0], out var parsedRam) ? parsedRam : 4096;
            var options = new MLaunchOption
            {
                Session = session,
                MaximumRamMb = ram
            };

            StatusText.Text = $"Запускаем Minecraft {profile.Version}...";
            var process = await launcher.BuildProcessAsync(profile.Version, options);
            process.Start();

            try { _gameOverlay?.Close(); } catch { }
            _runningMinecraftProcess = process;
            var overlaySettingsPath = Path.Combine(ConfigFolder, "game-overlay.json");
            _gameOverlay = new GameOverlayWindow(
                process,
                profile.Version,
                profile.Directory,
                overlaySettingsPath,
                () => Dispatcher.BeginInvoke(new Action(() =>
                {
                    Show();
                    Activate();
                })));
            _gameOverlay.Show();
            _gameOverlay.Start();
            process.EnableRaisingEvents = true;
            process.Exited += (_, _) => Dispatcher.BeginInvoke(new Action(() =>
            {
                try { _gameOverlay?.Close(); } catch { }
                SyncGraphicsSettingsFromGame(profile.Directory);
                _gameOverlay = null;
                _runningMinecraftProcess = null;
                StatusText.Text = $"Сеанс Minecraft {profile.Version} завершён.";
            }));

            DownloadProgress.Value = 100;
            StatusText.Text = $"Запущена сборка «{profile.Name}» — Minecraft {profile.Version}. BL-MENU: Esc / P.";
            SaveSettings();
            Hide();
        }
        catch (Exception ex)
        {
            StatusText.Text = "Не удалось запустить выбранную сборку.";
            SaveDiagnostic("Build manager launch", ex);
            MessageBox.Show(ex.ToString(), "Bounty Launcher — ошибка запуска",
                MessageBoxButton.OK, MessageBoxImage.Error);
        }
        finally
        {
            LaunchButton.IsEnabled = true;
            RefreshButton.IsEnabled = true;
            AuthButton.IsEnabled = true;
            CancelDownloadButton.IsEnabled = false;
            _busy = false;
        }
    }
}
