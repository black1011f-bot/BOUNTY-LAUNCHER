#!/usr/bin/env python3
"""Apply BL Client branding to the pinned Xelo upstream checkout before building."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "third_party" / "Xelo-Client"
def edit(rel, replacements):
    p = ROOT / rel
    s = p.read_text(encoding="utf-8")
    original = s
    for old, new in replacements:
        if old not in s:
            print(f"NOTICE: pattern not found in {rel}: {old[:70]!r}")
        s = s.replace(old, new)
    if s != original:
        p.write_text(s, encoding="utf-8")
        print(f"Patched {rel}")

edit("app/build.gradle", [
    ("applicationId \"com.origin.launcher\"", "applicationId \"com.bountygaming.blclient\""),
    ('versionName "1.6"', 'versionName "1.0"'),
    ('applicationIdSuffix ".beta"', ''),
    ('versionNameSuffix "-beta"', ''),
    ('useLegacyPackaging = true', 'useLegacyPackaging = false'),
])

edit("app/src/main/res/values/strings.xml", [
    ("<string name=\"app_name\">Xelo Client</string>", "<string name=\"app_name\">BL Client</string>"),
    ("<string name=\"default_string\">Hello moron!</string>", "<string name=\"default_string\">Welcome</string>"),
    ("<string name=\"xeloversion\">Xelo Client v1.6</string>", "<string name=\"xeloversion\">BL Client v1.0</string>"),
    ("<string name=\"welcome\">Xelo Client - Minecraft Bedrock Client</string>", "<string name=\"welcome\">BL Client - Minecraft Bedrock</string>"),
    ("<string name=\"thank_you_support\">Thank you for your support</string>", "<string name=\"thank_you_support\">Welcome to BL Client</string>"),
])

edit("app/src/main/res/values/colors.xml", [
    ("#4AE0A0", "#D7D7D7"), ("#00FFFF", "#AEB4BC"),
    ("#FF00E676", "#FFBFC5CC"), ("#FF64B5F6", "#FFB0B7C0"),
    ("#FFFFC107", "#FFE1E3E6"),
])

edit("app/src/main/java/com/origin/launcher/activity/MainActivity.java", [
    ('"Welcome to Xelo Client"', '"Welcome to BL Client"'),
    ('"Using the best MCPE Client"', '"Minecraft Bedrock launcher"'),
    ('"Using Xelo Client"', '"Using BL Client"'),
    ('"Xelo Client", "Using the best MCPE Client"', '"BL Client", "Minecraft Bedrock launcher"'),
    ('"games/xelo_client"', '"games/bl_client"'),
    ("showThanksDialog(prefs);", "prefs.edit().putBoolean(KEY_CREDITS_SHOWN, true).apply();"),
    ("showGithubStarDialog(prefs);", "prefs.edit().putBoolean(KEY_GITHUB_STAR_SHOWN, true).apply();"),
])

edit("app/src/main/java/com/origin/launcher/fragments/AboutFragment.java", [
    ('"Xelo Client v" + versionName', '"BL Client v" + versionName'),
    ('"Xelo Client - Version unavailable"', '"BL Client - Version unavailable"'),
    ("        setupButtonListeners();", "        if (githubButton != null) githubButton.setVisibility(View.GONE);\n        if (discordButton != null) discordButton.setVisibility(View.GONE);"),
    ("        loadCommits();", "        if (commitsContainer != null) commitsContainer.setVisibility(View.GONE);"),
])

edit("app/src/main/java/com/origin/launcher/fragments/SupportFragment.java", [
    ("        setupButtonListeners();", "        if (githubButton != null) githubButton.setVisibility(View.GONE);\n        if (discordButton != null) discordButton.setVisibility(View.GONE);\n        if (donateButton != null) donateButton.setVisibility(View.GONE);"),
])

edit("app/src/main/java/com/origin/launcher/fragments/DashboardFragment.java", [
    ("/Android/data/com.origin.launcher/", "/Android/data/com.bountygaming.blclient/"),
])

print("BL Client branding patch completed.")

edit("app/src/main/res/layout/fragment_home.xml", [
    ('android:text="Xelo Client"', 'android:text="BL Client"'),
])

edit("app/src/main/java/com/origin/launcher/fragments/SettingsFragment.java", [
    ("    discordUserText = fragmentView.findViewById(R.id.discord_user_text);",
     "    discordUserText = fragmentView.findViewById(R.id.discord_user_text);\n    if (discordLoginButton != null) discordLoginButton.setVisibility(View.GONE);\n    if (discordStatusText != null) discordStatusText.setVisibility(View.GONE);\n    if (discordUserText != null) discordUserText.setVisibility(View.GONE);"),
])


# --- Full BL Client interface overhaul (landscape / Russian / winter) ---
import shutil
import re

def write(rel, content):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    print(f"Created/replaced {rel}")

# Use both exact images supplied by the user.
project_root = ROOT.parent.parent
source_assets = {
    project_root / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/drawable-nodpi/bounty_launcher_user.webp":
        ROOT / "app/src/main/res/drawable-nodpi/bounty_launcher_user.webp",
    project_root / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/drawable-nodpi/bl_overlay_user.webp":
        ROOT / "app/src/main/res/drawable-nodpi/bl_overlay_user.webp",
}
for source, target in source_assets.items():
    if not source.exists():
        raise FileNotFoundError("Required user artwork is missing: " + str(source))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    print("Installed supplied artwork: " + target.name)

# Use the supplied overlay image for the floating in-game mod-menu button.
old_mod_icon = ROOT / "app/src/main/res/drawable/ic_modmenu.xml"
if old_mod_icon.exists():
    old_mod_icon.unlink()
shutil.copy2(
    project_root / "BOUNTY-LAUNCHER-MOBILE/app/src/main/res/drawable-nodpi/bl_overlay_user.webp",
    ROOT / "app/src/main/res/drawable-nodpi/ic_modmenu.webp"
)

# Apply the user's launcher icon in the home page and loading screen.
for rel in ("app/src/main/res/layout/fragment_home.xml",
            "app/src/main/res/layout/activity_main.xml"):
    p = ROOT / rel
    content = p.read_text(encoding="utf-8")
    content = content.replace("@drawable/bounty_launcher_user", "@drawable/bounty_launcher_user")
    p.write_text(content, encoding="utf-8")

# Add the supplied overlay image to the built-in mods page.
mods_layout = ROOT / "app/src/main/res/layout/activity_inbuilt_mods.xml"
content = mods_layout.read_text(encoding="utf-8")
marker = '        <ImageButton\n            android:id="@+id/customise_inbuilt_mod_button"'
icon = '''        <ImageView
            android:layout_width="34dp"
            android:layout_height="34dp"
            android:layout_marginEnd="10dp"
            android:src="@drawable/bl_overlay_user"
            android:scaleType="fitCenter"
            android:contentDescription="Игровой оверлей" />

'''
if marker in content:
    content = content.replace(marker, icon + marker)
mods_layout.write_text(content, encoding="utf-8")

# The launcher UI is landscape-first. Minecraft itself remains landscape as well.
manifest = ROOT / "app/src/main/AndroidManifest.xml"
m = manifest.read_text(encoding="utf-8")

def force_landscape(xml, activity_name):
    pattern = re.compile(
        r'(<activity\b(?=[^>]*android:name="' + re.escape(activity_name) + r'")[^>]*?)(/?>)',
        re.DOTALL
    )
    def replace_tag(match):
        tag = re.sub(r'\s+android:screenOrientation="[^"]+"', "", match.group(1))
        tag += '\n            android:screenOrientation="sensorLandscape"'
        return tag + match.group(2)
    updated, count = pattern.subn(replace_tag, xml, count=1)
    if count == 0:
        print("NOTICE: activity not found for landscape: " + activity_name)
    return updated

for activity_name in (
    ".activity.MainActivity",
    ".activity.InbuiltModsActivity",
    ".activity.InbuiltModsCustomizeActivity",
    ".activity.CrashActivity",
):
    m = force_landscape(m, activity_name)

m = m.replace('android:icon="@mipmap/ic_launcher"',
              'android:icon="@drawable/bounty_launcher_user"')
if 'android:roundIcon=' not in m:
    m = m.replace('android:icon="@drawable/bounty_launcher_user"',
                  'android:icon="@drawable/bounty_launcher_user"\n        android:roundIcon="@drawable/bounty_launcher_user"')
else:
    m = re.sub(r'android:roundIcon="[^"]+"',
               'android:roundIcon="@drawable/bounty_launcher_user"', m)
manifest.write_text(m, encoding="utf-8")

# Rebuild the home page as a two-column landscape dashboard while preserving
# the view IDs consumed by HomeFragment.java.
write("app/src/main/res/layout/fragment_home.xml", """<?xml version="1.0" encoding="utf-8"?>
<ScrollView xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:app="http://schemas.android.com/apk/res-auto"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:background="@color/background"
    android:fillViewport="true"
    android:overScrollMode="never">
    <LinearLayout
        android:id="@+id/linearlayout"
        android:layout_width="match_parent"
        android:layout_height="match_parent"
        android:orientation="vertical"
        android:paddingStart="22dp"
        android:paddingEnd="22dp"
        android:paddingTop="16dp"
        android:paddingBottom="16dp">
        <LinearLayout
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:gravity="center_vertical"
            android:orientation="horizontal"
            android:layout_marginBottom="14dp">
            <ImageView
                android:layout_width="42dp"
                android:layout_height="42dp"
                android:src="@drawable/bounty_launcher_user"
                android:contentDescription="BL Client" />
            <LinearLayout
                android:layout_width="0dp"
                android:layout_height="wrap_content"
                android:layout_weight="1"
                android:orientation="vertical"
                android:paddingStart="12dp">
                <TextView
                    android:id="@+id/textview"
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:text="BL CLIENT"
                    android:textColor="@color/onBackground"
                    android:textSize="23sp"
                    android:textStyle="bold"
                    android:letterSpacing="0.12" />
                <TextView
                    android:layout_width="wrap_content"
                    android:layout_height="wrap_content"
                    android:text="Зимняя сборка • Minecraft Bedrock"
                    android:textColor="@color/onSurfaceVariant"
                    android:textSize="12sp" />
            </LinearLayout>
            <com.google.android.material.button.MaterialButton
                android:id="@+id/versions_button"
                style="@style/Widget.Material3.Button.OutlinedButton"
                android:layout_width="wrap_content"
                android:layout_height="46dp"
                android:text="ВЕРСИИ"
                android:textSize="12sp"
                android:textStyle="bold"
                app:cornerRadius="14dp"
                app:icon="@drawable/swap_horizontal"
                app:iconTint="@color/onBackground" />
        </LinearLayout>

        <LinearLayout
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:orientation="horizontal"
            android:gravity="top"
            android:baselineAligned="false">
            <com.google.android.material.card.MaterialCardView
                android:layout_width="0dp"
                android:layout_height="match_parent"
                android:layout_weight="1.25"
                android:layout_marginEnd="9dp"
                app:cardBackgroundColor="@color/surface"
                app:cardCornerRadius="22dp"
                app:cardElevation="0dp"
                app:strokeColor="@color/outline"
                app:strokeWidth="1dp">
                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="match_parent"
                    android:gravity="center_vertical"
                    android:orientation="vertical"
                    android:padding="22dp">
                    <TextView
                        android:layout_width="wrap_content"
                        android:layout_height="wrap_content"
                        android:text="ТВОЯ ИГРА"
                        android:textColor="@color/onSurfaceVariant"
                        android:textSize="11sp"
                        android:textStyle="bold"
                        android:letterSpacing="0.16" />
                    <TextView
                        android:id="@+id/textview1"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:layout_marginTop="9dp"
                        android:layout_marginBottom="20dp"
                        android:text="@string/buildinfo"
                        android:textColor="@color/onSurface"
                        android:textSize="21sp"
                        android:textStyle="bold" />
                    <com.google.android.material.button.MaterialButton
                        android:id="@+id/mbl2_load"
                        android:layout_width="match_parent"
                        android:layout_height="58dp"
                        android:text="ЗАПУСТИТЬ MINECRAFT"
                        android:textAllCaps="false"
                        android:textSize="15sp"
                        android:textStyle="bold"
                        app:cornerRadius="17dp"
                        app:icon="@drawable/ic_play"
                        app:iconGravity="textStart"
                        app:iconPadding="10dp"
                        style="@style/Widget.Material3.Button" />
                    <TextView
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:layout_marginTop="12dp"
                        android:text="Выбери версию и нажми запуск"
                        android:textColor="@color/onSurfaceVariant"
                        android:textSize="12sp" />
                </LinearLayout>
            </com.google.android.material.card.MaterialCardView>

            <com.google.android.material.card.MaterialCardView
                android:layout_width="0dp"
                android:layout_height="match_parent"
                android:layout_weight="1"
                android:layout_marginStart="9dp"
                app:cardBackgroundColor="@color/surface"
                app:cardCornerRadius="22dp"
                app:cardElevation="0dp"
                app:strokeColor="@color/outline"
                app:strokeWidth="1dp">
                <LinearLayout
                    android:layout_width="match_parent"
                    android:layout_height="match_parent"
                    android:orientation="vertical"
                    android:padding="18dp">
                    <LinearLayout
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:gravity="center_vertical"
                        android:orientation="horizontal"
                        android:layout_marginBottom="12dp">
                        <TextView
                            android:id="@+id/textview4"
                            android:layout_width="0dp"
                            android:layout_height="wrap_content"
                            android:layout_weight="1"
                            android:text="ЖУРНАЛ ЗАПУСКА"
                            android:textColor="@color/onSurface"
                            android:textSize="13sp"
                            android:textStyle="bold"
                            android:letterSpacing="0.08" />
                        <com.google.android.material.button.MaterialButton
                            android:id="@+id/share_logs_button"
                            style="@style/Widget.Material3.Button.TextButton"
                            android:layout_width="wrap_content"
                            android:layout_height="38dp"
                            android:text="Поделиться"
                            android:textAllCaps="false"
                            android:textSize="11sp"
                            app:icon="@drawable/ic_share"
                            app:iconSize="15dp"
                            app:cornerRadius="12dp" />
                    </LinearLayout>
                    <com.google.android.material.card.MaterialCardView
                        android:id="@+id/logCard"
                        android:layout_width="match_parent"
                        android:layout_height="0dp"
                        android:layout_weight="1"
                        app:cardBackgroundColor="@color/surfaceVariant"
                        app:cardCornerRadius="15dp"
                        app:cardElevation="0dp"
                        app:strokeColor="@color/outline"
                        app:strokeWidth="1dp">
                        <ScrollView
                            android:layout_width="match_parent"
                            android:layout_height="match_parent"
                            android:padding="14dp"
                            android:scrollbars="vertical">
                            <TextView
                                android:id="@+id/listener"
                                android:layout_width="match_parent"
                                android:layout_height="wrap_content"
                                android:text="BL Client готов к работе."
                                android:textColor="@color/onSurfaceVariant"
                                android:textSize="12sp"
                                android:fontFamily="monospace"
                                android:lineSpacingExtra="5dp" />
                        </ScrollView>
                    </com.google.android.material.card.MaterialCardView>
                </LinearLayout>
            </com.google.android.material.card.MaterialCardView>
        </LinearLayout>
    </LinearLayout>
