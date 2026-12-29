package com.bountygaming.bountymenu;

import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.text.Text;

public final class BountyMenuScreen extends Screen {
    private static final int PANEL_HEIGHT = 276;

    public BountyMenuScreen() {
        super(Text.literal("BOUNTY MENU"));
    }

    @Override
    protected void init() {
        int panelWidth = Math.min(420, this.width - 24);
        int buttonWidth = Math.max(190, panelWidth - 64);
        int buttonLeft = (this.width - buttonWidth) / 2;
        int panelTop = panelTop();

        addDrawableChild(ButtonWidget.builder(coordinatesLabel(), button -> {
            BountyMenuConfig.showCoordinates = !BountyMenuConfig.showCoordinates;
            BountyMenuConfig.save();
            button.setMessage(coordinatesLabel());
        }).dimensions(buttonLeft, panelTop + 100, buttonWidth, 24).build());

        addDrawableChild(ButtonWidget.builder(fpsLabel(), button -> {
            BountyMenuConfig.showFps = !BountyMenuConfig.showFps;
            BountyMenuConfig.save();
            button.setMessage(fpsLabel());
        }).dimensions(buttonLeft, panelTop + 136, buttonWidth, 24).build());

        addDrawableChild(ButtonWidget.builder(Text.translatable("bounty_menu.close"),
                button -> this.client.setScreen(null))
                .dimensions(buttonLeft, panelTop + 204, buttonWidth, 24)
                .build());
    }

    private static Text coordinatesLabel() {
        return Text.translatable(BountyMenuConfig.showCoordinates
                ? "bounty_menu.coordinates_on"
                : "bounty_menu.coordinates_off");
    }

    private static Text fpsLabel() {
        return Text.translatable(BountyMenuConfig.showFps
                ? "bounty_menu.fps_on"
                : "bounty_menu.fps_off");
    }

    private int panelTop() {
        return Math.max(8, (this.height - PANEL_HEIGHT) / 2);
    }

    @Override
    public void render(DrawContext context, int mouseX, int mouseY, float delta) {
        context.fill(0, 0, this.width, this.height, 0x99000000);

        int panelWidth = Math.min(420, this.width - 24);
        int panelHeight = PANEL_HEIGHT;
        int panelLeft = (this.width - panelWidth) / 2;
        int panelTop = panelTop();

        fillRounded(context, panelLeft, panelTop, panelWidth, panelHeight, 14, 0xF20E0E0F);
        fillRounded(context, panelLeft + 1, panelTop + 1, panelWidth - 2, 48, 12, 0xFF1A1A1B);
        context.fill(panelLeft + 24, panelTop + 58, panelLeft + panelWidth - 24, panelTop + 59, 0xFF5F5F5F);

        context.drawCenteredTextWithShadow(this.textRenderer, "BOUNTY MENU",
                this.width / 2, panelTop + 18, 0xFFFFFFFF);
        context.drawCenteredTextWithShadow(this.textRenderer, "SINGLE-PLAYER CLIENT TOOLS",
                this.width / 2, panelTop + 35, 0xFFBDBDBD);

        context.drawTextWithShadow(this.textRenderer, "КЛАВИША ОТКРЫТИЯ",
                panelLeft + 28, panelTop + 72, 0xFFBDBDBD);
        String keyName = BountyMenuClient.OPEN_MENU.getBoundKeyLocalizedText().getString();
        context.drawTextWithShadow(this.textRenderer, keyName,
                panelLeft + panelWidth - 28 - this.textRenderer.getWidth(keyName),
                panelTop + 72, 0xFFFFFFFF);

        context.drawTextWithShadow(this.textRenderer, "Клавишу можно поменять в настройках управления.",
                panelLeft + 28, panelTop + 174, 0xFFBDBDBD);
        context.drawTextWithShadow(this.textRenderer, "Настройки → Управление → Назначение клавиш → BOUNTY MENU",
                panelLeft + 28, panelTop + 190, 0xFF8F8F8F);

        super.render(context, mouseX, mouseY, delta);
    }

    private static void fillRounded(DrawContext context, int x, int y, int width, int height,
                                    int radius, int color) {
        int r = Math.min(radius, Math.min(width, height) / 2);
        context.fill(x + r, y, x + width - r, y + height, color);
        context.fill(x, y + r, x + width, y + height - r, color);

        for (int row = 0; row < r; row++) {
            int offset = r - (int) Math.floor(Math.sqrt((double) r * r - (double) (r - row) * (r - row)));
            context.fill(x + offset, y + row, x + width - offset, y + row + 1, color);
            context.fill(x + offset, y + height - row - 1, x + width - offset, y + height - row, color);
        }
    }

    @Override
    public boolean shouldPause() {
        return false;
    }
}
