package com.bountygaming.visuals;

import net.fabricmc.loader.api.FabricLoader;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

final class VisualsConfig {
    private static final Path FILE = FabricLoader.getInstance().getConfigDir().resolve("bounty-visuals.properties");

    boolean playerEsp = true;
    boolean hud = true;

    static VisualsConfig load() {
        VisualsConfig config = new VisualsConfig();
        if (!Files.isRegularFile(FILE)) {
            config.save();
            return config;
        }
        Properties properties = new Properties();
        try (InputStream input = Files.newInputStream(FILE)) {
            properties.load(input);
            config.playerEsp = Boolean.parseBoolean(properties.getProperty("playerEsp", "true"));
            config.hud = Boolean.parseBoolean(properties.getProperty("hud", "true"));
        } catch (IOException ignored) {
            // Keep safe defaults; a malformed config must never prevent the game from starting.
        }
        return config;
    }

    void save() {
        Properties properties = new Properties();
        properties.setProperty("playerEsp", Boolean.toString(playerEsp));
        properties.setProperty("hud", Boolean.toString(hud));
        try {
            Files.createDirectories(FILE.getParent());
            try (OutputStream output = Files.newOutputStream(FILE)) {
                properties.store(output, "BOUNTY VISUALS settings");
            }
        } catch (IOException ignored) {
            // Config persistence is optional; rendering remains available for this session.
        }
    }
}
