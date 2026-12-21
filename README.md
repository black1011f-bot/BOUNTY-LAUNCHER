# BOUNTY LAUNCHER

An independent Minecraft launcher by Bounty Gaming. The Windows edition is the main desktop launcher and uses an original monochrome interface.

## Windows — direct download

- **[Download BOUNTY-LAUNCHER-Windows.exe](https://github.com/black1011f-bot/BOUNTY-LAUNCHER/releases/download/bounty-launcher-windows-v1.0/BOUNTY-LAUNCHER-Windows.exe)**

The Windows build is a self-contained, single-file Windows x64 executable. The .NET 8 runtime is included.

### Windows features

- Minecraft Java Edition version catalog, including official releases and older versions.
- Offline profile with a custom nickname (3–16 Latin letters, digits or underscores).
- Microsoft sign-in through the CmlLib authentication flow for accounts that own Minecraft: Java Edition.
- Automatic installation/repair of missing Minecraft files and required Java runtime.
- RAM allocation selector.
- PNG skin import and a 3D character preview; after Microsoft sign-in, the launcher attempts to load the account's official skin.
- Saves the selected nickname, version and memory setting locally.
- 16:9 desktop layout with a black-and-white BOUNTY identity.

### Account limitations

An offline profile is not a Microsoft account and does not grant a Minecraft licence. It works for single-player and servers configured to allow offline-mode accounts. Servers that require authenticated Microsoft sessions, Realms and other premium services require a Microsoft account that owns Minecraft: Java Edition.

A PNG skin selected for an offline profile is used for the launcher's preview. To display a custom skin inside an offline game, the game/server must separately support a skin mod or skin service. Microsoft account skins are retrieved from the official Minecraft profile when available.

The first launch requires an internet connection to download Minecraft libraries, assets and Java. The launcher executable does not contain Minecraft game files. Windows Microsoft sign-in may require the Microsoft Edge WebView2 Runtime.

## Build Windows from source

Requirements:
- Windows 10/11 x64
- .NET 8 SDK

Commands:

```powershell
dotnet restore BountyLauncher/BountyLauncher.csproj
dotnet build BountyLauncher/BountyLauncher.csproj -c Release
dotnet publish BountyLauncher/BountyLauncher.csproj -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -o publish
```

GitHub Actions builds on `windows-latest`, uploads a workflow artifact and updates the direct Windows release asset.

## Android companion

The repository also contains a separate Android companion for an already-installed Minecraft Bedrock app. It detects the installed game and can pass supported add-on files to Minecraft for import. It does not install or distribute Minecraft itself.

## Third-party project references

The Windows launcher uses [CmlLib.Core](https://github.com/CmlLib/CmlLib.Core) for Minecraft version installation and launching, plus its Microsoft authentication package. The interface and BOUNTY-specific application code are maintained in this repository.

## Disclaimer

BOUNTY LAUNCHER is an unofficial third-party project and is not affiliated with, endorsed by, or associated with Mojang Studios or Microsoft. Minecraft is a trademark of Microsoft.
