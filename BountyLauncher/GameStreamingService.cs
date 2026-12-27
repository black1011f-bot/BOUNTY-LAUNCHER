using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Threading;
using System.Threading.Tasks;
using ScreenRecorderLib;

namespace BountyLauncher;

internal sealed record GameStreamingSettings(
    string FfmpegPath,
    string Endpoint,
    string StreamKey,
    GameRecordingSettings CaptureSettings);

internal sealed class GameStreamingService
{
    private readonly object _sync = new();
    private readonly string _temporaryDirectory;
    private readonly Queue<string> _ffmpegErrors = new();
    private Recorder? _recorder;
    private Process? _ffmpeg;
    private FileStream? _writer;
    private Task? _forwardTask;
    private TaskCompletionSource<bool>? _recordingCompleted;
    private string? _temporaryFile;
    private bool _stopForward;
    private bool _isStreaming;
    private string _statusText = "Трансляция не выполняется";

    public event EventHandler? StateChanged;

    public GameStreamingService(string temporaryDirectory)
    {
        _temporaryDirectory = temporaryDirectory;
    }

    public bool IsStreaming
    {
        get { lock (_sync) return _isStreaming; }
    }

    public string StatusText
    {
        get { lock (_sync) return _statusText; }
    }

    public void Start(IntPtr gameWindow, string gameVersion, GameStreamingSettings settings)
    {
        if (!OperatingSystem.IsWindowsVersionAtLeast(10, 0, 18362))
            throw new NotSupportedException("Захват игрового окна требует Windows 10 версии 1903 или новее.");
        if (gameWindow == IntPtr.Zero)
            throw new InvalidOperationException("Окно Minecraft не найдено.");
        if (string.IsNullOrWhiteSpace(settings.Endpoint) ||
            !Uri.TryCreate(settings.Endpoint.Trim(), UriKind.Absolute, out var endpoint) ||
            (endpoint.Scheme != "rtmp" && endpoint.Scheme != "rtmps") ||
            !string.IsNullOrWhiteSpace(endpoint.Query) ||
            !string.IsNullOrWhiteSpace(endpoint.Fragment))
            throw new InvalidOperationException("Укажи корректный RTMP или RTMPS-адрес без ключа трансляции.");
        if (string.IsNullOrWhiteSpace(settings.StreamKey) ||
            settings.StreamKey.Any(char.IsWhiteSpace) ||
            settings.StreamKey.Contains('?') ||
            settings.StreamKey.Contains('#'))
            throw new InvalidOperationException("Ключ трансляции пустой или содержит недопустимые символы.");

        lock (_sync)
        {
            if (_isStreaming)
                throw new InvalidOperationException("Трансляция уже запущена.");
            _statusText = "Подготовка прямого эфира…";
            _isStreaming = true;
            _stopForward = false;
            _ffmpegErrors.Clear();
            _recordingCompleted = new TaskCompletionSource<bool>(
                TaskCreationOptions.RunContinuationsAsynchronously);
        }
        StateChanged?.Invoke(this, EventArgs.Empty);

        Process? ffmpeg = null;
        FileStream? writer = null;
        Recorder? recorder = null;
        try
        {
            Directory.CreateDirectory(_temporaryDirectory);
            _temporaryFile = Path.Combine(
                _temporaryDirectory, "bl-stream-" + Guid.NewGuid().ToString("N") + ".mp4");

            var targetUrl = endpoint.AbsoluteUri.TrimEnd('/') + "/" + settings.StreamKey.Trim('/');
            var startInfo = new ProcessStartInfo
            {
                FileName = string.IsNullOrWhiteSpace(settings.FfmpegPath)
                    ? "ffmpeg"
                    : settings.FfmpegPath.Trim(),
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardInput = true,
                RedirectStandardError = true,
                WorkingDirectory = _temporaryDirectory
            };
            startInfo.ArgumentList.Add("-hide_banner");
            startInfo.ArgumentList.Add("-loglevel");
            startInfo.ArgumentList.Add("warning");
            startInfo.ArgumentList.Add("-fflags");
            startInfo.ArgumentList.Add("+genpts");
            startInfo.ArgumentList.Add("-f");
            startInfo.ArgumentList.Add("mp4");
            startInfo.ArgumentList.Add("-i");
            startInfo.ArgumentList.Add("pipe:0");
            startInfo.ArgumentList.Add("-map");
            startInfo.ArgumentList.Add("0:v:0");
            startInfo.ArgumentList.Add("-map");
            startInfo.ArgumentList.Add("0:a?");
            startInfo.ArgumentList.Add("-c:v");
            startInfo.ArgumentList.Add("copy");
            startInfo.ArgumentList.Add("-c:a");
            startInfo.ArgumentList.Add("aac");
            startInfo.ArgumentList.Add("-b:a");
            startInfo.ArgumentList.Add("160k");
            startInfo.ArgumentList.Add("-ar");
            startInfo.ArgumentList.Add("44100");
            startInfo.ArgumentList.Add("-flvflags");
            startInfo.ArgumentList.Add("no_duration_filesize");
            startInfo.ArgumentList.Add("-flush_packets");
            startInfo.ArgumentList.Add("1");
            startInfo.ArgumentList.Add("-f");
            startInfo.ArgumentList.Add("flv");
            startInfo.ArgumentList.Add(targetUrl);

            ffmpeg = new Process { StartInfo = startInfo, EnableRaisingEvents = true };
            ffmpeg.ErrorDataReceived += (_, args) =>
            {
                if (string.IsNullOrWhiteSpace(args.Data)) return;
                lock (_sync)
                {
                    _ffmpegErrors.Enqueue(args.Data);
                    while (_ffmpegErrors.Count > 20) _ffmpegErrors.Dequeue();
                }
            };
            if (!ffmpeg.Start())
                throw new InvalidOperationException("Не удалось запустить FFmpeg.");
            ffmpeg.BeginErrorReadLine();

            writer = new FileStream(
                _temporaryFile,
                FileMode.CreateNew,
                FileAccess.ReadWrite,
                FileShare.ReadWrite,
                65536,
                FileOptions.Asynchronous);

            var captureOptions = GameRecordingService.BuildOptions(
                gameWindow, settings.CaptureSettings, fragmentedMp4: true);
            recorder = Recorder.CreateRecorder(captureOptions);
            recorder.OnRecordingComplete += (_, _) =>
            {
                _recordingCompleted?.TrySetResult(true);
                SetStatus("Запись потока завершена, отправляем оставшиеся данные…");
            };
            recorder.OnRecordingFailed += (_, args) =>
            {
                _recordingCompleted?.TrySetException(
                    new InvalidOperationException("ScreenRecorderLib: " + args.Error));
                SetStatus("Ошибка захвата игрового окна.");
            };

            lock (_sync)
            {
                _ffmpeg = ffmpeg;
                _writer = writer;
                _recorder = recorder;
                _statusText = "ПРЯМОЙ ЭФИР • подключение…";
            }

            _forwardTask = Task.Run(() =>
                ForwardGrowingMp4ToFfmpegAsync(_temporaryFile, ffmpeg));

            recorder.Record(writer);
            SetStatus("ПРЯМОЙ ЭФИР • захват игрового окна");
        }
        catch (Exception ex)
        {
            try { recorder?.Stop(); } catch { }
            try { writer?.Dispose(); } catch { }
            try
            {
                if (ffmpeg is not null && !ffmpeg.HasExited)
                    ffmpeg.Kill(true);
            }
            catch { }

            lock (_sync)
            {
                _recorder = null;
                _writer = null;
                _ffmpeg = null;
                _isStreaming = false;
                _statusText = "Не удалось запустить трансляцию.";
            }

            try
            {
                if (!string.IsNullOrWhiteSpace(_temporaryFile) && File.Exists(_temporaryFile))
                    File.Delete(_temporaryFile);
            }
            catch { }

            StateChanged?.Invoke(this, EventArgs.Empty);
            if (ex is System.ComponentModel.Win32Exception)
                throw new InvalidOperationException(
                    "FFmpeg не найден. Установи FFmpeg для Windows и выбери ffmpeg.exe в настройках трансляции.", ex);
            throw;
        }
    }

