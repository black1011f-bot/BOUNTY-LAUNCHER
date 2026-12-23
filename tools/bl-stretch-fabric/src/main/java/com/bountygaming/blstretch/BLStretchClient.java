package com.bountygaming.blstretch;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.loader.api.FabricLoader;

import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

public final class BLStretchClient implements ClientModInitializer {
    public static volatile boolean enabled = false;
    public static volatile float ratioMultiplier = 1.0f;

    @Override
    public void onInitializeClient() {
        Path config = FabricLoader.getInstance().getGameDir()
                .resolve("config")
                .resolve("bl_client_stretch.properties");
        Properties properties = new Properties();
        try (InputStream input = Files.newInputStream(config)) {
            properties.load(input);
            enabled = Boolean.parseBoolean(properties.getProperty("enabled", "false"));
            float parsed = Float.parseFloat(properties.getProperty("ratio", "1.0"));
            ratioMultiplier = Float.isFinite(parsed) ? Math.max(0.35f, Math.min(1.25f, parsed)) : 1.0f;
        } catch (Exception ignored) {
            enabled = false;
            ratioMultiplier = 1.0f;
        }
    }

    private BLStretchClient() {}
}
