using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Linq;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;

namespace BountyLauncher;

internal sealed record CurseForgeModpackSearchResult(
    int Id,
    string Name,
    string Summary,
    string WebsiteUrl,
    int LatestFileId,
    string LatestFileName);

internal sealed record CurseForgeFileInfo(
    string FileName,
    long FileLength,
    string? Sha1,
    string? Md5);

internal sealed class CurseForgeApiClient
{
    private const string ApiRoot = "https://api.curseforge.com/v1";
    private readonly HttpClient _http;

    public CurseForgeApiClient(HttpClient http)
    {
        _http = http;
    }

    public async Task<IReadOnlyList<CurseForgeModpackSearchResult>> SearchModpacksAsync(
        string apiKey,
        string searchText,
        CancellationToken token)
    {
        var query = ApiRoot + "/mods/search?gameId=432&classId=4471&pageSize=20&index=0&sortField=2&sortOrder=desc";
        if (!string.IsNullOrWhiteSpace(searchText))
            query += "&searchFilter=" + Uri.EscapeDataString(searchText.Trim());

        using var request = CreateApiRequest(HttpMethod.Get, query, apiKey);
        using var response = await _http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, token);
        await EnsureApiSuccessAsync(response, token);
        using var document = JsonDocument.Parse(await response.Content.ReadAsStringAsync(token));
        var data = document.RootElement.GetProperty("data");
        var results = new List<CurseForgeModpackSearchResult>();

