# Bounty Launcher

A Bounty Gaming desktop launcher for Minecraft Java Edition. The Windows edition uses a native WPF desktop interface designed for keyboard, mouse, laptop displays and larger PC monitors.

## Windows build

The Windows branch publishes two files through the **Build Bounty Launcher Windows port** GitHub Actions workflow:

- `BountyLauncher-Windows-1.0.55.exe` — portable, self-contained Windows x64 executable.
- `Bounty-Launcher-Setup-1.0.55.exe` — Windows installer.

The installer and portable executable are built from the same published application. The .NET runtime is included; users do not need to install .NET separately. The first Minecraft installation still requires an internet connection to download official game libraries, assets and a compatible Java runtime.

The workflow artifact is available on the branch's Actions run. It is not a permanent GitHub Release asset until a release is explicitly published.

## Windows features

- Native-feeling desktop navigation and mouse/keyboard interaction.
- Responsive layout with compact single-column mode, scrollable content, user UI scaling and per-monitor DPI awareness.
- Official Minecraft Java version catalog with Release, Snapshot, Beta and Alpha filters.
- Separate Vanilla game profiles with create, install, rename, delete and launch.
- Microsoft account authentication and offline nickname profiles.
- Minecraft installation/repair, Java launch and RAM allocation.
- Graphics profiles and common Java Edition options stored in the selected instance's `options.txt`.
- Ten-category Minecraft sound mixer and per-instance key-binding editor.
- PNG skin import and a rotatable 3D skin preview.
- Windows GPU scaling integration for AMD ADLX, NVIDIA NVAPI and Intel IGCL; support depends on the installed GPU and driver.
- Keyboard HUD, Mouse HUD and CPU HUD; BL-MENU, Photo Mode and session statistics.
- Appearance settings, first-run guide, diagnostic logging and Windows release checker.

### Platform-specific scope

Android-only touch controls, mobile renderer switches such as Vulkan/Zink, gyroscope options and touch-specific scaling are not copied as inactive Windows controls.

The Windows edition does not download or install third-party mods, texture packs, shader packs or other add-on files. Its in-game overlay scope is limited to Keyboard HUD, Mouse HUD and CPU HUD.

## Account limitations

An offline profile is not a Microsoft account and does not grant a Minecraft licence. It can be used in single-player and on servers that permit offline-mode accounts. Servers requiring online authentication, Realms and other premium services require a Microsoft account that owns Minecraft: Java Edition.

A PNG skin selected for an offline profile is used for the launcher's preview. The launcher cannot force a custom offline skin to appear in an unmodified Minecraft Java game or on servers that do not support it. Microsoft account skins are retrieved from the official Minecraft profile when available.

Microsoft sign-in may require the Microsoft Edge WebView2 Runtime.

## Build Windows from source

Requirements:
- Windows 10/11 x64
- .NET 8 SDK
- Visual Studio C++ Build Tools for the native GPU-scaling bridge
- Python 3.12 and Pillow for icon generation
- Inno Setup 6 to compile the installer locally

Commands:

```powershell
dotnet restore BountyLauncher/BountyLauncher.csproj
dotnet build BountyLauncher/BountyLauncher.csproj -c Release
dotnet publish BountyLauncher/BountyLauncher.csproj -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true -p:EnableCompressionInSingleFile=true -o publish
```

GitHub Actions builds the native GPU-scaling bridge, the self-contained Windows application and the Setup installer.

## Third-party project references

The Windows launcher uses [CmlLib.Core](https://github.com/CmlLib/CmlLib.Core) for Minecraft version installation and launching, plus its Microsoft authentication package. The interface and Bounty Launcher-specific application code are maintained in this repository.

## Disclaimer

Bounty Launcher is an unofficial third-party project and is not affiliated with, endorsed by, or associated with Mojang Studios or Microsoft. Minecraft is a trademark of Microsoft.
