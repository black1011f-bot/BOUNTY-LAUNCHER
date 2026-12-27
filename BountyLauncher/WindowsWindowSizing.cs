using System;
using System.Runtime.InteropServices;
using System.Runtime.CompilerServices;
using System.Windows;
using System.Windows.Interop;

namespace BountyLauncher;

internal static class WindowsWindowSizing
{
    private const uint MonitorDefaultToNearest = 2;

    private sealed class SizingState
    {
        public double PreferredWidth { get; init; }
        public double PreferredHeight { get; init; }
        public double MinimumWidth { get; init; }
        public double MinimumHeight { get; init; }
    }

    private static readonly ConditionalWeakTable<Window, SizingState> States = new();

    public static void FitToWorkArea(
        Window window,
        double preferredWidth,
        double preferredHeight,
        double minimumWidth,
        double minimumHeight)
    {
        var state = new SizingState
        {
            PreferredWidth = preferredWidth,
            PreferredHeight = preferredHeight,
            MinimumWidth = minimumWidth,
            MinimumHeight = minimumHeight
        };

        States.Remove(window);
        States.Add(window, state);

        Apply(window, state, usePreferredSize: true);
        window.Loaded += (_, _) => ApplyForCurrentMonitor(window);
        window.LocationChanged += (_, _) => ApplyForCurrentMonitor(window);
    }

    private static void ApplyForCurrentMonitor(Window window)
    {
        if (States.TryGetValue(window, out var state))
            Apply(window, state, usePreferredSize: false);
    }

    private static void Apply(Window window, SizingState state, bool usePreferredSize)
    {
        var monitorWorkArea = TryGetCurrentMonitorWorkArea(window);
        var fallbackWorkArea = SystemParameters.WorkArea;
        var workAreaWidth = monitorWorkArea?.Width ?? fallbackWorkArea.Width;
        var workAreaHeight = monitorWorkArea?.Height ?? fallbackWorkArea.Height;
        var maximumWidth = Math.Max(360, workAreaWidth - 24);
        var maximumHeight = Math.Max(320, workAreaHeight - 24);

        window.MinWidth = Math.Min(state.MinimumWidth, maximumWidth);
        window.MinHeight = Math.Min(state.MinimumHeight, maximumHeight);
        window.MaxWidth = maximumWidth;
        window.MaxHeight = maximumHeight;

        if (usePreferredSize)
        {
            window.Width = Math.Clamp(state.PreferredWidth, window.MinWidth, maximumWidth);
            window.Height = Math.Clamp(state.PreferredHeight, window.MinHeight, maximumHeight);
            return;
        }

        if (window.Width > maximumWidth) window.Width = maximumWidth;
        if (window.Height > maximumHeight) window.Height = maximumHeight;
    }

    private static Size? TryGetCurrentMonitorWorkArea(Window window)
    {
        try
        {
            var handle = new WindowInteropHelper(window).Handle;
            if (handle == IntPtr.Zero && window.Owner is not null)
                handle = new WindowInteropHelper(window.Owner).Handle;
            if (handle == IntPtr.Zero) return null;

            var monitor = MonitorFromWindow(handle, MonitorDefaultToNearest);
            if (monitor == IntPtr.Zero) return null;

            var info = new NativeMonitorInfo { Size = Marshal.SizeOf<NativeMonitorInfo>() };
            if (!GetMonitorInfo(monitor, ref info)) return null;

            var dpi = GetDpiForWindow(handle);
            if (dpi == 0) dpi = 96;
            var scale = dpi / 96.0;

            var width = (info.Work.Right - info.Work.Left) / scale;
            var height = (info.Work.Bottom - info.Work.Top) / scale;
            if (width <= 0 || height <= 0) return null;
            return new Size(width, height);
        }
        catch (DllNotFoundException) { return null; }
        catch (EntryPointNotFoundException) { return null; }
        catch (ExternalException) { return null; }
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct NativeRect
    {
        public int Left;
        public int Top;
        public int Right;
        public int Bottom;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct NativeMonitorInfo
    {
        public int Size;
        public NativeRect Monitor;
        public NativeRect Work;
        public uint Flags;
    }

    [DllImport("user32.dll")]
    private static extern IntPtr MonitorFromWindow(IntPtr hwnd, uint flags);

    [DllImport("user32.dll", CharSet = CharSet.Auto)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GetMonitorInfo(IntPtr monitor, ref NativeMonitorInfo info);

    [DllImport("user32.dll")]
    private static extern uint GetDpiForWindow(IntPtr hwnd);
}
