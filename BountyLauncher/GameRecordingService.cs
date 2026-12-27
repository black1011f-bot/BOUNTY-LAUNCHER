using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using ScreenRecorderLib;

namespace BountyLauncher;

internal sealed record GameRecordingSettings(
    string Quality,
    int Framerate,
    bool CaptureSystemAudio,
    bool CaptureMicrophone);

internal sealed class GameRecordingService
{
    private enum RecordingState
    {
        Idle,
        Starting,
        Recording,
        Paused,
        Stopping,
        Failed
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct NativeRect
    {
        public int Left;
        public int Top;
        public int Right;
        public int Bottom;
    }

    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool GetClientRect(IntPtr hWnd, out NativeRect rect);

    [DllImport("user32.dll")]
    private static extern bool IsWindow(IntPtr hWnd);

    private readonly object _sync = new();
    private readonly string _outputDirectory;
    private Recorder? _recorder;
    private RecordingState _state = RecordingState.Idle;
    private string? _lastSavedPath;
    private string? _lastError;

    public event EventHandler? StateChanged;

    public GameRecordingService(string outputDirectory)
    {
        _outputDirectory = outputDirectory;
        Directory.CreateDirectory(_outputDirectory);
    }

    public bool IsRecording
    {
        get { lock (_sync) return _state == RecordingState.Recording; }
    }

    public bool IsPaused
    {
        get { lock (_sync) return _state == RecordingState.Paused; }
    }

    public bool IsStarting
    {
        get { lock (_sync) return _state == RecordingState.Starting; }
    }

    public bool IsStopping
    {
        get { lock (_sync) return _state == RecordingState.Stopping; }
    }

    public string? LastSavedPath
    {
        get { lock (_sync) return _lastSavedPath; }
    }

    public string StatusText
    {
        get
        {
            lock (_sync)
            {
                return _state switch
                {
                    RecordingState.Idle => "Запись не выполняется",
                    RecordingState.Starting => "Подготовка записи…",
                    RecordingState.Recording => "ИДЁТ ЗАПИСЬ • MP4",
                    RecordingState.Paused => "ЗАПИСЬ НА ПАУЗЕ",
                    RecordingState.Stopping => "Сохранение видео…",
                    RecordingState.Failed => "Ошибка записи: " + (_lastError ?? "неизвестная ошибка"),
                    _ => "Запись не выполняется"
                };
            }
        }
    }

    public void Start(IntPtr gameWindow, string gameVersion, GameRecordingSettings settings)
    {
        if (!OperatingSystem.IsWindowsVersionAtLeast(10, 0, 18362))
            throw new NotSupportedException("Захват отдельного окна Minecraft требует Windows 10 версии 1903 (сборка 18362) или новее.");
        if (gameWindow == IntPtr.Zero || !IsWindow(gameWindow))
            throw new InvalidOperationException("Окно Minecraft не найдено или уже закрыто. Дождись полной загрузки игры и повтори запуск записи.");

        lock (_sync)
        {
            if (_state is RecordingState.Starting or RecordingState.Recording or RecordingState.Paused or RecordingState.Stopping)
                throw new InvalidOperationException("Запись уже запущена или завершается.");
            _state = RecordingState.Starting;
            _lastError = null;
        }
        StateChanged?.Invoke(this, EventArgs.Empty);

        Recorder? recorder = null;
        try
        {
            var options = BuildOptions(gameWindow, settings);
            recorder = Recorder.CreateRecorder(options);
            recorder.OnRecordingComplete += (_, args) =>
            {
                lock (_sync)
                {
                    _lastSavedPath = args.FilePath;
                    _state = RecordingState.Idle;
                    _recorder = null;
                }
                StateChanged?.Invoke(this, EventArgs.Empty);
            };
            recorder.OnRecordingFailed += (_, args) =>
            {
                lock (_sync)
                {
                    _lastError = args.Error;
                    _state = RecordingState.Failed;
                    _recorder = null;
                }
                StateChanged?.Invoke(this, EventArgs.Empty);
            };
            recorder.OnStatusChanged += (_, args) =>
            {
                var stateName = args.Status.ToString();
                lock (_sync)
                {
                    if (stateName.Equals("Recording", StringComparison.OrdinalIgnoreCase))
                        _state = RecordingState.Recording;
                    else if (stateName.Equals("Paused", StringComparison.OrdinalIgnoreCase))
                        _state = RecordingState.Paused;
                    else if (stateName.Equals("Stopping", StringComparison.OrdinalIgnoreCase))
                        _state = RecordingState.Stopping;
                }
                StateChanged?.Invoke(this, EventArgs.Empty);
            };

            var safeVersion = string.Concat(gameVersion.Select(ch =>
                char.IsLetterOrDigit(ch) || ch is '.' or '-' or '_' ? ch : '_'));
            if (string.IsNullOrWhiteSpace(safeVersion)) safeVersion = "Minecraft";
            var fileStem = $"Minecraft_{safeVersion}_{DateTime.Now:yyyy-MM-dd_HH-mm-ss}";
            var outputPath = Path.Combine(_outputDirectory, fileStem + ".mp4");
            for (var suffix = 1; File.Exists(outputPath); suffix++)
                outputPath = Path.Combine(_outputDirectory, $"{fileStem}_{suffix:00}.mp4");

            lock (_sync) _recorder = recorder;
            recorder.Record(outputPath);
            lock (_sync)
            {
                if (_state == RecordingState.Starting)
                    _state = RecordingState.Recording;
            }
            StateChanged?.Invoke(this, EventArgs.Empty);
        }
        catch (Exception ex)
        {
            lock (_sync)
            {
                _recorder = null;
                _state = RecordingState.Failed;
                _lastError = ex.Message;
            }
            StateChanged?.Invoke(this, EventArgs.Empty);
            var guidance = settings.CaptureMicrophone
                ? "\n\nПроверь доступ к микрофону в Параметры Windows → Конфиденциальность и защита → Микрофон."
                : string.Empty;
            throw new InvalidOperationException(
                "Не удалось начать запись игрового окна. Проверь поддержку Windows Graphics Capture, наличие Media Foundation и Microsoft Visual C++ Redistributable x64.\n\n" +
                ex.Message + guidance, ex);
        }
    }

