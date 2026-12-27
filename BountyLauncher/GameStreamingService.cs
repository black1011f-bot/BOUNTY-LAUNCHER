using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Threading;
using System.Windows;

namespace BountyLauncher;

internal sealed record GameStreamingSettings(
    string FfmpegPath,
    string ServerUrl,
    string StreamKey,
    int Framerate,
    string Encoder,
    string VideoBitrate,
    bool CaptureSystemAudio);

internal sealed class GameStreamingService : IDisposable
{
    private readonly object _sync = new();
    private Process? _process;
    private string _statusText = "Трансляция не запущена";
    private string? _lastError;
    private bool _disposed;

    public event EventHandler? StateChanged;

    public bool IsStreaming
    {
        get { lock (_sync) return _process is { HasExited: false }; }
    }

    public string StatusText
    {
        get { lock (_sync) return _statusText; }
    }

    public string? LastError
    {
        get { lock (_sync) return _lastError; }
    }

    public void Start(IntPtr gameWindow, string windowTitle, GameStreamingSettings settings)
    {
        if (!OperatingSystem.IsWindowsVersionAtLeast(10, 0, 18362))
            throw new NotSupportedException("Захват игрового окна для трансляции требует Windows 10 версии 1903 или новее.");
        if (gameWindow == IntPtr.Zero || !IsWindow(gameWindow))
            throw new InvalidOperationException("Окно Minecraft не найдено. Дождись полной загрузки игры.");
        if (string.IsNullOrWhiteSpace(windowTitle))
            throw new InvalidOperationException("Не удалось определить заголовок окна Minecraft.");

        lock (_sync)
        {
            ObjectDisposedException.ThrowIf(_disposed, this);
            if (_process is { HasExited: false })
                throw new InvalidOperationException("Трансляция уже запущена.");
        }

        var ffmpeg = ResolveFfmpeg(settings.FfmpegPath);
        var target = BuildTargetUrl(settings.ServerUrl, settings.StreamKey);
        var fps = Math.Clamp(settings.Framerate, 24, 120);
        var encoder = NormalizeEncoder(settings.Encoder);
        var bitrate = NormalizeBitrate(settings.VideoBitrate);
        var startInfo = new ProcessStartInfo
        {
            FileName = ffmpeg,
            WorkingDirectory = Path.GetDirectoryName(ffmpeg)!,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true
        };

        Add(startInfo, "-hide_banner");
        Add(startInfo, "-loglevel");
        Add(startInfo, "warning");
        Add(startInfo, "-nostats");
        Add(startInfo, "-progress");
        Add(startInfo, "pipe:1");
        Add(startInfo, "-thread_queue_size");
        Add(startInfo, "512");
        Add(startInfo, "-f");
        Add(startInfo, "gdigrab");
        Add(startInfo, "-framerate");
        Add(startInfo, fps.ToString());
        Add(startInfo, "-draw_mouse");
        Add(startInfo, "1");
        Add(startInfo, "-i");
        Add(startInfo, "title=" + windowTitle);

        if (settings.CaptureSystemAudio)
        {
            Add(startInfo, "-thread_queue_size");
            Add(startInfo, "512");
            Add(startInfo, "-f");
            Add(startInfo, "wasapi");
            Add(startInfo, "-loopback");
            Add(startInfo, "1");
            Add(startInfo, "-i");
            Add(startInfo, "default");
            Add(startInfo, "-map");
            Add(startInfo, "0:v:0");
            Add(startInfo, "-map");
            Add(startInfo, "1:a:0");
            Add(startInfo, "-c:a");
            Add(startInfo, "aac");
            Add(startInfo, "-b:a");
            Add(startInfo, "160k");
        }
        else
        {
            Add(startInfo, "-map");
            Add(startInfo, "0:v:0");
            Add(startInfo, "-an");
        }

        Add(startInfo, "-vf");
        Add(startInfo, "scale=trunc(iw/2)*2:trunc(ih/2)*2");
        Add(startInfo, "-c:v");
        Add(startInfo, encoder);
        if (encoder == "libx264")
        {
            Add(startInfo, "-preset");
            Add(startInfo, "veryfast");
            Add(startInfo, "-tune");
            Add(startInfo, "zerolatency");
        }
        Add(startInfo, "-pix_fmt");
        Add(startInfo, "yuv420p");
        Add(startInfo, "-r");
        Add(startInfo, fps.ToString());
        Add(startInfo, "-b:v");
        Add(startInfo, bitrate);
        Add(startInfo, "-maxrate");
        Add(startInfo, bitrate);
        Add(startInfo, "-bufsize");
        Add(startInfo, ScaleBitrate(bitrate, 2));
        Add(startInfo, "-g");
        Add(startInfo, (fps * 2).ToString());
        Add(startInfo, "-f");
        Add(startInfo, "flv");
        Add(startInfo, target);

        var process = new Process { StartInfo = startInfo, EnableRaisingEvents = true };
        process.ErrorDataReceived += (_, args) => TrackFfmpegMessage(args.Data);
        process.OutputDataReceived += (_, args) => TrackFfmpegMessage(args.Data);
        process.Exited += (_, _) => HandleExit(process);

        lock (_sync)
        {
            if (_disposed)
                throw new ObjectDisposedException(nameof(GameStreamingService));
            _process = process;
            _lastError = null;
            _statusText = "Запускаем FFmpeg…";
        }

        try
        {
            if (!process.Start())
                throw new InvalidOperationException("FFmpeg не запустился.");
            process.BeginOutputReadLine();
            process.BeginErrorReadLine();
            lock (_sync)
                _statusText = "Подключаемся к RTMP-серверу…";
            StateChanged?.Invoke(this, EventArgs.Empty);
        }
        catch
        {
            lock (_sync)
            {
                if (ReferenceEquals(_process, process))
                    _process = null;
            }
            try { process.Dispose(); } catch { }
            throw;
        }
    }

