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
}
