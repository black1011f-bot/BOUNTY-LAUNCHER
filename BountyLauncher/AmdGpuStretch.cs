using System;
using System.Runtime.InteropServices;
using System.Windows;

namespace BountyLauncher;

public partial class MainWindow
{
    [DllImport("bl-adlx-helper.dll",
        EntryPoint = "BLLauncher_GetAmdGpuStretchState",
        CallingConvention = CallingConvention.Cdecl)]
    private static extern int GetAmdGpuStretchState(out int supported, out int enabled);

    [DllImport("bl-adlx-helper.dll",
        EntryPoint = "BLLauncher_SetAmdGpuStretch",
        CallingConvention = CallingConvention.Cdecl)]
    private static extern int SetAmdGpuStretch(int enabled);

    private string GetAmdGpuStretchStatusText()
    {
        try
        {
            var result = GetAmdGpuStretchState(out var supported, out var enabled);
            if (result != 0)
                return DescribeAdlxError(result);

            if (supported == 0)
                return "AMD-драйвер найден, но GPU-масштабирование не поддерживается текущим дисплеем.";

            return enabled != 0
                ? "GPU-масштабирование AMD включено."
                : "GPU-масштабирование AMD выключено.";
        }
        catch (DllNotFoundException)
        {
            return "AMD ADLX-модуль не включён в эту сборку. Для работы нужен драйвер AMD Radeon.";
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
            var result = GetAmdGpuStretchState(out var supported, out var current);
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

            result = SetAmdGpuStretch(enabled ? 1 : 0);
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
        catch (DllNotFoundException)
        {
            MessageBox.Show(
                "AMD ADLX-модуль не найден. Установи актуальный драйвер AMD Radeon и используй Windows-сборку с native ADLX helper.",
                "BL-Launcher — GPU-масштабирование",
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
            8 => "Служба AMD ADLX завершена. Перезапусти BL-Launcher.",
            9 => "AMD ADLX не обнаружил подключённый дисплей.",
            12 => "GPU-масштабирование не поддерживается выбранным дисплеем или драйвером.",
            13 => "AMD GPU сейчас неактивен.",
            _ => "AMD ADLX вернул ошибку " + nativeCode + ". Обнови драйвер Radeon и повтори попытку."
        };
    }
}
