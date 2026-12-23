#!/usr/bin/env python3
"""BOUNTY CLIENT 1.0.7: accounts/skin viewer redesign and remove broken Themes section."""
from pathlib import Path
import shutil
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = "src/main/java/com/israadev/nuxlauncher"

def read(rel: str) -> str:
    path = APP / rel
    if not path.is_file():
        raise SystemExit("1.0.7 required source is missing: " + rel)
    return path.read_text(encoding="utf-8")

def write(rel: str, value: str) -> None:
    path = APP / rel
    path.write_text(value, encoding="utf-8")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)

# A. Install the BOUNTY 3D account viewer (skinview3d, not a flat screenshot).
viewer_source = ROOT / "BL-CLIENT-ANDROID" / "BLAccountSkinViewer.kt"
if not viewer_source.is_file() or viewer_source.stat().st_size < 2500:
    raise SystemExit("BLAccountSkinViewer.kt is missing or incomplete.")
viewer_target = APP / JAVA / "ui/screens/BLAccountSkinViewer.kt"
viewer_target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(viewer_source, viewer_target)

accounts_rel = JAVA + "/ui/screens/AccountsScreen.kt"
accounts = read(accounts_rel)

# Keep the account list on the left: every row shows the head from the currently saved skin
# and the account name. The active account's live 3D preview occupies the right pane.
card_start = accounts.find("private fun AccountListCard(")
card_end = accounts.find("private fun AccountDetailCard(", card_start)
if card_start < 0 or card_end < 0:
    raise SystemExit("Account list card boundaries were not found.")
card = accounts[card_start:card_end]
card = once(
    card,
    """.size(46.dp)
                .clip(CircleShape)""",
    """.size(46.dp)
                .clip(RoundedCornerShape(10.dp))""",
    "skin head avatar shape"
)
accounts = accounts[:card_start] + card + accounts[card_end:]

# Replace the inherited compact profile card with a full-size 3D viewport.
detail_start = accounts.find("@Composable\nprivate fun AccountDetailCard(")
detail_end = accounts.find("/** Satu baris info", detail_start)
if detail_start < 0 or detail_end < 0:
    raise SystemExit("Account detail card boundaries were not found.")
detail_card = """@Composable
private fun AccountDetailCard(
    account: UserAccount,
    refreshing: Boolean,
    onEdit: () -> Unit,
    onOpenSkin: () -> Unit,
    onRefresh: () -> Unit,
    onDelete: () -> Unit,
    modifier: Modifier = Modifier
) {
    val shape = RoundedCornerShape(20.dp)
    val type = account.safeAccountType
    val needsRefresh = type == "microsoft" && MicrosoftAuthService.needsRefresh(account)
    val (statusText, statusColor) = when {
        type == "offline" -> "Offline" to AmberUi.TextDim
        needsRefresh -> "Требуется обновление" to NuxColors.Amber
        else -> "Подключён" to AmberUi.AccentSoft
    }

    Box(
        modifier = modifier
            .clip(shape)
            .amberGlass(shape)
    ) {
        BLAccountSkinViewer(
            account = account,
            modifier = Modifier.fillMaxSize()
        )

        Row(
            modifier = Modifier
                .align(Alignment.TopStart)
                .padding(10.dp)
                .clip(RoundedCornerShape(13.dp))
                .background(Color(0xC9090B0E))
                .border(1.dp, Color.White.copy(alpha = 0.16f), RoundedCornerShape(13.dp))
                .padding(horizontal = 10.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            NuxAccountAvatar(
                account = account,
                modifier = Modifier.size(40.dp).clip(RoundedCornerShape(8.dp))
            )
            Spacer(Modifier.width(9.dp))
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    account.username,
                    color = Color.White,
                    fontWeight = FontWeight.Bold,
                    fontSize = 14.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(7.dp).background(statusColor, CircleShape))
                    Spacer(Modifier.width(5.dp))
                    Text(
                        "$type · $statusText",
                        color = Color.White.copy(alpha = 0.72f),
                        fontSize = 9.sp,
                        maxLines = 1
                    )
                }
            }
            Spacer(Modifier.width(7.dp))
            AmberRoundIcon(
                icon = Icons.Outlined.Edit,
                description = "Изменить скин",
                onClick = onEdit
            )
        }

        Row(
            modifier = Modifier
                .align(Alignment.BottomCenter)
                .fillMaxWidth()
                .padding(9.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            AmberPillButton(
                text = "Скины",
                icon = Icons.Outlined.Image,
                filled = false,
                onClick = onOpenSkin
            )
            AmberPillButton(
                text = if (refreshing) "Обновление..." else "Обновить",
                icon = Icons.Outlined.Refresh,
                filled = false,
                enabled = (type == "microsoft" || type == "elyby") && !refreshing,
                onClick = onRefresh
            )
            AmberPillButton(
                text = "Удалить",
                icon = Icons.Outlined.Delete,
                filled = false,
                danger = true,
                onClick = onDelete
            )
        }
    }
}

"""
accounts = accounts[:detail_start] + detail_card + accounts[detail_end:]