    public async Task StopAsync()
    {
        Recorder? recorder;
        Process? ffmpeg;
        FileStream? writer;
        Task? forwardTask;
        TaskCompletionSource<bool>? completion;

        lock (_sync)
        {
            if (!_isStreaming)
                return;
            _statusText = "Остановка трансляции…";
            recorder = _recorder;
            ffmpeg = _ffmpeg;
            writer = _writer;
            forwardTask = _forwardTask;
            completion = _recordingCompleted;
        }
        StateChanged?.Invoke(this, EventArgs.Empty);

        Exception? failure = null;
        try
        {
            recorder?.Stop();
            if (completion is not null)
                await completion.Task.WaitAsync(TimeSpan.FromSeconds(30));

            lock (_sync) _stopForward = true;
            if (forwardTask is not null)
                await forwardTask.WaitAsync(TimeSpan.FromSeconds(20));

            try { await writer!.FlushAsync(); } catch { }
            try { writer?.Dispose(); } catch { }

            if (ffmpeg is not null && !ffmpeg.HasExited)
                ffmpeg.StandardInput.Close();

            if (ffmpeg is not null)
            {
                await ffmpeg.WaitForExitAsync().WaitAsync(TimeSpan.FromSeconds(20));
                if (ffmpeg.ExitCode != 0)
                    throw new InvalidOperationException(
                        "FFmpeg завершил отправку с ошибкой. " + GetFfmpegErrorSummary());
            }
        }
        catch (Exception ex)
        {
            failure = ex;
            try
            {
                if (ffmpeg is not null && !ffmpeg.HasExited)
                    ffmpeg.Kill(true);
            }
            catch { }
        }
        finally
        {
            try { writer?.Dispose(); } catch { }
            try { ffmpeg?.Dispose(); } catch { }
            try
            {
                if (!string.IsNullOrWhiteSpace(_temporaryFile) && File.Exists(_temporaryFile))
                    File.Delete(_temporaryFile);
            }
            catch { }

            lock (_sync)
            {
                _recorder = null;
                _writer = null;
                _ffmpeg = null;
                _forwardTask = null;
                _recordingCompleted = null;
                _temporaryFile = null;
                _stopForward = false;
                _isStreaming = false;
                _statusText = failure is null
                    ? "Трансляция остановлена"
                    : "Трансляция остановлена с ошибкой: " + failure.Message;
            }
            StateChanged?.Invoke(this, EventArgs.Empty);
        }

        if (failure is not null)
            throw new InvalidOperationException(
                "Не удалось корректно завершить трансляцию. " + failure.Message, failure);
    }

