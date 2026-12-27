package com.bountygaming.bountylauncher

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class ResponsivePolicyTest {
    @Test
    fun fullSizeLaptopUsesExpandedDesktopNavigation() {
        val layout = ResponsivePolicy.resolve(1366, 768)
        assertEquals(NavigationMode.EXPANDED, layout.navigation)
        assertFalse(layout.stackedContent)
        assertFalse(layout.compactSpacing)
    }

    @Test
    fun scaledLaptopUsesCompactIconRailAndStackedContent() {
        val layout = ResponsivePolicy.resolve(1024, 600)
        assertEquals(NavigationMode.ICON_RAIL, layout.navigation)
        assertTrue(layout.stackedContent)
        assertTrue(layout.compactSpacing)
    }

    @Test
    fun narrowWindowCollapsesNavigationInsteadOfClippingIt() {
        val layout = ResponsivePolicy.resolve(800, 560)
        assertEquals(NavigationMode.COLLAPSED, layout.navigation)
        assertTrue(layout.stackedContent)
        assertTrue(layout.compactSpacing)
    }

    @Test
    fun unexpectedSmallSizesAreClampedToUsableBounds() {
        val layout = ResponsivePolicy.resolve(0, 0)
        assertEquals(320, layout.widthDp)
        assertEquals(240, layout.heightDp)
        assertEquals(NavigationMode.COLLAPSED, layout.navigation)
    }

    @Test
    fun highDpiSmallLaptopUsesCollapsedNavigationWithoutClipping() {
        // Roughly 1280 physical pixels wide at 150% Windows scaling.
        val layout = ResponsivePolicy.resolve(853, 480)
        assertEquals(NavigationMode.COLLAPSED, layout.navigation)
        assertTrue(layout.stackedContent)
        assertTrue(layout.compactSpacing)
    }

    @Test
    fun midSizeWindowKeepsIconRailButStacksMainContent() {
        val layout = ResponsivePolicy.resolve(960, 720)
        assertEquals(NavigationMode.ICON_RAIL, layout.navigation)
        assertTrue(layout.stackedContent)
        assertFalse(layout.compactSpacing)
    }

    @Test
    fun largeHighDpiMonitorCanUseFullDesktopNavigation() {
        // Roughly 1920 physical pixels at 150% scaling.
        val layout = ResponsivePolicy.resolve(1280, 720)
        assertEquals(NavigationMode.EXPANDED, layout.navigation)
        assertFalse(layout.stackedContent)
        assertFalse(layout.compactSpacing)
    }
}
