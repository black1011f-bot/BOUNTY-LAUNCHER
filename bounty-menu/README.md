# BOUNTY MENU — bundled BOUNTY LAUNCHER component

This in-game component is built and packaged automatically as part of **BOUNTY LAUNCHER** for Minecraft Java 1.21.11 + Fabric. Users do not download or place its JAR manually.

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

## Build

Run `gradle build` from this directory with JDK 21 and Gradle 9.2.1. The build workflow packages the runtime together with the BOUNTY LAUNCHER Windows installer and portable ZIP.
