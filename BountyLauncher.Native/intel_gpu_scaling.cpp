#include <windows.h>
#include <vector>
#include <new>
#define CTL_APIEXPORT
#include "igcl_api.h"

namespace
{
    constexpr uint32_t IntelPciVendorId = 0x8086;

    struct IntelDisplayContext
    {
        ctl_api_handle_t api = nullptr;
        ctl_device_adapter_handle_t adapter = nullptr;
        ctl_display_output_handle_t output = nullptr;

        ~IntelDisplayContext()
        {
            if (api)
                ctlClose(api);
        }
    };

    static bool TryGetPrimaryTargetId(uint32_t* targetId)
    {
        if (!targetId)
            return false;

        UINT32 pathCount = 0;
        UINT32 modeCount = 0;
        LONG status = GetDisplayConfigBufferSizes(QDC_ONLY_ACTIVE_PATHS, &pathCount, &modeCount);
        if (status != ERROR_SUCCESS || pathCount == 0 || pathCount > 128 || modeCount > 256)
            return false;

        std::vector<DISPLAYCONFIG_PATH_INFO> paths(pathCount);
        std::vector<DISPLAYCONFIG_MODE_INFO> modes(modeCount);
        status = QueryDisplayConfig(
            QDC_ONLY_ACTIVE_PATHS,
            &pathCount,
            paths.data(),
            &modeCount,
            modes.data(),
            nullptr);
        if (status != ERROR_SUCCESS)
            return false;

        for (UINT32 i = 0; i < pathCount; ++i)
        {
            const auto& path = paths[i];
            if (path.sourceInfo.modeInfoIdx == DISPLAYCONFIG_PATH_MODE_IDX_INVALID)
                continue;
            if (path.sourceInfo.modeInfoIdx >= modeCount)
                continue;

            const auto& mode = modes[path.sourceInfo.modeInfoIdx];
            if (mode.infoType != DISPLAYCONFIG_MODE_INFO_TYPE_SOURCE)
                continue;
            if (mode.sourceMode.position.x == 0 && mode.sourceMode.position.y == 0)
            {
                *targetId = path.targetInfo.id;
                return true;
            }
        }

        return false;
    }

    static int OpenPrimaryIntelDisplay(IntelDisplayContext& context)
    {
        uint32_t primaryTargetId = 0;
        if (!TryGetPrimaryTargetId(&primaryTargetId))
            return 3001;

        ctl_init_args_t initArgs{};
        initArgs.AppVersion = CTL_MAKE_VERSION(CTL_IMPL_MAJOR_VERSION, CTL_IMPL_MINOR_VERSION);
        initArgs.flags = 0;
        initArgs.Size = sizeof(initArgs);
        initArgs.Version = 0;

        ctl_result_t result = ctlInit(&initArgs, &context.api);
        if (result != CTL_RESULT_SUCCESS)
            return 3000 + static_cast<int>(result);

        uint32_t adapterCount = 0;
        result = ctlEnumerateDevices(context.api, &adapterCount, nullptr);
        if (result != CTL_RESULT_SUCCESS)
            return 3100 + static_cast<int>(result);
        if (adapterCount == 0 || adapterCount > 32)
            return 3101;

        std::vector<ctl_device_adapter_handle_t> adapters(adapterCount);
        result = ctlEnumerateDevices(context.api, &adapterCount, adapters.data());
        if (result != CTL_RESULT_SUCCESS)
            return 3100 + static_cast<int>(result);

        for (auto adapter : adapters)
        {
            ctl_device_adapter_properties_t adapterProperties{};
            adapterProperties.Size = sizeof(adapterProperties);
            adapterProperties.Version = 0;
            result = ctlGetDeviceProperties(adapter, &adapterProperties);
            if (result != CTL_RESULT_SUCCESS || adapterProperties.pci_vendor_id != IntelPciVendorId)
                continue;

            uint32_t outputCount = 0;
            result = ctlEnumerateDisplayOutputs(adapter, &outputCount, nullptr);
            if (result != CTL_RESULT_SUCCESS || outputCount == 0 || outputCount > 64)
                continue;

            std::vector<ctl_display_output_handle_t> outputs(outputCount);
            result = ctlEnumerateDisplayOutputs(adapter, &outputCount, outputs.data());
            if (result != CTL_RESULT_SUCCESS)
                continue;

            ctl_display_output_handle_t fallbackOutput = nullptr;
            for (auto output : outputs)
            {
                ctl_display_properties_t displayProperties{};
                displayProperties.Size = sizeof(displayProperties);
                displayProperties.Version = 0;
                result = ctlGetDisplayProperties(output, &displayProperties);
                if (result != CTL_RESULT_SUCCESS)
                    continue;

                if (!fallbackOutput)
                    fallbackOutput = output;

                if (displayProperties.Os_display_encoder_handle.WindowsDisplayEncoderID == primaryTargetId)
                {
                    context.adapter = adapter;
                    context.output = output;
                    return 0;
                }
            }

            // Some OEM drivers expose one output but do not publish its Windows target ID.
            if (outputs.size() == 1 && fallbackOutput)
            {
                context.adapter = adapter;
                context.output = fallbackOutput;
                return 0;
            }
        }

        return 0;
    }

