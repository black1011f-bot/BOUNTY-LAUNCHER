using System;
using System.Runtime.InteropServices;

namespace BountyLauncher;

internal sealed class DisplayModeService : IDisposable
{
    private const int EnumCurrentSettings = -1;
    private const int DmPelsWidth = 0x00080000;
    private const int DmPelsHeight = 0x00100000;
    private const int CdsTest = 0x00000002;
    private const int CdsFullscreen = 0x00000004;
    private const int DispChangeSuccessful = 0;
    private const int MonitorDefaultToNearest = 2;

    [StructLayout(LayoutKind.Sequential)]
    private struct Rect
    {
        public int Left;
        public int Top;
        public int Right;
        public int Bottom;
    }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    private struct MonitorInfoEx
    {
        public int Size;
        public Rect Monitor;
        public Rect Work;
        public uint Flags;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)]
        public string DeviceName;
    }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    private struct DevMode
    {
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)]
        public string DeviceName;
        public short SpecVersion;
        public short DriverVersion;
        public short Size;
        public short DriverExtra;
        public int Fields;
        public int PositionX;
        public int PositionY;
        public int DisplayOrientation;
        public int DisplayFixedOutput;
        public short Color;
        public short Duplex;
        public short YResolution;
        public short TTOption;
        public short Collate;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)]
        public string FormName;
        public short LogPixels;
        public int BitsPerPel;
        public int PelsWidth;
        public int PelsHeight;
        public int DisplayFlags;
        public int DisplayFrequency;
        public int ICMMethod;
        public int ICMIntent;
        public int MediaType;
        public int DitherType;
        public int Reserved1;
        public int Reserved2;
        public int PanningWidth;
        public int PanningHeight;
    }

    private readonly object _sync = new();
    private DevMode? _originalMode;
    private string? _activeDevice;
    private int _activeWidth;
    private int _activeHeight;

    public string StatusText { get; private set; } = "GPU-масштабирование выключено";

    public bool ApplyForWindow(IntPtr gameWindow, bool enabled, int width, int height)
    {
        lock (_sync)
        {
            if (!enabled)
            {
                RestoreCore();
                StatusText = "GPU-масштабирование выключено";
                return true;
            }

            var monitor = MonitorFromWindow(gameWindow, MonitorDefaultToNearest);
            if (monitor == IntPtr.Zero)
                throw new InvalidOperationException("Не удалось определить монитор Minecraft.");

            var info = new MonitorInfoEx { Size = Marshal.SizeOf<MonitorInfoEx>(), DeviceName = string.Empty };
            if (!GetMonitorInfo(monitor, ref info) || string.IsNullOrWhiteSpace(info.DeviceName))
                throw new InvalidOperationException("Windows не вернула имя монитора для GPU-масштабирования.");

            width = Math.Clamp(width, 800, 7680);
            height = Math.Clamp(height, 600, 4320);
            if (_originalMode is not null &&
                string.Equals(_activeDevice, info.DeviceName, StringComparison.OrdinalIgnoreCase) &&
                _activeWidth == width && _activeHeight == height)
                return true;

            RestoreCore();

            var current = NewMode();
            if (!EnumDisplaySettings(info.DeviceName, EnumCurrentSettings, ref current))
                throw new InvalidOperationException("Не удалось прочитать текущее разрешение монитора.");

            DevMode? supported = null;
            for (var index = 0; index < 512; index++)
            {
                var candidate = NewMode();
                if (!EnumDisplaySettings(info.DeviceName, index, ref candidate))
                    break;
                if (candidate.PelsWidth == width && candidate.PelsHeight == height &&
                    candidate.BitsPerPel >= 32)
                {
                    supported = candidate;
                    break;
                }
            }

            if (supported is null)
            {
                StatusText = $"Режим {width} × {height} не поддерживается выбранным монитором.";
                return false;
            }

            var target = supported.Value;
            target.Fields = DmPelsWidth | DmPelsHeight;
            target.PelsWidth = width;
            target.PelsHeight = height;

            var test = target;
            var testResult = ChangeDisplaySettingsEx(info.DeviceName, ref test, IntPtr.Zero,
                CdsTest | CdsFullscreen, IntPtr.Zero);
            if (testResult != DispChangeSuccessful)
                throw new InvalidOperationException("Драйвер видеокарты отклонил тестовый режим " + width + " × " + height + " (код " + testResult + ").");

            var applyResult = ChangeDisplaySettingsEx(info.DeviceName, ref target, IntPtr.Zero,
                CdsFullscreen, IntPtr.Zero);
            if (applyResult != DispChangeSuccessful)
                throw new InvalidOperationException("Не удалось переключить монитор на " + width + " × " + height + " (код " + applyResult + ").");

            _originalMode = current;
            _activeDevice = info.DeviceName;
            _activeWidth = width;
            _activeHeight = height;
            StatusText = $"Режим вывода {width} × {height} включён. Масштабирование изображения выполняет драйвер GPU.";
            return true;
        }
    }

    public void Restore()
    {
        lock (_sync)
        {
            RestoreCore();
            StatusText = "Исходное разрешение монитора восстановлено";
        }
    }

    private void RestoreCore()
    {
        if (_originalMode is not { } original || string.IsNullOrWhiteSpace(_activeDevice))
            return;

        try
        {
            ChangeDisplaySettingsEx(_activeDevice, ref original, IntPtr.Zero, 0, IntPtr.Zero);
        }
        finally
        {
            _originalMode = null;
            _activeDevice = null;
            _activeWidth = 0;
            _activeHeight = 0;
        }
    }

    private static DevMode NewMode() => new()
    {
        Size = (short)Marshal.SizeOf<DevMode>(),
        DeviceName = string.Empty,
        FormName = string.Empty
    };

    public void Dispose() => Restore();

    [DllImport("user32.dll")]
    private static extern IntPtr MonitorFromWindow(IntPtr handle, int flags);

    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool GetMonitorInfo(IntPtr monitor, ref MonitorInfoEx info);

    [DllImport("user32.dll", EntryPoint = "EnumDisplaySettingsW", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool EnumDisplaySettings(string? deviceName, int modeNumber, ref DevMode devMode);

    [DllImport("user32.dll", EntryPoint = "ChangeDisplaySettingsExW", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern int ChangeDisplaySettingsEx(string? deviceName, ref DevMode devMode,
        IntPtr window, int flags, IntPtr parameter);
}