    private async Task ForwardGrowingMp4ToFfmpegAsync(string filePath, Process ffmpeg)
    {
        using var reader = new FileStream(
            filePath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite,
            65536, FileOptions.Asynchronous | FileOptions.SequentialScan);
        var buffer = new byte[65536];

        while (true)
        {
            if (ffmpeg.HasExited)
                throw new InvalidOperationException(
                    "FFmpeg завершился во время трансляции. " + GetFfmpegErrorSummary());

            var available = Math.Max(0, new FileInfo(filePath).Length - reader.Position);
            if (available <= 0)
            {
                lock (_sync)
                {
                    if (_stopForward)
                        break;
                }
                await Task.Delay(35);
                continue;
            }

            var count = (int)Math.Min(buffer.Length, available);
            var read = await reader.ReadAsync(buffer.AsMemory(0, count));
            if (read <= 0)
            {
                await Task.Delay(20);
                continue;
            }

            await ffmpeg.StandardInput.BaseStream.WriteAsync(buffer.AsMemory(0, read));
            await ffmpeg.StandardInput.BaseStream.FlushAsync();
        }
    }

    private string GetFfmpegErrorSummary()
    {
        lock (_sync)
            return string.Join(" | ", _ffmpegErrors);
    }

    private void SetStatus(string status)
    {
        lock (_sync)
        {
            if (_isStreaming)
                _statusText = status;
        }
        StateChanged?.Invoke(this, EventArgs.Empty);
    }
}
