import {
  world,
  system,
  PlayerWaypoint,
  WaypointTexture
} from "@minecraft/server";

const textureSelector = {
  textureBoundsList: [
    { lowerBound: 0, texture: WaypointTexture.Circle }
  ]
};

const playerWaypointsByViewer = new Map();

function getViewerWaypoints(viewerId) {
  let waypoints = playerWaypointsByViewer.get(viewerId);
  if (!waypoints) {
    waypoints = new Map();
    playerWaypointsByViewer.set(viewerId, waypoints);
  }
  return waypoints;
}

function removeWaypoint(viewer, waypoints, targetId) {
  const waypoint = waypoints.get(targetId);
  if (!waypoint) return;

  try {
    viewer.locatorBar.removeWaypoint(waypoint);
  } catch {
    // The game can remove invalid waypoints automatically.
  }
  waypoints.delete(targetId);
}

function syncPlayerRadar() {
  const players = world.getAllPlayers();
  const onlineIds = new Set(players.map((player) => player.id));

  for (const viewer of players) {
    const waypoints = getViewerWaypoints(viewer.id);

    for (const targetId of [...waypoints.keys()]) {
      const target = players.find((player) => player.id === targetId);
      const shouldTrack =
        target &&
        target.id !== viewer.id &&
        target.dimension.id === viewer.dimension.id;

      if (!shouldTrack) {
        removeWaypoint(viewer, waypoints, targetId);
      }
    }

    for (const target of players) {
      if (
        target.id === viewer.id ||
        target.dimension.id !== viewer.dimension.id ||
        waypoints.has(target.id)
      ) {
        continue;
      }

      try {
        const waypoint = new PlayerWaypoint(
          target,
          textureSelector,
          {
            showHidden: false,
            showSpectator: false,
            showSpectatorToSpectator: false
          },
          { red: 0.92, green: 0.92, blue: 0.92 }
        );

        viewer.locatorBar.addWaypoint(waypoint);
        waypoints.set(target.id, waypoint);
      } catch {
        // Keep the game running if the locator is full or a player changes state.
      }
    }
  }

  for (const [viewerId, waypoints] of [...playerWaypointsByViewer.entries()]) {
    if (onlineIds.has(viewerId)) continue;

    for (const waypoint of waypoints.values()) {
      try {
        waypoint.remove();
      } catch {
        // Ignore waypoints already invalidated by the game.
      }
    }
    playerWaypointsByViewer.delete(viewerId);
  }
}

world.afterEvents.playerSpawn.subscribe(() => {
  system.runTimeout(syncPlayerRadar, 1);
});

world.afterEvents.playerLeave.subscribe(() => {
  system.runTimeout(syncPlayerRadar, 1);
});

// Refresh once per second to handle dimension changes and disconnects.
system.runInterval(syncPlayerRadar, 20);
