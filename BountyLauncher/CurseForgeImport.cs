using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using Microsoft.Win32;
using CmlLib.Core;
using CmlLib.Core.ModLoaders.FabricMC;
using CmlLib.Core.ModLoaders.QuiltMC;

namespace BountyLauncher;

public partial class MainWindow
{
    private sealed record CurseForgeFileInfo(
        string FileName,
        long FileLength,
        string? Sha1,
        string DownloadUrl);

    private string? GetCurseForgeApiKey()
    {
        if (!string.IsNullOrWhiteSpace(_profile.CurseForgeApiKeyProtected))
        {
            try
            {
                var protectedBytes = Convert.FromBase64String(_profile.CurseForgeApiKeyProtected);
                var plainBytes = ProtectedData.Unprotect(
                    protectedBytes, null, DataProtectionScope.CurrentUser);
                var storedKey = Encoding.UTF8.GetString(plainBytes);
                if (!string.IsNullOrWhiteSpace(storedKey))
                    return storedKey.Trim();
            }
            catch (Exception ex)
            {
                SaveDiagnostic("CurseForge API key decrypt", ex);
                _profile.CurseForgeApiKeyProtected = string.Empty;
                SaveSettings();
            }
        }

        return PromptForCurseForgeApiKey();
    }

    private string? PromptForCurseForgeApiKey()
    {
        var dialog = new Window
        {
            Title = "CurseForge API",
            Width = 520,
            Height = 300,
            Owner = this,
            WindowStartupLocation = WindowStartupLocation.CenterOwner,
            ResizeMode = ResizeMode.NoResize,
            WindowStyle = WindowStyle.ToolWindow,
            Background = new SolidColorBrush(Color.FromRgb(17, 21, 27)),
            Foreground = Brushes.White,
            ShowInTaskbar = false
        };

        var content = new StackPanel { Margin = new Thickness(22) };
        content.Children.Add(new TextBlock
        {
            Text = "КЛЮЧ CURSEFORGE",
            Foreground = Brushes.White,
            FontSize = 17,
            FontWeight = FontWeights.Bold
        });
        content.Children.Add(new TextBlock
        {
            Text = "Для загрузки файлов модпака нужен личный API-ключ CurseForge. Он не вшивается в сборку. При сохранении ключ шифруется Windows DPAPI и доступен только текущей учётной записи Windows.",
            Foreground = new SolidColorBrush(Color.FromRgb(170, 180, 194)),
            FontSize = 11,
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 9, 0, 14)
        });

        var password = new PasswordBox
        {
            Height = 38,
            Padding = new Thickness(10, 7, 10, 7),
            Background = new SolidColorBrush(Color.FromRgb(31, 39, 50)),
            Foreground = Brushes.White,
            BorderBrush = new SolidColorBrush(Color.FromRgb(65, 77, 94))
        };
        content.Children.Add(password);

        var remember = new CheckBox
        {
            Content = "Зашифровать и сохранить ключ на этом ПК",
            IsChecked = true,
            Foreground = new SolidColorBrush(Color.FromRgb(213, 220, 230)),
            FontSize = 11,
            Margin = new Thickness(0, 12, 0, 0)
        };
        content.Children.Add(remember);

