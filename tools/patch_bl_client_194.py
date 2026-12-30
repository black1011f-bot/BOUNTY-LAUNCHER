#!/usr/bin/env python3
"""BOUNTY Launcher 1.2.01: Home-matched Accounts Liquid Glass and resilient auth flows."""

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


# 1. Convert the account-scoped theme to the same sampled white glass material as Home.
theme_path = UI / "BLAccountDarkGlass.kt"
theme = require(theme_path)
theme = replace_once(theme, "val Background = Color(0xFF050505)", "val Background = Color.Transparent", "transparent account root")
theme = replace_once(theme, "val Card = Color(0xFF141414)", "val Card = Color.White.copy(alpha = 0.095f)", "translucent account card")
theme = replace_once(theme, "val Nested = Color(0xFF292929)", "val Nested = Color.White.copy(alpha = 0.075f)", "translucent nested card")
theme = replace_once(theme, "val Border = Color(0xFFBDBDBD)", "val Border = Color.White", "white glass border")
theme = replace_once(theme, "val Secondary = Color(0xFFBDBDBD)", "val Secondary = Color.White.copy(alpha = 0.76f)", "secondary account text")
theme = replace_once(theme, "val Button = Color(0xFFFFFFFF)", "val Button = Color.White.copy(alpha = 0.14f)", "translucent account button")
theme = replace_once(theme, "val ButtonText = Color(0xFF050505)", "val ButtonText = Color.White", "white account button text")
theme = replace_once(
    theme,
    "val ButtonBrush = Brush.verticalGradient(listOf(Color.White, Color(0xFFF4F4F4)))",
    "val ButtonBrush = Brush.verticalGradient(listOf(Color.White.copy(alpha = 0.22f), Color.White.copy(alpha = 0.07f)))",
    "translucent provider selection brush"
)
old_glass = """fun Modifier.blAccountGlass(shape: Shape, nested: Boolean = false): Modifier {
    val fill = if (nested) BLAccountColors.Nested else BLAccountColors.Card
    return clip(shape)
        .background(Brush.verticalGradient(listOf(Color.White.copy(alpha = 0.055f), fill.copy(alpha = 0.98f), fill)), shape)
        .border(1.dp, BLAccountColors.Border.copy(alpha = 0.28f), shape)
}"""
new_glass = """fun Modifier.blAccountGlass(shape: Shape, nested: Boolean = false): Modifier =
    this.blHomeGlass(shape, selected = nested)"""
theme = replace_once(theme, old_glass, new_glass, "delegate account cards to Home backdrop glass")
theme = replace_once(
    theme,
    "    val fill = if (primary) BLAccountColors.Button else BLAccountColors.Nested\n    val label = if (primary) BLAccountColors.ButtonText else BLAccountColors.Primary",
    "    val label = if (danger) Color(0xFFFF8585) else BLAccountColors.Primary",
    "account button neutral glass label"
)
theme = add_import(theme, "androidx.compose.ui.draw.alpha")
theme = replace_once(
    theme,
    """        modifier = modifier.height(if (compact) 38.dp else 44.dp)
            .clip(shape).background(fill.copy(alpha = if (enabled) 1f else 0.45f), shape)
            .border(1.dp, BLAccountColors.Border.copy(alpha = if (primary) 0.58f else 0.26f), shape)
            .clickable(enabled = enabled) { onClick() }""",
    """        modifier = modifier.height(if (compact) 38.dp else 44.dp)
            .blHomeGlass(shape, selected = primary)
            .then(if (danger) Modifier.border(1.dp, Color(0x88FF8585), shape) else Modifier)
            .alpha(if (enabled) 1f else 0.48f)
            .clickable(enabled = enabled) { onClick() }""",
    "account action buttons use Home glass"
)
theme = replace_once(
    theme,
    """        modifier = modifier.size(42.dp).clip(shape).background(BLAccountColors.Nested)
            .border(1.dp, BLAccountColors.Border.copy(alpha = 0.28f), shape)
            .clickable(onClick = onClick),""",
    """        modifier = modifier.size(42.dp).blHomeGlass(shape)
            .clickable(onClick = onClick),""",
    "account icon buttons use Home glass"
)
for token in ("this.blHomeGlass(shape, selected = nested)", ".blHomeGlass(shape, selected = primary)", ".alpha(if (enabled) 1f else 0.48f)"):
    if token not in theme:
        raise SystemExit("Account Home glass helper validation failed: " + token)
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
    body += len("\n) {")
    accounts = accounts[:body] + """
    // BOUNTY_ACCOUNT_SCOPE_WHOLE_SCREEN: include every account modal in the same glass theme.
    BLAccountTheme {
""" + accounts[body:]
    accounts = accounts.replace(end_marker, "\n    }\n}\n\n/** Kartu satu akun", 1)

# Retry/refresh must always release its busy state, including thrown network/client exceptions.
old_refresh = """                            coroutineScope.launch {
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
                                        Toast.makeText(context, "Login berhasil disegarkan", Toast.LENGTH_SHORT).show()
                                    }
                                    .onFailure { e ->
                                        Toast.makeText(
                                            context,
                                            e.message ?: "Gagal menyegarkan login",
                                            Toast.LENGTH_LONG
                                        ).show()
                                    }
                                refreshing = false
                            }"""
new_refresh = """                            coroutineScope.launch {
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
                            }"""
accounts = replace_once(accounts, old_refresh, new_refresh, "refresh token exception safety")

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

# The current-account card must sample the same wallpaper glass, not a solid selected fill.
accounts = replace_once(
    accounts,
    """                if (isCurrent) {
                    Modifier
                        .background(BLAccountColors.Card, shape)
                        .border(1.5.dp, BLAccountColors.Border.copy(alpha = 0.34f), shape)
                } else {
                    Modifier.blAccountGlass(shape)
                }""",
    """                if (isCurrent) Modifier.blAccountGlass(shape, nested = true)
                else Modifier.blAccountGlass(shape)""",
    "selected account card uses Home glass"
)

# Provider tabs share one neutral palette; provider identity remains clear from names and labels.
accounts = replace_once(accounts, "val tintMicrosoft = Color(0xFF6CB6FF)", "val tintMicrosoft = Color.White", "neutral Microsoft accent")
accounts = replace_once(accounts, "val tintElyBy = Color(0xFFB79CFF)", "val tintElyBy = Color.White.copy(alpha = 0.82f)", "neutral Ely.by accent")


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
    "finally {\n                                    refreshing = false",
    "withContext(Dispatchers.IO)",
    "finally {\n                isElyLoading = false",
    "finally {\n                                    isMsLoading = false",
    "val tintMicrosoft = Color.White",
    "val tintElyBy = Color.White.copy(alpha = 0.82f)",
):
    if token not in accounts:
        raise SystemExit("Accounts safety validation failed: " + token)
if accounts.count("BLAccountTheme {") < 2:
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


# 5. Static checks: all account dialogs inherit the same white material and callbacks remain present.
page = require(JAVA / "ui/components/AmberPage.kt")
components = require(JAVA / "ui/components/NuxComponents.kt")
for token in ("LocalBLAccountDarkGlass", "accountColor", "accountGlass"):
    if token not in page:
        raise SystemExit("Account-aware page controls are missing: " + token)
for token in ("accountDarkGlass", "BLAccountColors.Card"):
    if token not in components:
        raise SystemExit("Account dialog glass palette is missing: " + token)
for token in (
    "AccountManager.selectAccount(acc)",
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