</ScrollView>
""")

# Custom monochrome BL mark used by the home screen and loading screen.
write("app/src/main/res/drawable/ic_bl_brand.xml", """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="64dp" android:height="64dp" android:viewportWidth="64" android:viewportHeight="64">
    <path android:fillColor="#FFFFFFFF" android:pathData="M12,5h24c11,0 17,5 17,14 0,6 -3,10 -8,12 7,2 11,7 11,14 0,10 -8,15 -20,15H12z"/>
    <path android:fillColor="#FF101216" android:pathData="M23,15h12c5,0 8,2 8,6 0,4 -3,6 -8,6H23zM23,36h13c6,0 9,2 9,6 0,4 -3,6 -9,6H23z"/>
</vector>
""")

# Snow particle layer. It is transparent, non-interactive and self-animating.
write("app/src/main/java/com/origin/launcher/ui/SnowfallView.java", """package com.origin.launcher.ui;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.util.AttributeSet;
import android.view.View;
import android.view.animation.LinearInterpolator;
import java.util.Random;

public class SnowfallView extends View {
    private static final int COUNT = 42;
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final float[] x = new float[COUNT], y = new float[COUNT], radius = new float[COUNT], speed = new float[COUNT], drift = new float[COUNT];
    private final Random random = new Random(7319);
    private ValueAnimator animator;

    public SnowfallView(Context context) { super(context); init(); }
    public SnowfallView(Context context, AttributeSet attrs) { super(context, attrs); init(); }
    public SnowfallView(Context context, AttributeSet attrs, int style) { super(context, attrs, style); init(); }

