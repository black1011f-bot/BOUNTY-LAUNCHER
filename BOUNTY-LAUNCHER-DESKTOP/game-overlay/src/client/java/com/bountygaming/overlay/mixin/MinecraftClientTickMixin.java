package com.bountygaming.overlay.mixin;

import com.bountygaming.overlay.BountyOverlayClient;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Minecraft.class)
public abstract class MinecraftClientTickMixin {
    @Inject(method = "tick", at = @At("HEAD"))
    private void bounty$pollOverlayShortcut(CallbackInfo callbackInfo) {
        BountyOverlayClient.onClientTick((Minecraft) (Object) this);
    }
}