# Restore the requested landscape split: account avatars/names on the left, 3D model on the right.
body_start_anchor = """        } else {
            Column(
                modifier = Modifier.weight(1f).fillMaxWidth(),
                verticalArrangement = Arrangement.spacedBy(9.dp)
            ) {"""
body_end_anchor = """        }
    }

    // DIALOG: SKIN & JUBAH"""
body_start = accounts.find(body_start_anchor)
body_end = accounts.find(body_end_anchor, body_start)
if body_start < 0 or body_end < 0:
    raise SystemExit("Could not locate the portrait account layout to replace.")
new_body = """        } else {
            Row(
                modifier = Modifier.weight(1f).fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Column(
                    modifier = Modifier.weight(0.82f).fillMaxHeight(),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Text(
                        "АККАУНТЫ",
                        color = AmberUi.Text,
                        fontWeight = FontWeight.Bold,
                        fontSize = 12.sp,
                        letterSpacing = 1.sp
                    )
                    LazyColumn(
                        modifier = Modifier.weight(1f).fillMaxWidth(),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                        contentPadding = PaddingValues(bottom = 8.dp)
                    ) {
                        items(accounts, key = { it.id }) { item ->
                            AccountListCard(
                                account = item,
                                isCurrent = item.id == currentAccount?.id,
                                onClick = { AccountManager.selectAccount(item) }
                            )
                        }
                    }
                }

                val acc = currentAccount
                if (acc != null) {
                    AccountDetailCard(
                        account = acc,
                        refreshing = refreshing,
                        onEdit = { openWardrobe(acc) },
                        onOpenSkin = { openWardrobe(acc) },
                        onRefresh = {
                            val accType = acc.safeAccountType
                            if (accType != "microsoft" && accType != "elyby") return@AccountDetailCard
                            coroutineScope.launch {
                                refreshing = true
                                val refreshResult = if (accType == "elyby") {
                                    ElyByAuthService.refreshElyByAccount(acc)
                                } else {
                                    MicrosoftAuthService.refreshMicrosoftAccount(acc)
                                }
                                refreshResult
                                    .onSuccess { fresh ->
                                        AccountManager.updateAccount(context, fresh)
                                        if (accType == "microsoft") SkinUtils.refreshMojangTextures(fresh.uuid)
                                        Toast.makeText(context, "Авторизация обновлена", Toast.LENGTH_SHORT).show()
                                    }
                                    .onFailure { e ->
                                        Toast.makeText(
                                            context,
                                            e.message ?: "Не удалось обновить авторизацию",
                                            Toast.LENGTH_LONG
                                        ).show()
                                    }
                                refreshing = false
                            }
                        },
                        onDelete = { accountToDelete = acc },
                        modifier = Modifier.weight(1.55f).fillMaxHeight()
                    )
                } else {
                    Box(
                        modifier = Modifier.weight(1.55f).fillMaxHeight(),
                        contentAlignment = Alignment.Center
                    ) {
                        Text("Выбери аккаунт для просмотра скина", color = AmberUi.TextDim, fontSize = 13.sp)
                    }
                }
            }
        }
    }

    // DIALOG: SKIN & JUBAH"""
accounts = accounts[:body_start] + new_body + accounts[body_end + len(body_end_anchor):]
write(accounts_rel, accounts)

# B. Make only the first/offline registration nickname field semi-rounded.
page_rel = JAVA + "/ui/components/AmberPage.kt"
page = read(page_rel)
page = once(
    page,
    """    password: Boolean = false,
    keyboardType: KeyboardType = KeyboardType.Text
) {
    Row(
        modifier = modifier
            .fillMaxWidth()
            .height(48.dp)
            .clip(CircleShape)
            .amberGlass(CircleShape)""",
    """    password: Boolean = false,
    keyboardType: KeyboardType = KeyboardType.Text,
    cornerRadiusDp: Int = 24
) {
    val fieldShape = RoundedCornerShape(cornerRadiusDp.dp)
    Row(
        modifier = modifier
            .fillMaxWidth()
            .height(48.dp)
            .clip(fieldShape)
            .amberGlass(fieldShape)""",
    "allow semi-rounded AmberField corners"
)
write(page_rel, page)

accounts = read(accounts_rel)
accounts = once(
    accounts,
    """                        AmberField(
                            value = offlineName,
                            onValueChange = { offlineName = it },
                            placeholder = "Nama pemain (Steve, Alex...)",
                            modifier = Modifier.weight(1f)
                        )""",
    """                        AmberField(
                            value = offlineName,
                            onValueChange = { offlineName = it },
                            placeholder = "Nama pemain (Steve, Alex...)",
                            cornerRadiusDp = 14,
                            modifier = Modifier.weight(1f)
                        )""",
    "semi-rounded nickname field"
)
write(accounts_rel, accounts)