    private void init() {
        setLayerType(View.LAYER_TYPE_SOFTWARE, null);
        paint.setColor(0x99FFFFFF);
        paint.setStyle(Paint.Style.FILL);
        for (int i = 0; i < COUNT; i++) reset(i, true);
    }

    private void reset(int i, boolean initial) {
        x[i] = random.nextFloat() * Math.max(1, getWidth());
        y[i] = initial ? random.nextFloat() * Math.max(1, getHeight()) : -4;
        radius[i] = 0.8f + random.nextFloat() * 2.0f;
        speed[i] = 0.55f + random.nextFloat() * 1.65f;
        drift[i] = -0.35f + random.nextFloat() * 0.7f;
    }

    @Override protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        if (animator == null) {
            animator = ValueAnimator.ofFloat(0f, 1f);
            animator.setDuration(16000);
            animator.setRepeatCount(ValueAnimator.INFINITE);
            animator.setInterpolator(new LinearInterpolator());
            animator.addUpdateListener(a -> {
                for (int i = 0; i < COUNT; i++) {
                    y[i] += speed[i];
                    x[i] += drift[i];
                    if (y[i] > getHeight() + 5) reset(i, false);
                    if (x[i] < -5) x[i] = getWidth() + 5;
                    if (x[i] > getWidth() + 5) x[i] = -5;
                }
                invalidate();
            });
            animator.start();
        }
    }

    @Override protected void onDetachedFromWindow() {
        if (animator != null) { animator.cancel(); animator = null; }
        super.onDetachedFromWindow();
    }

    @Override protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        for (int i = 0; i < COUNT; i++) canvas.drawCircle(x[i], y[i], radius[i], paint);
    }
}
""")

# Add animated snow and a branded startup cover above the normal app content.
main_layout = ROOT / "app/src/main/res/layout/activity_main.xml"
layout = main_layout.read_text(encoding="utf-8")
insert = """
    <com.origin.launcher.ui.SnowfallView
        android:id="@+id/bl_snowfall"
        android:layout_width="0dp"
        android:layout_height="0dp"
        android:clickable="false"
        android:importantForAccessibility="no"
        app:layout_constraintTop_toTopOf="parent"
        app:layout_constraintBottom_toBottomOf="parent"
        app:layout_constraintStart_toStartOf="parent"
        app:layout_constraintEnd_toEndOf="parent" />

    <FrameLayout
        android:id="@+id/bl_splash"
        android:layout_width="match_parent"
        android:layout_height="match_parent"
        android:background="#FF090B0F"
        android:elevation="30dp">
        <LinearLayout
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:layout_gravity="center"
            android:gravity="center"
            android:orientation="vertical">
            <ImageView
                android:layout_width="92dp"
                android:layout_height="92dp"
                android:src="@drawable/bounty_launcher_user"
                android:contentDescription="BL Client" />
            <TextView
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:layout_marginTop="18dp"
                android:text="BL CLIENT"
                android:textColor="#FFFFFFFF"
                android:textSize="27sp"
                android:textStyle="bold"
                android:letterSpacing="0.18" />
            <TextView
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:layout_marginTop="7dp"
                android:text="ЗИМНЯЯ СБОРКА"
                android:textColor="#FFBFC5CE"
                android:textSize="10sp"
                android:letterSpacing="0.24" />
            <ProgressBar
                style="?android:attr/progressBarStyleHorizontal"
                android:layout_width="156dp"
                android:layout_height="3dp"
                android:layout_marginTop="24dp"
                android:indeterminate="true"
                android:indeterminateTint="#FFFFFFFF" />
        </LinearLayout>
    </FrameLayout>
"""
layout = layout.replace("</androidx.constraintlayout.widget.ConstraintLayout>", insert + "\n</androidx.constraintlayout.widget.ConstraintLayout>")
main_layout.write_text(layout, encoding="utf-8")

# Fade the splash away after the first frame and add subtle native click sounds.
activity = ROOT / "app/src/main/java/com/origin/launcher/activity/MainActivity.java"
java = activity.read_text(encoding="utf-8")
if "android.media.AudioManager;" not in java:
    java = java.replace("import android.graphics.Color;", "import android.graphics.Color;\nimport android.media.AudioManager;\nimport android.view.MotionEvent;")
java = java.replace(
    "        setContentView(R.layout.activity_main);",
    "        setContentView(R.layout.activity_main);\n"
    "        View blSplash = findViewById(R.id.bl_splash);\n"
    "        if (blSplash != null) new Handler().postDelayed(() -> blSplash.animate().alpha(0f).setDuration(520).withEndAction(() -> blSplash.setVisibility(View.GONE)).start(), 1350);")
if "dispatchTouchEvent(MotionEvent event)" not in java:
    anchor = "    private int getCurrentFragmentIndex() {"
    method = """    @Override
    public boolean dispatchTouchEvent(MotionEvent event) {
        if (event != null && event.getAction() == MotionEvent.ACTION_UP) {
            try {
                AudioManager audio = (AudioManager) getSystemService(AUDIO_SERVICE);
                if (audio != null) audio.playSoundEffect(AudioManager.FX_KEY_CLICK);
            } catch (Exception ignored) { }
        }
        return super.dispatchTouchEvent(event);
    }

