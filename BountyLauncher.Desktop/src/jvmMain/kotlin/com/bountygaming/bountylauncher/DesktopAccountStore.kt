package com.bountygaming.bountylauncher

import com.google.gson.Gson
import com.google.gson.reflect.TypeToken
import com.sun.jna.platform.win32.Crypt32Util
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.nio.file.Files
import java.nio.file.StandardCopyOption

/**
 * Stores Microsoft/Offline account records encrypted by Windows DPAPI for the current user.
 * Refresh tokens are never written to an unencrypted JSON file.
 */
class DesktopAccountStore(
    private val paths: DesktopPaths = DesktopPaths()
) {
    private val gson = Gson()
    private val encryptedFile = File(paths.root, "accounts.dpapi")
    private val selectedFile = File(paths.root, "selected-account.txt")

    suspend fun loadAccounts(): List<DesktopMicrosoftAccount> = withContext(Dispatchers.IO) {
        if (!encryptedFile.isFile) return@withContext emptyList()
        val plainBytes = try {
            Crypt32Util.cryptUnprotectData(encryptedFile.readBytes())
        } catch (e: Exception) {
            throw IllegalStateException(
                "Windows не смог расшифровать сохранённые аккаунты. Войдите в ту же учётную запись Windows, на которой они были добавлены.",
                e
            )
        }
        val type = object : TypeToken<List<DesktopMicrosoftAccount>>() {}.type
        gson.fromJson<List<DesktopMicrosoftAccount>>(String(plainBytes, Charsets.UTF_8), type)
            .orEmpty()
    }

    suspend fun saveAccounts(accounts: List<DesktopMicrosoftAccount>) = withContext(Dispatchers.IO) {
        paths.createDirectories()
        val encryptedBytes = Crypt32Util.cryptProtectData(gson.toJson(accounts).toByteArray(Charsets.UTF_8))
        val temporary = File(paths.root, "accounts.dpapi.tmp")
        temporary.writeBytes(encryptedBytes)
        try {
            Files.move(
                temporary.toPath(),
                encryptedFile.toPath(),
                StandardCopyOption.REPLACE_EXISTING,
                StandardCopyOption.ATOMIC_MOVE
            )
        } catch (_: Exception) {
            Files.move(
                temporary.toPath(),
                encryptedFile.toPath(),
                StandardCopyOption.REPLACE_EXISTING
            )
        }
    }

    suspend fun loadSelectedAccountId(): String? = withContext(Dispatchers.IO) {
        if (!selectedFile.isFile) null else selectedFile.readText(Charsets.UTF_8).trim().takeIf { it.isNotBlank() }
    }

    suspend fun saveSelectedAccountId(id: String?) = withContext(Dispatchers.IO) {
        paths.createDirectories()
        if (id.isNullOrBlank()) {
            selectedFile.delete()
        } else {
            selectedFile.writeText(id, Charsets.UTF_8)
        }
    }

    suspend fun addOrUpdate(account: DesktopMicrosoftAccount): List<DesktopMicrosoftAccount> {
        val accounts = loadAccounts().toMutableList()
        accounts.removeAll { it.id == account.id }
        accounts.add(0, account)
        saveAccounts(accounts)
        saveSelectedAccountId(account.id)
        return accounts
    }

    suspend fun delete(accountId: String): List<DesktopMicrosoftAccount> {
        val accounts = loadAccounts().filterNot { it.id == accountId }
        saveAccounts(accounts)
        if (loadSelectedAccountId() == accountId) {
            saveSelectedAccountId(accounts.firstOrNull()?.id)
        }
        return accounts
    }
}
