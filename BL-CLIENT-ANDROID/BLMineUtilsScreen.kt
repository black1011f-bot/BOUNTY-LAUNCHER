package com.israadev.nuxlauncher.ui.screens

import android.app.DownloadManager
import android.net.Uri
import android.os.Environment
import android.webkit.CookieManager
import android.webkit.URLUtil
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.weight
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.ArrowBack
import androidx.compose.material.icons.outlined.ArrowForward
import androidx.compose.material.icons.outlined.Close
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Refresh
import androidx.compose.material3.Icon
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView

private enum class BountyToolsSite(val label: String, val startUrl: String) {
    CHUNKBASE("Chunkbase", "https://www.chunkbase.com/apps/seed-map"),
    MINEUTILS("MineUtils", "https://mineutils.net/")
}

private object BountyToolsColors {
    val Background = Color(0xFF050505)
    val Glass = Color(0xFF141414)
    val Raised = Color(0xFF292929)
    val Border = Color(0x55BDBDBD)
    val BorderActive = Color(0x99BDBDBD)
    val Text = Color.White
    val Muted = Color(0xFFBDBDBD)
}

@Composable
fun BLMineUtilsScreen(
    onNavigateBack: () -> Unit,
    modifier: Modifier = Modifier
) {
    val context = LocalContext.current
    var selectedSite by remember { mutableStateOf(BountyToolsSite.CHUNKBASE) }
    var webView by remember { mutableStateOf<WebView?>(null) }
    val currentWebView by rememberUpdatedState(webView)
    var progress by remember { mutableIntStateOf(0) }
    var canGoBack by remember { mutableStateOf(false) }
    var canGoForward by remember { mutableStateOf(false) }
    var fileCallback by remember { mutableStateOf<ValueCallback<Array<Uri>>?>(null) }

    val filePicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        fileCallback?.onReceiveValue(if (uri != null) arrayOf(uri) else null)
        fileCallback = null
    }

    BackHandler {
        val current = webView
        if (current?.canGoBack() == true) {
            current.goBack()
        } else {
            onNavigateBack()
        }
    }

    Column(
        modifier = modifier
            .fillMaxSize()
            .background(BountyToolsColors.Background)
            .padding(7.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp)
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(42.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Column(
                modifier = Modifier.weight(1f),
                verticalArrangement = Arrangement.Center
            ) {
                Text(
                    "BOUNTY TOOLS",
                    color = BountyToolsColors.Text,
                    fontSize = 14.sp,
                    fontWeight = FontWeight.Black,
                    letterSpacing = 0.8.sp,
                    maxLines = 1
                )
                Text(
                    "ВСТРОЕННЫЕ ИНСТРУМЕНТЫ",
                    color = BountyToolsColors.Muted,
                    fontSize = 8.sp,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 0.8.sp,
                    maxLines = 1
                )
            }

            BountyToolsSiteTab(
                label = "Chunkbase",
                selected = selectedSite == BountyToolsSite.CHUNKBASE,
                onClick = { selectedSite = BountyToolsSite.CHUNKBASE }
            )
            BountyToolsSiteTab(
                label = "MineUtils",
                selected = selectedSite == BountyToolsSite.MINEUTILS,
                onClick = { selectedSite = BountyToolsSite.MINEUTILS }
            )

            BountyToolsIconButton(
                description = "Назад",
                enabled = canGoBack,
                onClick = { webView?.goBack() }
            ) {
                Icon(Icons.Outlined.ArrowBack, contentDescription = null, tint = it, modifier = Modifier.size(17.dp))
            }
            BountyToolsIconButton(
                description = "Вперёд",
                enabled = canGoForward,
                onClick = { webView?.goForward() }
            ) {
                Icon(Icons.Outlined.ArrowForward, contentDescription = null, tint = it, modifier = Modifier.size(17.dp))
            }
            BountyToolsIconButton(
                description = "Обновить",
                onClick = { webView?.reload() }
            ) {
                Icon(Icons.Outlined.Refresh, contentDescription = null, tint = it, modifier = Modifier.size(17.dp))
            }
            BountyToolsIconButton(
                description = "Главная",
                onClick = {
                    webView?.apply {
                        clearHistory()
                        loadUrl(selectedSite.startUrl)
                    }
                }
            ) {
                Icon(Icons.Outlined.Home, contentDescription = null, tint = it, modifier = Modifier.size(17.dp))
            }
            BountyToolsIconButton(
                description = "Закрыть раздел",
                onClick = onNavigateBack
            ) {
                Icon(Icons.Outlined.Close, contentDescription = null, tint = it, modifier = Modifier.size(17.dp))
            }
        }

        if (progress in 1..99) {
            LinearProgressIndicator(
                progress = { progress / 100f },
                modifier = Modifier.fillMaxWidth().height(2.dp),
                color = BountyToolsColors.Text,
                trackColor = BountyToolsColors.Raised
            )
        }

        AndroidView(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .clip(RoundedCornerShape(13.dp))
                .border(1.dp, BountyToolsColors.Border, RoundedCornerShape(13.dp)),
            factory = { viewContext ->
                WebView(viewContext).apply {
                    webView = this
                    setBackgroundColor(android.graphics.Color.rgb(5, 5, 5))
                    settings.javaScriptEnabled = true
                    settings.domStorageEnabled = true
                    settings.databaseEnabled = true
                    settings.loadsImagesAutomatically = true
                    settings.useWideViewPort = true
                    settings.loadWithOverviewMode = true
                    settings.javaScriptCanOpenWindowsAutomatically = false
                    settings.setSupportMultipleWindows(false)
                    settings.allowFileAccess = false
                    settings.allowContentAccess = true
                    settings.mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
                    settings.cacheMode = WebSettings.LOAD_DEFAULT
                    settings.builtInZoomControls = false
                    settings.displayZoomControls = false
                    CookieManager.getInstance().setAcceptCookie(true)
                    CookieManager.getInstance().setAcceptThirdPartyCookies(this, true)

                    webViewClient = object : WebViewClient() {
                        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                            val scheme = request.url.scheme?.lowercase()
                            return scheme != "https" && scheme != "http"
                        }

                        override fun onPageStarted(view: WebView, url: String, favicon: android.graphics.Bitmap?) {
                            progress = 1
                            canGoBack = view.canGoBack()
                            canGoForward = view.canGoForward()
                        }

                        override fun onPageFinished(view: WebView, url: String) {
                            progress = 100
                            canGoBack = view.canGoBack()
                            canGoForward = view.canGoForward()
                        }
                    }

                    webChromeClient = object : WebChromeClient() {
                        override fun onProgressChanged(view: WebView, newProgress: Int) {
                            progress = newProgress
                            canGoBack = view.canGoBack()
                            canGoForward = view.canGoForward()
                        }

                        override fun onShowFileChooser(
                            view: WebView,
                            callback: ValueCallback<Array<Uri>>,
                            params: FileChooserParams
                        ): Boolean {
                            fileCallback?.onReceiveValue(null)
                            fileCallback = callback
                            filePicker.launch("*/*")
                            return true
                        }
                    }

                    setDownloadListener { url, userAgent, contentDisposition, mimeType, _ ->
                        if (url.isNullOrBlank() || !(url.startsWith("https://", true) || url.startsWith("http://", true))) {
                            return@setDownloadListener
                        }
                        runCatching {
                            val fileName = URLUtil.guessFileName(url, contentDisposition, mimeType)
                                .replace(Regex("[^A-Za-z0-9._ -]"), "_")
                                .take(120)
                                .ifBlank { "bounty-tools-download" }
                            val request = DownloadManager.Request(Uri.parse(url))
                                .setTitle(fileName)
                                .setDescription("Загрузка из BOUNTY TOOLS")
                                .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                                .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, "BOUNTY-$fileName")
                                .setAllowedOverMetered(true)
                            val cookie = CookieManager.getInstance().getCookie(url)
                            if (!cookie.isNullOrBlank()) request.addRequestHeader("Cookie", cookie)
                            if (!userAgent.isNullOrBlank()) request.addRequestHeader("User-Agent", userAgent)
                            val manager = context.getSystemService(DownloadManager::class.java)
                                ?: throw IllegalStateException("DownloadManager недоступен")
                            manager.enqueue(request)
                            Toast.makeText(context, "Загрузка добавлена в уведомления", Toast.LENGTH_SHORT).show()
                        }.onFailure {
                            Toast.makeText(context, "Не удалось начать загрузку: ${it.message}", Toast.LENGTH_LONG).show()
                        }
                    }

                    tag = selectedSite.startUrl
                    loadUrl(selectedSite.startUrl)
                }.also { webView = it }
            },
            update = { view ->
                if (view.tag != selectedSite.startUrl) {
                    view.stopLoading()
                    view.clearHistory()
                    view.tag = selectedSite.startUrl
                    view.loadUrl(selectedSite.startUrl)
                }
                webView = view
            }
        )
    }

    DisposableEffect(Unit) {
        onDispose {
            fileCallback?.onReceiveValue(null)
            fileCallback = null
            currentWebView?.apply {
                stopLoading()
                webChromeClient = null
                webViewClient = WebViewClient()
                removeAllViews()
                destroy()
            }
            webView = null
        }
    }
}

