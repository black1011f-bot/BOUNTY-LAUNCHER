package com.bountygaming.launchermobile

import android.service.notification.NotificationListenerService

/**
 * Notification access is explicitly optional. This first version only exposes
 * the Android permission switch; it does not read, forward, or store notifications.
 */
class BLNotificationListener : NotificationListenerService()
