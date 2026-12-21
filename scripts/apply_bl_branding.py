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
