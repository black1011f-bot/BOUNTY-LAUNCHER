package com.bountygaming.overlay;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.options.OptionsScreen;
import net.minecraft.network.chat.Component;

public final class BountyOverlayScreen extends Screen {
    private final long openedAtNanos = System.nanoTime();

    public BountyOverlayScreen() { super(Component.literal("BOUNTY GAME MENU")); }

    @Override
    protected void init() {
        int buttonWidth = Math.min(290, Math.max(190, width - 48));
        int left = (width - buttonWidth) / 2;
        int centerY = height / 2;
        addRenderableWidget(Button.builder(Component.literal("Продолжить игру"), button -> onClose())
            .bounds(left, centerY + 55, buttonWidth, 22).build());
        addRenderableWidget(Button.builder(Component.literal("Настройки Minecraft"), button ->
                minecraft.gui.setScreen(new OptionsScreen(this, minecraft.options)))
            .bounds(left, centerY + 83, buttonWidth, 22).build());
    }

    @Override
    public boolean isPauseScreen() { return false; }

    @Override
    public void onClose() { minecraft.gui.setScreen(null); }

    @Override
    public void extractRenderState(GuiGraphicsExtractor graphics) {
        float elapsed = (System.nanoTime() - openedAtNanos) / 260_000_000.0f;
        float progress = Math.max(0.0f, Math.min(1.0f, elapsed));
        float eased = 1.0f - (float) Math.pow(1.0f - progress, 3.0);
        int panelWidth = Math.min(470, Math.max(300, width - 28));
        int panelHeight = 280;
        int left = (width - panelWidth) / 2;
        int top = (height - panelHeight) / 2;
        int panelAlpha = Math.round(242 * eased);
        int shadeAlpha = Math.round(145 * eased);
        int slide = Math.round((1.0f - eased) * 10.0f);

        graphics.fill(0, 0, width, height, withAlpha(0x000000, shadeAlpha));
        graphics.fill(left, top + slide, left + panelWidth, top + panelHeight + slide, withAlpha(0x0D0F12, panelAlpha));
        graphics.outline(left, top + slide, panelWidth, panelHeight, withAlpha(0x7C858D, panelAlpha));
        graphics.fill(left + 24, top + 23 + slide, left + panelWidth - 24, top + 25 + slide, withAlpha(0xF2F4F5, Math.round(220 * eased)));
        graphics.fill(left + 24, top + 23 + slide, left + 24 + Math.round((panelWidth - 48) * eased), top + 25 + slide, 0xFFFFFFFF);

        graphics.text(font, "BOUNTY", left + 28, top + 43 + slide, 0xFFFFFFFF, true);
        graphics.text(font, "GAME MENU", left + 28, top + 60 + slide, 0xFF9EA6AD, false);
        graphics.text(font, "Игровое меню", left + 28, top + 94 + slide, 0xFFFFFFFF, true);
        graphics.text(font, "Профиль: " + BountyOverlayClient.playerName(), left + 28, top + 116 + slide, 0xFFD8DDE1, false);
        graphics.text(font, "Minecraft Java 26.4.1", left + 28, top + 134 + slide, 0xFF9DA5AC, false);
        graphics.text(font, "Клавиша меню: " + BountyOverlayClient.configuredHotkey(), left + 28, top + 152 + slide, 0xFF9DA5AC, false);
        graphics.text(font, "Меню работает внутри окна Minecraft.", left + 28, top + 168 + slide, 0xFFB8C0C6, false);
        super.extractRenderState(graphics);
        graphics.text(font, "ESC — закрыть меню", left + 28, top + panelHeight - 22, 0xFF818B93, false);
    }

    private static int withAlpha(int rgb, int alpha) {
        return (Math.max(0, Math.min(255, alpha)) << 24) | (rgb & 0x00FFFFFF);
    }
}
