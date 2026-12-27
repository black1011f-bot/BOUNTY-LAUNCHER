using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

namespace BountyLauncher;

public partial class MainWindow
{
    private sealed record CurseForgeCatalogEntry(
        int Id,
        string Name,
        string Summary,
        string Author,
        long Downloads,
        int MainFileId,
        int PreferredFileId,
        string? WebsiteUrl);

    private async void BrowseCurseForgeModpacksButton_Click(object sender, RoutedEventArgs e)
    {
        var apiKey = GetCurseForgeApiKey();
        if (string.IsNullOrWhiteSpace(apiKey))
            return;

        var dialog = new Window
        {
            Title = "CurseForge — каталог модпаков",
            Width = 900,
            Height = 680,
            MinWidth = 720,
            MinHeight = 520,
            Owner = this,
            WindowStartupLocation = WindowStartupLocation.CenterOwner,
            Background = new SolidColorBrush(Color.FromRgb(14, 18, 24)),
            Foreground = Brushes.White,
            ShowInTaskbar = false
        };

        var root = new DockPanel { Margin = new Thickness(22) };
        var header = new StackPanel { Margin = new Thickness(0, 0, 0, 14) };
        header.Children.Add(new TextBlock
        {
            Text = "CURSEFORGE MODPACKS",
            FontSize = 21,
            FontWeight = FontWeights.Bold,
            Foreground = Brushes.White
        });
        header.Children.Add(new TextBlock
        {
            Text = "Каталог Minecraft • официальный CurseForge API • установка в отдельный профиль",
            FontSize = 11,
            Foreground = new SolidColorBrush(Color.FromRgb(157, 170, 188)),
            Margin = new Thickness(0, 4, 0, 0)
        });
        DockPanel.SetDock(header, Dock.Top);
        root.Children.Add(header);

        var footer = new StackPanel { Margin = new Thickness(0, 14, 0, 0) };
        var status = new TextBlock
        {
            Text = "Загрузи популярные модпаки или найди нужный по названию.",
            Foreground = new SolidColorBrush(Color.FromRgb(160, 173, 190)),
            TextWrapping = TextWrapping.Wrap,
            Margin = new Thickness(0, 0, 0, 10)
        };
        footer.Children.Add(status);

        var results = new ListBox
        {
            Background = new SolidColorBrush(Color.FromRgb(20, 26, 34)),
            Foreground = Brushes.White,
            BorderBrush = new SolidColorBrush(Color.FromRgb(48, 60, 76)),
            BorderThickness = new Thickness(1),
            Padding = new Thickness(5),
            HorizontalContentAlignment = HorizontalAlignment.Stretch
        };

        var footerButtons = new StackPanel
        {
            Orientation = Orientation.Horizontal,
            HorizontalAlignment = HorizontalAlignment.Right
        };
        var openPage = new Button
        {
            Content = "СТРАНИЦА CURSEFORGE",
            Height = 38,
            Padding = new Thickness(14, 0, 14, 0),
            Margin = new Thickness(0, 0, 8, 0),
            Background = new SolidColorBrush(Color.FromRgb(39, 48, 61)),
            Foreground = Brushes.White,
            BorderThickness = new Thickness(0)
        };
        openPage.Click += (_, _) =>
        {
            if (results.SelectedItem is ListBoxItem selected &&
                selected.Tag is CurseForgeCatalogEntry project &&
                TryGetCurseForgeWebsiteUri(project.WebsiteUrl, out var website))
            {
                try
                {
                    System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(
                        website.AbsoluteUri) { UseShellExecute = true });
                }
                catch (Exception ex)
                {
                    MessageBox.Show(ex.Message, "BL-Launcher", MessageBoxButton.OK, MessageBoxImage.Warning);
                }
            }
        };
        footerButtons.Children.Add(openPage);

