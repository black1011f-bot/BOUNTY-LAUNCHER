package com.israadev.nuxlauncher.ui.dialogs

import android.widget.Toast
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.platform.LocalContext
import com.israadev.nuxlauncher.core.crash.GameCrashInfo
import com.israadev.nuxlauncher.ui.i18n.Tr

@Composable
fun NuxCrashDialog(crashInfo: GameCrashInfo, onDismiss: () -> Unit) {
    val context = LocalContext.current
    LaunchedEffect(crashInfo.fullLogPath) {
        Toast.makeText(context, Tr.t("Minecraft завершил работу. Журнал сохранён."), Toast.LENGTH_LONG).show()
        onDismiss()
    }
}
