# BL-Launcher

**BL-Launcher** is a native Windows desktop launcher for Minecraft: Java Edition.

The application is designed specifically for Windows PC. It uses a desktop navigation layout, mouse and keyboard interaction, Windows window controls, and a separate Minecraft game window.

## Windows edition

- Native WPF application for Windows 10/11 x64.
- Minecraft Java version catalog and version selection.
- Installation and launch through CmlLib.Core.
- Microsoft account sign-in for accounts that own Minecraft: Java Edition.
- Offline profile with a custom nickname.
- RAM allocation selector.
- PNG skin import and a 3D character preview.
- Automatic attempt to retrieve the official Microsoft profile skin.
- Standard Windows Java Edition directory: `%APPDATA%\\.minecraft`, including `mods`, `resourcepacks`, `shaderpacks`, `saves`, `screenshots`, `logs`, `versions`, `libraries`, and `assets`.
- Official Fabric, Quilt, Forge, and NeoForge installation for the selected Minecraft version; compatible mod `.jar` files can be added to `mods`.
- Clean Vanilla profiles can be created beside imported modpacks, with their own version selection and game directory.
- Import of Modrinth `.mrpack` files into isolated Windows game profiles under `%APPDATA%\\.minecraft\\instances`, including client files and overrides. Vanilla, Fabric, Quilt, Forge, and NeoForge loader profiles are supported. Loader installers run with cancellation and cleanup.
- CurseForge modpack search through the official API, latest-file installation, and ZIP manifest import into isolated profiles. Fabric, Quilt, Forge, and NeoForge loaders are recognized; manifest files and their SHA-1/MD5 hashes are checked before installation.
- CurseForge uses a user-supplied API key. The key is encrypted with Windows DPAPI for the current Windows user; BL-Launcher does not ship a shared CurseForge key.
- Manual installation of `.jar` mods, zipped resource packs, and shader packs into the active profile's standard Minecraft folders.
- Editable PC keyboard and mouse controls written to the active profile's `options.txt`, including movement, actions, hotbar slots, screenshots, view switching, and mouse buttons, with a reset-to-default option.
- Configurable keystrokes/mouse HUD, live display of physically pressed keyboard keys, mouse buttons and wheel, Minecraft-process CPU meter, custom crosshair, and hotkey-only desktop BL-Menu (default `P`). The configurable Escape replacement opens BL-Menu instead of Minecraft's pause screen.
- Actual Windows game-window size/position and borderless mode adjustments. Optional GPU scaling switches the monitor to a supported display mode temporarily and restores the original mode when the overlay closes; the fill/aspect policy itself remains controlled by the GPU driver.
- Native MP4 game-window recording with system audio/microphone options and H.264 hardware encoding when available. RTMP/RTMPS live streaming is available from BL-Menu through an external FFmpeg executable, with optional WASAPI system-audio loopback and x264/NVENC/AMF/QSV encoders.
- Configurable BL-Launcher UI scale, panel opacity, and page transitions. Launcher settings and skin preview data are stored in `%APPDATA%\\BL-Launcher`. Videos are played in a built-in WPF player with system-player fallback for unsupported codecs; the launcher video folder is `%USERPROFILE%\\Videos\\BL-Launcher`.

## Build from source

Requirements:
- Windows 10/11 x64
- .NET 8 SDK

Commands:

```powershell
dotnet restore BountyLauncher/BountyLauncher.csproj
dotnet build BountyLauncher/BountyLauncher.csproj -c Release
dotnet publish BountyLauncher/BountyLauncher.csproj -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true -o publish
```

GitHub Actions builds a self-contained Windows x64 executable and publishes it as `BL-Launcher-Windows.exe`.

## Accounts

An offline profile is not a Microsoft account and does not grant a Minecraft licence. It works only where offline-mode accounts are allowed. Servers that require an authenticated Microsoft session, Realms, and other premium services require a Microsoft account that owns Minecraft: Java Edition.

The first launch needs an internet connection to download Minecraft libraries, assets, and the required Java runtime. The launcher executable does not contain Minecraft game files. A separate Windows overlay displays configurable keyboard/mouse inputs, Minecraft-process CPU usage and the crosshair. BL-Menu opens only with a configurable hotkey (default: P), without an on-screen launch button. The overlay is intended for windowed or borderless-windowed Minecraft; exclusive fullscreen can prevent an external overlay from appearing. Supported video formats play in a dedicated WPF window using Windows Media Foundation codecs. Minecraft downloads show real byte progress in MB. Microsoft sign-in may require the Microsoft Edge WebView2 Runtime.

## Third-party software

BL-Launcher uses [CmlLib.Core](https://github.com/CmlLib/CmlLib.Core) for Minecraft installation and launching, [ScreenRecorderLib](https://github.com/sskodje/ScreenRecorderLib) for Windows game-window recording, and the official CurseForge REST API for modpack metadata and downloads.

For live streaming, install a Windows FFmpeg build that includes the `gdigrab` input and, when system audio is enabled, the `wasapi` input. BL-Launcher does not bundle FFmpeg; select the local `ffmpeg.exe` in the Recording page. The streaming key is stored using Windows DPAPI under the current Windows user.

CurseForge API access is not anonymous. A third-party launcher needs its own API key approved by CurseForge; enter that key in the CurseForge section. The key is never embedded in the repository or shipped by BL-Launcher.

## Disclaimer

BL-Launcher is an unofficial third-party project and is not affiliated with, endorsed by, or associated with Mojang Studios or Microsoft. Minecraft is a trademark of Microsoft.


## Platform limitations

The Windows edition launches Minecraft Java as a normal Windows process. BL-Menu remains a separate desktop overlay; the Escape replacement suppresses Minecraft's pause-screen input and opens BL-Menu, but it does not inject into or replace Minecraft's Java title screen or render code. GPU scaling uses Windows' supported display modes and relies on the NVIDIA/AMD/Intel driver for the actual Full-screen or Aspect-ratio policy; unavailable monitor modes are rejected and the original display mode is restored when the game overlay closes. RTMP live streaming requires a compatible external FFmpeg build; hardware encoders are only available when the matching GPU driver and FFmpeg codec are present. CurseForge API access requires an approved key, and files whose authors or project settings block external distribution cannot be downloaded by the launcher. Windows gameplay and device-specific capture/scaling behavior still require runtime testing on real PCs.
