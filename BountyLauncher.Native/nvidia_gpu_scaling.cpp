#include <windows.h>
#include <vector>
#include <new>
#include "nvapi.h"

namespace
{
    constexpr NvU32 NvapiInitializeId = 0x0150e828;
    constexpr NvU32 NvapiUnloadId = 0xd22bdd7e;
    constexpr NvU32 NvapiGetPrimaryDisplayId = 0xae457190;
    constexpr NvU32 NvapiGetDisplayConfigId = 0x11abccf8;
    constexpr NvU32 NvapiSetDisplayConfigId = 0x5d8cf8de;

    using NvApiQueryInterfaceFn = void* (__cdecl*)(NvU32);
    using NvApiInitializeFn = NvAPI_Status (__cdecl*)();
    using NvApiUnloadFn = NvAPI_Status (__cdecl*)();
    using NvApiGetPrimaryDisplayIdFn = NvAPI_Status (__cdecl*)(const char*, NvU32*);
    using NvApiGetDisplayConfigFn = NvAPI_Status (__cdecl*)(NvU32*, NV_DISPLAYCONFIG_PATH_INFO*);
    using NvApiSetDisplayConfigFn = NvAPI_Status (__cdecl*)(NvU32, NV_DISPLAYCONFIG_PATH_INFO*, NvU32);

    struct NvApiContext
    {
        HMODULE module = nullptr;
        NvApiQueryInterfaceFn query = nullptr;
        NvApiUnloadFn unload = nullptr;
        NvApiGetPrimaryDisplayIdFn getPrimaryDisplayId = nullptr;
        NvApiGetDisplayConfigFn getDisplayConfig = nullptr;
        NvApiSetDisplayConfigFn setDisplayConfig = nullptr;
        bool initialized = false;

        ~NvApiContext()
        {
            if (initialized && unload)
                unload();
            if (module)
                FreeLibrary(module);
        }
    };

    static void* Resolve(NvApiContext& context, NvU32 id)
    {
        return context.query ? context.query(id) : nullptr;
    }

    static int OpenNvApi(NvApiContext& context)
    {
        context.module = LoadLibraryW(L"nvapi64.dll");
        if (!context.module)
            return 2001;

        context.query = reinterpret_cast<NvApiQueryInterfaceFn>(
            GetProcAddress(context.module, "nvapi_QueryInterface"));
        if (!context.query)
            return 2002;

        auto initialize = reinterpret_cast<NvApiInitializeFn>(
            Resolve(context, NvapiInitializeId));
        context.unload = reinterpret_cast<NvApiUnloadFn>(
            Resolve(context, NvapiUnloadId));
        context.getPrimaryDisplayId = reinterpret_cast<NvApiGetPrimaryDisplayIdFn>(
            Resolve(context, NvapiGetPrimaryDisplayId));
        context.getDisplayConfig = reinterpret_cast<NvApiGetDisplayConfigFn>(
            Resolve(context, NvapiGetDisplayConfigId));
        context.setDisplayConfig = reinterpret_cast<NvApiSetDisplayConfigFn>(
            Resolve(context, NvapiSetDisplayConfigId));

        if (!initialize || !context.unload || !context.getPrimaryDisplayId ||
            !context.getDisplayConfig || !context.setDisplayConfig)
            return 2003;

        const NvAPI_Status initStatus = initialize();
        if (initStatus != NVAPI_OK)
            return 2000 + static_cast<int>(initStatus);

        context.initialized = true;
        return 0;
    }

    struct NvDisplayConfiguration
    {
        std::vector<NV_DISPLAYCONFIG_PATH_INFO> paths;
        std::vector<std::vector<NV_DISPLAYCONFIG_PATH_TARGET_INFO>> targets;
        std::vector<std::vector<NV_DISPLAYCONFIG_PATH_ADVANCED_TARGET_INFO>> details;
        NvU32 primaryDisplayId = 0;
        bool hasPrimaryNvidiaOutput = false;
        size_t primaryPathIndex = 0;
        size_t primaryTargetIndex = 0;
    };

    static int GetPrimaryNvidiaDisplayId(NvApiContext& context, NvU32* displayId)
    {
        if (!displayId)
            return 2004;

        for (DWORD index = 0; index < 32; ++index)
        {
            DISPLAY_DEVICEW device{};
            device.cb = sizeof(device);
            if (!EnumDisplayDevicesW(nullptr, index, &device, 0))
                break;
            if ((device.StateFlags & DISPLAY_DEVICE_PRIMARY_DEVICE) == 0)
                continue;

            // NVAPI expects the GDI name such as "\\DISPLAY1", without the Win32 "\\.\\" prefix.
            const wchar_t* suffix = device.DeviceName;
            if (wcsncmp(suffix, L"\\\\.\\", 4) == 0)
                suffix += 4;

            wchar_t nvDisplayName[128]{};
            if (swprintf_s(nvDisplayName, L"\\\\%s", suffix) < 0)
                return 2005;

            char narrowName[256]{};
            if (WideCharToMultiByte(CP_ACP, 0, nvDisplayName, -1,
                                    narrowName, static_cast<int>(sizeof(narrowName)),
                                    nullptr, nullptr) == 0)
                return 2005;

            const NvAPI_Status status = context.getPrimaryDisplayId(narrowName, displayId);
            return status == NVAPI_OK ? 0 : 2000 + static_cast<int>(status);
        }

        return 2006;
    }

