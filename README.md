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
- Import of Modrinth `.mrpack` files into isolated Windows game profiles under `%APPDATA%\\.minecraft\\instances`, including client files and overrides. Vanilla, Fabric, Quilt, Forge, and NeoForge loader profiles are supported. Loader installers run in the background with cancellation and cleanup.
- Manual installation of `.jar` mods, zipped resource packs, and shader packs into the active profile's standard Minecraft folders.
- Editable PC keyboard and mouse controls written to the active profile's `options.txt`, including movement, actions, hotbar slots, screenshots, view switching, and mouse buttons, with a reset-to-default option.
- Configurable keystrokes/mouse HUD, live display of physically pressed keyboard keys, mouse buttons and wheel, Minecraft-process CPU meter, custom crosshair, and hotkey-only desktop BL-Menu (default `P`).
- Actual Windows game-window size/position and borderless mode adjustments, plus configurable BL-Launcher UI scale, panel opacity, and page transitions.
- Launcher settings and skin preview data stored in `%APPDATA%\\BL-Launcher`. Videos are played in a built-in WPF player with system-player fallback for unsupported codecs; the launcher video folder is `%USERPROFILE%\\Videos\\BL-Launcher`.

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

BL-Launcher uses [CmlLib.Core](https://github.com/CmlLib/CmlLib.Core) for Minecraft installation and launching, and its Microsoft authentication package.

## Disclaimer

BL-Launcher is an unofficial third-party project and is not affiliated with, endorsed by, or associated with Mojang Studios or Microsoft. Minecraft is a trademark of Microsoft.


## Platform limitations

The Windows edition launches Minecraft Java as a normal Windows process. BL-Menu is a separate PC desktop overlay that pauses the native Minecraft pause screen underneath; it does not inject into or replace Minecraft's Java GUI/render code. Stretching changes the real game window's client resolution, position, and borderless mode; it does not replace the Minecraft GPU render pipeline. Modrinth `.mrpack` supports Vanilla, Fabric, Quilt, Forge, and NeoForge. CurseForge archives are stored but their external mod dependencies are not automatically downloaded; files inside `overrides` must be installed manually. Built-in gameplay recording/streaming is not yet connected. Runtime gameplay has not been validated on a user's Windows PC; CI verifies compilation and packaging.