# C. Saved PNG skins already use the wardrobe save action. When a user resets/removes a custom
# skin, release the old per-account file so it is actually deleted instead of orphaned.
wardrobe_rel = JAVA + "/ui/dialogs/NuxWardrobeDialog.kt"
wardrobe = read(wardrobe_rel)
wardrobe = once(
    wardrobe,
    """    val persistAccountChanges: (File?, File?, String) -> UserAccount = { skinFile, capeFile, model ->
        val updated = activeAccount.copy(""",
    """    val persistAccountChanges: (File?, File?, String) -> UserAccount = { skinFile, capeFile, model ->
        val previousSkinPath = activeAccount.customSkinPath
        val updated = activeAccount.copy(""",
    "remember previous saved skin file"
)
wardrobe = once(
    wardrobe,
    """        SkinUtils.invalidateHeadCache(activeAccount.id)
        AccountManager.updateAccount(context, updated)""",
    """        SkinUtils.invalidateHeadCache(activeAccount.id)
        AccountManager.updateAccount(context, updated)
        if (!previousSkinPath.isNullOrBlank() &&
            previousSkinPath != skinFile?.absolutePath &&
            AccountManager.accounts.value.none { it.id != activeAccount.id && it.customSkinPath == previousSkinPath }
        ) {
            runCatching { java.io.File(previousSkinPath).delete() }
        }""",
    "delete unused previous custom skin file after save/reset"
)
wardrobe = once(
    wardrobe,
    'text = "↺ Reset ke Skin Default (Klasik)"',
    'text = "Удалить локальный PNG-скин"',
    "label custom skin removal action"
)
write(wardrobe_rel, wardrobe)

# D. Remove the broken top-level Themes section from Settings. Keep the independent panel-edge
# controls that follow it; only the non-working color/theme group is removed.
settings_rel = JAVA + "/ui/screens/SettingsScreen.kt"
settings = read(settings_rel)
theme_start = settings.find('                            SettingsGroup("Tema") {')
next_group = settings.find('                            SettingsGroup("Tepi dan panel") {', theme_start)
if theme_start < 0 or next_group < 0 or next_group <= theme_start:
    raise SystemExit("Could not safely locate the broken Themes settings group.")
settings = settings[:theme_start] + settings[next_group:]
write(settings_rel, settings)

# Remove the actual top-level Themes navigation item and its route. The screen source remains
# in BL-CLIENT-ANDROID only because the legacy 0.9.6 patcher expects to copy it; it is unreachable.
chrome_rel = JAVA + "/ui/screens/BLLauncherChrome.kt"
chrome = read(chrome_rel)
chrome, removed_nav = re.subn(
    r'^\s*MobileNavItem\("Темы",\s*"themes",\s*Icons\.Outlined\.Palette\),\s*\n',
    '',
    chrome,
    count=1,
    flags=re.MULTILINE
)
if removed_nav == 0 and 'MobileNavItem("Темы", "themes", Icons.Outlined.Palette)' in chrome:
    raise SystemExit("Could not remove the broken Themes navigation item.")
write(chrome_rel, chrome)

dashboard_rel = JAVA + "/ui/screens/DashboardScreen.kt"
dashboard = read(dashboard_rel)
theme_route = """                            "themes" -> BLThemesScreen(
                                onNavigateBack = { currentTab = "home" },
                                modifier = Modifier.fillMaxSize()
                            )
"""
if theme_route in dashboard:
    dashboard = dashboard.replace(theme_route, "", 1)
elif '"themes" -> BLThemesScreen(' in dashboard:
    raise SystemExit("Could not safely remove the Themes dashboard route.")
write(dashboard_rel, dashboard)
if 'MobileNavItem("Темы", "themes", Icons.Outlined.Palette)' in chrome:
    raise SystemExit("Themes navigation item is still visible.")
if '"themes" -> BLThemesScreen(' in dashboard:
    raise SystemExit("Themes dashboard route is still active.")

# E. Validate the integration before Gradle starts.
viewer = read(JAVA + "/ui/screens/BLAccountSkinViewer.kt")
for required in (
    "PlayerSkin(context)",
    "viewer.setAutoRotate",
    "viewer.setCamera(0, 86, 52)",
    "viewer.setCamera(0, -86, 52)",
):
    if required not in viewer:
        raise SystemExit("3D account viewer missing required control: " + required)
if "BLAccountSkinViewer(" not in accounts:
    raise SystemExit("Accounts page is not using the 3D viewer.")
if "cornerRadiusDp = 14" not in accounts:
    raise SystemExit("Nickname field is not semi-rounded.")
if 'SettingsGroup("Tema")' in settings:
    raise SystemExit("The broken Themes section is still present.")
if 'text = "Удалить локальный PNG-скин"' not in wardrobe:
    raise SystemExit("Custom skin delete/reset action was not installed.")

print("BL-Client 1.0.7: 3D skin viewer with 360/top/bottom controls, skin avatar refresh, PNG save/delete cleanup, semi-rounded nickname field, and Themes navigation/route/settings removed.")