    static int ReadDisplayConfiguration(NvApiContext& context, NvDisplayConfiguration& config)
    {
        const int primaryStatus = GetPrimaryNvidiaDisplayId(context, &config.primaryDisplayId);
        if (primaryStatus != 0)
            return primaryStatus;
        if (status != NVAPI_OK)
            return 2100 + static_cast<int>(status);

        // Pass 1: get the number of active display paths.
        NvU32 pathCount = 0;
        status = context.getDisplayConfig(&pathCount, nullptr);
        if (status != NVAPI_OK || pathCount == 0 || pathCount > 64)
            return status == NVAPI_OK ? 2101 : 2100 + static_cast<int>(status);

        // Pass 2: get path metadata, including each path's target count.
        config.paths.resize(pathCount);
        for (auto& path : config.paths)
        {
            ZeroMemory(&path, sizeof(path));
            path.version = NV_DISPLAYCONFIG_PATH_INFO_VER;
        }

        status = context.getDisplayConfig(&pathCount, config.paths.data());
        if (status != NVAPI_OK)
            return 2100 + static_cast<int>(status);
        if (pathCount == 0 || pathCount > 64)
            return 2102;
        config.paths.resize(pathCount);

        // Pass 3: allocate each path's target array and NVIDIA advanced details.
        config.targets.resize(pathCount);
        config.details.resize(pathCount);
        for (size_t pathIndex = 0; pathIndex < config.paths.size(); ++pathIndex)
        {
            auto& path = config.paths[pathIndex];
            if (path.targetInfoCount > 32)
                return 2103;

            config.targets[pathIndex].resize(path.targetInfoCount);
            config.details[pathIndex].resize(path.targetInfoCount);
            for (size_t targetIndex = 0; targetIndex < path.targetInfoCount; ++targetIndex)
            {
                auto& target = config.targets[pathIndex][targetIndex];
                ZeroMemory(&target, sizeof(target));

                if (!path.IsNonNVIDIAAdapter)
                {
                    auto& details = config.details[pathIndex][targetIndex];
                    ZeroMemory(&details, sizeof(details));
                    details.version = NV_DISPLAYCONFIG_PATH_ADVANCED_TARGET_INFO_VER;
                    target.details = &details;
                }
                else
                {
                    target.details = nullptr;
                }
            }

            path.targetInfo = config.targets[pathIndex].empty()
                ? nullptr
                : config.targets[pathIndex].data();
        }

        status = context.getDisplayConfig(&pathCount, config.paths.data());
        if (status != NVAPI_OK)
            return 2100 + static_cast<int>(status);

        for (size_t pathIndex = 0; pathIndex < config.paths.size(); ++pathIndex)
        {
            const auto& path = config.paths[pathIndex];
            if (path.IsNonNVIDIAAdapter)
                continue;

            for (size_t targetIndex = 0; targetIndex < config.targets[pathIndex].size(); ++targetIndex)
            {
                const auto& target = config.targets[pathIndex][targetIndex];
                if (target.displayId == config.primaryDisplayId && target.details != nullptr)
                {
                    config.hasPrimaryNvidiaOutput = true;
                    config.primaryPathIndex = pathIndex;
                    config.primaryTargetIndex = targetIndex;
                    return 0;
                }
            }
        }

        return 0;
    }

    static int GetState(int* supported, int* enabled)
    {
        if (!supported || !enabled)
            return 2004;
        *supported = 0;
        *enabled = 0;

        NvApiContext context;
        const int openStatus = OpenNvApi(context);
        if (openStatus != 0)
            return openStatus;

        NvDisplayConfiguration config;
        const int configStatus = ReadDisplayConfiguration(context, config);
        if (configStatus != 0)
            return configStatus;

        if (!config.hasPrimaryNvidiaOutput)
            return 0;

        const auto& target = config.targets[config.primaryPathIndex][config.primaryTargetIndex];
        *supported = 1;
        *enabled = target.details &&
                   target.details->scaling == NV_SCALING_GPU_SCALING_TO_NATIVE
            ? 1
            : 0;
        return 0;
    }

    static int SetState(int enabled)
    {
        NvApiContext context;
        const int openStatus = OpenNvApi(context);
        if (openStatus != 0)
            return openStatus;

        NvDisplayConfiguration config;
        const int configStatus = ReadDisplayConfiguration(context, config);
        if (configStatus != 0)
            return configStatus;
        if (!config.hasPrimaryNvidiaOutput)
            return 2201;

        auto& target = config.targets[config.primaryPathIndex][config.primaryTargetIndex];
        if (!target.details)
            return 2202;

        target.details->scaling = enabled
            ? NV_SCALING_GPU_SCALING_TO_NATIVE
            : NV_SCALING_GPU_SCANOUT_TO_NATIVE;

        NvAPI_Status status = context.setDisplayConfig(
            static_cast<NvU32>(config.paths.size()),
            config.paths.data(),
            NV_DISPLAYCONFIG_VALIDATE_ONLY);
        if (status != NVAPI_OK)
            return 2300 + static_cast<int>(status);

        status = context.setDisplayConfig(
            static_cast<NvU32>(config.paths.size()),
            config.paths.data(),
            0);
        if (status != NVAPI_OK)
            return 2400 + static_cast<int>(status);

        return 0;
    }
}

extern "C" __declspec(dllexport) int __cdecl BLLauncher_GetNvidiaGpuStretchState(
    int* supported,
    int* enabled)
{
    try
    {
        return GetState(supported, enabled);
    }
    catch (const std::bad_alloc&)
    {
        return 2501;
    }
    catch (...)
    {
        return 2502;
    }
}

extern "C" __declspec(dllexport) int __cdecl BLLauncher_SetNvidiaGpuStretch(
    int enabled)
{
    try
    {
        return SetState(enabled != 0 ? 1 : 0);
    }
    catch (const std::bad_alloc&)
    {
        return 2501;
    }
    catch (...)
    {
        return 2502;
    }
}