        var install = new Button
        {
            Content = "УСТАНОВИТЬ В BL-LAUNCHER",
            Height = 38,
            Padding = new Thickness(16, 0, 16, 0),
            Background = new SolidColorBrush(Color.FromRgb(235, 239, 244)),
            Foreground = new SolidColorBrush(Color.FromRgb(17, 21, 27)),
            BorderThickness = new Thickness(0),
            FontWeight = FontWeights.Bold
        };
        install.Click += async (_, _) =>
        {
            if (results.SelectedItem is not ListBoxItem selected ||
                selected.Tag is not CurseForgeCatalogEntry project)
            {
                status.Text = "Сначала выбери модпак из списка.";
                return;
            }

            dialog.Close();
            await DownloadAndImportCurseForgeProjectAsync(project, apiKey);
        };
        footerButtons.Children.Add(install);
        footer.Children.Add(footerButtons);
        DockPanel.SetDock(footer, Dock.Bottom);
        root.Children.Add(footer);

        var searchPanel = new DockPanel { Margin = new Thickness(0, 0, 0, 12) };
        var searchButton = new Button
        {
            Content = "НАЙТИ",
            Width = 108,
            Height = 40,
            Margin = new Thickness(8, 0, 0, 0),
            Background = new SolidColorBrush(Color.FromRgb(235, 239, 244)),
            Foreground = new SolidColorBrush(Color.FromRgb(17, 21, 27)),
            BorderThickness = new Thickness(0),
            FontWeight = FontWeights.Bold
        };
        var searchBox = new TextBox
        {
            Height = 40,
            Padding = new Thickness(11, 8, 11, 8),
            FontSize = 13,
            VerticalContentAlignment = VerticalAlignment.Center,
            Background = new SolidColorBrush(Color.FromRgb(29, 37, 48)),
            Foreground = Brushes.White,
            BorderBrush = new SolidColorBrush(Color.FromRgb(65, 77, 94)),
            ToolTip = "Название модпака или автора"
        };
        DockPanel.SetDock(searchButton, Dock.Right);
        searchPanel.Children.Add(searchButton);
        searchPanel.Children.Add(searchBox);
        DockPanel.SetDock(searchPanel, Dock.Top);
        root.Children.Add(searchPanel);

        root.Children.Add(results);
        dialog.Content = root;

        var searchCts = new CancellationTokenSource();
        dialog.Closed += (_, _) => searchCts.Cancel();

