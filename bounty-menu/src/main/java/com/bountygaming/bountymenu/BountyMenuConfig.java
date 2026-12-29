package com.bountygaming.bountymenu;

import net.fabricmc.loader.api.FabricLoader;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

public final class BountyMenuConfig {
    private static final Path FILE = FabricLoader.getInstance()
            .getConfigDir()
            .resolve("bounty-menu.properties");

    public static boolean showCoordinates = true;
    public static boolean showFps = true;

    private BountyMenuConfig() {
    }

    public static void load() {
        if (!Files.isRegularFile(FILE)) {
            return;
        }

        Properties properties = new Properties();
        try (InputStream input = Files.newInputStream(FILE)) {
            properties.load(input);
            showCoordinates = Boolean.parseBoolean(properties.getProperty("showCoordinates", "true"));
            showFps = Boolean.parseBoolean(properties.getProperty("showFps", "true"));
        } catch (IOException exception) {
            System.err.println("[BOUNTY MENU] Could not read config: " + exception.getMessage());
        }
    }

    public static void save() {
        Properties properties = new Properties();
        properties.setProperty("showCoordinates", Boolean.toString(showCoordinates));
        properties.setProperty("showFps", Boolean.toString(showFps));

        try {
            Files.createDirectories(FILE.getParent());
            try (OutputStream output = Files.newOutputStream(FILE)) {
                properties.store(output, "BOUNTY MENU settings");
            }
        } catch (IOException exception) {
            System.err.println("[BOUNTY MENU] Could not save config: " + exception.getMessage());
        }
    }
}