@Composable
private fun BountyToolsSiteTab(
    label: String,
    selected: Boolean,
    onClick: () -> Unit
) {
    val background by animateColorAsState(
        targetValue = if (selected) BountyToolsColors.Text else BountyToolsColors.Glass,
        animationSpec = tween(160),
        label = "bountyToolsTabBackground"
    )
    val foreground = if (selected) BountyToolsColors.Background else BountyToolsColors.Text
    Box(
        modifier = Modifier
            .height(34.dp)
            .clip(RoundedCornerShape(10.dp))
            .background(background)
            .border(1.dp, if (selected) BountyToolsColors.Text else BountyToolsColors.Border, RoundedCornerShape(10.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 13.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(label, color = foreground, fontSize = 11.sp, fontWeight = FontWeight.Bold, maxLines = 1)
    }
}

@Composable
private fun BountyToolsIconButton(
    description: String,
    enabled: Boolean = true,
    onClick: () -> Unit,
    content: @Composable (Color) -> Unit
) {
    Box(
        modifier = Modifier
            .size(34.dp)
            .clip(RoundedCornerShape(10.dp))
            .background(BountyToolsColors.Raised)
            .border(1.dp, BountyToolsColors.Border, RoundedCornerShape(10.dp))
            .clickable(enabled = enabled, onClick = onClick),
        contentAlignment = Alignment.Center
    ) {
        content(if (enabled) BountyToolsColors.Text else BountyToolsColors.Muted.copy(alpha = 0.35f))
    }
}