        var buttons = new StackPanel
        {
            Orientation = Orientation.Horizontal,
            HorizontalAlignment = HorizontalAlignment.Right,
            Margin = new Thickness(0, 18, 0, 0)
        };
        var openPortal = new Button
        {
            Content = "ПОРТАЛ API",
            Height = 36,
            Padding = new Thickness(14, 0, 14, 0),
            Margin = new Thickness(0, 0, 8, 0),
            Background = new SolidColorBrush(Color.FromRgb(43, 51, 63)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0)
        };
        openPortal.Click += (_, _) =>
        {
            try
            {
                System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(
                    "https://console.curseforge.com/#/api-keys") { UseShellExecute = true });
            }
            catch (Exception ex)
            {
                MessageBox.Show(ex.Message, "BL-Launcher", MessageBoxButton.OK, MessageBoxImage.Warning);
            }
        };
        buttons.Children.Add(openPortal);

        var cancel = new Button
        {
            Content = "ОТМЕНА",
            Height = 36,
            Padding = new Thickness(14, 0, 14, 0),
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
            if (string.IsNullOrWhiteSpace(password.Password) || password.Password.Trim().Length < 12)
            {
                MessageBox.Show("Введи действующий API-ключ CurseForge.", "BL-Launcher",
                    MessageBoxButton.OK, MessageBoxImage.Information);
                return;
            }

            var key = password.Password.Trim();
            if (remember.IsChecked == true)
            {
                var encrypted = ProtectedData.Protect(
                    Encoding.UTF8.GetBytes(key), null, DataProtectionScope.CurrentUser);
                _profile.CurseForgeApiKeyProtected = Convert.ToBase64String(encrypted);
            }
            else
            {
                _profile.CurseForgeApiKeyProtected = string.Empty;
            }

            SaveSettings();
            dialog.Tag = key;
            dialog.DialogResult = true;
        };
        buttons.Children.Add(save);
        content.Children.Add(buttons);
        dialog.Content = content;

        return dialog.ShowDialog() == true ? dialog.Tag as string : null;
    }

    private void ConfigureCurseForgeApiKeyButton_Click(object sender, RoutedEventArgs e)
    {
        var key = PromptForCurseForgeApiKey();
        if (!string.IsNullOrWhiteSpace(key))
            StatusText.Text = "API-ключ CurseForge сохранён в защищённом виде.";
        else
            StatusText.Text = "Изменение API-ключа CurseForge отменено.";
    }

    private async void ImportCurseForgePackButton_Click(object sender, RoutedEventArgs e)
    {
        var dialog = new OpenFileDialog
        {
            Title = "Выбери CurseForge-модпак",
            Filter = "CurseForge Modpack (*.zip)|*.zip",
            Multiselect = false,
            CheckFileExists = true
        };
        if (dialog.ShowDialog(this) != true) return;

        var apiKey = GetCurseForgeApiKey();
        if (string.IsNullOrWhiteSpace(apiKey)) return;
        await ImportCurseForgePackAsync(dialog.FileName, apiKey);
    }

    private async Task ImportCurseForgePackAsync(string archivePath, string apiKey)
    {
        if (_busy) return;

        var previousGameDirectory = _gameDir;
        var previousVersion = _savedVersion;
        var previousLauncher = _launcher;
        string? createdProfilePath = null;
        var importCompleted = false;

        _busy = true;
        _installCts = new CancellationTokenSource();
        LaunchButton.IsEnabled = false;
        CancelDownloadButton.IsEnabled = true;
        RefreshButton.IsEnabled = false;
        AuthButton.IsEnabled = false;
        DownloadProgress.Value = 0;

        try
        {
            using var archive = ZipFile.OpenRead(archivePath);
            if (archive.Entries.Count > 50000)
                throw new InvalidDataException("В архиве слишком много элементов (лимит 50 000).");

            var manifestEntry = archive.GetEntry("manifest.json")
                ?? throw new InvalidDataException("В архиве отсутствует manifest.json. Это не CurseForge-модпак.");

            using var manifestStream = manifestEntry.Open();
            using var manifest = await JsonDocument.ParseAsync(
                manifestStream, cancellationToken: _installCts.Token);
            var root = manifest.RootElement;

            var packName = root.TryGetProperty("name", out var nameElement)
                ? nameElement.GetString() ?? "CurseForge pack"
                : "CurseForge pack";
            if (!root.TryGetProperty("minecraft", out var minecraft))
                throw new InvalidDataException("В manifest.json отсутствует блок minecraft.");

            var gameVersion = minecraft.TryGetProperty("version", out var versionElement)
                ? versionElement.GetString()
                : null;
            if (string.IsNullOrWhiteSpace(gameVersion) ||
                !Regex.IsMatch(gameVersion, "^[0-9A-Za-z._-]{1,64}$"))
                throw new InvalidDataException("В CurseForge-манифесте указана недопустимая версия Minecraft.");

            string? loaderId = null;
            string? loaderVersion = null;
            if (minecraft.TryGetProperty("modLoaders", out var loaderArray) &&
                loaderArray.ValueKind == JsonValueKind.Array)
            {
                var loaderItems = loaderArray.EnumerateArray().ToList();
                var selectedLoader = loaderItems.FirstOrDefault(item =>
                    item.TryGetProperty("primary", out var primary) &&
                    primary.ValueKind == JsonValueKind.True);
                if (selectedLoader.ValueKind != JsonValueKind.Object)
                    selectedLoader = loaderItems.FirstOrDefault();

                if (selectedLoader.ValueKind == JsonValueKind.Object &&
                    selectedLoader.TryGetProperty("id", out var loaderElement))
                {
                    var loaderValue = loaderElement.GetString();
                    var separator = loaderValue?.IndexOf('-') ?? -1;
                    if (separator <= 0 || separator >= loaderValue!.Length - 1)
                        throw new InvalidDataException("В манифесте указана неизвестная версия загрузчика.");

                    loaderId = loaderValue[..separator].ToLowerInvariant();
                    loaderVersion = loaderValue[(separator + 1)..];
                    if (!Regex.IsMatch(loaderVersion, "^[0-9A-Za-z._-]{1,64}$"))
                        throw new InvalidDataException("В манифесте указана недопустимая версия загрузчика.");

                    if (loaderId is not ("fabric" or "quilt" or "forge" or "neoforge"))
                        throw new NotSupportedException("Загрузчик " + loaderId + " пока не поддерживается.");
                }
            }

            var overridesFolder = root.TryGetProperty("overrides", out var overridesElement)
                ? overridesElement.GetString() ?? "overrides"
                : "overrides";
            overridesFolder = overridesFolder.Trim('/', '\\');
            if (!Regex.IsMatch(overridesFolder, "^[A-Za-z0-9._-]{1,64}$") ||
                overridesFolder is "." or "..")
                throw new InvalidDataException("В манифесте указана недопустимая папка overrides.");

            var files = root.GetProperty("files");
            if (files.ValueKind != JsonValueKind.Array)
                throw new InvalidDataException("Поле files в CurseForge-манифесте должно быть массивом.");
            var packFiles = files.EnumerateArray().ToList();
            if (packFiles.Count > 2000)
                throw new InvalidDataException("В модпаке слишком много зависимостей (лимит 2 000 файлов).");

            var cleanName = Regex.Replace(packName, @"[^\p{L}\p{N} _.-]", "_").Trim(' ', '.');
            if (string.IsNullOrWhiteSpace(cleanName)) cleanName = "CurseForge pack";
            var instancesRoot = Path.Combine(_minecraftRoot, "instances");
            Directory.CreateDirectory(instancesRoot);
            var targetDir = Path.Combine(instancesRoot, cleanName);
            var suffix = 2;
            while (Directory.Exists(targetDir))
            {
                targetDir = Path.Combine(instancesRoot, cleanName + " (" + suffix + ")");
                suffix++;
            }
            Directory.CreateDirectory(targetDir);
            createdProfilePath = targetDir;
            EnsureGameDirectories();

            var archiveTarget = Path.Combine(_minecraftRoot, "modpacks", Path.GetFileName(archivePath));
            if (File.Exists(archiveTarget))
            {
                archiveTarget = Path.Combine(
                    _minecraftRoot, "modpacks",
                    Path.GetFileNameWithoutExtension(archivePath) + " (" +
                    DateTime.Now.ToString("yyyyMMdd-HHmmss") + ")" + Path.GetExtension(archivePath));
            }
            File.Copy(archivePath, archiveTarget);

            ExtractPackOverrides(
                archive, overridesFolder + "/", targetDir, _installCts.Token);

            using var http = new HttpClient { Timeout = TimeSpan.FromMinutes(3) };
            http.DefaultRequestHeaders.UserAgent.ParseAdd("BL-Launcher/1.0");
            http.DefaultRequestHeaders.Remove("x-api-key");
            http.DefaultRequestHeaders.Add("x-api-key", apiKey);

            var requiredFiles = packFiles.Where(item =>
                !item.TryGetProperty("required", out var required) ||
                required.ValueKind != JsonValueKind.False).ToList();

            long totalBytes = 0;
            var completed = 0;
            foreach (var item in requiredFiles)
            {
                _installCts.Token.ThrowIfCancellationRequested();
                if (!item.TryGetProperty("projectID", out var projectElement) ||
                    !projectElement.TryGetInt32(out var projectId) || projectId <= 0 ||
                    !item.TryGetProperty("fileID", out var fileElement) ||
                    !fileElement.TryGetInt32(out var fileId) || fileId <= 0)
                    throw new InvalidDataException("CurseForge-манифест содержит некорректный projectID или fileID.");

                var fileInfo = await ResolveCurseForgeFileAsync(
                    http, projectId, fileId, apiKey, _installCts.Token);
                if (fileInfo.FileLength < 0 || fileInfo.FileLength > 2L * 1024 * 1024 * 1024)
                    throw new InvalidDataException("Размер файла " + fileInfo.FileName + " превышает лимит 2 ГБ.");

                totalBytes = checked(totalBytes + fileInfo.FileLength);
                if (totalBytes > 20L * 1024 * 1024 * 1024)
                    throw new InvalidDataException("Общий размер файлов модпака превышает лимит 20 ГБ.");

                var safeFileName = Path.GetFileName(fileInfo.FileName);
                if (string.IsNullOrWhiteSpace(safeFileName) ||
                    safeFileName is "." or ".." ||
                    safeFileName.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0 ||
                    safeFileName.Contains('/') || safeFileName.Contains('\\'))
                    throw new InvalidDataException("CurseForge API вернул недопустимое имя файла.");

                var destination = Path.Combine(targetDir, "mods", safeFileName);
                Directory.CreateDirectory(Path.GetDirectoryName(destination)!);

                await DownloadModrinthFileAsync(
                    http,
                    new[] { fileInfo.DownloadUrl },
                    destination,
                    fileInfo.FileLength,
                    fileInfo.Sha1,
                    _installCts.Token,
                    (downloaded, total) =>
                    {
                        var downloadedMb = downloaded / (1024d * 1024d);
                        var totalMb = total > 0 ? total / (1024d * 1024d) : 0;
                        StatusText.Text = totalMb > 0
                            ? $"CurseForge: {safeFileName} — {downloadedMb:0.0} / {totalMb:0.0} МБ"
                            : $"CurseForge: {safeFileName} — {downloadedMb:0.0} МБ";
                    });

                completed++;
                DownloadProgress.Value = requiredFiles.Count == 0
                    ? 0
                    : completed * 100.0 / requiredFiles.Count;
                StatusText.Text = $"CurseForge «{packName}»: файлы {completed}/{requiredFiles.Count}";
            }

            var packLauncher = new MinecraftLauncher(new MinecraftPath(targetDir));
            packLauncher.FileProgressChanged += Launcher_FileProgressChanged;
            packLauncher.ByteProgressChanged += Launcher_ByteProgressChanged;
            string launchVersion;
            try
            {
                StatusText.Text = $"Подготавливаем Minecraft {gameVersion}...";
                await packLauncher.InstallAsync(gameVersion, _installCts.Token);

                if (loaderId == "fabric")
                    launchVersion = await new FabricInstaller(http).Install(
                        gameVersion, loaderVersion!, packLauncher.MinecraftPath);
                else if (loaderId == "quilt")
                    launchVersion = await new QuiltInstaller(http).Install(
                        gameVersion, loaderVersion!, packLauncher.MinecraftPath);
                else if (loaderId == "forge")
                    launchVersion = await InstallModLoaderFromInstallerJarAsync(
                        packLauncher, http, targetDir, gameVersion, "forge", loaderVersion!, _installCts.Token);
                else if (loaderId == "neoforge")
                    launchVersion = await InstallModLoaderFromInstallerJarAsync(
                        packLauncher, http, targetDir, gameVersion, "neoforge", loaderVersion!, _installCts.Token);
                else
                    launchVersion = gameVersion;

                await packLauncher.InstallAsync(launchVersion, _installCts.Token);
            }
            finally
            {
                packLauncher.FileProgressChanged -= Launcher_FileProgressChanged;
                packLauncher.ByteProgressChanged -= Launcher_ByteProgressChanged;
            }

            _launcher = packLauncher;
            _gameDir = targetDir;
            _savedVersion = launchVersion;
            _profile.SelectedGameDirectory = targetDir;
            _profile.Version = launchVersion;
            _profile.InstanceVersions[targetDir] = launchVersion;
            VersionBox.SelectedIndex = -1;
            SaveSettings();

            File.WriteAllText(
                Path.Combine(targetDir, "bl-launcher-instance.json"),
                JsonSerializer.Serialize(new
                {
                    name = packName,
                    source = "CurseForge",
                    minecraft = gameVersion,
                    loader = loaderId ?? "vanilla",
                    loaderVersion,
                    importedAtUtc = DateTimeOffset.UtcNow
                }, new JsonSerializerOptions { WriteIndented = true }),
                new UTF8Encoding(false));

            importCompleted = true;
            StatusText.Text = $"CurseForge-модпак «{packName}» установлен. Профиль: {Path.GetFileName(targetDir)}.";
            DownloadProgress.Value = 100;
            await InitializeLauncherAsync();
            ShowPage("content");
        }
        catch (OperationCanceledException)
        {
            StatusText.Text = "Импорт CurseForge отменён. Временный профиль удалён.";
            DownloadProgress.Value = 0;
        }
        catch (Exception ex)
        {
            SaveDiagnostic("CurseForge import", ex);
            StatusText.Text = "Не удалось импортировать CurseForge-модпак.";
            MessageBox.Show(ex.Message, "BL-Launcher — импорт CurseForge",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
        finally
        {
            if (!importCompleted && !string.IsNullOrWhiteSpace(createdProfilePath))
            {
                try
                {
                    if (Directory.Exists(createdProfilePath))
                        Directory.Delete(createdProfilePath, true);
                    _launcher = previousLauncher ?? new MinecraftLauncher(new MinecraftPath(previousGameDirectory));
                    _gameDir = previousGameDirectory;
                    _savedVersion = previousVersion;
                    _profile.SelectedGameDirectory = previousGameDirectory;
                    _profile.Version = previousVersion;
                    SaveSettings();
                }
                catch (Exception cleanupError)
                {
                    SaveDiagnostic("CurseForge profile cleanup", cleanupError);
                }
            }

            _installCts?.Dispose();
            _installCts = null;
            LaunchButton.IsEnabled = true;
            CancelDownloadButton.IsEnabled = false;
            RefreshButton.IsEnabled = true;
            AuthButton.IsEnabled = true;
            _busy = false;
        }
    }

    private static async Task<CurseForgeFileInfo> ResolveCurseForgeFileAsync(
        HttpClient http,
        int projectId,
        int fileId,
        string apiKey,
        CancellationToken token)
    {
        using var request = new HttpRequestMessage(
            HttpMethod.Get,
            $"https://api.curseforge.com/v1/mods/{projectId}/files/{fileId}");
        request.Headers.Add("x-api-key", apiKey);
        request.Headers.Accept.ParseAdd("application/json");

        using var response = await http.SendAsync(request, token);
        if (response.StatusCode == HttpStatusCode.Unauthorized)
            throw new InvalidOperationException(
                "CurseForge отклонил API-ключ (401). Проверь ключ в настройках импорта CurseForge.");
        if (response.StatusCode == HttpStatusCode.Forbidden)
            throw new InvalidOperationException(
                "CurseForge запретил доступ к файлу (403). Проверь доступ API-ключа к этому проекту.");
        if (response.StatusCode == HttpStatusCode.NotFound)
            throw new InvalidOperationException(
                $"CurseForge не нашёл файл {fileId} проекта {projectId} (404). Возможно, файл удалён.");
        if (response.StatusCode == (HttpStatusCode)429)
            throw new InvalidOperationException(
                "CurseForge временно ограничил запросы (429). Повтори импорт позже.");
        response.EnsureSuccessStatusCode();

        using var document = JsonDocument.Parse(await response.Content.ReadAsStringAsync(token));
        var data = document.RootElement.GetProperty("data");
        var fileName = data.TryGetProperty("fileName", out var fileNameElement)
            ? fileNameElement.GetString()
            : null;
        if (string.IsNullOrWhiteSpace(fileName))
            fileName = $"curseforge-{projectId}-{fileId}.jar";

        var fileLength = data.TryGetProperty("fileLength", out var lengthElement) &&
                         lengthElement.TryGetInt64(out var length)
            ? length
            : -1L;

        string? sha1 = null;
        if (data.TryGetProperty("hashes", out var hashes) &&
            hashes.ValueKind == JsonValueKind.Array)
        {
            foreach (var hash in hashes.EnumerateArray())
            {
                if (hash.TryGetProperty("algo", out var algorithm) &&
                    algorithm.TryGetInt32(out var algorithmId) &&
                    algorithmId == 1 &&
                    hash.TryGetProperty("value", out var hashValue))
                {
                    sha1 = hashValue.GetString();
                    break;
                }
            }
        }

        var downloadUrl = data.TryGetProperty("downloadUrl", out var urlElement)
            ? urlElement.GetString()
            : null;
        if (string.IsNullOrWhiteSpace(downloadUrl))
        {
            using var urlRequest = new HttpRequestMessage(
                HttpMethod.Get,
                $"https://api.curseforge.com/v1/mods/{projectId}/files/{fileId}/download-url");
            urlRequest.Headers.Add("x-api-key", apiKey);
            urlRequest.Headers.Accept.ParseAdd("application/json");
            using var urlResponse = await http.SendAsync(urlRequest, token);
            if (urlResponse.StatusCode == HttpStatusCode.Unauthorized)
                throw new InvalidOperationException("CurseForge отклонил API-ключ при получении ссылки на файл.");
            urlResponse.EnsureSuccessStatusCode();
            using var urlDocument = JsonDocument.Parse(await urlResponse.Content.ReadAsStringAsync(token));
            downloadUrl = urlDocument.RootElement.GetProperty("data").GetString();
        }

        if (!Uri.TryCreate(downloadUrl, UriKind.Absolute, out var uri) ||
            !string.Equals(uri.Scheme, Uri.UriSchemeHttps, StringComparison.OrdinalIgnoreCase) ||
            !(uri.Host.Equals("forgecdn.net", StringComparison.OrdinalIgnoreCase) ||
              uri.Host.EndsWith(".forgecdn.net", StringComparison.OrdinalIgnoreCase)))
            throw new InvalidDataException("CurseForge API вернул недопустимый адрес загрузки.");

        if (!string.IsNullOrWhiteSpace(sha1) &&
            !Regex.IsMatch(sha1, "^[a-fA-F0-9]{40}$"))
            throw new InvalidDataException("CurseForge API вернул некорректную SHA-1-сумму.");

        return new CurseForgeFileInfo(fileName, fileLength, sha1, uri.AbsoluteUri);
    }
}
