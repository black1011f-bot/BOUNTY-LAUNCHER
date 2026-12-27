using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Windows;

namespace BountyLauncher;

public partial class MainWindow
{
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int NativeGetAmdGpuStretchState(out int supported, out int enabled);

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int NativeSetAmdGpuStretch(int enabled);

    private static readonly Lazy<IntPtr> AmdGpuHelperModule = new(LoadAmdGpuHelperModule);
    private static readonly Lazy<NativeGetAmdGpuStretchState> AmdGpuGetState =
        new(() => Marshal.GetDelegateForFunctionPointer<NativeGetAmdGpuStretchState>(
            NativeLibrary.GetExport(AmdGpuHelperModule.Value, "BLLauncher_GetAmdGpuStretchState")));
    private static readonly Lazy<NativeSetAmdGpuStretch> AmdGpuSetState =
        new(() => Marshal.GetDelegateForFunctionPointer<NativeSetAmdGpuStretch>(
            NativeLibrary.GetExport(AmdGpuHelperModule.Value, "BLLauncher_SetAmdGpuStretch")));

    private static IntPtr LoadAmdGpuHelperModule()
    {
        const string resourceName = "BountyLauncher.bl-adlx-helper.dll";
        using var resource = Assembly.GetExecutingAssembly().GetManifestResourceStream(resourceName);
        if (resource is null)
            throw new DllNotFoundException(
                "В этой сборке отсутствует AMD ADLX helper. Используй официальный Windows build BL-Launcher.");

        if (resource.Length <= 0 || resource.Length > 20 * 1024 * 1024)
            throw new BadImageFormatException("Встроенный AMD ADLX helper имеет недопустимый размер.");

        using var memory = new MemoryStream();
        resource.CopyTo(memory);
        var bytes = memory.ToArray();
        var digest = SHA256.HashData(bytes);
        var fileName = "bl-adlx-helper-" + Convert.ToHexString(digest.AsSpan(0, 8)) + ".dll";
        var directory = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "BL-Launcher", "native");
        Directory.CreateDirectory(directory);
        var destination = Path.Combine(directory, fileName);

        var existingMatches = false;
        if (File.Exists(destination) && new FileInfo(destination).Length == bytes.Length)
        {
            try
            {
                var existingDigest = SHA256.HashData(File.ReadAllBytes(destination));
                existingMatches = CryptographicOperations.FixedTimeEquals(existingDigest, digest);
            }
            catch (IOException)
            {
                existingMatches = false;
            }
            catch (UnauthorizedAccessException)
            {
                existingMatches = false;
            }
        }

        if (!existingMatches)
        {
            var temporary = destination + "." + Guid.NewGuid().ToString("N") + ".tmp";
            try
            {
                File.WriteAllBytes(temporary, bytes);
                File.Move(temporary, destination, true);
            }
            finally
            {
                try { if (File.Exists(temporary)) File.Delete(temporary); } catch { }
            }
        }

        return NativeLibrary.Load(destination);
    }

    private string GetAmdGpuStretchStatusText()
    {
        try
        {
            var result = AmdGpuGetState.Value(out var supported, out var enabled);
            if (result != 0)
                return DescribeAdlxError(result);

            if (supported == 0)
                return "AMD-драйвер найден, но GPU-масштабирование не поддерживается текущим дисплеем.";

            return enabled != 0
                ? "GPU-масштабирование AMD включено."
                : "GPU-масштабирование AMD выключено.";
        }
        catch (DllNotFoundException ex)
        {
            return ex.Message;
        }
        catch (EntryPointNotFoundException)
        {
            return "Установлен несовместимый AMD ADLX-модуль.";
        }
        catch (BadImageFormatException)
        {
            return "Разрядность AMD ADLX-модуля не совпадает с BL-Launcher x64.";
        }
        catch (Exception ex)
        {
            return "Не удалось проверить GPU-масштабирование: " + ex.Message;
        }
    }

    private void SetAmdGpuStretchEnabled(bool enabled)
    {
        try
        {
            var result = AmdGpuGetState.Value(out var supported, out var current);
            if (result != 0)
            {
                MessageBox.Show(DescribeAdlxError(result), "BL-Launcher — GPU-масштабирование",
                    MessageBoxButton.OK, MessageBoxImage.Warning);
                return;
            }

            if (supported == 0)
            {
                MessageBox.Show(
                    "Текущий AMD-драйвер или дисплей не поддерживает аппаратное GPU-масштабирование.",
                    "BL-Launcher — GPU-масштабирование",
                    MessageBoxButton.OK, MessageBoxImage.Information);
                return;
            }

            if ((current != 0) == enabled)
            {
                MessageBox.Show(
                    enabled ? "GPU-масштабирование уже включено." : "GPU-масштабирование уже выключено.",
                    "BL-Launcher", MessageBoxButton.OK, MessageBoxImage.Information);
                return;
            }

            result = AmdGpuSetState.Value(enabled ? 1 : 0);
            if (result != 0)
            {
                MessageBox.Show(DescribeAdlxError(result), "BL-Launcher — GPU-масштабирование",
                    MessageBoxButton.OK, MessageBoxImage.Warning);
                return;
            }

            StatusText.Text = enabled
                ? "AMD GPU Scaling включено. Режим изображения установлен на Full Panel."
                : "AMD GPU Scaling выключено.";
            MessageBox.Show(StatusText.Text, "BL-Launcher",
                MessageBoxButton.OK, MessageBoxImage.Information);
        }
        catch (DllNotFoundException ex)
        {
            MessageBox.Show(ex.Message, "BL-Launcher — GPU-масштабирование",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
        catch (EntryPointNotFoundException)
        {
            MessageBox.Show("Версия AMD ADLX-модуля несовместима с BL-Launcher.",
                "BL-Launcher — GPU-масштабирование", MessageBoxButton.OK, MessageBoxImage.Warning);
        }
        catch (BadImageFormatException)
        {
            MessageBox.Show("Разрядность AMD ADLX-модуля не совпадает с BL-Launcher x64.",
                "BL-Launcher — GPU-масштабирование", MessageBoxButton.OK, MessageBoxImage.Warning);
        }
        catch (Exception ex)
        {
            SaveDiagnostic("AMD GPU stretch", ex);
            MessageBox.Show(ex.Message, "BL-Launcher — GPU-масштабирование",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private static string DescribeAdlxError(int result)
    {
        var nativeCode = result >= 1000 ? result - 1000 : result;
        return nativeCode switch
        {
            3 => "AMD ADLX не смог запуститься. Проверь установленный драйвер Radeon.",
            7 => "Служба AMD ADLX завершена. Перезапусти BL-Launcher.",
            8 => "Не удалось инициализировать компонент AMD ADL, необходимый драйверу.",
            9 => "AMD ADLX не обнаружил подключённый дисплей.",
            12 => "GPU-масштабирование не поддерживается выбранным дисплеем или драйвером.",
            14 => "AMD GPU сейчас неактивен.",
            _ => "AMD ADLX вернул ошибку " + nativeCode + ". Обнови драйвер Radeon и повтори попытку."
        };
    }
}
