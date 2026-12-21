# BOUNTY Client build and notices

BOUNTY Client packages a locally patched build of **Wurst Client 7.58** for Minecraft Java 26.4.1. The launcher installs its Fabric Loader and Fabric API requirements automatically into the selected BOUNTY profile; users do not need to download or copy JAR files manually.

The upstream project is available at:

- Repository: https://github.com/Wurst-Imperium/Wurst7
- Pinned source commit: `3fc9e15dd83ac1cd32e7511dc831d9578f1ce249`
- Upstream license: GNU GPL v3 (see the upstream `LICENSE.txt`, also copied into the installer as `BOUNTY-CLIENT/WURST-LICENSE.txt`).

The patch in `wurst-bounty.patch` changes the default ClickGUI palette to black and white, translates the category names, brands the settings window as BOUNTY CLIENT, uses Right Shift as the default ClickGUI shortcut, and restricts gameplay features to an integrated single-player world. Active gameplay features are switched off after leaving single-player.

This is a modified GPL-3.0 build. The complete corresponding upstream source is available from the pinned commit URL:

https://github.com/Wurst-Imperium/Wurst7/tree/3fc9e15dd83ac1cd32e7511dc831d9578f1ce249

Apply `wurst-bounty.patch` to that commit to reproduce the BOUNTY changes. This client is intended for local single-player use only. It does not include anti-cheat bypass modifications.
