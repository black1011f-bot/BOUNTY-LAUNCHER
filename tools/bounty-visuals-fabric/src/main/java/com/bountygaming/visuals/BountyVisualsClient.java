package com.bountygaming.visuals;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.WorldRenderer;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;
import org.lwjgl.glfw.GLFW;

public final class BountyVisualsClient implements ClientModInitializer {
    private static KeyBinding toggleEsp;
    private static KeyBinding toggleHud;
    private static final VisualsConfig CONFIG = VisualsConfig.load();

    @Override
    public void onInitializeClient() {
        toggleEsp = KeyBindingHelper.registerKeyBinding(new KeyBinding(
                "key.bounty_visuals.toggle_esp",
                InputUtil.Type.KEYSYM,
                GLFW.GLFW_KEY_O,
                "category.bounty_visuals"
        ));
        toggleHud = KeyBindingHelper.registerKeyBinding(new KeyBinding(
                "key.bounty_visuals.toggle_hud",
                InputUtil.Type.KEYSYM,
                GLFW.GLFW_KEY_H,
                "category.bounty_visuals"
        ));

        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (toggleEsp.wasPressed()) {
                CONFIG.playerEsp = !CONFIG.playerEsp;
                CONFIG.save();
            }
            while (toggleHud.wasPressed()) {
                CONFIG.hud = !CONFIG.hud;
                CONFIG.save();
            }
        });

        WorldRenderEvents.AFTER_ENTITIES.register(context -> renderPlayerEsp(context));
        HudRenderCallback.EVENT.register((drawContext, tickCounter) -> renderHud(drawContext));
    }

    private static void renderPlayerEsp(net.fabricmc.fabric.api.client.rendering.v1.WorldRenderContext context) {
        MinecraftClient client = MinecraftClient.getInstance();
        if (!CONFIG.playerEsp || client.world == null || client.player == null || context.consumers() == null) return;

        Vec3d camera = context.camera().getPos();
        VertexConsumer lines = context.consumers().getBuffer(RenderLayer.getLines());
        for (PlayerEntity target : client.world.getPlayers()) {
            if (target == client.player || target.isRemoved() || target.isSpectator()) continue;
            Box box = target.getBoundingBox().offset(-camera.x, -camera.y, -camera.z);
            float healthRatio = Math.max(0.0f, Math.min(1.0f, target.getHealth() / Math.max(1.0f, target.getMaxHealth())));
            float red = 1.0f - healthRatio;
            float green = healthRatio;
            WorldRenderer.drawBox(context.matrixStack(), lines, box, red, green, 0.15f, 0.95f);
        }
    }

    private static void renderHud(MatrixStack matrices) {
        MinecraftClient client = MinecraftClient.getInstance();
        if (!CONFIG.hud || client.player == null) return;

        int y = 8;
        client.textRenderer.drawWithShadow(matrices, "BOUNTY VISUALS", 8, y, 0xFFFFFFFF);
        y += 12;
        client.textRenderer.drawWithShadow(matrices, "FPS: " + client.getCurrentFps(), 8, y, 0xFFFFFFFF);
        y += 12;
        client.textRenderer.drawWithShadow(
                matrices,
                String.format(java.util.Locale.ROOT, "XYZ: %.1f / %.1f / %.1f",
                        client.player.getX(), client.player.getY(), client.player.getZ()),
                8, y, 0xFFFFFFFF
        );
    }

    private BountyVisualsClient() {}
}
