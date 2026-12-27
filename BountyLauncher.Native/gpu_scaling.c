#include <string.h>
#include "ADLXHelper/Windows/C/ADLXHelper.h"
#include "ISystem.h"
#include "IDisplays.h"
#include "IDisplaySettings.h"

static int FinishAdlx(ADLX_RESULT result)
{
    ADLXHelper_Terminate();
    return ADLX_SUCCEEDED(result) ? 0 : (1000 + (int)result);
}

static ADLX_RESULT GetFirstDisplay(
    IADLXDisplayServices** displayServices,
    IADLXDisplayList** displayList,
    IADLXDisplay** display)
{
    ADLX_RESULT result;
    IADLXSystem* systemServices = ADLXHelper_GetSystemServices();
    if (systemServices == NULL)
        return ADLX_FAIL;

    result = systemServices->pVtbl->GetDisplaysServices(systemServices, displayServices);
    if (ADLX_FAILED(result))
        return result;

    result = (*displayServices)->pVtbl->GetDisplays(*displayServices, displayList);
    if (ADLX_FAILED(result))
        return result;

    if ((*displayList)->pVtbl->Size((IADLXList*)(*displayList)) == 0)
        return ADLX_NOT_FOUND;

    result = (*displayList)->pVtbl->At_DisplayList(*displayList, 0, display);
    return result;
}

static void ReleaseDisplayObjects(
    IADLXDisplayGPUScaling* gpuScaling,
    IADLXDisplayScalingMode* scalingMode,
    IADLXDisplay* display,
    IADLXDisplayList* displayList,
    IADLXDisplayServices* displayServices)
{
    if (gpuScaling != NULL)
        gpuScaling->pVtbl->Release(gpuScaling);
    if (scalingMode != NULL)
        scalingMode->pVtbl->Release(scalingMode);
    if (display != NULL)
        display->pVtbl->Release(display);
    if (displayList != NULL)
        displayList->pVtbl->Release(displayList);
    if (displayServices != NULL)
        displayServices->pVtbl->Release(displayServices);
}

__declspec(dllexport) int __cdecl BLLauncher_GetAmdGpuStretchState(
    int* supported,
    int* enabled)
{
    ADLX_RESULT result;
    IADLXDisplayServices* displayServices = NULL;
    IADLXDisplayList* displayList = NULL;
    IADLXDisplay* display = NULL;
    IADLXDisplayGPUScaling* gpuScaling = NULL;
    adlx_bool isSupported = false;
    adlx_bool isEnabled = false;

    if (supported == NULL || enabled == NULL)
        return 1000 + (int)ADLX_INVALID_ARGS;
    *supported = 0;
    *enabled = 0;

    result = ADLXHelper_Initialize();
    if (ADLX_FAILED(result))
        return 1000 + (int)result;

    result = GetFirstDisplay(&displayServices, &displayList, &display);
    if (ADLX_SUCCEEDED(result))
        result = displayServices->pVtbl->GetGPUScaling(displayServices, display, &gpuScaling);
    if (ADLX_SUCCEEDED(result))
        result = gpuScaling->pVtbl->IsSupported(gpuScaling, &isSupported);
    if (ADLX_SUCCEEDED(result) && isSupported)
        result = gpuScaling->pVtbl->IsEnabled(gpuScaling, &isEnabled);

    if (ADLX_SUCCEEDED(result))
    {
        *supported = isSupported ? 1 : 0;
        *enabled = isEnabled ? 1 : 0;
    }

    ReleaseDisplayObjects(gpuScaling, NULL, display, displayList, displayServices);
    return FinishAdlx(result);
}

__declspec(dllexport) int __cdecl BLLauncher_SetAmdGpuStretch(int enabled)
{
    ADLX_RESULT result;
    IADLXDisplayServices* displayServices = NULL;
    IADLXDisplayList* displayList = NULL;
    IADLXDisplay* display = NULL;
    IADLXDisplayGPUScaling* gpuScaling = NULL;
    IADLXDisplayScalingMode* scalingMode = NULL;
    adlx_bool isSupported = false;

    result = ADLXHelper_Initialize();
    if (ADLX_FAILED(result))
        return 1000 + (int)result;

    result = GetFirstDisplay(&displayServices, &displayList, &display);
    if (ADLX_SUCCEEDED(result))
        result = displayServices->pVtbl->GetGPUScaling(displayServices, display, &gpuScaling);
    if (ADLX_SUCCEEDED(result))
        result = gpuScaling->pVtbl->IsSupported(gpuScaling, &isSupported);

    if (ADLX_SUCCEEDED(result) && !isSupported)
        result = ADLX_NOT_SUPPORTED;

    if (ADLX_SUCCEEDED(result) && enabled)
    {
        result = displayServices->pVtbl->GetScalingMode(displayServices, display, &scalingMode);
        if (ADLX_SUCCEEDED(result))
        {
            adlx_bool modeSupported = false;
            result = scalingMode->pVtbl->IsSupported(scalingMode, &modeSupported);
            if (ADLX_SUCCEEDED(result) && !modeSupported)
                result = ADLX_NOT_SUPPORTED;
            if (ADLX_SUCCEEDED(result))
                result = scalingMode->pVtbl->SetMode(scalingMode, FULL_PANEL);
        }
    }

    if (ADLX_SUCCEEDED(result))
        result = gpuScaling->pVtbl->SetEnabled(gpuScaling, enabled ? true : false);

    ReleaseDisplayObjects(gpuScaling, scalingMode, display, displayList, displayServices);
    return FinishAdlx(result);
}
