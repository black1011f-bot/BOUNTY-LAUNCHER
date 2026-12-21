package com.bountygaming.overlay;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.Minecraft;
import org.lwjgl.sdl.SDLKeyboard;

import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.FileTime;
import java.util.Properties;

public final class BountyOverlayClient implements ClientModInitializer {
    private static final long CONFIG_POLL_INTERVAL_NS = 500_000_000L;
    private static final int SHIFT_MASK = 0x0003;
    private static final int CTRL_MASK = 0x00C0;
    private static final int ALT_MASK = 0x0300;
    private static final int GUI_MASK = 0x0C00;

    private static Path configPath;
    private static long lastPoll;
    private static FileTime lastModified;
    private static String configuredHotkey = "F8";
    private static String playerName = "Player";
    private static int configuredScancode;
    private static boolean needsShift, needsControl, needsAlt, needsGui, wasPressed;

    @Override
    public void onInitializeClient() {
        configPath = FabricLoader.getInstance().getConfigDir().resolve("bounty-launcher-overlay.properties");
        reloadConfig(true);
    }

    public static void onClientTick(Minecraft client) {
        long now = System.nanoTime();
        if (now - lastPoll >= CONFIG_POLL_INTERVAL_NS) {
            lastPoll = now;
            reloadConfig(false);
        }
        if (client == null || configuredScancode <= 0) {
            wasPressed = false;
            return;
        }
        ByteBuffer keyboardState = SDLKeyboard.SDL_GetKeyboardState();
        if (keyboardState == null || configuredScancode >= keyboardState.limit()) {
            wasPressed = false;
            return;
        }
        boolean keyDown = keyboardState.get(configuredScancode) != 0;
        int modifiers = Short.toUnsignedInt(SDLKeyboard.SDL_GetModState());
        boolean modifiersMatch =
            (((modifiers & SHIFT_MASK) != 0) == needsShift) &&
            (((modifiers & CTRL_MASK) != 0) == needsControl) &&
            (((modifiers & ALT_MASK) != 0) == needsAlt) &&
            (((modifiers & GUI_MASK) != 0) == needsGui);
        boolean pressed = keyDown && modifiersMatch;
        if (pressed && !wasPressed && client.player != null && client.level != null) {
            if (client.gui.screen() instanceof BountyOverlayScreen) {
                client.gui.setScreen(null);
            } else if (client.gui.screen() == null) {
                client.gui.setScreen(new BountyOverlayScreen());
            }
        }
        wasPressed = pressed;
    }

    public static String playerName() { return playerName; }
    public static String configuredHotkey() { return configuredHotkey; }

    private static void reloadConfig(boolean force) {
        try {
            if (configPath == null) return;
            FileTime modified = Files.exists(configPath) ? Files.getLastModifiedTime(configPath) : FileTime.fromMillis(-1);
            if (!force && modified.equals(lastModified)) return;
            Properties properties = new Properties();
            if (Files.exists(configPath)) {
                try (InputStream input = Files.newInputStream(configPath)) { properties.load(input); }
            }
            String nextHotkey = properties.getProperty("overlayHotkey", "F8").trim();
            String nextName = properties.getProperty("nickname", "Player").trim();
            if (nextName.isEmpty()) nextName = "Player";
            ParsedHotkey parsed = parseHotkey(nextHotkey);
            if (parsed.scancode > 0) {
                configuredHotkey = nextHotkey;
                configuredScancode = parsed.scancode;
                needsShift = parsed.shift;
                needsControl = parsed.control;
                needsAlt = parsed.alt;
                needsGui = parsed.gui;
                playerName = nextName;
                wasPressed = false;
            }
            lastModified = modified;
        } catch (Exception exception) {
            System.err.println("[BOUNTY Overlay] Не удалось прочитать настройки: " + exception.getMessage());
        }
    }

    private static ParsedHotkey parseHotkey(String value) {
        String[] parts = value.split("\\+");
        boolean shift = false, control = false, alt = false, gui = false;
        String primary = null;
        for (String raw : parts) {
            String part = raw.trim();
            switch (part.toLowerCase()) {
                case "control", "ctrl" -> control = true;
                case "alt" -> alt = true;
                case "shift" -> shift = true;
                case "super", "win", "windows" -> gui = true;
                default -> {
                    if (primary != null) return ParsedHotkey.invalid();
                    primary = toSdlScancodeName(part);
                }
            }
        }
        if (primary == null || primary.isEmpty()) return ParsedHotkey.invalid();
        int scan = SDLKeyboard.SDL_GetScancodeFromName(primary);
        if (scan <= 0) return ParsedHotkey.invalid();
        return new ParsedHotkey(scan, shift, control, alt, gui);
    }

    private static String toSdlScancodeName(String key) {
        if (key.matches("[A-Z]") || key.matches("[0-9]") || key.matches("F([1-9]|1[0-9]|2[0-4])")) return key;
        return switch (key) {
            case "Space" -> "Space";
            case "Tab" -> "Tab";
            case "Backspace" -> "Backspace";
            case "Delete" -> "Delete";
            case "Insert" -> "Insert";
            case "Home" -> "Home";
            case "End" -> "End";
            case "PageUp" -> "Page Up";
            case "PageDown" -> "Page Down";
            case "Up" -> "Up";
            case "Down" -> "Down";
            case "Left" -> "Left";
            case "Right" -> "Right";
            case "Enter" -> "Return";
            case "Escape" -> "Escape";
            case "Capslock" -> "Caps Lock";
            case "Numlock" -> "Num Lock";
            case "Scrolllock" -> "Scroll Lock";
            case "num0" -> "Keypad 0";
            case "num1" -> "Keypad 1";
            case "num2" -> "Keypad 2";
            case "num3" -> "Keypad 3";
            case "num4" -> "Keypad 4";
            case "num5" -> "Keypad 5";
            case "num6" -> "Keypad 6";
            case "num7" -> "Keypad 7";
            case "num8" -> "Keypad 8";
            case "num9" -> "Keypad 9";
            case "numadd" -> "Keypad +";
            case "numsub" -> "Keypad -";
            case "nummult" -> "Keypad *";
            case "numdiv" -> "Keypad /";
            case "numdec" -> "Keypad .";
            case "Minus" -> "Minus";
            case "Equal" -> "Equal";
            case "BracketLeft" -> "Left Bracket";
            case "BracketRight" -> "Right Bracket";
            case "Backslash" -> "Backslash";
            case "Semicolon" -> "Semicolon";
            case "Quote" -> "Apostrophe";
            case "Backquote" -> "Grave";
            case "Comma" -> "Comma";
            case "Period" -> "Period";
            case "Slash" -> "Slash";
            case "IntlBackslash" -> "Non-US Backslash";
            default -> "";
        };
    }

    private record ParsedHotkey(int scancode, boolean shift, boolean control, boolean alt, boolean gui) {
        private static ParsedHotkey invalid() { return new ParsedHotkey(0, false, false, false, false); }
    }
}