"""
    java = java.replace(anchor, method + anchor)
activity.write_text(java, encoding="utf-8")

# Russian navigation labels and primary app metadata.
edit("app/src/main/res/menu/bottom_nav_menu.xml", [
    ('android:title="Home"', 'android:title="Главная"'),
    ('android:title="Dashboard"', 'android:title="Обзор"'),
    ('android:title="Settings"', 'android:title="Настройки"'),
])
edit("app/src/main/res/values/strings.xml", [
    ('<string name="app_name">BL Client</string>', '<string name="app_name">BL Client</string>'),
    ('<string name="buildinfo">Release Build</string>', '<string name="buildinfo">Выбери установленную версию Minecraft</string>'),
    ('<string name="xeloversion">BL Client v1.0</string>', '<string name="xeloversion">BL Client v1.0</string>'),
    ('<string name="welcome">BL Client - Minecraft Bedrock</string>', '<string name="welcome">BL Client — клиент Minecraft Bedrock</string>'),
    ('<string name="mc_pkgname">minecraft package id:</string>', '<string name="mc_pkgname">Пакет Minecraft:</string>'),
    ('<string name="version_isolation">Version isolation</string>', '<string name="version_isolation">Изоляция версий</string>'),
    ('<string name="inbuilt_mods">Inbuilt Mods</string>', '<string name="inbuilt_mods">Встроенные моды</string>'),
    ('<string name="inbuilt_mods_title">Inbuilt Mods</string>', '<string name="inbuilt_mods_title">Встроенные моды</string>'),
    ('<string name="inbuilt_mods_subtitle">Internal mods that run without native libraries</string>', '<string name="inbuilt_mods_subtitle">Игровой оверлей и встроенные моды. Используй их только в одиночном мире без подключения к сети.</string>'),
    ('<string name="no_inbuilt_mods_available">All inbuilt mods have been added</string>', '<string name="no_inbuilt_mods_available">Все встроенные моды уже добавлены</string>'),
    ('<string name="add">Add</string>', '<string name="add">Добавить</string>'),
    ('<string name="remove">Remove</string>', '<string name="remove">Удалить</string>'),
    ('<string name="configure">Configure</string>', '<string name="configure">Настроить</string>'),
    ('<string name="back">Back</string>', '<string name="back">Назад</string>'),
    ('<string name="game_version_select_title">Select Version</string>', '<string name="game_version_select_title">Выбор версии</string>'),
    ('<string name="launch_now">Launch Now</string>', '<string name="launch_now">Запустить</string>'),
    ('<string name="launch_later">Launch Later</string>', '<string name="launch_later">Позже</string>'),
    ('<string name="mod_menu_title">Mod Menu</string>', '<string name="mod_menu_title">Меню модов</string>'),
    ('<string name="mod_menu_enable_all">Enable All</string>', '<string name="mod_menu_enable_all">Включить всё</string>'),
    ('<string name="mod_menu_disable_all">Disable All</string>', '<string name="mod_menu_disable_all">Выключить всё</string>'),
    ('<string name="dialog_title_no_version">No Version</string>', '<string name="dialog_title_no_version">Нет версии</string>'),
    ('<string name="dialog_message_no_version">Please select a version</string>', '<string name="dialog_message_no_version">Сначала выбери версию Minecraft</string>'),
    ('<string name="dialog_positive_ok">OK</string>', '<string name="dialog_positive_ok">Понятно</string>'),
    ('<string name="dialog_negative_cancel">Cancel</string>', '<string name="dialog_negative_cancel">Отмена</string>'),
    ('<string name="dialog_title_launch_failed">Launch Failed</string>', '<string name="dialog_title_launch_failed">Не удалось запустить игру</string>'),
    ('<string name="dialog_title_exit_app">Exit App</string>', '<string name="dialog_title_exit_app">Выход</string>'),
    ('<string name="dialog_message_exit_app">Are you sure you want to exit?</string>', '<string name="dialog_message_exit_app">Точно хочешь выйти из BL Client?</string>'),
    ('<string name="dialog_positive_exit">Exit</string>', '<string name="dialog_positive_exit">Выйти</string>'),
    ('<string name="show_logcat_overlay">Logcat overlay</string>', '<string name="show_logcat_overlay">Окно системного журнала</string>'),
    ('<string name="logcat_filter_hint">Keyword filter</string>', '<string name="logcat_filter_hint">Фильтр по словам</string>'),
    ('<string name="logcat_blacklist_hint">Blacklist (comma-separated)</string>', '<string name="logcat_blacklist_hint">Исключить слова через запятую</string>'),
    ('<string name="logcat_filter_clear">Clear filters</string>', '<string name="logcat_filter_clear">Сбросить фильтры</string>'),
    ('<string name="logcat_filter">Filter</string>', '<string name="logcat_filter">Фильтр</string>'),
    ('<string name="logcat_autoscroll">Auto-scroll</string>', '<string name="logcat_autoscroll">Автопрокрутка</string>'),
    ('<string name="logcat_pause">Pause</string>', '<string name="logcat_pause">Пауза</string>'),
    ('<string name="logcat_clear">Clear</string>', '<string name="logcat_clear">Очистить</string>'),
    ('<string name="logcat_close">Close</string>', '<string name="logcat_close">Закрыть</string>'),
    ('<string name="crash_title">Application crashed</string>', '<string name="crash_title">Произошёл сбой приложения</string>'),
    ('<string name="crash_back_to_main">Back to Home</string>', '<string name="crash_back_to_main">На главную</string>'),
    ('<string name="crash_log_file_label">Log file:</string>', '<string name="crash_log_file_label">Файл журнала:</string>'),
    ('<string name="crash_no_details">No crash details available.</string>', '<string name="crash_no_details">Подробности сбоя отсутствуют.</string>'),
])

# Translate visible English labels in the remaining static layouts and Java dialogs.
translations = {
    "Dashboard":"Обзор", "Quick Stats":"Краткая информация", "Status:":"Статус:",
    "Ready":"Готово", "Installed":"Установлена", "Minecraft:":"Minecraft:",
    "Launcher:":"Лаунчер:", "Version manager":"Менеджер версий",
    "Install or change between minecraft versions":"Установка и переключение версий Minecraft",
    "Modules":"Моды", "Configure your game modifications":"Настрой модификации игры",
    "Settings":"Настройки", "Home":"Главная", "Latest Logs":"Последние события",
    "Share":"Поделиться", "Launch Minecraft":"Запустить Minecraft",
    "Ready to launch Minecraft":"BL Client готов к запуску Minecraft",
    "Application crashed":"Произошёл сбой приложения", "Back to Home":"На главную",
    "Storage Permission Required":"Требуется доступ к файлам",
    "Exit":"Выйти", "Grant Permission":"Разрешить доступ",
    "Please grant storage permission to continue.":"Разреши доступ к файлам, чтобы продолжить.",
    "Launch Failed":"Не удалось запустить игру", "Select Version":"Выбор версии",
    "Version Manager":"Менеджер версий", "Add":"Добавить", "Remove":"Удалить",
    "Enable All":"Включить всё", "Disable All":"Выключить всё",
    "Mod Menu":"Меню модов", "Back":"Назад", "Cancel":"Отмена",
    "OK":"Понятно", "Close":"Закрыть", "Save":"Сохранить",
    "Apply":"Применить", "General":"Основные", "Appearance":"Внешний вид",
    "About":"О приложении", "Support":"Поддержка", "Themes":"Темы",
    "Resource Packs":"Наборы ресурсов", "Maps":"Карты", "Logs":"Журнал",
    "Customize":"Настроить", "Reset":"Сбросить", "Done":"Готово", "Lock":"Закрепить",
    "Unlock":"Открепить", "Opacity":"Прозрачность", "Enable":"Включить",
    "Disable":"Отключить", "Move":"Переместить", "Edit":"Изменить",
    "Default":"По умолчанию", "Search":"Поиск", "Version":"Версия",
    "Xelo Client":"BL Client", "Utility":"Инструменты", "QoL":"Удобство",
    "Stats":"Статистика", "Back":"Назад",
    "Install":"Установить", "Download":"Скачать", "Refresh":"Обновить",
    "Loading...":"Загрузка...", "Error":"Ошибка", "Warning":"Внимание",
    "General Settings":"Основные настройки", "Privacy":"Конфиденциальность",
    "Appearance Settings":"Внешний вид", "Game Settings":"Настройки игры",
}
for base in ["app/src/main/res/layout", "app/src/main/res/menu"]:
    for p in (ROOT / base).glob("*.xml"):
        s = p.read_text(encoding="utf-8")
        old_s = s
        for en, ru in translations.items():
            s = s.replace(f'android:text="{en}"', f'android:text="{ru}"')
            s = s.replace(f'android:title="{en}"', f'android:title="{ru}"')
            s = s.replace(f'android:hint="{en}"', f'android:hint="{ru}"')
            s = s.replace(f'android:contentDescription="{en}"', f'android:contentDescription="{ru}"')
        if s != old_s:
            p.write_text(s, encoding="utf-8")

# Translate the most visible runtime dialogs and messages in Java sources.
java_translations = {
    '"Welcome to Xelo Client"':'"Добро пожаловать в BL Client"',
    '"Launch Minecraft once before doing anything, to make the config load properly"':'"Для корректной настройки сначала один раз запусти Minecraft."',
    '"Storage Permission Required"':'"Требуется доступ к файлам"',
    '"Xelo Client requires storage access to launch Minecraft and manage game files properly. Without this permission, the game cannot be launched.\\\\n\\\\nPlease grant storage permission to continue."':'"BL Client нужен доступ к файлам для запуска Minecraft и управления игровыми данными.\\\\n\\\\nРазреши доступ, чтобы продолжить."',
    '"Grant Permission"':'"Разрешить доступ"',
    '"Exit"':'"Выйти"',
    '"Launch Failed"':'"Не удалось запустить игру"',
    '"No Version"':'"Нет выбранной версии"',
    '"Please select a version"':'"Сначала выбери версию Minecraft"',
    '"Using the best MCPE Client"':'"Работа в BL Client"',
    '"In Home"':'"Главная"',
    '"In Dashboard"':'"Обзор"',
    '"In Settings"':'"Настройки"',
    '"Dashboard"':'"Обзор"',
    '"Quick Stats"':'"Краткая информация"',
    '"Ready"':'"Готово"',
}
for p in (ROOT / "app/src/main/java").rglob("*.java"):
    s = p.read_text(encoding="utf-8")
    old_s = s
    for en, ru in java_translations.items():
        s = s.replace(en, ru)
    if s != old_s:
        p.write_text(s, encoding="utf-8")

# Force a neutral monochrome winter palette (no green/cyan accent colors).
edit("app/src/main/res/values/colors.xml", [
    ("#4AE0A0", "#D8DDE5"), ("#00FFFF", "#AEB8C6"),
    ("#FF00E676", "#FFD8DDE5"), ("#FF64B5F6", "#FFB8C2D0"),
    ("#FFFFC107", "#FFE2E6EC"), ("#FF00E676", "#FFD8DDE5"),
    ("#FF64B5F6", "#FFB8C2D0"), ("#FFFFC107", "#FFE2E6EC"),
])

# Remove remaining upstream brand strings from visible resource text.
for rel in ["app/src/main/res/layout/fragment_home.xml", "app/src/main/res/values/strings.xml"]:
    p = ROOT / rel
    s = p.read_text(encoding="utf-8").replace("Xelo Client", "BL Client").replace("xelo_client", "bl_client")
    p.write_text(s, encoding="utf-8")

edit("app/src/main/res/layout/dialog_mod_menu.xml", [
    ('@drawable/xelo_icn', '@drawable/bounty_launcher_user'),
    ('android:text="Xelo Client"', 'android:text="BL Client"'),
])

# Show an offline-only reminder inside the actual floating game menu.
game_menu = ROOT / "app/src/main/res/layout/dialog_mod_menu.xml"
menu_xml = game_menu.read_text(encoding="utf-8")
divider_marker = '    <View\\n        android:id="@+id/mod_menu_divider"'
offline_note = '''    <TextView
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginStart="10dp"
        android:layout_marginEnd="10dp"
        android:layout_marginBottom="8dp"
        android:text="Только для одиночного мира. Перед сетевой игрой отключи моды."
        android:textColor="@color/onSurfaceVariant"
        android:textSize="11sp" />

'''
if offline_note.strip() not in menu_xml and divider_marker in menu_xml:
    menu_xml = menu_xml.replace(divider_marker, offline_note + divider_marker)
game_menu.write_text(menu_xml, encoding="utf-8")

print("BL Client full landscape/winter UI patch completed.")


# Finish Russian localization of the launcher resource catalog.
edit("app/src/main/res/values/strings.xml", [
    ("<string name=\"crash_log_file_missing\">Log file not found or unreadable.</string>", "<string name=\"crash_log_file_missing\">Файл журнала не найден или недоступен.</string>"),
    ("<string name=\"crash_read_failed\">Failed to read log: %1$s</string>", "<string name=\"crash_read_failed\">Не удалось прочитать журнал: %1$s</string>"),
    ("<string name=\"crash_emergency_label\">Emergency:</string>", "<string name=\"crash_emergency_label\">Восстановление:</string>"),
    ("<string name=\"label_current_account\">Current Account</string>", "<string name=\"label_current_account\">Текущий аккаунт</string>"),
    ("<string name=\"label_other_accounts\">Other Accounts</string>", "<string name=\"label_other_accounts\">Другие аккаунты</string>"),
    ("<string name=\"logcat_live\">Logcat: <b>live</b></string>", "<string name=\"logcat_live\">Журнал: <b>активен</b></string>"),
    ("<string name=\"logcat_paused\">Logcat: paused</string>", "<string name=\"logcat_paused\">Журнал: пауза</string>"),
    ("<string name=\"logcat_corner_bottom_left\">Resize: bottom-left</string>", "<string name=\"logcat_corner_bottom_left\">Изменить размер: снизу слева</string>"),
    ("<string name=\"logcat_corner_bottom_right\">Resize: bottom-right</string>", "<string name=\"logcat_corner_bottom_right\">Изменить размер: снизу справа</string>"),
    ("<string name=\"inbuilt_mod_added\">%s added to mods</string>", "<string name=\"inbuilt_mod_added\">%s добавлен в моды</string>"),
    ("<string name=\"inbuilt_mod_removed\">%s removed from mods</string>", "<string name=\"inbuilt_mod_removed\">%s удалён из модов</string>"),
    ("<string name=\"inbuilt_mod_quick_drop\">Quick Drop</string>", "<string name=\"inbuilt_mod_quick_drop\">Быстро выбросить</string>"),
    ("<string name=\"inbuilt_mod_quick_drop_desc\">Drop items quickly</string>", "<string name=\"inbuilt_mod_quick_drop_desc\">Быстро выбрасывает предметы</string>"),
    ("<string name=\"inbuilt_mod_hotbarone\">Hotbar 1</string>", "<string name=\"inbuilt_mod_hotbarone\">Ячейка 1</string>"),
    ("<string name=\"inbuilt_mod_hotbartwo\">Hotbar 2</string>", "<string name=\"inbuilt_mod_hotbartwo\">Ячейка 2</string>"),
    ("<string name=\"inbuilt_mod_hotbarthree\">Hotbar 3</string>", "<string name=\"inbuilt_mod_hotbarthree\">Ячейка 3</string>"),
    ("<string name=\"inbuilt_mod_hotbarfour\">Hotbar 4</string>", "<string name=\"inbuilt_mod_hotbarfour\">Ячейка 4</string>"),
    ("<string name=\"inbuilt_mod_hotbarfive\">Hotbar 5</string>", "<string name=\"inbuilt_mod_hotbarfive\">Ячейка 5</string>"),
    ("<string name=\"inbuilt_mod_hotbarsix\">Hotbar 6</string>", "<string name=\"inbuilt_mod_hotbarsix\">Ячейка 6</string>"),
    ("<string name=\"inbuilt_mod_hotbarseven\">Hotbar 7</string>", "<string name=\"inbuilt_mod_hotbarseven\">Ячейка 7</string>"),
    ("<string name=\"inbuilt_mod_hotbareight\">Hotbar 8</string>", "<string name=\"inbuilt_mod_hotbareight\">Ячейка 8</string>"),
    ("<string name=\"inbuilt_mod_hotbarnine\">Hotbar 9</string>", "<string name=\"inbuilt_mod_hotbarnine\">Ячейка 9</string>"),
    ("<string name=\"inbuilt_mod_hotbarone_desc\">switches to hotbar one</string>", "<string name=\"inbuilt_mod_hotbarone_desc\">Переключает на первую ячейку</string>"),
    ("<string name=\"inbuilt_mod_hotbartwo_desc\">Switches to hotbar slot 2</string>", "<string name=\"inbuilt_mod_hotbartwo_desc\">Переключает на ячейку 2</string>"),
    ("<string name=\"inbuilt_mod_hotbarthree_desc\">Switches to hotbar slot 3</string>", "<string name=\"inbuilt_mod_hotbarthree_desc\">Переключает на ячейку 3</string>"),
    ("<string name=\"inbuilt_mod_hotbarfour_desc\">Switches to hotbar slot 4</string>", "<string name=\"inbuilt_mod_hotbarfour_desc\">Переключает на ячейку 4</string>"),
    ("<string name=\"inbuilt_mod_hotbarfive_desc\">Switches to hotbar slot 5</string>", "<string name=\"inbuilt_mod_hotbarfive_desc\">Переключает на ячейку 5</string>"),
    ("<string name=\"inbuilt_mod_hotbarsix_desc\">Switches to hotbar slot 6</string>", "<string name=\"inbuilt_mod_hotbarsix_desc\">Переключает на ячейку 6</string>"),
    ("<string name=\"inbuilt_mod_hotbarseven_desc\">Switches to hotbar slot 7</string>", "<string name=\"inbuilt_mod_hotbarseven_desc\">Переключает на ячейку 7</string>"),
    ("<string name=\"inbuilt_mod_hotbareight_desc\">Switches to hotbar slot 8</string>", "<string name=\"inbuilt_mod_hotbareight_desc\">Переключает на ячейку 8</string>"),
    ("<string name=\"inbuilt_mod_hotbarnine_desc\">Switches to hotbar slot 9</string>", "<string name=\"inbuilt_mod_hotbarnine_desc\">Переключает на ячейку 9</string>"),
    ("<string name=\"inbuilt_mod_camera\">Quick Camera Perspective</string>", "<string name=\"inbuilt_mod_camera\">Быстрая смена вида</string>"),
    ("<string name=\"inbuilt_mod_camera_desc\">Toggle camera view</string>", "<string name=\"inbuilt_mod_camera_desc\">Переключает вид камеры</string>"),
    ("<string name=\"inbuilt_mod_hud\">Hide HUD</string>", "<string name=\"inbuilt_mod_hud\">Скрыть интерфейс</string>"),
    ("<string name=\"inbuilt_mod_hud_desc\">Hide hotbar and UI</string>", "<string name=\"inbuilt_mod_hud_desc\">Скрывает панель быстрого доступа и интерфейс</string>"),
    ("<string name=\"inbuilt_mod_autosprint\">Auto Sprint</string>", "<string name=\"inbuilt_mod_autosprint\">Автобег</string>"),
    ("<string name=\"inbuilt_mod_autosprint_desc\">Toggle sprint on/off</string>", "<string name=\"inbuilt_mod_autosprint_desc\">Включает и выключает автоматический бег</string>"),
    ("<string name=\"inbuilt_badge\">INBUILT</string>", "<string name=\"inbuilt_badge\">ВСТРОЕНО</string>"),
    ("<string name=\"autosprint_key_ctrl\">Ctrl Left</string>", "<string name=\"autosprint_key_ctrl\">Левый Ctrl</string>"),
    ("<string name=\"autosprint_key_label\">Sprint Key:</string>", "<string name=\"autosprint_key_label\">Клавиша бега:</string>"),
    ("<string name=\"inbuilt_mod_zoom\">Zoom</string>", "<string name=\"inbuilt_mod_zoom\">Приближение</string>"),
    ("<string name=\"inbuilt_mod_zoom_desc\">Hold to zoom in, like OptiFine zoom</string>", "<string name=\"inbuilt_mod_zoom_desc\">Удерживай клавишу для приближения</string>"),
    ("<string name=\"zoom_level_label\">Zoom Level:</string>", "<string name=\"zoom_level_label\">Уровень приближения:</string>"),
    ("<string name=\"zoom_keybind_label\">Zoom Keybind:</string>", "<string name=\"zoom_keybind_label\">Клавиша приближения:</string>"),
    ("<string name=\"zoom_keybind_press\">Press any key…</string>", "<string name=\"zoom_keybind_press\">Нажми любую клавишу…</string>"),
    ("<string name=\"zoom_keybind_tap_to_change\">Tap to change</string>", "<string name=\"zoom_keybind_tap_to_change\">Нажми, чтобы изменить</string>"),
    ("<string name=\"inbuilt_mod_fps_display\">FPS Display</string>", "<string name=\"inbuilt_mod_fps_display\">Счётчик FPS</string>"),
    ("<string name=\"inbuilt_mod_fps_display_desc\">Shows current frames per second</string>", "<string name=\"inbuilt_mod_fps_display_desc\">Показывает текущую частоту кадров</string>"),
    ("<string name=\"inbuilt_mod_cps_display\">CPS Display</string>", "<string name=\"inbuilt_mod_cps_display\">Счётчик CPS</string>"),
    ("<string name=\"inbuilt_mod_cps_display_desc\">Shows clicks per second</string>", "<string name=\"inbuilt_mod_cps_display_desc\">Показывает количество нажатий в секунду</string>"),
    ("<string name=\"resourcepack_detected_title\">Resource Pack Detected</string>", "<string name=\"resourcepack_detected_title\">Найден набор ресурсов</string>"),
    ("<string name=\"resourcepack_detected_message\">Found resource pack: %1$s. Apply it?</string>", "<string name=\"resourcepack_detected_message\">Найден набор ресурсов: %1$s. Применить?</string>"),
    ("<string name=\"dialog_title_version_isolation\">Version Isolation</string>", "<string name=\"dialog_title_version_isolation\">Изоляция версий</string>"),
    ("<string name=\"dialog_message_version_isolation\">Enable isolation?</string>", "<string name=\"dialog_message_version_isolation\">Включить изоляцию?</string>"),
    ("<string name=\"dialog_positive_enable\">Enable</string>", "<string name=\"dialog_positive_enable\">Включить</string>"),
    ("<string name=\"dialog_message_launch_failed\">Error: %1$s</string>", "<string name=\"dialog_message_launch_failed\">Ошибка: %1$s</string>"),
    ("<string name=\"no_mods_enabled\">No mods enabled\n\nAdd mods from the\nmain menu first</string>", "<string name=\"no_mods_enabled\">Моды не включены\n\nСначала добавь моды\nв главном меню</string>"),
    ("<string name=\"inbuilt_mod_mod_menu\">Mod Menu</string>", "<string name=\"inbuilt_mod_mod_menu\">Меню модов</string>"),
    ("<string name=\"inbuilt_mod_mod_menu_desc\">The mod menu button for accessing all mods in-game</string>", "<string name=\"inbuilt_mod_mod_menu_desc\">Кнопка для доступа ко всем модам прямо в игре</string>"),
    ("<string name=\"inbuilt_mod_nametag\">Third Person Name Tag</string>", "<string name=\"inbuilt_mod_nametag\">Ник в третьем лице</string>"),
    ("<string name=\"inbuilt_mod_nametag_desc\">Shows name tags in third person view</string>", "<string name=\"inbuilt_mod_nametag_desc\">Показывает имена игроков в режиме от третьего лица</string>"),
    ("<string name=\"inbuilt_mod_motion_blur\">Motion Blur</string>", "<string name=\"inbuilt_mod_motion_blur\">Размытие движения</string>"),
    ("<string name=\"inbuilt_mod_motion_blur_desc\">Applies motion blur effect</string>", "<string name=\"inbuilt_mod_motion_blur_desc\">Добавляет эффект размытия при движении</string>"),
])


# --- BL Client cleanup based on device testing screenshots ---

# Keep the original extracted native-library packaging. xCrash 3.1.0 launches
# its dumper from the installed nativeLibraryDir; non-legacy packaging can
# leave the dumper in an execution layout that this older dumper cannot use.
edit("app/build.gradle", [
    ("useLegacyPackaging = false", "useLegacyPackaging = true"),
    ("versionCode 16", "versionCode 19"),
])

# Store crash reports under the BL Client folder, not the upstream Xelo folder.
edit("app/src/main/java/com/origin/launcher/Launcher/Application.kt", [
    ("games/xelo_client/crash_logs", "games/bl_client/crash_logs"),
])

# Localize the first-run messages and preserve only the legally useful
# Minecraft/Mojang non-affiliation notice. Remove upstream promotion dialogs.
edit("app/src/main/java/com/origin/launcher/activity/MainActivity.java", [
    ('"Welcome to BL Client"', '"Добро пожаловать в BL Client"'),
    ('"Launch Minecraft once before doing anything, to make the config load properly"',
     '"Сначала запусти Minecraft один раз, чтобы лаунчер подготовил игровые файлы."'),
    ('"Proceed"', '"Продолжить"'),
    ('"Important Disclaimer"', '"Важная информация"'),
    ('"This application is not affiliated with, endorsed by, or related to Mojang Studios, Microsoft Corporation, or any of their subsidiaries."',
     '"BL Client не является продуктом Mojang Studios или Microsoft и не связан с этими компаниями."'),
    ('"Minecraft is a trademark of Mojang Studios. This is an independent third-party launcher."',
     '"Minecraft является товарным знаком Mojang Studios. BL Client — независимый сторонний лаунчер."'),
    ('"By clicking \'I Understand\', you acknowledge that you use this launcher at your own risk and that the developers are not responsible for any issues that may arise."',
     '"Используя BL Client, ты принимаешь ответственность за его использование и возможные последствия."'),
    ('"I Understand"', '"Понятно"'),
    ('"Using Xelo Client"', '"Используется BL Client"'),
    ('"Xelo Client"', '"BL Client"'),
])

# Use the artwork provided by the user on the About page instead of the
# upstream snowflake icon, and replace every remaining visible upstream label.
about_layout = ROOT / "app/src/main/res/layout/fragment_about.xml"
about_xml = about_layout.read_text(encoding="utf-8")
for old, new in [
    ("@mipmap/ic_launcher", "@drawable/bounty_launcher_user"),
    ("Xelo Client Logo", "Логотип BL Client"),
    ('android:text="About"', 'android:text="О приложении"'),
    ('android:text="Xelo Client v1.0.0"', 'android:text="BL Client"'),
    ('android:text="Minecraft Bedrock Edition Client"', 'android:text="Клиент Minecraft Bedrock"'),
    ('android:text="A powerful and customizable Minecraft Bedrock client designed for enhanced gameplay experience."',
     'android:text="Лаунчер Minecraft Bedrock с удобным запуском игры и встроенным игровым меню."'),
    ('android:text="Credits"', 'android:text="О проекте"'),
    ('android:text="© 2024 Xelo Client Team"', 'android:text="BL Client • Bounty Gaming"'),
    ('android:text="Built with love for the Minecraft community"', 'android:text="Создано для комфортной игры в Minecraft Bedrock"'),
    ('android:text="Special thanks to all contributors and beta testers who made this project possible."',
     'android:text="В BL Client используются открытые компоненты с сохранением их лицензий."'),
]:
    about_xml = about_xml.replace(old, new)

def hide_about_card_containing(source, marker):
    idx = source.find(marker)
    if idx < 0:
        print("NOTICE: About card marker not found: " + marker)
        return source
    start = source.rfind("<com.google.android.material.card.MaterialCardView", 0, idx)
    if start < 0:
        print("NOTICE: About card start not found: " + marker)
        return source
    end = source.find(">", start)
    if end < 0:
        return source
    opening = source[start:end]
    if "android:visibility=" not in opening:
        source = source[:end] + '\n        android:visibility="gone"' + source[end:]
    return source

about_xml = hide_about_card_containing(about_xml, 'android:text="О проекте"')
about_layout.write_text(about_xml, encoding="utf-8")
print("Rebranded BL Client About screen and removed upstream credits card.")

# When Minecraft exits normally, return through Android's existing activity
# stack. Do not start a duplicate launcher, clear its task, or kill the process.
edit("app/src/main/java/com/origin/launcher/Launcher/MinecraftActivity.kt", [
    ('''    override fun onDestroy() {
        MinecraftActivityState.onDestroyed()
        stopInbuiltModServices()
        super.onDestroy()

        val intent = Intent(applicationContext, com.origin.launcher.activity.MainActivity::class.java)
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK)
        startActivity(intent)

        finishAndRemoveTask()
        android.os.Process.killProcess(android.os.Process.myPid())
    }''',
     '''    override fun onDestroy() {
        MinecraftActivityState.onDestroyed()
        stopInbuiltModServices()
        super.onDestroy()
    }'''),
])

# Sweep only Android resource XML text so internal package/class names and
# upstream license notices remain intact while no Xelo branding is visible.
for xml_path in (ROOT / "app/src/main/res").rglob("*.xml"):
    xml = xml_path.read_text(encoding="utf-8")
    updated = xml.replace("Xelo Client", "BL Client").replace("Xelo client", "BL Client")
    if updated != xml:
        xml_path.write_text(updated, encoding="utf-8")
        print("Cleaned visible branding in " + str(xml_path.relative_to(ROOT)))

print("BL Client screenshot fixes applied.")


# xCrash 3.1.1 fork includes the upstream AAB/extractNativeLibs fix:
# execute the dumper through Android's linker instead of exec'ing the .so
# directly, which otherwise produces child exit status 102 (ENOENT).
edit("app/build.gradle", [
    ("com.iqiyi.xcrash:xcrash-android-lib:3.1.0",
     "io.github.shiqos:xcrash-android-lib:3.1.1-alpha1"),
])
edit("app/src/main/java/com/origin/launcher/Launcher/Application.kt", [
    ('''            setLogDir(File( Environment.getExternalStorageDirectory(), "games/bl_client/crash_logs").absolutePath)
            setNativeCallback(callback)''',
     '''            setLogDir(File(Environment.getExternalStorageDirectory(), "games/bl_client/crash_logs").absolutePath)
            setNativeLibPath(applicationInfo.nativeLibraryDir)
            setLoadNativeWithLinker(true)
            setNativeCallback(callback)'''),
])
print("Configured xCrash 3.1.1 linker-based dumper launch for BL Client.")


# Apply linker settings using the original Kotlin formatting (the upstream
# source contains a space after File(). Keep the formatting unchanged).
edit("app/src/main/java/com/origin/launcher/Launcher/Application.kt", [
    ('''            setLogDir(File( Environment.getExternalStorageDirectory(), "games/bl_client/crash_logs").absolutePath)
            setNativeCallback(callback)''',
     '''            setLogDir(File( Environment.getExternalStorageDirectory(), "games/bl_client/crash_logs").absolutePath)
            setNativeLibPath(applicationInfo.nativeLibraryDir)
            setLoadNativeWithLinker(true)
            setNativeCallback(callback)'''),
])


# --- Finish user-facing BL branding and preserve existing game data ---

# Move all external game/config paths to BL Client's own folder. The legacy
# folder is migrated below before any version/mod managers initialize.
for source_path in (ROOT / "app/src/main/java").rglob("*"):
    if source_path.is_file() and source_path.suffix in {".java", ".kt"}:
        source_text = source_path.read_text(encoding="utf-8")
        updated_text = source_text.replace("games/xelo_client", "games/bl_client")
        if updated_text != source_text:
            source_path.write_text(updated_text, encoding="utf-8")
            print("Updated BL Client storage path in " + str(source_path.relative_to(ROOT)))

# Move old user data rather than silently making previously installed game
# versions, configs and crosshair files disappear from the new launcher.
application_path = ROOT / "app/src/main/java/com/origin/launcher/Launcher/Application.kt"
application_text = application_path.read_text(encoding="utf-8")
startup_anchor = "        super.onCreate()\n        context = applicationContext\n"
startup_replacement = "        super.onCreate()\n        migrateLegacyGameFolder()\n        context = applicationContext\n"
if startup_anchor in application_text and "migrateLegacyGameFolder()" not in application_text:
    application_text = application_text.replace(startup_anchor, startup_replacement, 1)
migration_method = r"""
    private fun migrateLegacyGameFolder() {
        val gamesDir = File(Environment.getExternalStorageDirectory(), "games")
        val legacyRoot = File(gamesDir, "xelo_client")
        val blRoot = File(gamesDir, "bl_client")
        if (!legacyRoot.exists()) return

        if (!blRoot.exists() && legacyRoot.renameTo(blRoot)) {
            Log.i("BLClient", "Migrated existing game data to games/bl_client")
            return
        }

        moveLegacyPath(legacyRoot, blRoot)
    }

    private fun moveLegacyPath(source: File, destination: File) {
        if (source.isDirectory) {
            if (!destination.exists() && !destination.mkdirs()) {
                Log.w("BLClient", "Could not create " + destination.absolutePath)
                return
            }
            source.listFiles()?.forEach { child ->
                moveLegacyPath(child, File(destination, child.name))
            }
            if (source.listFiles()?.isEmpty() == true) source.delete()
            return
        }

        if (destination.exists()) return
        destination.parentFile?.mkdirs()
        if (!source.renameTo(destination)) {
            try {
                source.inputStream().use { input ->
                    destination.outputStream().use { output -> input.copyTo(output) }
                }
                source.delete()
            } catch (e: Exception) {
                Log.w("BLClient", "Could not migrate " + source.absolutePath, e)
                destination.delete()
            }
        }
    }