    public void Stop()
    {
        Process? process;
        lock (_sync)
        {
            process = _process;
            if (process is null || process.HasExited) return;
            _statusText = "Завершаем трансляцию…";
        }
        StateChanged?.Invoke(this, EventArgs.Empty);

        try
        {
            process.StandardInput.WriteLine("q");
            process.StandardInput.Flush();
        }
        catch
        {
            try { process.Kill(true); } catch { }
        }
    }

    private void TrackFfmpegMessage(string? line)
    {
        if (string.IsNullOrWhiteSpace(line)) return;
        lock (_sync)
        {
            if (line.Contains("error", StringComparison.OrdinalIgnoreCase) ||
                line.Contains("failed", StringComparison.OrdinalIgnoreCase))
                _lastError = line.Length > 500 ? line[..500] : line;
            if (_process is { HasExited: false } &&
                (line.StartsWith("frame=", StringComparison.OrdinalIgnoreCase) ||
                 line.StartsWith("progress=continue", StringComparison.OrdinalIgnoreCase)))
                _statusText = "Трансляция активна";
        }
        StateChanged?.Invoke(this, EventArgs.Empty);
    }

    private void HandleExit(Process process)
    {
        string? error;
        lock (_sync)
        {
            if (!ReferenceEquals(_process, process)) return;
            _process = null;
            error = _lastError;
            _statusText = process.ExitCode == 0
                ? "Трансляция завершена"
                : "FFmpeg остановил трансляцию (код " + process.ExitCode + ")";
            if (process.ExitCode != 0 && string.IsNullOrWhiteSpace(error))
                _lastError = "FFmpeg завершился с кодом " + process.ExitCode + ". Проверь адрес RTMP, ключ, кодировщик и наличие gdigrab/wasapi в сборке FFmpeg.";
        }
        try { process.Dispose(); } catch { }
        StateChanged?.Invoke(this, EventArgs.Empty);
    }

    private static string ResolveFfmpeg(string configuredPath)
    {
        if (!string.IsNullOrWhiteSpace(configuredPath))
        {
            var full = Path.GetFullPath(configuredPath.Trim().Trim('"'));
            if (File.Exists(full)) return full;
            throw new FileNotFoundException("Указанный ffmpeg.exe не найден.", full);
        }

        var besideLauncher = Path.Combine(AppContext.BaseDirectory, "ffmpeg.exe");
        if (File.Exists(besideLauncher)) return besideLauncher;

        var path = Environment.GetEnvironmentVariable("PATH") ?? string.Empty;
        foreach (var directory in path.Split(Path.PathSeparator, StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
        {
            try
            {
                var candidate = Path.Combine(directory.Trim('"'), "ffmpeg.exe");
                if (File.Exists(candidate)) return candidate;
            }
            catch { }
        }

        throw new FileNotFoundException("Не найден FFmpeg. Укажи путь к ffmpeg.exe в разделе «Запись и эфир» BL-Launcher.");
    }

    private static string BuildTargetUrl(string server, string key)
    {
        if (!Uri.TryCreate(server.Trim(), UriKind.Absolute, out var uri) ||
            (uri.Scheme != "rtmp" && uri.Scheme != "rtmps") ||
            string.IsNullOrWhiteSpace(uri.Host))
            throw new InvalidOperationException("Укажи корректный адрес сервера RTMP или RTMPS.");

        var cleanKey = key.Trim().Trim('/');
        if (string.IsNullOrWhiteSpace(cleanKey))
            throw new InvalidOperationException("Укажи ключ трансляции.");
        if (cleanKey.Contains('?') || cleanKey.Contains('#'))
            throw new InvalidOperationException("Ключ трансляции содержит недопустимые символы.");

        var baseUrl = server.Trim().TrimEnd('/');
        return baseUrl + "/" + cleanKey;
    }

    private static string NormalizeEncoder(string value) =>
        value switch
        {
            "h264_nvenc" => "h264_nvenc",
            "h264_amf" => "h264_amf",
            "h264_qsv" => "h264_qsv",
            _ => "libx264"
        };

    private static string NormalizeBitrate(string value) =>
        value switch
        {
            "4500k" => "4500k",
            "6000k" => "6000k",
            "8000k" => "8000k",
            "12000k" => "12000k",
            _ => "6000k"
        };

    private static string ScaleBitrate(string bitrate, int multiplier)
    {
        var number = int.Parse(bitrate[..^1]);
        return checked(number * multiplier) + "k";
    }

    private static void Add(ProcessStartInfo info, string argument) =>
        info.ArgumentList.Add(argument);

    public void Dispose()
    {
        Process? process;
        lock (_sync)
        {
            if (_disposed) return;
            _disposed = true;
            process = _process;
            _process = null;
        }
        if (process is not null)
        {
            try
            {
                if (!process.HasExited)
                {
                    process.StandardInput.WriteLine("q");
                    process.StandardInput.Flush();
                    if (!process.WaitForExit(3000))
                        process.Kill(true);
                }
            }
            catch { try { process.Kill(true); } catch { } }
            try { process.Dispose(); } catch { }
        }
    }

    [System.Runtime.InteropServices.DllImport("user32.dll")]
    private static extern bool IsWindow(IntPtr handle);
}
