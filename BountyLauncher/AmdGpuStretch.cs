using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Windows;

namespace BountyLauncher;

public partial class MainWindow
{
    private enum GpuScalingProvider
    {
        Amd,
        Nvidia,
        Intel
    }

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int NativeGetGpuStretchState(out int supported, out int enabled);

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int NativeSetGpuStretch(int enabled);

    private sealed record GpuScalingApi(
        GpuScalingProvider Provider,
        string DisplayName,
        NativeGetGpuStretchState GetState,
        NativeSetGpuStretch SetState);

    private static readonly Lazy<IntPtr> GpuScalingHelperModule = new(LoadGpuScalingHelperModule);

    private static readonly Lazy<GpuScalingApi[]> GpuScalingApis = new(() =>
    {
        var module = GpuScalingHelperModule.Value;
        return new[]
        {
            new GpuScalingApi(
                GpuScalingProvider.Nvidia,
                "NVIDIA",
                Export<NativeGetGpuStretchState>(module, "BLLauncher_GetNvidiaGpuStretchState"),
                Export<NativeSetGpuStretch>(module, "BLLauncher_SetNvidiaGpuStretch")),
            new GpuScalingApi(
                GpuScalingProvider.Intel,
                "Intel Graphics",
                Export<NativeGetGpuStretchState>(module, "BLLauncher_GetIntelGpuStretchState"),
                Export<NativeSetGpuStretch>(module, "BLLauncher_SetIntelGpuStretch")),
            new GpuScalingApi(
                GpuScalingProvider.Amd,
                "AMD Radeon",
                Export<NativeGetGpuStretchState>(module, "BLLauncher_GetAmdGpuStretchState"),
                Export<NativeSetGpuStretch>(module, "BLLauncher_SetAmdGpuStretch"))
        };
    });

    private static T Export<T>(IntPtr module, string name) where T : Delegate
    {
        return Marshal.GetDelegateForFunctionPointer<T>(NativeLibrary.GetExport(module, name));
    }

    private static IntPtr LoadGpuScalingHelperModule()
    {
        const string resourceName = "BountyLauncher.bl-gpu-scaling-helper.dll";
        using var resource = Assembly.GetExecutingAssembly().GetManifestResourceStream(resourceName);
        if (resource is null)
            throw new DllNotFoundException(
                "В этой Windows-сборке отсутствует общий модуль GPU Scaling. Установи актуальную версию Bounty Launcher.");

        if (resource.Length <= 0 || resource.Length > 40 * 1024 * 1024)
            throw new BadImageFormatException("Встроенный модуль GPU Scaling имеет недопустимый размер.");

        using var memory = new MemoryStream();
        resource.CopyTo(memory);
        var bytes = memory.ToArray();
        var digest = SHA256.HashData(bytes);
        var fileName = "bl-gpu-scaling-" + Convert.ToHexString(digest.AsSpan(0, 8)) + ".dll";
        var directory = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "BOUNTY CLIENT", "native");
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

    private bool TryGetActiveGpuScalingApi(
        out GpuScalingApi? activeApi,
        out int enabled,
        out string diagnostic)
    {
        activeApi = null;
        enabled = 0;
        diagnostic = string.Empty;

        try
        {
            foreach (var api in GpuScalingApis.Value)
            {
                var result = api.GetState(out var supported, out var currentEnabled);
                if (result == 0 && supported != 0)
                {
                    activeApi = api;
                    enabled = currentEnabled != 0 ? 1 : 0;
                    return true;
                }

                if (result != 0)
                {
                    diagnostic = api.DisplayName + ": " + DescribeGpuScalingError(api.Provider, result);
                }
            }

            return false;
        }
        catch (DllNotFoundException ex)
        {
            diagnostic = ex.Message;
            return false;
        }
        catch (EntryPointNotFoundException)
        {
            diagnostic = "Общий модуль GPU Scaling несовместим с этой версией Bounty Launcher.";
            return false;
        }
        catch (BadImageFormatException)
        {
            diagnostic = "Разрядность общего GPU-модуля не совпадает с Bounty Launcher x64.";
            return false;
        }
        catch (Exception ex)
        {
            diagnostic = ex.Message;
            return false;
        }
    }

    private string GetGpuStretchStatusText()
    {
        if (TryGetActiveGpuScalingApi(out var api, out var enabled, out var diagnostic) &&
            api is not null)
        {
            return enabled != 0
                ? $"{api.DisplayName}: аппаратное GPU-растягивание включено."
                : $"{api.DisplayName}: аппаратное GPU-растягивание выключено.";
        }

        return string.IsNullOrWhiteSpace(diagnostic)
            ? "Не найден подключённый к основному экрану AMD-, NVIDIA- или Intel-драйвер с поддержкой GPU Scaling."
            : "GPU Scaling недоступен. " + diagnostic;
    }

