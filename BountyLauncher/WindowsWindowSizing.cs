using System;
using System.Windows;

namespace BountyLauncher;

internal static class WindowsWindowSizing
{
    public static void FitToWorkArea(Window window, double preferredWidth, double preferredHeight, double minimumWidth, double minimumHeight)
    {
        var area = SystemParameters.WorkArea;
        var maximumWidth = Math.Max(360, area.Width - 24);
        var maximumHeight = Math.Max(320, area.Height - 24);
        window.MinWidth = Math.Min(minimumWidth, maximumWidth);
        window.MinHeight = Math.Min(minimumHeight, maximumHeight);
        window.Width = Math.Clamp(preferredWidth, window.MinWidth, maximumWidth);
        window.Height = Math.Clamp(preferredHeight, window.MinHeight, maximumHeight);
    }
}
