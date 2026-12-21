# BOUNTY MENU

Client-side Fabric mod for **Minecraft Java 1.21.11**.

## Included in version 1.0.0

- In-game monochrome BOUNTY MENU screen.
- Default open key: **Left Ctrl**.
- The menu key is registered in Minecraft's normal keybind list, so it can be changed to any available keyboard key in **Options → Controls → Key Binds → BOUNTY MENU**.
- Single-player HUD toggles for coordinates and FPS.
- Toggle states are stored in `config/bounty-menu.properties`.
- The HUD features are intentionally disabled outside a local single-player world.

This is a small client-side utility menu, not a combat cheat. It does not aim, attack, reveal hidden players, bypass server rules, or interfere with anti-cheat systems.

## Requirements

- Minecraft Java Edition **1.21.11**
- Fabric Loader **0.18.1** or newer
- Fabric API **0.141.7+1.21.11** or newer
- Java 21

## Install

1. Start the Minecraft 1.21.11 Fabric profile once.
2. Put the generated `bounty-menu-1.0.0.jar` into that profile's `mods` folder.
3. Put the matching Fabric API jar in the same `mods` folder.
4. Launch the Fabric profile.

For Prism Launcher, open the 1.21.11 instance folder and place both jars in its `mods` directory.

## Build

Run `gradle build` from this directory with JDK 21 and Gradle 9.2.1. The distributable mod jar is written to `build/libs/`.
