# BOUNTY LAUNCHER

Windows x64 Minecraft Java launcher built with WPF and CmlLib.Core.

## Current MVP
- Loads the Minecraft release version list.
- Defaults to Minecraft 1.14.1 when available.
- Accepts a local offline nickname.
- Downloads the selected vanilla version and launches it.
- Lets the user choose a RAM allocation.
- GitHub Actions publishes a self-contained single-file Windows x64 executable.

## Build
Run the **Build Windows EXE** workflow from the Actions tab. Download the artifact named `BOUNTY-LAUNCHER-Windows-x64`. To publish a GitHub Release, create and push a tag such as `v0.1.0`.

## Important limitations
- Offline profiles are not Microsoft accounts. Servers requiring official Microsoft authentication will not accept them.
- Forge/Fabric installation, mod management, Microsoft sign-in, in-game overlay/menu, and friend-to-friend internet relay are not implemented in this MVP.
- The EXE contains the launcher, not the Minecraft game files. The first launch downloads the selected Minecraft version and requires internet access.
- Performance depends on the computer, Java runtime, graphics drivers, network, and selected Minecraft version. No launcher can guarantee zero lag.

This is an unofficial third-party launcher and is not affiliated with Mojang or Microsoft.