        async Task SearchAsync()
        {
            if (searchButton.IsEnabled == false)
                return;

            searchButton.IsEnabled = false;
            install.IsEnabled = false;
            openPage.IsEnabled = false;
            results.Items.Clear();
            status.Text = "Ищем модпаки в CurseForge…";

            try
            {
                using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(35) };
                http.DefaultRequestHeaders.UserAgent.ParseAdd("BL-Launcher/1.0");
                var projects = await SearchCurseForgeModpacksAsync(
                    http, apiKey, searchBox.Text.Trim(), 0, searchCts.Token);

                foreach (var project in projects)
                {
                    var itemPanel = new StackPanel { Margin = new Thickness(8, 7, 8, 7) };
                    itemPanel.Children.Add(new TextBlock
                    {
                        Text = project.Name,
                        FontSize = 14,
                        FontWeight = FontWeights.SemiBold,
                        Foreground = Brushes.White,
                        TextWrapping = TextWrapping.Wrap
                    });
                    itemPanel.Children.Add(new TextBlock
                    {
                        Text = string.IsNullOrWhiteSpace(project.Summary)
                            ? "Описание отсутствует."
                            : project.Summary,
                        FontSize = 10,
                        Foreground = new SolidColorBrush(Color.FromRgb(171, 183, 199)),
                        TextWrapping = TextWrapping.Wrap,
                        Margin = new Thickness(0, 4, 0, 0),
                        MaxHeight = 34
                    });
                    itemPanel.Children.Add(new TextBlock
                    {
                        Text = $"Автор: {project.Author}    •    Загрузок: {project.Downloads:N0}",
                        FontSize = 10,
                        Foreground = new SolidColorBrush(Color.FromRgb(135, 151, 171)),
                        Margin = new Thickness(0, 5, 0, 0)
                    });

                    var item = new ListBoxItem
                    {
                        Content = itemPanel,
                        Tag = project,
                        Padding = new Thickness(2),
                        Background = new SolidColorBrush(Color.FromRgb(25, 32, 42)),
                        BorderBrush = new SolidColorBrush(Color.FromRgb(43, 53, 67)),
                        BorderThickness = new Thickness(0, 0, 0, 1),
                        Margin = new Thickness(0, 0, 0, 4)
                    };
                    results.Items.Add(item);
                }

                status.Text = projects.Count == 0
                    ? "Ничего не найдено. Измени запрос и попробуй снова."
                    : $"Найдено модпаков: {projects.Count}. Выбери один и нажми «УСТАНОВИТЬ В BL-LAUNCHER».";
                if (results.Items.Count > 0)
                    results.SelectedIndex = 0;
            }
            catch (OperationCanceledException)
            {
                status.Text = "Поиск отменён.";
            }
            catch (Exception ex)
            {
                SaveDiagnostic("CurseForge catalogue search", ex);
                status.Text = "Не удалось получить каталог CurseForge: " + ex.Message;
            }
            finally
            {
                searchButton.IsEnabled = true;
                install.IsEnabled = results.Items.Count > 0;
                openPage.IsEnabled = results.Items.Count > 0;
            }
        }

        searchButton.Click += async (_, _) => await SearchAsync();
        searchBox.KeyDown += async (_, args) =>
        {
            if (args.Key == System.Windows.Input.Key.Enter)
                await SearchAsync();
        };

        dialog.Loaded += async (_, _) => await SearchAsync();
        dialog.ShowDialog();
        searchCts.Dispose();
    }

    private static async Task<List<CurseForgeCatalogEntry>> SearchCurseForgeModpacksAsync(
        HttpClient http,
        string apiKey,
        string searchFilter,
        int index,
        CancellationToken token)
    {
        const int gameIdMinecraft = 432;
        const int classIdModpacks = 4471;
        const int pageSize = 50;

        if (index < 0 || index + pageSize > 10000)
            throw new ArgumentOutOfRangeException(nameof(index));

        var url =
            $"https://api.curseforge.com/v1/mods/search?gameId={gameIdMinecraft}" +
            $"&classId={classIdModpacks}&pageSize={pageSize}&index={index}" +
            "&sortField=2&sortOrder=desc";
        if (!string.IsNullOrWhiteSpace(searchFilter))
            url += "&searchFilter=" + Uri.EscapeDataString(searchFilter);

        using var request = new HttpRequestMessage(HttpMethod.Get, url);
        request.Headers.Add("x-api-key", apiKey);
        request.Headers.Accept.ParseAdd("application/json");

        using var response = await http.SendAsync(request, token);
        if (response.StatusCode == HttpStatusCode.Unauthorized ||
            response.StatusCode == HttpStatusCode.Forbidden)
            throw new InvalidOperationException(
                "CurseForge отклонил API-ключ. Для каталога нужен действующий ключ с доступом к API.");
        if (response.StatusCode == (HttpStatusCode)429)
            throw new InvalidOperationException(
                "CurseForge временно ограничил число запросов. Повтори поиск позже.");
        response.EnsureSuccessStatusCode();

        using var document = JsonDocument.Parse(await response.Content.ReadAsStringAsync(token));
        if (!document.RootElement.TryGetProperty("data", out var data) ||
            data.ValueKind != JsonValueKind.Array)
            throw new InvalidDataException("CurseForge вернул ответ каталога без массива data.");

        var projects = new List<CurseForgeCatalogEntry>();
        foreach (var mod in data.EnumerateArray())
        {
            if (!mod.TryGetProperty("id", out var idElement) ||
                !idElement.TryGetInt32(out var id) || id <= 0 ||
                !mod.TryGetProperty("name", out var nameElement))
                continue;

            var name = nameElement.GetString() ?? "CurseForge modpack";
            var summary = mod.TryGetProperty("summary", out var summaryElement)
                ? summaryElement.GetString() ?? string.Empty
                : string.Empty;
            var downloads = mod.TryGetProperty("downloadCount", out var downloadsElement) &&
                            downloadsElement.TryGetInt64(out var count)
                ? count
                : 0L;
            var author = "Неизвестный автор";
            if (mod.TryGetProperty("authors", out var authors) &&
                authors.ValueKind == JsonValueKind.Array &&
                authors.GetArrayLength() > 0 &&
                authors[0].TryGetProperty("name", out var authorName))
                author = authorName.GetString() ?? author;

            var mainFileId = mod.TryGetProperty("mainFileId", out var mainFileElement) &&
                             mainFileElement.TryGetInt32(out var mainId)
                ? mainId
                : 0;

            var preferredFileId = 0;
            if (mod.TryGetProperty("latestFiles", out var latestFiles) &&
                latestFiles.ValueKind == JsonValueKind.Array)
            {
                var files = latestFiles.EnumerateArray().ToList();
                var stableZip = files.FirstOrDefault(file =>
                    file.TryGetProperty("isAvailable", out var available) &&
                    available.ValueKind == JsonValueKind.True &&
                    file.TryGetProperty("releaseType", out var releaseType) &&
                    releaseType.TryGetInt32(out var release) && release == 1 &&
                    file.TryGetProperty("fileName", out var fileName) &&
                    (fileName.GetString()?.EndsWith(".zip", StringComparison.OrdinalIgnoreCase) ?? false));

                if (stableZip.ValueKind != JsonValueKind.Object)
                    stableZip = files.FirstOrDefault(file =>
                        file.TryGetProperty("isAvailable", out var available) &&
                        available.ValueKind == JsonValueKind.True &&
                        file.TryGetProperty("fileName", out var fileName) &&
                        (fileName.GetString()?.EndsWith(".zip", StringComparison.OrdinalIgnoreCase) ?? false));

                if (stableZip.ValueKind == JsonValueKind.Object &&
                    stableZip.TryGetProperty("id", out var fileIdElement))
                    fileIdElement.TryGetInt32(out preferredFileId);
            }

            var websiteUrl = string.Empty;
            if (mod.TryGetProperty("links", out var links) &&
                links.ValueKind == JsonValueKind.Object &&
                links.TryGetProperty("websiteUrl", out var websiteElement))
                websiteUrl = websiteElement.GetString() ?? string.Empty;

            projects.Add(new CurseForgeCatalogEntry(
                id, name, summary, author, downloads, mainFileId, preferredFileId, websiteUrl));
        }

        return projects;
    }

    private async Task DownloadAndImportCurseForgeProjectAsync(
        CurseForgeCatalogEntry project,
        string apiKey)
    {
        if (_busy)
            return;

        string? temporaryArchive = null;
        Exception? downloadFailure = null;

        _busy = true;
        _installCts = new CancellationTokenSource();
        LaunchButton.IsEnabled = false;
        CancelDownloadButton.IsEnabled = true;
        RefreshButton.IsEnabled = false;
        AuthButton.IsEnabled = false;
        DownloadProgress.Value = 0;

        try
        {
            using var http = new HttpClient { Timeout = TimeSpan.FromMinutes(5) };
            http.DefaultRequestHeaders.UserAgent.ParseAdd("BL-Launcher/1.0");

            var fileId = project.PreferredFileId > 0
                ? project.PreferredFileId
                : project.MainFileId;
            if (fileId <= 0)
                throw new InvalidDataException("CurseForge не указал доступный файл модпака.");

            var file = await ResolveCurseForgeFileAsync(
                http, project.Id, fileId, apiKey, _installCts.Token);
            if (!file.FileName.EndsWith(".zip", StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException(
                    "Основной файл проекта не является ZIP-модпаком. Выбери другой файл на странице CurseForge.");

            if (file.FileLength <= 0 || file.FileLength > 20L * 1024 * 1024 * 1024)
                throw new InvalidDataException("Размер архива модпака недопустим или превышает 20 ГБ.");

            var safeTempName = Guid.NewGuid().ToString("N") + ".zip";
            var tempDirectory = Path.Combine(ConfigFolder, "temp", "curseforge");
            Directory.CreateDirectory(tempDirectory);
            temporaryArchive = Path.Combine(tempDirectory, safeTempName);

            StatusText.Text = $"Загрузка CurseForge: {project.Name}";
            await DownloadModrinthFileAsync(
                http,
                new[] { file.DownloadUrl },
                temporaryArchive,
                file.FileLength,
                file.Sha1,
                _installCts.Token,
                (downloaded, total) =>
                {
                    var downloadedMb = downloaded / (1024d * 1024d);
                    var totalMb = total > 0 ? total / (1024d * 1024d) : 0;
                    StatusText.Text = totalMb > 0
                        ? $"CurseForge «{project.Name}»: {downloadedMb:0.0} / {totalMb:0.0} МБ"
                        : $"CurseForge «{project.Name}»: {downloadedMb:0.0} МБ";
                });

            StatusText.Text = $"Архив «{project.Name}» загружен. Устанавливаем…";
            DownloadProgress.Value = 100;
        }
        catch (OperationCanceledException)
        {
            downloadFailure = new OperationCanceledException("Загрузка CurseForge отменена.");
        }
        catch (Exception ex)
        {
            downloadFailure = ex;
            SaveDiagnostic("CurseForge catalogue download", ex);
        }
        finally
        {
            _installCts?.Dispose();
            _installCts = null;
            LaunchButton.IsEnabled = true;
            CancelDownloadButton.IsEnabled = false;
            RefreshButton.IsEnabled = true;
            AuthButton.IsEnabled = true;
            _busy = false;
        }

        if (downloadFailure is not null)
        {
            if (!string.IsNullOrWhiteSpace(temporaryArchive))
            {
                try { if (File.Exists(temporaryArchive)) File.Delete(temporaryArchive); } catch { }
            }

            StatusText.Text = downloadFailure is OperationCanceledException
                ? "Загрузка CurseForge отменена."
                : "Не удалось загрузить модпак CurseForge.";
            if (downloadFailure is not OperationCanceledException)
                MessageBox.Show(downloadFailure.Message, "BL-Launcher — CurseForge",
                    MessageBoxButton.OK, MessageBoxImage.Warning);
            return;
        }

        if (string.IsNullOrWhiteSpace(temporaryArchive) || !File.Exists(temporaryArchive))
        {
            StatusText.Text = "CurseForge не создал архив модпака.";
            return;
        }

        try
        {
            await ImportCurseForgePackAsync(temporaryArchive, apiKey);
        }
        finally
        {
            try
            {
                if (File.Exists(temporaryArchive))
                    File.Delete(temporaryArchive);
            }
            catch (Exception ex)
            {
                SaveDiagnostic("CurseForge temporary archive cleanup", ex);
            }
        }
    }

    private static bool TryGetCurseForgeWebsiteUri(string? value, out Uri uri)
    {
        uri = null!;
        if (!Uri.TryCreate(value, UriKind.Absolute, out var parsed) ||
            !string.Equals(parsed.Scheme, Uri.UriSchemeHttps, StringComparison.OrdinalIgnoreCase) ||
            !(parsed.Host.Equals("curseforge.com", StringComparison.OrdinalIgnoreCase) ||
              parsed.Host.EndsWith(".curseforge.com", StringComparison.OrdinalIgnoreCase)))
            return false;

        uri = parsed;
        return true;
    }
}