    private void SetGpuStretchEnabled(bool enabled)
    {
        if (!TryGetActiveGpuScalingApi(out var api, out var current, out var diagnostic) ||
            api is null)
        {
            MessageBox.Show(
                string.IsNullOrWhiteSpace(diagnostic)
                    ? "Основной монитор не подключён к поддерживаемому AMD-, NVIDIA- или Intel-драйверу GPU Scaling."
                    : diagnostic,
                "Bounty Launcher — GPU Scaling",
                MessageBoxButton.OK,
                MessageBoxImage.Information);
            return;
        }

        if ((current != 0) == enabled)
        {
            MessageBox.Show(
                enabled
                    ? $"{api.DisplayName}: GPU-растягивание уже включено."
                    : $"{api.DisplayName}: GPU-растягивание уже выключено.",
                "Bounty Launcher — GPU Scaling",
                MessageBoxButton.OK,
                MessageBoxImage.Information);
            return;
        }

        try
        {
            var result = api.SetState(enabled ? 1 : 0);
            if (result != 0)
            {
                MessageBox.Show(
                    api.DisplayName + ": " + DescribeGpuScalingError(api.Provider, result),
                    "Bounty Launcher — GPU Scaling",
                    MessageBoxButton.OK,
                    MessageBoxImage.Warning);
                return;
            }

            var verifyResult = api.GetState(out var supported, out var applied);
            if (verifyResult != 0 || supported == 0 || (applied != 0) != enabled)
            {
                MessageBox.Show(
                    $"{api.DisplayName} не подтвердил новое состояние GPU Scaling. " +
                    "Возможно, видеодрайвер или дисплей не поддерживает выбранный режим.",
                    "Bounty Launcher — GPU Scaling",
                    MessageBoxButton.OK,
                    MessageBoxImage.Warning);
                return;
            }

            StatusText.Text = enabled
                ? $"{api.DisplayName}: GPU-растягивание включено средствами видеодрайвера."
                : $"{api.DisplayName}: GPU-растягивание выключено; выбран режим без растяжения.";

            MessageBox.Show(
                StatusText.Text,
                "Bounty Launcher — GPU Scaling",
                MessageBoxButton.OK,
                MessageBoxImage.Information);
        }
        catch (Exception ex)
        {
            SaveDiagnostic("GPU scaling", ex);
            MessageBox.Show(ex.Message, "Bounty Launcher — GPU Scaling",
                MessageBoxButton.OK, MessageBoxImage.Warning);
        }
    }

    private static string DescribeGpuScalingError(GpuScalingProvider provider, int result)
    {
        if (provider == GpuScalingProvider.Amd)
        {
            var code = result >= 1000 ? result - 1000 : result;
            return code switch
            {
                3 => "AMD ADLX не смог запуститься. Проверь установленный драйвер Radeon.",
                7 => "Служба AMD ADLX завершена. Перезапусти Bounty Launcher.",
                8 => "Не удалось инициализировать компонент AMD ADL, необходимый драйверу.",
                9 => "AMD ADLX не обнаружил подключённый дисплей.",
                12 => "GPU-масштабирование не поддерживается выбранным дисплеем или драйвером.",
                14 => "AMD GPU сейчас неактивен.",
                _ => "AMD ADLX вернул ошибку " + code + ". Проверь драйвер Radeon."
            };
        }

        if (provider == GpuScalingProvider.Nvidia)
        {
            if (result >= 2000 && result < 3000)
                return "NVAPI: " + (result switch
                {
                    2001 => "драйвер NVIDIA или nvapi64.dll не найден.",
                    2002 => "в драйвере отсутствует nvapi_QueryInterface.",
                    2003 => "драйвер NVIDIA не предоставляет нужные функции управления дисплеем.",
                    2101 => "активная конфигурация дисплеев не найдена.",
                    2102 => "драйвер вернул недопустимое количество дисплеев.",
                    2103 => "драйвер вернул слишком много целей отображения.",
                    2201 => "основной дисплей не подключён к NVIDIA GPU.",
                    2202 => "NVIDIA не предоставила параметры масштабирования основного дисплея.",
                    _ => "код ошибки " + (result - 2000) + "."
                });

            return "NVAPI вернул ошибку " + result + ". Проверь драйвер NVIDIA.";
        }

        if (result >= 3000 && result < 4000)
        {
            return result switch
            {
                3001 => "не удалось определить основной монитор Windows.",
                3101 => "Intel IGCL не обнаружил графический адаптер.",
                3401 => "основной монитор не подключён к Intel GPU.",
                3402 => "этот дисплей или драйвер Intel не поддерживает режим Stretched.",
                3601 => "драйвер Intel не подтвердил применение режима Stretched.",
                _ => "Intel IGCL вернул код " + result + ". Проверь актуальность Intel Graphics Driver."
            };
        }

        return provider + ": ошибка GPU Scaling " + result + ".";
    }
}
