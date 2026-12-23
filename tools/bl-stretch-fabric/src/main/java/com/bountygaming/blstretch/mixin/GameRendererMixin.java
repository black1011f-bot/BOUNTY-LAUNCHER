/*
 * BOUNTY CLIENT Stretch compatibility module.
 * Modified on 2026-12-23 by Bounty Gaming.
 *
 * The world-projection hook is derived from the GPL-3.0-licensed
 * AspectRatio project by nullablepointer:
 * https://github.com/nullablepointer/aspectratio
 *
 * Changes: standalone BOUNTY CLIENT integration, persisted config file,
 * managed installer, and only the renderWorld projection path.
 * This modified source remains under GPL-3.0-or-later.
 */
package com.bountygaming.blstretch.mixin;

import com.bountygaming.blstretch.BLStretchClient;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.GameRenderer;
import org.joml.Matrix4f;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(GameRenderer.class)
public abstract class GameRendererMixin {
    @Final
    @Shadow
    private MinecraftClient client;

    @Shadow private float zoom;
    @Shadow private float zoomY;
    @Shadow private float zoomX;

    @Shadow
    public abstract float getFarPlaneDistance();

    /*
     * Redirect only the first projection call made by renderWorld.
     * Minecraft's later projection calls for the hand/view model, GUI,
     * chat and menus remain untouched.
     */
    @Redirect(
        method = "renderWorld",
        at = @At(
            value = "INVOKE",
            target = "Lnet/minecraft/client/render/GameRenderer;getBasicProjectionMatrix(D)Lorg/joml/Matrix4f;",
            ordinal = 0
        )
    )
    private Matrix4f blClient$worldProjection(GameRenderer renderer, double fov) {
        Matrix4f projection = new Matrix4f();
        if (this.zoom != 1.0F) {
            projection.translate(this.zoomX, -this.zoomY, 0.0F);
            projection.scale(this.zoom, this.zoom, 1.0F);
        }

        int framebufferWidth = this.client.getWindow().getFramebufferWidth();
        int framebufferHeight = this.client.getWindow().getFramebufferHeight();
        float baseAspect = framebufferHeight > 0
                ? (float) framebufferWidth / (float) framebufferHeight
                : 16.0f / 9.0f;
        float multiplier = BLStretchClient.enabled ? BLStretchClient.ratioMultiplier : 1.0f;
        float aspect = baseAspect * multiplier;

        return projection.perspective(
                (float) Math.toRadians(fov),
                aspect,
                0.05F,
                this.getFarPlaneDistance()
        );
    }
}
