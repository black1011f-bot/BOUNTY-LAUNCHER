package com.bountygaming.bountymenu;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.render.RenderTickCounter;
import net.minecraft.client.util.InputUtil;
import net.minecraft.util.Identifier;
import org.lwjgl.glfw.GLFW;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

public final class BountyMenuClient implements ClientModInitializer {
    public static final String MOD_ID = "bounty_menu";

    private static final KeyBinding.Category CATEGORY =
            KeyBinding.Category.create(Identifier.of(MOD_ID, "main"));

    public static final KeyBinding OPEN_MENU = KeyBindingHelper.registerKeyBinding(
            new KeyBinding(
                    "key.bounty_menu.open_menu",
                    InputUtil.Type.KEYSYM,
                    GLFW.GLFW_KEY_LEFT_CONTROL,
                    CATEGORY
            )
    );

    @Override
    public void onInitializeClient() {
        BountyMenuConfig.load();

        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (OPEN_MENU.wasPressed()) {
                if (client.currentScreen instanceof BountyMenuScreen) {
                    client.setScreen(null);
                } else if (client.player != null && client.isIntegratedServerRunning()
                        && client.currentScreen == null) {
                    client.setScreen(new BountyMenuScreen());
                }
            }
        });

        HudElementRegistry.attachElementBefore(
                VanillaHudElements.CHAT,
                Identifier.of(MOD_ID, "singleplayer_hud"),
                BountyMenuClient::renderHud
        );
    }

    private static void renderHud(DrawContext context, RenderTickCounter tickCounter) {
        MinecraftClient client = MinecraftClient.getInstance();

        // These display helpers intentionally run only in a local single-player world.
        if (!client.isIntegratedServerRunning() || client.player == null) {
            return;
        }

        List<String> lines = new ArrayList<>(2);
        if (BountyMenuConfig.showCoordinates) {
            var position = client.player.getBlockPos();
            lines.add(String.format(
                    Locale.ROOT,
                    "XYZ  %d  /  %d  /  %d",
                    position.getX(),
                    position.getY(),
                    position.getZ()
            ));
        }
        if (BountyMenuConfig.showFps) {
            lines.add("FPS  " + client.getCurrentFps());
        }
        if (lines.isEmpty()) {
            return;
        }

        int textWidth = 0;
        for (String line : lines) {
            textWidth = Math.max(textWidth, client.textRenderer.getWidth(line));
        }

        int left = 10;
        int top = 10;
        int lineHeight = 12;
        context.fill(left - 5, top - 5, left + textWidth + 7,
                top + lines.size() * lineHeight + 3, 0x990A0A0A);

        for (int index = 0; index < lines.size(); index++) {
            context.drawTextWithShadow(
                    client.textRenderer,
                    lines.get(index),
                    left,
                    top + index * lineHeight,
                    0xFFFFFFFF
            );
        }
    }
}