"""
if "private fun migrateLegacyGameFolder()" not in application_text:
    companion_anchor = "    companion object {\n"
    if companion_anchor in application_text:
        application_text = application_text.replace(companion_anchor, migration_method + companion_anchor, 1)
    else:
        print("NOTICE: Could not find companion object insertion point in Application.kt")
application_path.write_text(application_text, encoding="utf-8")

# Russian storage/launch dialogs and share text.
edit("app/src/main/java/com/origin/launcher/fragments/HomeFragment.java", [
    ('"Storage Permission Required"', '"Требуется доступ к файлам"'),
    ('"Xelo Client requires storage access to launch Minecraft and manage game files properly. Without this permission, the game cannot be launched.\\n\\nPlease grant storage permission to continue."',
     '"BL Client нужен доступ к файлам, чтобы запускать Minecraft и управлять игровыми версиями. Без этого разрешения игра не запустится.\\n\\nРазреши доступ к файлам в настройках Android."'),
    ('"Version Isolation Required"', '"Нужна изоляция версий"'),
    ('"Enable version isolation to launch uninstalled versions?"',
     '"Включить изоляцию, чтобы запускать ещё не установленные версии?"'),
    ('"Enable"', '"Включить"'),
    ('"Cancel"', '"Отмена"'),
    ('"Xelo Client Logs"', '"Журналы BL Client"'),
    ('"Xelo Client Latest Logs"', '"Последние журналы BL Client"'),
    ('"Share Logs"', '"Поделиться журналом"'),
    ('"Failed to share logs: "', '"Не удалось отправить журнал: "'),
    ('"Xelo client cant work with it"', '"BL Client не может запустить эту версию Minecraft."'),
])

# Keep the About screen's dynamically populated version label rebranded.
edit("app/src/main/java/com/origin/launcher/fragments/AboutFragment.java", [
    ('"Xelo Client v" + versionName', '"BL Client v" + versionName'),
    ('"Xelo Client - Version unavailable"', '"BL Client — версия недоступна"'),
])

# Rename the Android document picker root and the in-game mod menu icon/title.
edit("app/src/main/java/com/origin/launcher/utils/XeloDocumentsProvider.kt", [
    ('"Xelo Client"', '"BL Client"'),
    ('"External Storage"', '"Файлы BL Client"'),
])
edit("app/src/main/res/layout/dialog_mod_menu.xml", [
    ('android:src="@drawable/xelo_icn"', 'android:src="@drawable/bl_overlay_user"'),
    ('android:text="Xelo Client"', 'android:text="BL Client"'),
    ('android:contentDescription="Back"', 'android:contentDescription="Назад"'),
    ('android:contentDescription="Customize"', 'android:contentDescription="Настроить"'),
])

# Russian names for the remaining visible module catalog. Internal module IDs
# remain unchanged so the existing game-side native hooks continue to work.
edit("app/src/main/java/com/origin/launcher/fragments/ModulesFragment.java", [
    ('"Storage Permission Required"', '"Требуется доступ к файлам"'),
    ('"Xelo Modules need storage access to save and load your mod settings. Without this permission, your changes will not be saved.\\n\\nPlease grant storage permission to continue."',
     '"BL Client нужен доступ к файлам, чтобы сохранять настройки модификаций.\\n\\nРазреши доступ к файлам в настройках Android."'),
    ('"Touch Modules"', '"Игровое меню"'),
    ('"Manage Xelo touch mods (AutoSprint, Quick Drop, etc.)"',
     '"Настройка модификаций и быстрых действий прямо в игре"'),
    ('"No hurt cam"', '"Без тряски камеры"'),
    ('"allows you to toggle the in-game hurt cam"', '"Отключает тряску камеры при получении урона"'),
    ('"Better Brightness"', '"Повышенная яркость"'),
    ('"allows you to see in the dark"', '"Помогает лучше видеть в тёмных местах"'),
    ('"Particles Disabler"', '"Отключение частиц"'),
    ('"allows you to toggle the in-game particles"', '"Отключает визуальные частицы"'),
    ('"Java Fancy Clouds"', '"Облака в стиле Java"'),
    ('"Changes the clouds to Java Fancy Clouds"', '"Меняет внешний вид облаков"'),
    ('"Classic Vanilla skins"', '"Классические скины"'),
    ('"Disables the newly added skins by mojang"', '"Отключает новые типы скинов"'),
    ('"No flipbook animation"', '"Без анимации блоков"'),
    ('"optimizes your fps by disabling block animation"', '"Повышает производительность за счёт отключения анимации блоков"'),
    ('"No Shadows"', '"Без теней"'),
    ('"optimizes your fps by disabling shadows"', '"Отключает тени для повышения производительности"'),
    ('"Xelo Title"', '"Заголовок меню"'),
    ('"Changes the Start screen title image"', '"Меняет изображение заголовка стартового экрана"'),
    ('"2x tpp view"', '"Дальность вида ×2"'),
    ('"doubles your third person view radius, letting you see more than you\'re supposed to"', '"Увеличивает дальность обзора от третьего лица"'),
    ('"White Block Outline"', '"Белая обводка блоков"'),
    ('"changes the block selection outline to white"', '"Делает контур выбранного блока белым"'),
    ('"No pumpkin overlay"', '"Без маски тыквы"'),
    ('"disables the dark blurry overlay when wearing pumpkin"', '"Убирает затемнение при надетой тыкве"'),
    ('"No spyglass overlay"', '"Без наложения подзорной трубы"'),
    ('"disables the spyglass overlay when using spyglass"', '"Убирает затемняющее оформление подзорной трубы"'),
    ('"No Eating animation"', '"Без анимации еды"'),
    ('"disables the eating animation of food items"', '"Отключает анимацию употребления еды"'),
    ('"No Bow animation"', '"Без анимации лука"'),
    ('"disables the bow animation"', '"Отключает анимацию натягивания лука"'),
    ('"Portal optimizer"', '"Оптимизация порталов"'),
    ('"optimizes the portal by tweaking"', '"Улучшает производительность возле порталов"'),
    ('"Custom CrossHair"', '"Свой прицел"'),
    ('"lets you use your own CrossHair"', '"Позволяет установить собственное изображение прицела"'),
])

# Rebrand status messages sent to Discord and browser identification strings.
edit("app/src/main/java/com/origin/launcher/fragments/SettingsFragment.java", [
    ('"Configuring Xelo Client"', '"Настройка BL Client"'),
])
edit("app/src/main/java/com/origin/launcher/discord/DiscordRPC.java", [
    ('"Xelo Client"', '"BL Client"'),
    ('"Using Xelo Client"', '"Используется BL Client"'),
    ('"Xelo Client - Best MCPE Client"', '"BL Client — Minecraft Bedrock"'),
])
edit("app/src/main/java/com/origin/launcher/discord/DiscordRPCHelper.java", [
    ('"Using Xelo Client"', '"Используется BL Client"'),
])
edit("app/src/main/java/com/origin/launcher/discord/DiscordLoginActivity.java", [
    ('" XeloClient/1.0"', '" BLClient/1.0"'),
    ('"XeloClient"', '"BLClient"'),
])
edit("app/src/main/java/com/origin/launcher/fragments/OptionsEditorFragment.java", [
    ('"Version Isolation (/games/xelo_client/minecraft/)"',
     '"Изоляция версий (/games/bl_client/minecraft/)"'),
    ('"Select options.txt Source"', '"Выбери источник options.txt"'),
])

# Replace the last visible Xelo vector assets used by the in-game HUD with
# the BL monogram, while keeping native implementation identifiers untouched.
for drawable_name in ("xelo_overlay_dec.xml", "ic_xelo_vector_inset.xml"):
    drawable_path = ROOT / "app/src/main/res/drawable" / drawable_name
    if drawable_path.exists():
        drawable_text = drawable_path.read_text(encoding="utf-8")
        drawable_text = drawable_text.replace("@drawable/ic_xelo_vector", "@drawable/ic_bl_brand")
        drawable_path.write_text(drawable_text, encoding="utf-8")

# Remove the upstream customizer wallpaper: use a clean monochrome surface.
customize_path = ROOT / "app/src/main/res/layout/activity_inbuilt_mods_customize.xml"
if customize_path.exists():
    customize_xml = customize_path.read_text(encoding="utf-8")
    customize_xml = customize_xml.replace(
        'android:layout_height="match_parent"\n        android:src="@drawable/xelo_customize_background"\n        android:scaleType="centerCrop" />',
        'android:layout_height="match_parent"\n        android:visibility="gone" />'
    )
    customize_xml = customize_xml.replace(
        '<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"\n    xmlns:app="http://schemas.android.com/apk/res-auto"\n    android:layout_width="match_parent"\n    android:layout_height="match_parent">',
        '<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"\n    xmlns:app="http://schemas.android.com/apk/res-auto"\n    android:layout_width="match_parent"\n    android:layout_height="match_parent"\n    android:background="@color/background">'
    )
    customize_path.write_text(customize_xml, encoding="utf-8")

# Keep both selectable themes monochrome and remove upstream author branding.
import json
default_theme_path = ROOT / "app/src/main/assets/themes/default.json"
purple_theme_path = ROOT / "app/src/main/assets/themes/purple.json"
if default_theme_path.exists():
    default_theme = json.loads(default_theme_path.read_text(encoding="utf-8"))
    default_theme["name"] = "BL Client"
    default_theme["author"] = "Bounty Gaming"
    default_theme["description"] = "Чёрно-белая тема BL Client"
    default_theme["colors"]["error"] = "#B0B0B0"
    default_theme["colors"]["errorContainer"] = "#444444"
    default_theme["colors"]["success"] = "#D0D0D0"
    default_theme["colors"]["info"] = "#A0A0A0"
    default_theme["colors"]["warning"] = "#C0C0C0"
    default_theme_path.write_text(json.dumps(default_theme, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if purple_theme_path.exists():
        winter_theme = json.loads(purple_theme_path.read_text(encoding="utf-8"))
        winter_theme["name"] = "Зимняя"
        winter_theme["author"] = "Bounty Gaming"
        winter_theme["description"] = "Монохромная зимняя тема BL Client"
        winter_theme["colors"] = default_theme["colors"]
        purple_theme_path.write_text(json.dumps(winter_theme, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print("Completed Russian BL branding, monochrome themes and legacy data migration.")


# The folder path is normalized earlier in the script; re-apply the visible
# Russian label after that normalization so this dialog is fully localized.
edit("app/src/main/java/com/origin/launcher/fragments/OptionsEditorFragment.java", [
    ('"Version Isolation (/games/bl_client/minecraft/)"',
     '"Изоляция версий (/games/bl_client/minecraft/)"'),
])


# Ensure dynamically assembled About labels are rebranded even if formatting
# in the upstream Java source changes between commits.
about_java_path = ROOT / "app/src/main/java/com/origin/launcher/fragments/AboutFragment.java"
if about_java_path.exists():
    about_java = about_java_path.read_text(encoding="utf-8")
    about_java = about_java.replace("Xelo Client", "BL Client")
    about_java = about_java.replace("Version unavailable", "версия недоступна")
    about_java_path.write_text(about_java, encoding="utf-8")


# The earlier generic pass may have switched the mod-menu image to the main
# launcher artwork. Force the dedicated user-supplied overlay artwork last.
mod_menu_path = ROOT / "app/src/main/res/layout/dialog_mod_menu.xml"
if mod_menu_path.exists():
    mod_menu_xml = mod_menu_path.read_text(encoding="utf-8")
    mod_menu_xml = mod_menu_xml.replace('@drawable/xelo_icn', '@drawable/bl_overlay_user')
    mod_menu_xml = mod_menu_xml.replace('@drawable/bounty_launcher_user', '@drawable/bl_overlay_user')
    mod_menu_path.write_text(mod_menu_xml, encoding="utf-8")
