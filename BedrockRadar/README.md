# BOUNTY PLAYER RADAR

Behavior pack for Minecraft Bedrock Edition. It adds player-position waypoints to each player's locator bar.

## What it does

- Shows a locator marker for other players in the same dimension.
- Updates the marker as players move.
- Removes markers when players leave or move to another dimension.
- Respects hidden and spectator states.
- Uses the official `@minecraft/server` Script API and the `PlayerWaypoint` / `LocatorBar` classes.

This is a locator/radar marker, not a wallhack that renders player models through blocks. The pack must be enabled in the world or installed by the server owner. It does not work on public servers where you cannot install behavior packs.

## Install on Android

1. Download `BOUNTY-PLAYER-RADAR.mcpack` from the BOUNTY LAUNCHER release.
2. Open the downloaded file with Minecraft and wait for the import confirmation.
3. Open the world's settings.
4. Open **Behavior Packs → My Packs** and activate **BOUNTY PLAYER RADAR**.
5. Enter the world with at least one other player and check the locator bar.

For a multiplayer server, the server owner must install and activate the behavior pack for that world.

## Compatibility

The pack declares minimum engine version 1.26.30 and depends on stable `@minecraft/server` 2.8.0. It is intended for Bedrock versions with that API or newer.
