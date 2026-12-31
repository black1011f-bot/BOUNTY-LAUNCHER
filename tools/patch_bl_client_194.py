#!/usr/bin/env python3
"""New World Craft 1.2.02: Home-matched Accounts Liquid Glass and resilient auth flows."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "third_party/AmberLauncher/app"
JAVA = APP / "src/main/java/com/israadev/nuxlauncher"
UI = JAVA / "ui/screens"


def require(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Required Accounts source is missing: " + str(path))
    return path.read_text(encoding="utf-8")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)


def add_import(source: str, name: str) -> str:
    line = "import " + name
    if line in source:
        return source
    first = source.find("\n")
    if first < 0:
        raise SystemExit("Package declaration is missing while adding " + line)
    return source[:first + 1] + "\n" + line + "\n" + source[first + 1:]

def replace_optional(source: str, old: str, new: str, label: str) -> str:
    """Apply a visual tweak when the legacy snapshot still exists; earlier migrations may already restyle it."""
    count = source.count(old)
    if count == 0:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected at most one legacy anchor, found {count}")
    return source.replace(old, new, 1)


# 1. Convert the account-scoped theme to the same sampled white glass material as Home.
theme_path = UI / "BLAccountDarkGlass.kt"
theme = require(theme_path)
def set_theme_value(source: str, name: str, expression: str, label: str) -> str:
    if name == "ButtonBrush":
        # The legacy account palette declares ButtonBrush across several Kotlin
        # lines. Replace the whole initializer through the next property/object
        # boundary; replacing only its first line leaves an orphan listOf(...).
        pattern = re.compile(
            r"(?ms)^([ \\t]*(?:(?:private|internal|public|protected)[ \\t]+)?val[ \\t]+ButtonBrush[ \\t]*=[ \\t]*).*?(?=^[ \\t]*(?:val[ \\t]+[A-Za-z_][A-Za-z0-9_]*[ \\t]*=|}[ \\t]*$))"
        )
        updated, count = pattern.subn(
            lambda match: match.group(1) + expression + "\\n",
            source,
            count=1,
        )
    else:
        pattern = re.compile(r"(?m)^([ \\t]*(?:(?:private|internal|public|protected)[ \\t]+)?val[ \\t]+" + re.escape(name) + r"[ \\t]*=[ \\t]*).*$")
        updated, count = pattern.subn(lambda match: match.group(1) + expression, source, count=1)
    if count != 1:
        raise SystemExit(label + ": expected one BLAccountColors." + name + " declaration, found " + str(count))
    return updated

# The global 1.0.41 theme migration rewrites color literals before the NWC migration.
# Normalize by constant name rather than depending on those pre-migration literal values.
for name, expression, label in (
    ("Background", "Color.Transparent", "transparent account root"),
    ("Card", "Color.White.copy(alpha = 0.095f)", "translucent account card"),
    ("Nested", "Color.White.copy(alpha = 0.075f)", "translucent nested card"),
    ("Border", "Color.White", "white glass border"),
    ("Secondary", "Color.White.copy(alpha = 0.76f)", "secondary account text"),
    ("Button", "Color.White.copy(alpha = 0.14f)", "translucent account button"),
    ("ButtonText", "Color.White", "white account button text"),
    ("ButtonBrush", "Brush.verticalGradient(listOf(Color.White.copy(alpha = 0.22f), Color.White.copy(alpha = 0.07f)))", "translucent provider selection brush"),
):
    theme = set_theme_value(theme, name, expression, label)
# Replace the account component helpers by stable function boundaries. The 1.0.41
# global theme migration may rewrite their internal color literals before this NWC patch.
theme = add_import(theme, "androidx.compose.ui.draw.alpha")
def replace_region(source: str, start_marker: str, end_marker: str, replacement: str, label: str) -> str:
    start = source.find(start_marker)
    end = source.find(end_marker, start + len(start_marker)) if start >= 0 else -1
    if start < 0 or end < 0:
        raise SystemExit("Cannot locate " + label + " boundaries in BLAccountDarkGlass.kt.")
    return source[:start] + replacement + "\n\n" + source[end:]

glass_helper = """fun Modifier.blAccountGlass(shape: Shape, nested: Boolean = false): Modifier =
    this.blHomeGlass(shape, selected = nested)"""
theme = replace_region(
    theme,
    "fun Modifier.blAccountGlass(",
    "@Composable\ninternal fun BLAccountButton(",
    glass_helper,
    "blAccountGlass"
)

button_impl = """@Composable
internal fun BLAccountButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    primary: Boolean = false,
    danger: Boolean = false,
    enabled: Boolean = true,
    icon: ImageVector? = null,
    compact: Boolean = false
) {
    val shape = RoundedCornerShape(if (compact) 12.dp else 15.dp)
    val label = if (danger) Color(0xFFFF8585) else BLAccountColors.Primary
    Row(
        modifier = modifier
            .height(if (compact) 38.dp else 44.dp)
            .blHomeGlass(shape, selected = primary)
            .then(if (danger) Modifier.border(1.dp, Color(0x88FF8585), shape) else Modifier)
            .alpha(if (enabled) 1f else 0.48f)
            .clickable(enabled = enabled) { onClick() }
            .padding(horizontal = if (compact) 11.dp else 14.dp),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (icon != null) {
            Icon(icon, contentDescription = null, tint = label.copy(alpha = if (enabled) 1f else 0.58f), modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(6.dp))
        }
        Text(
            text,
            color = label.copy(alpha = if (enabled) 1f else 0.58f),
            fontSize = if (compact) 11.sp else 12.sp,
            fontWeight = FontWeight.Bold,
            maxLines = 1
        )
    }
}"""
theme = replace_region(
    theme,
    "@Composable\ninternal fun BLAccountButton(",
    "@Composable\ninternal fun BLAccountIconButton(",
    button_impl,
    "BLAccountButton"
)

icon_impl = """@Composable
internal fun BLAccountIconButton(
    icon: ImageVector,
    description: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    val shape = RoundedCornerShape(13.dp)
    Box(
        modifier = modifier
            .size(42.dp)
            .blHomeGlass(shape)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center
    ) {
        Icon(icon, contentDescription = description, tint = BLAccountColors.Primary)
    }
}"""
icon_start = theme.find("@Composable\ninternal fun BLAccountIconButton(")
if icon_start < 0:
    raise SystemExit("Cannot locate BLAccountIconButton in BLAccountDarkGlass.kt.")
theme = theme[:icon_start].rstrip() + "\n\n" + icon_impl.strip() + "\n"

for token in (
    "this.blHomeGlass(shape, selected = nested)",
    ".blHomeGlass(shape, selected = primary)",
    ".alpha(if (enabled) 1f else 0.48f)",
    ".blHomeGlass(shape)",
):
    if token not in theme:
        raise SystemExit("Account Home glass helper validation failed: " + token)
for token in ("this.blHomeGlass(shape, selected = nested)", ".blHomeGlass(shape, selected = primary)", ".alpha(if (enabled) 1f else 0.48f)"):
    if token not in theme:
        raise SystemExit("Account Home glass helper validation failed: " + token)
# Ensure the multiline legacy gradient was fully replaced, not truncated mid-expression.
button_brush_lines = theme.splitlines()
brush_index = next(
    (i for i, line in enumerate(button_brush_lines) if re.search(r"\\bval\\s+ButtonBrush\\s*=", line)),
    -1,
)
if brush_index < 0:
    raise SystemExit("BLAccountColors.ButtonBrush declaration is missing.")
next_nonempty = next(
    (line.strip() for line in button_brush_lines[brush_index + 1:] if line.strip()),
    "",
)
if next_nonempty != "}":
    raise SystemExit("BLAccountColors.ButtonBrush left orphan lines after its initializer.")
for stale in ("0xB44D7998", "0x88405F79", "0x9930475D"):
    if stale in theme:
        raise SystemExit("Old multiline ButtonBrush initializer remains: " + stale)

theme_path.write_text(theme, encoding="utf-8")


# 2. Scope the account theme around the entire screen, including add/wardrobe/Microsoft/delete dialogs.
accounts_path = UI / "AccountsScreen.kt"
accounts = require(accounts_path)
sig = accounts.find("@Composable\nfun AccountsScreen(")
body = accounts.find("\n) {", sig)
end_marker = "\n}\n\n/** Kartu satu akun"
if sig < 0 or body < 0 or accounts.count(end_marker) != 1:
    raise SystemExit("Cannot safely locate the AccountsScreen scope.")
if "BOUNTY_ACCOUNT_SCOPE_WHOLE_SCREEN" not in accounts:
    if "BLAccountTheme {" in accounts:
        # Patch 139 already places this theme around the whole function, including all dialogs.
        accounts = accounts.replace(
            "    BLAccountTheme {",
            "    // BOUNTY_ACCOUNT_SCOPE_WHOLE_SCREEN: dialogs inherit the account glass theme.\n    BLAccountTheme {",
            1
        )
    else:
        body += len("\n) {")
        accounts = accounts[:body] + """
    // BOUNTY_ACCOUNT_SCOPE_WHOLE_SCREEN: include every account modal in the same glass theme.
    BLAccountTheme {
""" + accounts[body:]
        accounts = accounts.replace(end_marker, "\n    }\n}\n\n/** Kartu satu akun", 1)

# Refresh must always clear its busy state, even when either provider throws.
# Normalize the complete onRefresh callback by its stable neighboring onDelete action;
# this avoids depending on historical indentation or localized toast wording.
refresh_start = accounts.find("onRefresh = {")
refresh_delete_anchor = "onDelete = { accountToDelete = acc }"
refresh_end = accounts.find(refresh_delete_anchor, refresh_start + len("onRefresh = {")) if refresh_start >= 0 else -1
if refresh_start < 0 or refresh_end < 0:
    raise SystemExit("Cannot locate the selected AccountDetailCard refresh callback.")
refresh_callback = """onRefresh = {
                            val accType = acc.safeAccountType
                            if (accType == "microsoft" || accType == "elyby") {
                                coroutineScope.launch {
                                    refreshing = true
                                    try {
                                        val refreshResult = if (accType == "elyby") {
                                            ElyByAuthService.refreshElyByAccount(acc)
                                        } else {
                                            MicrosoftAuthService.refreshMicrosoftAccount(acc)
                                        }
                                        refreshResult
                                            .onSuccess { fresh ->
                                                AccountManager.updateAccount(context, fresh)
                                                if (accType == "microsoft") SkinUtils.refreshMojangTextures(fresh.uuid)
                                                Toast.makeText(context, "Сеанс успешно обновлён", Toast.LENGTH_SHORT).show()
                                            }
                                            .onFailure { error ->
                                                Toast.makeText(
                                                    context,
                                                    error.message ?: "Не удалось обновить вход",
                                                    Toast.LENGTH_LONG
                                                ).show()
                                            }
                                    } catch (cancelled: kotlinx.coroutines.CancellationException) {
                                        throw cancelled
                                    } catch (error: Exception) {
                                        Toast.makeText(
                                            context,
                                            error.message ?: "Не удалось обновить вход",
                                            Toast.LENGTH_LONG
                                        ).show()
                                    } finally {
                                        refreshing = false
                                    }
                                }
                            }
                        },
                        """
accounts = accounts[:refresh_start] + refresh_callback + accounts[refresh_end:]
if re.search(r"finally\s*\{\s*refreshing\s*=\s*false", accounts) is None:
    raise SystemExit("The selected-account refresh callback is missing its guaranteed loading-state reset.")

# Keep the preview responsive: avatar image decoding/file reads run on IO and failures fall back to initials.
accounts = replace_once(
    accounts,
    "        value = SkinUtils.getAccountHeadBitmap(context, account, targetSize = 64)",
    """        value = withContext(Dispatchers.IO) {
            runCatching { SkinUtils.getAccountHeadBitmap(context, account, targetSize = 64) }.getOrNull()
        }""",
    "decode account avatar off the main thread"
)
accounts = replace_once(
    accounts,
    "modifier = modifier.background(NuxColors.SurfaceInput),",
    "modifier = modifier.background(Color.White.copy(alpha = 0.12f)),",
    "neutral avatar fallback surface"
)

# Normalize the account list card by component name. Historical theme migrations
# change its colors/modifier chain, but its selected state and click handler are stable.
list_card_start = accounts.find("private fun AccountListCard(")
list_card_modifier = accounts.find("modifier = Modifier", list_card_start) if list_card_start >= 0 else -1
list_card_click = accounts.find(".clickable { onClick() }", list_card_modifier) if list_card_modifier >= 0 else -1
if list_card_start < 0 or list_card_modifier < 0 or list_card_click < 0:
    if ".blAccountGlass(shape, nested = isCurrent)" not in accounts:
        raise SystemExit("Cannot safely locate AccountListCard's visual chain while preserving its select callback.")
else:
    normalized_list_modifier = (
        "modifier = Modifier\n"
        "            .fillMaxWidth()\n"
        "            .blAccountGlass(shape, nested = isCurrent)\n"
        "            "
    )
    accounts = accounts[:list_card_modifier] + normalized_list_modifier + accounts[list_card_click:]
if ".blAccountGlass(shape, nested = isCurrent)" not in accounts:
    raise SystemExit("Selected account list card is not using the shared Home Liquid Glass surface.")

# Provider tabs share one neutral palette; provider identity remains clear from names and labels.
# Upstream migration passes may normalize provider accent literals before this patch.
# Match the declaration by name so the result is independent of its prior color value.
for name, expression, label in (
    ("tintMicrosoft", "Color.White", "neutral Microsoft accent"),
    ("tintElyBy", "Color.White.copy(alpha = 0.82f)", "neutral Ely.by accent"),
):
    pattern = re.compile(r"(?m)^([ \t]*val\s+" + re.escape(name) + r"\s*=\s*).*$")
    accounts, count = pattern.subn(lambda match: match.group(1) + expression, accounts, count=1)
    if count != 1:
        raise SystemExit(label + ": expected one provider tint declaration, found " + str(count))


# 3. Handle thrown errors and cancellation in Ely.by and Microsoft authentication flows.
old_ely = """        scope.launch {
            val sentCode = elyTwoFactor.isNotBlank()
            val res = ElyByAuthService.loginWithCredentials(
                usernameOrEmail = elyLogin,
                password = elyPassword,
                twoFactorCode = if (elyNeedsTwoFactor) elyTwoFactor else null
            )
            val acc = res.getOrNull()
            if (acc != null) {
                val cached = try {
                    SkinUtils.ensureSkinAndCapeCached(context, acc)
                } catch (e: kotlinx.coroutines.CancellationException) {
                    throw e
                } catch (_: Exception) {
                    acc
                }
                isElyLoading = false
                elyPassword = ""
                elyTwoFactor = ""
                onAccountAdded(cached)
            } else {
                isElyLoading = false
                val err = res.exceptionOrNull()
                if (err is ElyByTwoFactorRequiredException) {
                    elyNeedsTwoFactor = true
                    elyErrorMsg = if (sentCode) "Kode 2FA salah atau sudah kedaluwarsa. Coba kode terbaru." else err.message
                    elyTwoFactor = ""
                } else {
                    elyErrorMsg = err?.message ?: "Gagal masuk ke Ely.by."
                }
            }
        }"""
new_ely = """        scope.launch {
            val sentCode = elyTwoFactor.isNotBlank()
            try {
                val res = ElyByAuthService.loginWithCredentials(
                    usernameOrEmail = elyLogin,
                    password = elyPassword,
                    twoFactorCode = if (elyNeedsTwoFactor) elyTwoFactor else null
                )
                val acc = res.getOrNull()
                if (acc != null) {
                    val cached = try {
                        SkinUtils.ensureSkinAndCapeCached(context, acc)
                    } catch (cancelled: kotlinx.coroutines.CancellationException) {
                        throw cancelled
                    } catch (_: Exception) {
                        acc
                    }
                    elyPassword = ""
                    elyTwoFactor = ""
                    onAccountAdded(cached)
                } else {
                    val err = res.exceptionOrNull()
                    if (err is ElyByTwoFactorRequiredException) {
                        elyNeedsTwoFactor = true
                        elyErrorMsg = if (sentCode) "Код 2FA неверный или устарел. Введи новый код." else err.message
                        elyTwoFactor = ""
                    } else {
                        elyErrorMsg = err?.message ?: "Не удалось войти в Ely.by."
                    }
                }
            } catch (cancelled: kotlinx.coroutines.CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                elyErrorMsg = error.message ?: "Не удалось связаться с Ely.by."
            } finally {
                isElyLoading = false
            }
        }"""
accounts = replace_once(accounts, old_ely, new_ely, "Ely.by auth exception safety")

old_ms = """                            scope.launch {
                                val res = MicrosoftAuthService.startDeviceCodeFlow()
                                isMsLoading = false
                                res.fold(
                                    onSuccess = { dc ->
                                        msDeviceCode = dc
                                    },
                                    onFailure = { err ->
                                        msErrorMsg = err.message ?: "Gagal memulai otorisasi Microsoft."
                                    }
                                )
                            }"""
new_ms = """                            scope.launch {
                                try {
                                    val res = MicrosoftAuthService.startDeviceCodeFlow()
                                    res.fold(
                                        onSuccess = { dc ->
                                            msDeviceCode = dc
                                        },
                                        onFailure = { error ->
                                            msErrorMsg = error.message ?: "Не удалось начать вход Microsoft."
                                        }
                                    )
                                } catch (cancelled: kotlinx.coroutines.CancellationException) {
                                    throw cancelled
                                } catch (error: Exception) {
                                    msErrorMsg = error.message ?: "Не удалось связаться с Microsoft."
                                } finally {
                                    isMsLoading = false
                                }
                            }"""
accounts = replace_once(accounts, old_ms, new_ms, "Microsoft auth exception safety")

for token in (
    "BOUNTY_ACCOUNT_SCOPE_WHOLE_SCREEN",
    "try {",

    "withContext(Dispatchers.IO)",
    "finally {\n                isElyLoading = false",
    "finally {\n                                    isMsLoading = false",
    "val tintMicrosoft = Color.White",
    "val tintElyBy = Color.White.copy(alpha = 0.82f)",
):
    if token not in accounts:
        raise SystemExit("Accounts safety validation failed: " + token)
if accounts.count("BLAccountTheme {") < 1:
    raise SystemExit("Account modal theme scope was not added around existing content.")
accounts_path.write_text(accounts, encoding="utf-8")


# 4. Explicitly enable the shared blurred secondary wallpaper on the Accounts route.
dashboard_path = UI / "DashboardScreen.kt"
dashboard = require(dashboard_path)
match = re.search(r'(?m)^[ \t]*val liquid = .*$', dashboard)
if match is None:
    raise SystemExit("Dashboard shared Liquid Glass condition is missing.")
liquid_line = match.group(0)
if 'currentTab == "accounts"' not in liquid_line:
    if 'currentTab == "mods"' in liquid_line:
        liquid_line = liquid_line.replace(
            'currentTab == "mods" ||',
            'currentTab == "mods" || currentTab == "accounts" ||',
            1
        )
    elif 'currentTab == "versions" ||' in liquid_line:
        liquid_line = liquid_line.replace(
            'currentTab == "versions" ||',
            'currentTab == "versions" || currentTab == "accounts" ||',
            1
        )
    else:
        raise SystemExit("Cannot safely add Accounts to the shared wallpaper blur condition.")
    dashboard = dashboard[:match.start()] + liquid_line + dashboard[match.end():]
if 'LocalGlassBackdrop provides (if (liquid) blurBackdrop else null)' not in dashboard:
    raise SystemExit("Accounts screen is not inside Dashboard's shared glass backdrop provider.")
if '"accounts" -> AccountsScreen(' not in dashboard:
    raise SystemExit("Dashboard no longer routes the Accounts screen.")
dashboard_path.write_text(dashboard, encoding="utf-8")


# 5. Make the actual account dialog window sample Home's blurred wallpaper instead of
#    painting the old dark panel. NuxDialog is shared, so the change is scoped to the account theme.
page = require(JAVA / "ui/components/AmberPage.kt")
components_path = JAVA / "ui/components/NuxComponents.kt"
components = require(components_path)
components = add_import(components, "com.israadev.nuxlauncher.ui.screens.blHomeGlass")
# patch177 already adds an account-scoped animated NuxDialog reflection and
# rewrites the card arguments. Extend that existing modifier instead of matching
# the pre-1.2.0 NuxCard snapshot.
nux_start = components.find("fun NuxDialog(")
nux_end = components.find("fun NuxWindowDialog(", nux_start) if nux_start >= 0 else -1
if nux_start < 0:
    raise SystemExit("Cannot locate NuxDialog for the shared Home backdrop glass.")
if nux_end < 0:
    nux_end = len(components)
nux_source = components[nux_start:nux_end]
card_call = nux_source.find("NuxCard(")
if card_call < 0:
    raise SystemExit("Cannot locate NuxDialog card composable for Home glass.")
if "accountDarkGlass" not in nux_source:
    raise SystemExit("NuxDialog account theme scope is missing.")
# Make the account modal body transparent so its backdrop-sampling material is visible.
background_pos = nux_source.find("backgroundColor =", card_call)
if background_pos < 0:
    raise SystemExit("Cannot locate NuxDialog backgroundColor argument.")
background_end = nux_source.find("\n", background_pos)
if background_end < 0:
    raise SystemExit("Cannot locate end of NuxDialog backgroundColor argument.")
background_line = nux_source[background_pos:background_end]
background_indent = background_line[:len(background_line) - len(background_line.lstrip())]
if "accountDarkGlass" not in background_line or "Color.Transparent" not in background_line:
    nux_source = (
        nux_source[:background_pos]
        + background_indent
        + "backgroundColor = if (accountDarkGlass) Color.Transparent else if (liquidGlassBackdrop) BLAccountColors.Card.copy(alpha = 0.82f) else NuxColors.Panel,"
        + nux_source[background_end:]
    )
# Keep patch177's reflection modifier and append the shared Home backdrop only
# for account-themed dialogs; non-account NuxDialog callers remain unchanged.
modifier_pos = nux_source.find("modifier", card_call)
while modifier_pos >= 0:
    before = nux_source[modifier_pos - 1] if modifier_pos > 0 else " "
    after = nux_source[modifier_pos + len("modifier")] if modifier_pos + len("modifier") < len(nux_source) else " "
    if not (before.isalnum() or before == "_") and after.isspace():
        break
    modifier_pos = nux_source.find("modifier", modifier_pos + len("modifier"))
if modifier_pos < 0:
    raise SystemExit("Cannot locate NuxDialog card modifier argument.")
equals_pos = nux_source.find("=", modifier_pos + len("modifier"))
if equals_pos < 0:
    raise SystemExit("NuxDialog card modifier argument is malformed.")
expr_start = equals_pos + 1
while expr_start < len(nux_source) and nux_source[expr_start].isspace():
    expr_start += 1
depth_paren = depth_brace = depth_bracket = 0
in_string = False
escaped = False
expr_end = -1
for idx in range(expr_start, len(nux_source)):
    ch = nux_source[idx]
    if in_string:
        if escaped:
            escaped = False
        elif ch == "\\":
            escaped = True
        elif ch == '"':
            in_string = False
        continue
    if ch == '"':
        in_string = True
    elif ch == "(":
        depth_paren += 1
    elif ch == ")":
        if depth_paren == 0 and depth_brace == 0 and depth_bracket == 0:
            expr_end = idx
            break
        depth_paren = max(0, depth_paren - 1)
    elif ch == "{":
        depth_brace += 1
    elif ch == "}":
        depth_brace = max(0, depth_brace - 1)
    elif ch == "[":
        depth_bracket += 1
    elif ch == "]":
        depth_bracket = max(0, depth_bracket - 1)
    elif ch == "," and depth_paren == 0 and depth_brace == 0 and depth_bracket == 0:
        expr_end = idx
        break
if expr_end < 0:
    raise SystemExit("Cannot find the end of NuxDialog card modifier expression.")
old_card_modifier = nux_source[expr_start:expr_end].strip()
if "blHomeGlass" not in old_card_modifier:
    new_card_modifier = "(" + old_card_modifier + """).then(
                        if (accountDarkGlass) Modifier.blHomeGlass(RoundedCornerShape((24.dp).resp()))
                        else Modifier
                    )"""
    nux_source = nux_source[:expr_start] + new_card_modifier + nux_source[expr_end:]
components = components[:nux_start] + nux_source + components[nux_end:]
if "backgroundColor = if (accountDarkGlass) Color.Transparent" not in nux_source or "blHomeGlass(RoundedCornerShape((24.dp).resp()))" not in nux_source:
    raise SystemExit("Account NuxDialog did not receive the shared Home backdrop glass.")
components_path.write_text(components, encoding="utf-8")

# Microsoft device-code dialog belongs to Accounts too: use white glass surfaces/text and
# convert unexpected polling exceptions into a visible error instead of a silent dialog failure.
microsoft_path = JAVA / "ui/dialogs/NuxMicrosoftAuthDialog.kt"
microsoft = require(microsoft_path)
microsoft = add_import(microsoft, "com.israadev.nuxlauncher.ui.screens.BLAccountColors")
microsoft = add_import(microsoft, "com.israadev.nuxlauncher.ui.screens.LocalBLAccountDarkGlass")
microsoft = add_import(microsoft, "com.israadev.nuxlauncher.ui.screens.blHomeGlass")
microsoft = microsoft.replace(
    "color = NuxColors.DarkGray,",
    "color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Primary else NuxColors.DarkGray,"
)
microsoft = microsoft.replace(
    "color = NuxColors.GrayNeutral,",
    "color = if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else NuxColors.GrayNeutral,"
)
microsoft = microsoft.replace(
    "tint = NuxColors.GrayNeutral,",
    "tint = if (LocalBLAccountDarkGlass.current) BLAccountColors.Secondary else NuxColors.GrayNeutral,"
)
microsoft = microsoft.replace(
    "background(NuxColors.SurfaceInput, CircleShape)",
    "background(if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.12f) else NuxColors.SurfaceInput, CircleShape)"
)
microsoft = microsoft.replace(
    "background(NuxColors.SurfaceInput, RoundedCornerShape(8.dp))",
    "background(if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.10f) else NuxColors.SurfaceInput, RoundedCornerShape(8.dp))"
)
microsoft = microsoft.replace(
    "Color(0xFF0078D4).copy(alpha = 0.15f)",
    "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.14f) else Color(0xFF0078D4).copy(alpha = 0.15f)"
)
microsoft = microsoft.replace(
    "Color(0xFF0078D4).copy(alpha = 0.4f)",
    "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.32f) else Color(0xFF0078D4).copy(alpha = 0.4f)"
)
microsoft = microsoft.replace(
    "Color(0xFF0078D4).copy(alpha = 0.5f)",
    "if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.42f) else Color(0xFF0078D4).copy(alpha = 0.5f)"
)
microsoft = microsoft.replace(
    "tint = Color(0xFF0078D4),",
    "tint = if (LocalBLAccountDarkGlass.current) Color.White else Color(0xFF0078D4),"
)
microsoft = microsoft.replace(
    "color = Color(0xFF0078D4),",
    "color = if (LocalBLAccountDarkGlass.current) Color.White else Color(0xFF0078D4),"
)
microsoft = replace_optional(
    microsoft,
    """.size(32.dp)
                            .background(if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.14f) else Color(0xFF0078D4).copy(alpha = 0.15f), RoundedCornerShape(8.dp))
                            .border(1.dp, if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.32f) else Color(0xFF0078D4).copy(alpha = 0.4f), RoundedCornerShape(8.dp))""",
    """.size(32.dp).blHomeGlass(RoundedCornerShape(8.dp))""",
    "Microsoft dialog provider icon glass"
)
microsoft = replace_optional(
    microsoft,
    """.size(30.dp)
                        .background(if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.12f) else NuxColors.SurfaceInput, CircleShape)
                        .border(NuxSizes.BorderWidth, NuxColors.CardBorder, CircleShape)""",
    """.size(30.dp).blHomeGlass(CircleShape)""",
    "Microsoft dialog close button glass"
)
microsoft = replace_optional(
    microsoft,
    """.fillMaxWidth()
                    .background(if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.10f) else NuxColors.SurfaceInput, RoundedCornerShape(8.dp))
                    .padding(horizontal = 12.dp, vertical = 10.dp)""",
    """.fillMaxWidth()
                    .blHomeGlass(RoundedCornerShape(8.dp))
                    .padding(horizontal = 12.dp, vertical = 10.dp)""",
    "Microsoft dialog status panel glass"
)
microsoft = replace_optional(
    microsoft,
    """.background(if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.10f) else NuxColors.SurfaceInput, RoundedCornerShape(8.dp))
                    .border(1.dp, if (LocalBLAccountDarkGlass.current) Color.White.copy(alpha = 0.42f) else Color(0xFF0078D4).copy(alpha = 0.5f), RoundedCornerShape(8.dp))""",
    """.blHomeGlass(RoundedCornerShape(8.dp))""",
    "Microsoft dialog device code glass"
)
microsoft = replace_optional(
    microsoft,
    """                color = if (LocalBLAccountDarkGlass.current) Color.White else Color(0xFF0078D4),
                fontSize = 16.sp,""",
    """                color = if (LocalBLAccountDarkGlass.current) Color.White else Color(0xFF0078D4),
                fontSize = 16.sp,""",
    "Microsoft device code text palette"
)
microsoft = replace_optional(
    microsoft,
    """                backgroundColor = NuxColors.Yellow,
                cornerRadius = 20.dp,
                modifier = Modifier.fillMaxWidth()""",
    """                backgroundColor = Color.Transparent,
                contentColor = Color.White,
                cornerRadius = 20.dp,
                modifier = Modifier.fillMaxWidth().blHomeGlass(RoundedCornerShape(20.dp))""",
    "Microsoft open browser action glass"
)
microsoft = replace_once(
    microsoft,
    """    LaunchedEffect(deviceCode) {
        withContext(Dispatchers.IO) {""",
    """    LaunchedEffect(deviceCode) {
        try {
            withContext(Dispatchers.IO) {""",
    "catch polling errors in Microsoft dialog"
)
microsoft = replace_once(
    microsoft,
    """        }
    }

    // Hentikan polling saat dialog ditutup""",
    """            }
        } catch (cancelled: CancellationException) {
            if (!isCancelled) {
                withContext(Dispatchers.Main) { onError("Вход Microsoft был прерван.") }
            }
        } catch (error: Exception) {
            if (!isCancelled) {
                withContext(Dispatchers.Main) {
                    onError(error.message ?: "Не удалось завершить вход Microsoft.")
                }
            }
        }
    }

    // Hentikan polling saat dialog ditutup""",
    "report unexpected Microsoft polling failures"
)
for token in (
    "imageVector = Icons.Outlined.Language",
    "imageVector = Icons.Outlined.Close",
    "text = statusText",
    "deviceCode.userCode",
    "onClick = openInBrowser",
):
    if token not in microsoft:
        raise SystemExit("Microsoft account dialog control missing: " + token)
if "LocalBLAccountDarkGlass.current" not in microsoft or "BLAccountColors.Primary" not in microsoft:
    raise SystemExit("Microsoft account dialog is not inheriting the account glass palette.")
microsoft_path.write_text(microsoft, encoding="utf-8")

for token in ("LocalBLAccountDarkGlass", "blHomeGlass", "accountDarkGlass"):
    if token not in components and token != "LocalBLAccountDarkGlass":
        raise SystemExit("Account dialog glass validation failed: " + token)
for token in ("LocalBLAccountDarkGlass.current", "BLAccountColors.Primary", "Не удалось завершить вход Microsoft."):
    if token not in microsoft:
        raise SystemExit("Microsoft account dialog validation failed: " + token)
if re.search(r"AccountManager\.selectAccount\(\s*(?:acc|item)\s*\)", accounts) is None:
    raise SystemExit("Selected-account tap callback is missing.")

for token in (
    "AccountManager.addAccount(context, newAcc)",
    "AccountManager.removeAccount(context, target)",
    "onClick = { saveOffline() }",
    "ElyByAuthService.loginWithCredentials(",
    "MicrosoftAuthService.startDeviceCodeFlow()",
    "NuxMicrosoftAuthDialog(",
    "NuxWardrobeDialog(",
):
    if token not in accounts and token not in page and token not in components:
        # The offline action is named saveOffline and passed as a callback on this source version.
        if token != "onClick = { saveOffline() }":
            raise SystemExit("Existing Accounts action disappeared: " + token)
if "0xFF050505" in theme or "0xFF141414" in theme or "0xFF292929" in theme:
    raise SystemExit("An opaque legacy account surface remains.")
if "background = Color.White.copy(alpha = 0.14f)" in theme:
    raise SystemExit("Unexpected unsupported account button palette token.")

print(
    "BOUNTY Launcher 1.2.01: Accounts now uses the Home backdrop-sampling white Liquid Glass, "
    "including account cards, buttons, provider tabs, fields and account modals. Microsoft/Ely.by "
    "login and token refresh always release loading states after exceptions; avatar decoding runs "
    "on IO. Existing account selection, add, wardrobe and delete actions are preserved. No APK built."
)