        foreach (var mod in data.EnumerateArray())
        {
            token.ThrowIfCancellationRequested();
            var id = mod.GetProperty("id").GetInt32();
            var name = mod.TryGetProperty("name", out var nameElement) ? nameElement.GetString() ?? "CurseForge pack" : "CurseForge pack";
            var summary = mod.TryGetProperty("summary", out var summaryElement) ? summaryElement.GetString() ?? string.Empty : string.Empty;
            var website = mod.TryGetProperty("links", out var links) && links.TryGetProperty("websiteUrl", out var websiteElement)
                ? websiteElement.GetString() ?? string.Empty
                : string.Empty;

            var fileId = 0;
            var fileName = string.Empty;
            if (mod.TryGetProperty("latestFiles", out var latestFiles) && latestFiles.ValueKind == JsonValueKind.Array)
            {
                foreach (var file in latestFiles.EnumerateArray())
                {
                    var candidateName = file.TryGetProperty("fileName", out var candidateNameElement)
                        ? candidateNameElement.GetString() ?? string.Empty
                        : string.Empty;
                    if (!candidateName.EndsWith(".zip", StringComparison.OrdinalIgnoreCase))
                        continue;
                    if (file.TryGetProperty("id", out var fileIdElement) && fileIdElement.TryGetInt32(out var parsedId))
                    {
                        fileId = parsedId;
                        fileName = candidateName;
                        break;
                    }
                }
            }

            if (fileId == 0 && mod.TryGetProperty("latestFilesIndexes", out var indexes) &&
                indexes.ValueKind == JsonValueKind.Array)
            {
                var latest = indexes.EnumerateArray().FirstOrDefault();
                if (latest.ValueKind == JsonValueKind.Object &&
                    latest.TryGetProperty("fileId", out var fileIdElement) &&
                    fileIdElement.TryGetInt32(out var parsedId))
                    fileId = parsedId;
            }

            results.Add(new CurseForgeModpackSearchResult(id, name, summary, website, fileId, fileName));
        }
        return results;
    }

    public async Task<CurseForgeFileInfo> GetFileInfoAsync(
        string apiKey, int modId, int fileId, CancellationToken token)
    {
        using var request = CreateApiRequest(HttpMethod.Get,
            ApiRoot + $"/mods/{modId}/files/{fileId}", apiKey);
        using var response = await _http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, token);
        await EnsureApiSuccessAsync(response, token);
        using var document = JsonDocument.Parse(await response.Content.ReadAsStringAsync(token));
        var data = document.RootElement.GetProperty("data");
        var name = data.GetProperty("fileName").GetString() ?? fileId + ".zip";
        var length = data.TryGetProperty("fileLength", out var lengthElement) && lengthElement.TryGetInt64(out var parsedLength)
            ? parsedLength
            : 0L;
        string? sha1 = null;
        string? md5 = null;

        if (data.TryGetProperty("hashes", out var hashes) && hashes.ValueKind == JsonValueKind.Array)
        {
            foreach (var hash in hashes.EnumerateArray())
            {
                var value = hash.TryGetProperty("value", out var valueElement) ? valueElement.GetString() : null;
                var algorithm = hash.TryGetProperty("algo", out var algoElement) && algoElement.TryGetInt32(out var parsedAlgo)
                    ? parsedAlgo
                    : 0;
                if (algorithm == 1) sha1 = value;
                else if (algorithm == 2) md5 = value;
            }
        }

        return new CurseForgeFileInfo(name, length, sha1, md5);
    }

    public async Task<string> GetDownloadUrlAsync(
        string apiKey, int modId, int fileId, CancellationToken token)
    {
        using var request = CreateApiRequest(HttpMethod.Get,
            ApiRoot + $"/mods/{modId}/files/{fileId}/download-url", apiKey);
        using var response = await _http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, token);
        await EnsureApiSuccessAsync(response, token);
        using var document = JsonDocument.Parse(await response.Content.ReadAsStringAsync(token));
        var url = document.RootElement.GetProperty("data").GetString();
        if (string.IsNullOrWhiteSpace(url))
            throw new InvalidOperationException("CurseForge не выдал прямую ссылку. Автор проекта мог запретить распространение этого файла.");
        return ValidateDownloadUrl(url);
    }

    public async Task DownloadFileAsync(
        string apiKey,
        string url,
        string destination,
        CurseForgeFileInfo info,
        CancellationToken token,
        Action<long, long>? progress = null)
    {
        var safeUrl = ValidateDownloadUrl(url);
        using var request = new HttpRequestMessage(HttpMethod.Get, safeUrl);
        if (IsCurseForgeCdn(safeUrl))
            request.Headers.TryAddWithoutValidation("x-api-key", apiKey);

        using var response = await _http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, token);
        response.EnsureSuccessStatusCode();
        Directory.CreateDirectory(Path.GetDirectoryName(destination)!);
        var temporary = destination + ".part";
        try
        {
            using var source = await response.Content.ReadAsStreamAsync(token);
            await using var target = new FileStream(temporary, FileMode.Create, FileAccess.Write, FileShare.None,
                65536, FileOptions.Asynchronous | FileOptions.SequentialScan);
            using var sha1 = IncrementalHash.CreateHash(HashAlgorithmName.SHA1);
            using var md5 = IncrementalHash.CreateHash(HashAlgorithmName.MD5);
            var buffer = new byte[65536];
            long received = 0;
            var total = response.Content.Headers.ContentLength ?? info.FileLength;
            int read;
            while ((read = await source.ReadAsync(buffer.AsMemory(0, buffer.Length), token)) > 0)
            {
                token.ThrowIfCancellationRequested();
                sha1.AppendData(buffer, 0, read);
                md5.AppendData(buffer, 0, read);
                await target.WriteAsync(buffer.AsMemory(0, read), token);
                received += read;
                progress?.Invoke(received, total);
            }
            await target.FlushAsync(token);

            if (info.FileLength > 0 && received != info.FileLength)
                throw new InvalidDataException("Размер загруженного CurseForge-файла не совпадает с API.");
            if (!string.IsNullOrWhiteSpace(info.Sha1) &&
                !string.Equals(Convert.ToHexString(sha1.GetHashAndReset()), info.Sha1, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Проверка SHA-1 CurseForge не пройдена.");
            if (!string.IsNullOrWhiteSpace(info.Md5) &&
                !string.Equals(Convert.ToHexString(md5.GetHashAndReset()), info.Md5, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Проверка MD5 CurseForge не пройдена.");

            File.Move(temporary, destination, true);
        }
        catch
        {
            try { if (File.Exists(temporary)) File.Delete(temporary); } catch { }
            throw;
        }
    }

    private static HttpRequestMessage CreateApiRequest(HttpMethod method, string url, string apiKey)
    {
        if (string.IsNullOrWhiteSpace(apiKey))
            throw new InvalidOperationException("Сначала сохрани собственный CurseForge API key.");
        var request = new HttpRequestMessage(method, url);
        request.Headers.TryAddWithoutValidation("x-api-key", apiKey.Trim());
        request.Headers.TryAddWithoutValidation("Accept", "application/json");
        request.Headers.TryAddWithoutValidation("User-Agent", "BL-Launcher/1.0");
        return request;
    }

    private static async Task EnsureApiSuccessAsync(HttpResponseMessage response, CancellationToken token)
    {
        if (response.IsSuccessStatusCode) return;
        var body = await response.Content.ReadAsStringAsync(token);
        var reason = response.StatusCode switch
        {
            HttpStatusCode.Forbidden or HttpStatusCode.Unauthorized => "CurseForge отклонил API key. Проверь ключ в Console CurseForge.",
            HttpStatusCode.NotFound => "CurseForge не нашёл указанный проект или файл.",
            HttpStatusCode.TooManyRequests => "CurseForge временно ограничил частоту запросов. Повтори позже.",
            _ => "Ошибка CurseForge API: " + (int)response.StatusCode
        };
        throw new HttpRequestException(reason + (string.IsNullOrWhiteSpace(body) ? string.Empty : " " + body[..Math.Min(body.Length, 300)]));
    }

    private static string ValidateDownloadUrl(string url)
    {
        if (!Uri.TryCreate(url, UriKind.Absolute, out var uri) ||
            uri.Scheme != Uri.UriSchemeHttps ||
            !(IsCurseForgeCdn(uri) ||
              uri.Host.Equals("curseforge.com", StringComparison.OrdinalIgnoreCase) ||
              uri.Host.EndsWith(".curseforge.com", StringComparison.OrdinalIgnoreCase)))
            throw new InvalidDataException("CurseForge вернул неподдерживаемый или небезопасный адрес загрузки.");
        return uri.AbsoluteUri;
    }

    private static bool IsCurseForgeCdn(string url) =>
        Uri.TryCreate(url, UriKind.Absolute, out var uri) && IsCurseForgeCdn(uri);

    private static bool IsCurseForgeCdn(Uri uri) =>
        uri.Host.Equals("forgecdn.net", StringComparison.OrdinalIgnoreCase) ||
        uri.Host.EndsWith(".forgecdn.net", StringComparison.OrdinalIgnoreCase);
}