    static int GetState(int* supported, int* enabled)
    {
        if (!supported || !enabled)
            return 3201;

        *supported = 0;
        *enabled = 0;

        IntelDisplayContext context;
        const int openStatus = OpenPrimaryIntelDisplay(context);
        if (openStatus != 0)
            return openStatus;
        if (!context.output)
            return 0;

        ctl_scaling_caps_t caps{};
        caps.Size = sizeof(caps);
        caps.Version = 0;
        ctl_result_t result = ctlGetSupportedScalingCapability(context.output, &caps);
        if (result != CTL_RESULT_SUCCESS)
            return 3200 + static_cast<int>(result);

        if ((caps.SupportedScaling & CTL_SCALING_TYPE_FLAG_STRETCHED) == 0)
            return 0;

        ctl_scaling_settings_t current{};
        current.Size = sizeof(current);
        current.Version = 1;
        result = ctlGetCurrentScaling(context.output, &current);
        if (result != CTL_RESULT_SUCCESS)
            return 3300 + static_cast<int>(result);

        *supported = 1;
        *enabled = current.Enable &&
                   current.ScalingType == CTL_SCALING_TYPE_FLAG_STRETCHED
            ? 1
            : 0;
        return 0;
    }

    static int SetState(int enabled)
    {
        IntelDisplayContext context;
        const int openStatus = OpenPrimaryIntelDisplay(context);
        if (openStatus != 0)
            return openStatus;
        if (!context.output)
            return 3401;

        ctl_scaling_caps_t caps{};
        caps.Size = sizeof(caps);
        caps.Version = 0;
        ctl_result_t result = ctlGetSupportedScalingCapability(context.output, &caps);
        if (result != CTL_RESULT_SUCCESS)
            return 3200 + static_cast<int>(result);
        if ((caps.SupportedScaling & CTL_SCALING_TYPE_FLAG_STRETCHED) == 0)
            return 3402;

        ctl_scaling_settings_t current{};
        current.Size = sizeof(current);
        current.Version = 1;
        result = ctlGetCurrentScaling(context.output, &current);
        if (result != CTL_RESULT_SUCCESS)
            return 3300 + static_cast<int>(result);

        current.Enable = enabled != 0;
        if (enabled)
            current.ScalingType = CTL_SCALING_TYPE_FLAG_STRETCHED;
        current.Size = sizeof(current);
        current.Version = 1;
        current.HardwareModeSet = false;

        result = ctlSetCurrentScaling(context.output, &current);
        if (result != CTL_RESULT_SUCCESS)
            return 3500 + static_cast<int>(result);

        ctl_scaling_settings_t verify{};
        verify.Size = sizeof(verify);
        verify.Version = 1;
        result = ctlGetCurrentScaling(context.output, &verify);
        if (result != CTL_RESULT_SUCCESS)
            return 3600 + static_cast<int>(result);

        const bool applied = enabled
            ? (verify.Enable && verify.ScalingType == CTL_SCALING_TYPE_FLAG_STRETCHED)
            : !verify.Enable;
        return applied ? 0 : 3601;
    }
}

extern "C" __declspec(dllexport) int __cdecl BLLauncher_GetIntelGpuStretchState(
    int* supported,
    int* enabled)
{
    try
    {
        return GetState(supported, enabled);
    }
    catch (const std::bad_alloc&)
    {
        return 3701;
    }
    catch (...)
    {
        return 3702;
    }
}

extern "C" __declspec(dllexport) int __cdecl BLLauncher_SetIntelGpuStretch(
    int enabled)
{
    try
    {
        return SetState(enabled != 0 ? 1 : 0);
    }
    catch (const std::bad_alloc&)
    {
        return 3701;
    }
    catch (...)
    {
        return 3702;
    }
}
