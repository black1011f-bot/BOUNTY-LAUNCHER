# BL-Launcher

**BL-Launcher** is a native Windows desktop launcher for Minecraft: Java Edition, developed from the BL-Client 1.0.52 release baseline.

The Windows edition is designed specifically for PC. It uses a desktop navigation layout, mouse and keyboard interaction, Windows window controls, and a separate Minecraft game window. It does not display Android navigation, touch controls, or mobile HUD buttons.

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
- Fabric and Quilt profile installation for the selected Minecraft version; compatible mod `.jar` files can be added to `mods`.
- Launcher settings and skin preview data stored in `%APPDATA%\\BL-Launcher`. Videos can be opened with the Windows default player; the launcher video folder is `%USERPROFILE%\\Videos\\BL-Launcher`.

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

The first launch needs an internet connection to download Minecraft libraries, assets, and the required Java runtime. The launcher executable does not contain Minecraft game files. A separate Windows overlay displays configurable keyboard/mouse inputs, Minecraft-process CPU usage and the crosshair. BL-Menu opens with a configurable hotkey (default: P). Supported video formats play in a dedicated WPF window using the Windows media codecs. Minecraft downloads show real byte progress in MB. Microsoft sign-in may require the Microsoft Edge WebView2 Runtime.

## Third-party software

BL-Launcher uses [CmlLib.Core](https://github.com/CmlLib/CmlLib.Core) for Minecraft installation and launching, and its Microsoft authentication package.

## Disclaimer

BL-Launcher is an unofficial third-party project and is not affiliated with, endorsed by, or associated with Mojang Studios or Microsoft. Minecraft is a trademark of Microsoft.
