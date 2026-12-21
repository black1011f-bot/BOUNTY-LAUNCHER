# Third-party notices

This application presents its own BOUNTY LAUNCHER name, icon, layout and user interface. The notices below are provided for license compliance only; they are not product branding.

## Minecraft runtime and installation libraries

- **XMCL packages** — `@xmcl/core` 2.17.2, `@xmcl/installer` 6.4.3, `@xmcl/modrinth` 2.5.3
- Source repository: https://github.com/Voxelum/x-minecraft-launcher
- License: MIT
- The corresponding MIT license text is included as `XMCL-MIT.txt`.

The application uses these separately published libraries for Minecraft version resolution, installation workflows, launch argument generation and the Modrinth-compatible project API. It does not redistribute the complete launcher application or its original user interface.

## 3D Minecraft skin preview

- **skinview3d** 3.4.2
- Source repository: https://github.com/bs-community/skinview3d
- License: MIT
- The license text is included as `SKINVIEW3D-MIT.txt`.

## ZIP archive support

- **fflate** 0.8.2
- Source repository: https://github.com/101arrowz/fflate
- License: MIT
- The license text is included as `FFLATE-MIT.txt`.

## 3D rendering dependency

- **three.js** — dependency used by the skin preview component
- Source repository: https://github.com/mrdoob/three.js
- License: MIT
- The license text is included as `THREEJS-MIT.txt`.

## Desktop runtime and build tooling

- **Electron** 43.8.1 — https://github.com/electron/electron — MIT
- **Vite** 7.3.2 — https://github.com/vitejs/vite — MIT
- **esbuild** 0.28.1 — https://github.com/evanw/esbuild — MIT
- Their MIT license texts are included below. Other transitive dependencies retain their license and notice files in their respective package metadata/source distributions.

## Branding and trademarks

BOUNTY LAUNCHER uses its own BOUNTY icon and interface. No third-party launcher logo or interface branding is used in the normal application screens. Trademark and product names that appear in these notices are used only to identify software components and APIs.

Minecraft is a trademark of Microsoft/Mojang Studios. This project is unofficial and is not affiliated with or endorsed by Microsoft or Mojang Studios.


## BOUNTY Client (bundled in supported profiles)

- **Wurst Client 7.58**, modified for BOUNTY Client and Minecraft 26.4.1.
- Upstream source: https://github.com/Wurst-Imperium/Wurst7/tree/3fc9e15dd83ac1cd32e7511dc831d9578f1ce249
- License: GNU General Public License v3.0. The complete upstream GPL text is included in the installer at `BOUNTY-CLIENT/WURST-LICENSE.txt`.
- BOUNTY changes: `BOUNTY-CLIENT/SOURCE-PATCH.patch`; source/build notes: `BOUNTY-CLIENT/README.txt`.
- **Fabric API** is installed automatically as a runtime dependency from https://modrinth.com/mod/fabric-api. Its separate upstream license and notices remain with that dependency.

The BOUNTY patch changes the default interface palette to black and white, translates the category names, brands the GUI settings window, assigns Right Shift to ClickGUI, and limits gameplay feature activation to an integrated single-player world. Gameplay features are disabled when leaving single-player. The BOUNTY Client is intended for local offline play only and does not add multiplayer anti-cheat bypass code.
