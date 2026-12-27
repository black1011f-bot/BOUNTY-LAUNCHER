package com.bountygaming.bountylauncher

import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.awt.SwingPanel
import javafx.application.Platform
import javafx.embed.swing.JFXPanel
import javafx.scene.Scene
import javafx.scene.layout.StackPane
import javafx.scene.media.Media
import javafx.scene.media.MediaPlayer
import javafx.scene.media.MediaView
import javafx.scene.paint.Color as FxColor
import java.awt.EventQueue
import java.io.File
import java.net.URL
import java.nio.file.Files
import javax.swing.SwingUtilities

/**
 * Video background for the Windows desktop launcher.
 * The packaged MP4 must be audio-free; the JavaFX player is muted as a second safeguard.
 */
@Composable
internal fun LauncherVideoBackground(modifier: Modifier = Modifier) {
    val source = remember { javaClassResource("bounty-launcher-background-muted.mp4") }
    if (source == null) return

    val surface = remember(source) { MutedAnimeVideoSurface(source) }
    SwingPanel(
        factory = { surface.panel },
        modifier = modifier,
        update = { }
    )
    DisposableEffect(surface) {
        surface.start()
        onDispose { surface.close() }
    }
}

private fun javaClassResource(name: String): URL? =
    Thread.currentThread().contextClassLoader.getResource(name)

private class MutedAnimeVideoSurface(private val source: URL) {
    val panel: JFXPanel = createPanel()
    @Volatile private var player: MediaPlayer? = null
    @Volatile private var tempVideo: File? = null

    init {
        panel.isOpaque = false
        panel.background = java.awt.Color(0, 0, 0, 0)
    }

    fun start() {
        Platform.runLater {
            if (player != null) return@runLater
            runCatching {
                val localFile = Files.createTempFile("bounty-launcher-background-", ".mp4").toFile()
                source.openStream().use { input -> localFile.outputStream().use(input::copyTo) }
                localFile.deleteOnExit()
                tempVideo = localFile

                val media = Media(localFile.toURI().toString())
                val created = MediaPlayer(media)
                val view = MediaView(created)
                val root = StackPane(view)
                view.isPreserveRatio = false
                view.fitWidthProperty().bind(root.widthProperty())
                view.fitHeightProperty().bind(root.heightProperty())
                root.style = "-fx-background-color: transparent;"
                panel.scene = Scene(root, FxColor.TRANSPARENT)

                created.setMute(true)
                created.setVolume(0.0)
                created.setCycleCount(MediaPlayer.INDEFINITE)
                created.setOnError {
                    runCatching { created.stop() }
                }
                player = created
                created.play()
            }.onFailure {
                panel.scene = Scene(StackPane(), FxColor.TRANSPARENT)
            }
        }
    }

    fun close() {
        Platform.runLater {
            player?.let { active ->
                runCatching { active.stop() }
                runCatching { active.dispose() }
            }
            player = null
            panel.scene = null
            tempVideo?.let { runCatching { it.delete() } }
            tempVideo = null
        }
    }

    companion object {
        private fun createPanel(): JFXPanel {
            if (SwingUtilities.isEventDispatchThread()) return JFXPanel()
            var result: JFXPanel? = null
            EventQueue.invokeAndWait { result = JFXPanel() }
            return requireNotNull(result)
        }
    }
}