    public void Pause()
    {
        Recorder? recorder;
        lock (_sync)
        {
            if (_state != RecordingState.Recording || _recorder is null) return;
            recorder = _recorder;
        }

        try
        {
            recorder.Pause();
            lock (_sync)
            {
                if (_state == RecordingState.Recording) _state = RecordingState.Paused;
            }
        }
        catch (Exception ex)
        {
            lock (_sync) _lastError = "Не удалось поставить запись на паузу: " + ex.Message;
        }
        StateChanged?.Invoke(this, EventArgs.Empty);
    }

    public void Resume()
    {
        Recorder? recorder;
        lock (_sync)
        {
            if (_state != RecordingState.Paused || _recorder is null) return;
            recorder = _recorder;
        }

        try
        {
            recorder.Resume();
            lock (_sync)
            {
                if (_state == RecordingState.Paused) _state = RecordingState.Recording;
            }
        }
        catch (Exception ex)
        {
            lock (_sync) _lastError = "Не удалось продолжить запись: " + ex.Message;
        }
        StateChanged?.Invoke(this, EventArgs.Empty);
    }

    public void Stop()
    {
        Recorder? recorder;
        lock (_sync)
        {
            if (_state is not (RecordingState.Recording or RecordingState.Paused or RecordingState.Starting) || _recorder is null)
                return;
            _state = RecordingState.Stopping;
            recorder = _recorder;
        }
        StateChanged?.Invoke(this, EventArgs.Empty);
        try
        {
            recorder.Stop();
        }
        catch (Exception ex)
        {
            lock (_sync)
            {
                _state = RecordingState.Failed;
                _lastError = "Не удалось завершить запись: " + ex.Message;
                _recorder = null;
            }
            StateChanged?.Invoke(this, EventArgs.Empty);
        }
    }

    public void OpenOutputFolder()
    {
        Directory.CreateDirectory(_outputDirectory);
        Process.Start(new ProcessStartInfo
        {
            FileName = "explorer.exe",
            Arguments = $"\"{_outputDirectory}\"",
            UseShellExecute = true
        });
    }

    internal static RecorderOptions BuildOptions(
        IntPtr gameWindow, GameRecordingSettings settings, bool fragmentedMp4 = false)
    {
        if (!GetClientRect(gameWindow, out var rect))
            throw new InvalidOperationException("Windows не смогла получить размер игрового окна Minecraft.");

        var sourceWidth = Math.Max(2, rect.Right - rect.Left);
        var sourceHeight = Math.Max(2, rect.Bottom - rect.Top);
        var outputHeight = settings.Quality switch
        {
            "540p" => 540,
            "720p" => 720,
            "1080p" => 1080,
            "1440p" => 1440,
            _ => 720
        };
        var outputWidth = Math.Max(2, (int)Math.Round(outputHeight * (sourceWidth / (double)sourceHeight)));
        outputWidth = (outputWidth + 1) & ~1;
        outputHeight = (outputHeight + 1) & ~1;

        var audioSources = new List<AudioSourceBase>();
        if (settings.CaptureSystemAudio)
        {
            var loopback = LoopbackAudioSource.Default;
            if (loopback is null)
                throw new InvalidOperationException("Windows не обнаружила устройство вывода звука для записи. Выбери динамики или наушники в настройках звука Windows.");
            audioSources.Add(loopback);
        }
        if (settings.CaptureMicrophone)
        {
            var microphone = CaptureAudioSource.Default;
            if (microphone is null)
                throw new InvalidOperationException("Windows не обнаружила микрофон. Подключи его и разреши доступ BL-Launcher в настройках конфиденциальности.");
            audioSources.Add(microphone);
        }

        var options = RecorderOptions.Default;
        options.SourceOptions = new SourceOptions
        {
            RecordingSources = new List<RecordingSourceBase>
            {
                new WindowRecordingSource(gameWindow)
            }
        };
        options.OutputOptions = new OutputOptions
        {
            RecorderMode = RecorderMode.Video,
            OutputFrameSize = new ScreenSize(outputWidth, outputHeight),
            Stretch = StretchMode.Uniform
        };
        options.AudioOptions = new AudioOptions
        {
            IsAudioEnabled = audioSources.Count > 0,
            AudioSources = audioSources
        };
        options.VideoEncoderOptions = new VideoEncoderOptions
        {
            Framerate = Math.Clamp(settings.Framerate, 24, 120),
            Bitrate = settings.Quality switch
            {
                "540p" => 3_000_000,
                "720p" => 5_000_000,
                "1080p" => 9_000_000,
                "1440p" => 18_000_000,
                _ => 5_000_000
            },
            IsFixedFramerate = true,
            IsHardwareEncodingEnabled = true,
            IsMp4FastStartEnabled = true,
            IsFragmentedMp4Enabled = fragmentedMp4,
            Encoder = new H264VideoEncoder
            {
                EncoderProfile = H264Profile.Main,
                BitrateMode = H264BitrateControlMode.UnconstrainedVBR
            }
        };
        return options;
    }
}
