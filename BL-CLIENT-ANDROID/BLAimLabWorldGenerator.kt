package com.israadev.nuxlauncher.core.aimlab

import java.io.ByteArrayOutputStream
import java.io.DataOutputStream
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.UUID
import java.util.zip.Deflater
import java.util.zip.DeflaterOutputStream
import java.util.zip.GZIPOutputStream

/**
 * Creates a real, local Java Edition save. The terrain is written in the 1.12 Anvil
 * chunk format and is intentionally marked with its source DataVersion so newer
 * Minecraft versions can upgrade it with their built-in DataFixer.
 */
object BLAimLabWorldGenerator {
    const val WORLD_FOLDER = "BOUNTY_AIM_LAB"
    const val DISPLAY_NAME = "BOUNTY AIM LAB"
    private const val SOURCE_DATA_VERSION = 1343 // 1.12.2
    private const val FLATTENED_PLAYER_DATA_VERSION = 1519 // 1.13
    private const val REGION_SECTOR_BYTES = 4096
    private const val REGION_HEADER_BYTES = REGION_SECTOR_BYTES * 2
    private const val ARENA_SIZE = 48

    data class Result(
        val directory: File,
        val created: Boolean,
        val playerDataUpdated: Boolean
    )

    private data class ItemStack(
        val id: String,
        val legacyId: Int?,
        val count: Int,
        val slot: Int,
        val damage: Int = 0
    )

    private data class Section(
        val y: Int,
        val blocks: ByteArray,
        val data: ByteArray,
        val blockLight: ByteArray,
        val skyLight: ByteArray
    )

    private data class Chunk(
        val x: Int,
        val z: Int,
        val sections: List<Section>
    )

    fun createOrUpdate(
        gameDirectory: File,
        minecraftVersion: String,
        playerUuid: String,
        playerName: String,
        weaponId: String,
        extraId: String,
        armorId: String
    ): Result {
        if (!isSupportedVersion(minecraftVersion)) {
            throw IOException("Aim Lab арена поддерживает Minecraft Java 1.12.0 и новее.")
        }
        if (!gameDirectory.exists() && !gameDirectory.mkdirs()) {
            throw IOException("Не удалось открыть папку выбранного экземпляра Minecraft.")
        }
        val saves = File(gameDirectory, "saves")
        if (!saves.exists() && !saves.mkdirs()) {
            throw IOException("Не удалось создать папку saves.")
        }

        val uuid = canonicalUuid(playerUuid, playerName)
        val destination = chooseWorldDirectory(saves, uuid)
        val inventory = createInventory(minecraftVersion, weaponId, extraId, armorId)

        if (destination.exists()) {
            if (!isOurWorld(destination, uuid)) {
                throw IOException("Папка арены занята другим миром. Переименуй существующий мир и повтори.")
            }
            writePlayerData(destination, uuid, minecraftVersion, playerName, inventory)
            return Result(destination, created = false, playerDataUpdated = true)
        }

        val staging = File(saves, ".bounty-aim-lab-${UUID.randomUUID()}")
        if (!staging.mkdirs()) throw IOException("Не удалось подготовить временную папку арены.")
        try {
            writeLevelData(staging, minecraftVersion, uuid)
            writeRegion(staging, worldDataVersion(minecraftVersion))
            writePlayerData(staging, uuid, minecraftVersion, playerName, inventory)
            writeSessionLock(staging)
            if (!staging.renameTo(destination)) {
                if (destination.exists() && isOurWorld(destination, uuid)) {
                    staging.deleteRecursively()
                    writePlayerData(destination, uuid, minecraftVersion, playerName, inventory)
                    return Result(destination, created = false, playerDataUpdated = true)
                }
                throw IOException("Не удалось сохранить арену в папку выбранного экземпляра.")
            }
            return Result(destination, created = true, playerDataUpdated = true)
        } catch (error: Throwable) {
            staging.deleteRecursively()
            throw error
        }
    }

    private fun isSupportedVersion(version: String): Boolean {
        val parts = Regex("\\d+").findAll(version).take(3).mapNotNull { it.value.toIntOrNull() }.toList()
        if (parts.size < 2) return false
        val major = parts[0]
        val minor = parts[1]
        return major > 1 || (major == 1 && minor >= 12)
    }

    private fun chooseWorldDirectory(saves: File, playerUuid: UUID): File {
        var candidate = File(saves, WORLD_FOLDER)
        var suffix = 2
        while (candidate.exists() && !isOurWorld(candidate, playerUuid)) {
            candidate = File(saves, "${WORLD_FOLDER}_$suffix")
            suffix += 1
            if (suffix > 100) throw IOException("Не удалось подобрать свободное имя для мира Aim Lab.")
        }
        return candidate
    }

    private fun isOurWorld(directory: File, playerUuid: UUID): Boolean {
        val level = File(directory, "level.dat")
        if (!level.isFile || !File(directory, "region/r.0.0.mca").isFile) return false
        // The marker file is outside Minecraft's data, so the game never needs to parse it.
        return File(directory, ".bounty-aim-lab").let { it.isFile && it.readText(Charsets.UTF_8).trim() == playerUuid.toString() }
    }

    private fun usesNewPlayerDataDirectory(version: String): Boolean {
        val parts = Regex("\\d+").findAll(version).take(2).mapNotNull { it.value.toIntOrNull() }.toList()
        return parts.size >= 2 && (parts[0] > 26 || (parts[0] == 26 && parts[1] >= 1))
    }

    private fun uuidToIntArray(uuid: UUID): IntArray = intArrayOf(
        (uuid.mostSignificantBits ushr 32).toInt(),
        uuid.mostSignificantBits.toInt(),
        (uuid.leastSignificantBits ushr 32).toInt(),
        uuid.leastSignificantBits.toInt()
    )

    private fun canonicalUuid(raw: String, playerName: String): UUID {
        val compact = raw.trim().replace("-", "")
        if (compact.length == 32 && compact.all { it in "0123456789abcdefABCDEF" }) {
            return UUID.fromString(
                compact.substring(0, 8) + "-" + compact.substring(8, 12) + "-" +
                    compact.substring(12, 16) + "-" + compact.substring(16, 20) + "-" +
                    compact.substring(20, 32)
            )
        }
        return runCatching { UUID.fromString(raw.trim()) }.getOrElse {
            UUID.nameUUIDFromBytes(("OfflinePlayer:" + playerName).toByteArray(Charsets.UTF_8))
        }
    }

    private fun worldDataVersion(selectedVersion: String): Int {
        val parts = Regex("\\d+").findAll(selectedVersion).take(3).mapNotNull { it.value.toIntOrNull() }.toList()
        return when {
            parts.getOrElse(0) { 1 } > 1 -> SOURCE_DATA_VERSION
            parts.getOrElse(1) { 12 } > 12 -> SOURCE_DATA_VERSION
            parts.getOrElse(2) { 0 } >= 2 -> SOURCE_DATA_VERSION
            parts.getOrElse(2) { 0 } == 1 -> 1241
            else -> 1139
        }
    }

    private fun writeLevelData(world: File, selectedVersion: String, playerUuid: UUID) {
        val legacyDataVersion = worldDataVersion(selectedVersion)
        val savedVersionName = when (legacyDataVersion) {
            1139 -> "1.12"
            1241 -> "1.12.1"
            else -> "1.12.2"
        }
        val bytes = writeNbtRoot {
            compound("Data") {
                int("DataVersion", legacyDataVersion)
                if (usesNewPlayerDataDirectory(selectedVersion)) {
                    intArray("singleplayer_uuid", uuidToIntArray(playerUuid))
                }
                string("LevelName", DISPLAY_NAME)
                int("version", 19133)
                long("LastPlayed", System.currentTimeMillis())
                long("SizeOnDisk", 0L)
                long("RandomSeed", 0x424F554E54594CL)
                int("SpawnX", 24)
                int("SpawnY", 64)
                int("SpawnZ", 39)
                int("GameType", 1)
                byte("MapFeatures", 0)
                byte("allowCommands", 1)
                byte("Difficulty", 0)
                byte("DifficultyLocked", 1)
                byte("hardcore", 0)
                byte("initialized", 1)
                string("generatorName", "flat")
                int("generatorVersion", 0)
                string("generatorOptions", "3;7,2x1,98;1;")
                long("Time", 0L)
                long("DayTime", 6000L)
                byte("raining", 0)
                byte("thundering", 0)
                int("rainTime", 0)
                int("thunderTime", 0)
                int("clearWeatherTime", 999999)
                compound("Version") {
                    string("Name", savedVersionName)
                    int("Id", legacyDataVersion)
                    byte("Snapshot", 0)
                }
                compound("GameRules") {
                    string("doDaylightCycle", "false")
                    string("doWeatherCycle", "false")
                    string("doMobSpawning", "false")
                    string("doFireTick", "false")
                    string("mobGriefing", "false")
                    string("keepInventory", "true")
                    string("naturalRegeneration", "true")
                }
                // Private marker lets the launcher safely recognize its own save without touching users' worlds.
                string("BL_AimLab_Format", "1")
            }
        }
        FileOutputStream(File(world, "level.dat")).use { file ->
            GZIPOutputStream(file).use { it.write(bytes) }
        }
        File(world, ".bounty-aim-lab").writeText(playerUuid.toString(), Charsets.UTF_8)
    }

    private fun writeRegion(world: File, dataVersion: Int) {
        val regionDirectory = File(world, "region")
        if (!regionDirectory.mkdirs() && !regionDirectory.isDirectory) {
            throw IOException("Не удалось создать папку региона Minecraft.")
        }

        val locations = ByteArray(REGION_SECTOR_BYTES)
        val timestamps = ByteArray(REGION_SECTOR_BYTES)
        val records = ByteArrayOutputStream()
        var nextSector = 2
        val now = (System.currentTimeMillis() / 1000L).toInt()

        for (chunkZ in 0..2) {
            for (chunkX in 0..2) {
                val chunkBytes = writeChunk(Chunk(chunkX, chunkZ, buildSections(chunkX, chunkZ)), dataVersion)
                val compressed = ByteArrayOutputStream().use { buffer ->
                    DeflaterOutputStream(buffer, Deflater(Deflater.DEFAULT_COMPRESSION)).use { it.write(chunkBytes) }
                    buffer.toByteArray()
                }
                val record = ByteArrayOutputStream()
                DataOutputStream(record).use { out ->
                    out.writeInt(compressed.size + 1)
                    out.writeByte(2) // zlib
                    out.write(compressed)
                }
                val paddedLength = ((record.size() + REGION_SECTOR_BYTES - 1) / REGION_SECTOR_BYTES) * REGION_SECTOR_BYTES
                val sectorCount = paddedLength / REGION_SECTOR_BYTES
                if (sectorCount <= 0 || sectorCount > 255 || nextSector > 0xFFFFFF) {
                    throw IOException("Blok data arena terlalu besar untuk format region Minecraft.")
                }
                val index = chunkX + chunkZ * 32
                val locOffset = index * 4
                locations[locOffset] = ((nextSector shr 16) and 0xFF).toByte()
                locations[locOffset + 1] = ((nextSector shr 8) and 0xFF).toByte()
                locations[locOffset + 2] = (nextSector and 0xFF).toByte()
                locations[locOffset + 3] = sectorCount.toByte()
                val timeOffset = index * 4
                ByteBuffer.wrap(timestamps, timeOffset, 4).order(ByteOrder.BIG_ENDIAN).putInt(now)
                records.write(record.toByteArray())
                repeat(paddedLength - record.size()) { records.write(0) }
                nextSector += sectorCount
            }
        }

        FileOutputStream(File(regionDirectory, "r.0.0.mca")).use { file ->
            file.write(locations)
            file.write(timestamps)
            records.writeTo(file)
        }
    }

    private fun buildSections(chunkX: Int, chunkZ: Int): List<Section> {
        val sections = (3..4).map { y ->
            Section(
                y = y,
                blocks = ByteArray(4096),
                data = ByteArray(2048),
                blockLight = ByteArray(2048),
                skyLight = ByteArray(2048)
            )
        }
        val byY = sections.associateBy { it.y }

        fun setBlock(globalX: Int, y: Int, globalZ: Int, id: Int, metadata: Int = 0) {
            val chunkXOfBlock = globalX shr 4
            val chunkZOfBlock = globalZ shr 4
            if (chunkXOfBlock != chunkX || chunkZOfBlock != chunkZ || y !in 48..79) return
            val section = byY[y shr 4] ?: return
            val localX = globalX and 15
            val localZ = globalZ and 15
            val localY = y and 15
            val index = (localY shl 8) or (localZ shl 4) or localX
            section.blocks[index] = id.toByte()
            val nibbleIndex = index shr 1
            val old = section.data[nibbleIndex].toInt() and 0xFF
            section.data[nibbleIndex] = if ((index and 1) == 0) {
                ((old and 0xF0) or (metadata and 0x0F)).toByte()
            } else {
                ((old and 0x0F) or ((metadata and 0x0F) shl 4)).toByte()
            }
        }

        // A three-layer, solid practice floor in the 1.12 block format.
        for (x in chunkX * 16 until chunkX * 16 + 16) {
            for (z in chunkZ * 16 until chunkZ * 16 + 16) {
                if (x !in 0 until ARENA_SIZE || z !in 0 until ARENA_SIZE) continue
                setBlock(x, 60, z, 7)   // bedrock
                setBlock(x, 61, z, 1)   // stone
                setBlock(x, 62, z, 98)  // stone bricks
                setBlock(x, 63, z, 98)
            }
        }

        // Glass perimeter: clear boundary and keep the practice area visually contained.
        for (y in 64..72) {
            for (p in 0 until ARENA_SIZE) {
                if (chunkX == 0) setBlock(0, y, p, 20)
                if (chunkX == 2) setBlock(47, y, p, 20)
                if (chunkZ == 0) setBlock(p, y, 0, 20)
                if (chunkZ == 2) setBlock(p, y, 47, 20)
            }
        }

        // Three wool bullseye boards, built from blocks that already exist in Minecraft 1.12.
        for (centerX in listOf(8, 24, 40)) {
            val centerY = 68
            for (dx in -4..4) {
                for (dy in -4..4) {
                    setBlock(centerX + dx, centerY + dy, 7, 98)
                    if (kotlin.math.abs(dx) <= 3 && kotlin.math.abs(dy) <= 3) {
                        val radius = maxOf(kotlin.math.abs(dx), kotlin.math.abs(dy))
                        val color = when (radius) {
                            0 -> 15  // black center
                            1 -> 14  // red ring
                            2 -> 0   // white ring
                            3 -> 14  // red outer ring
                            else -> 0
                        }
                        setBlock(centerX + dx, centerY + dy, 8, 35, color)
                    }
                }
            }
            setBlock(centerX, 64, 8, 5)
            setBlock(centerX, 65, 8, 5)
            setBlock(centerX, 66, 8, 5)
        }

        // Lane markers and low cover for movement and flick practice.
        for (x in listOf(12, 36)) {
            for (z in 19..28) setBlock(x, 64, z, 155)
            for (z in 20..27) setBlock(x, 65, z, 155)
        }
        for (x in 18..30) {
            setBlock(x, 64, 30, 98)
        }

        return sections
    }

    private fun writeChunk(chunk: Chunk, dataVersion: Int): ByteArray = writeNbtRoot {
        int("DataVersion", dataVersion)
        compound("Level") {
            int("xPos", chunk.x)
            int("zPos", chunk.z)
            long("LastUpdate", 0L)
            long("InhabitedTime", 0L)
            intArray("HeightMap", IntArray(256) { 64 })
            byteArray("Biomes", ByteArray(256) { 1 })
            listCompounds("Sections", chunk.sections.size) {
                for (section in chunk.sections) {
                    compoundPayload {
                        byte("Y", section.y.toByte())
                        byteArray("Blocks", section.blocks)
                        byteArray("Data", section.data)
                        byteArray("BlockLight", section.blockLight)
                        byteArray("SkyLight", section.skyLight)
                    }
                }
            }
            byte("TerrainPopulated", 1)
            byte("LightPopulated", 0)
            listCompounds("Entities", 0) {}
            listCompounds("TileEntities", 0) {}
            listCompounds("TileTicks", 0) {}
        }
    }

    private fun createInventory(
        minecraftVersion: String,
        weaponId: String,
        extraId: String,
        armorId: String
    ): List<ItemStack> {
        val legacy = compareVersion(minecraftVersion, "1.13") < 0
        val stacks = ArrayList<ItemStack>()
        val weapon = itemFor(weaponId, legacy) ?: itemFor("diamond_sword", legacy)!!
        val extra = itemFor(extraId, legacy) ?: itemFor("ender_pearl", legacy)!!
        stacks += weapon.copy(slot = 0)
        stacks += extra.copy(slot = 1, count = 16)
        stacks += (itemFor("arrow", legacy) ?: itemFor("arrow", true)!!).copy(slot = 2, count = 64)
        stacks += (itemFor("golden_apple", legacy) ?: itemFor("golden_apple", true)!!).copy(slot = 3, count = 16)

        val armor = armorItems(armorId, legacy)
        stacks += armor
        return stacks
    }

    private fun armorItems(armorId: String, legacy: Boolean): List<ItemStack> {
        val suffixes = listOf("boots", "leggings", "chestplate", "helmet")
        val itemNames = when (armorId) {
            "leather_armor" -> "leather"
            "chainmail_armor" -> "chainmail"
            "iron_armor" -> "iron"
            "gold_armor" -> "golden"
            "diamond_armor" -> "diamond"
            "netherite_armor" -> "netherite"
            "elytra" -> return listOfNotNull(itemFor("elytra", legacy)?.copy(slot = 102))
            else -> "diamond"
        }
        return suffixes.mapIndexedNotNull { index, suffix ->
            itemFor("${itemNames}_$suffix", legacy)?.copy(slot = 100 + index)
        }
    }

    private fun itemFor(id: String, legacy: Boolean): ItemStack? {
        val normalized = when (id) {
            "wood_sword" -> "wooden_sword"
            "gold_sword" -> "golden_sword"
            "wood_axe" -> "wooden_axe"
            "gold_axe" -> "golden_axe"
            "totem" -> "totem_of_undying"
            else -> id
        }
        val oldIds = mapOf(
            "wooden_sword" to 268, "stone_sword" to 272, "iron_sword" to 267,
            "golden_sword" to 283, "diamond_sword" to 276,
            "wooden_axe" to 271, "stone_axe" to 275, "iron_axe" to 258,
            "golden_axe" to 286, "diamond_axe" to 279, "bow" to 261,
            "shield" to 442, "ender_pearl" to 368, "snowball" to 332, "egg" to 344,
            "fishing_rod" to 346, "firework_rocket" to 401, "totem_of_undying" to 450,
            "arrow" to 262, "golden_apple" to 322,
            "leather_boots" to 301, "leather_leggings" to 300, "leather_chestplate" to 299, "leather_helmet" to 298,
            "chainmail_boots" to 305, "chainmail_leggings" to 304, "chainmail_chestplate" to 303, "chainmail_helmet" to 302,
            "iron_boots" to 309, "iron_leggings" to 308, "iron_chestplate" to 307, "iron_helmet" to 306,
            "golden_boots" to 317, "golden_leggings" to 316, "golden_chestplate" to 315, "golden_helmet" to 314,
            "diamond_boots" to 313, "diamond_leggings" to 312, "diamond_chestplate" to 311, "diamond_helmet" to 310,
            "elytra" to 443
        )
        if (legacy) {
            val old = oldIds[normalized] ?: return null
            return ItemStack(normalized, old, 1, 0)
        }
        val modernSupported = setOf(
            "wooden_sword", "stone_sword", "iron_sword", "golden_sword", "diamond_sword", "netherite_sword",
            "wooden_axe", "stone_axe", "iron_axe", "golden_axe", "diamond_axe", "netherite_axe",
            "bow", "trident", "crossbow", "mace", "wind_charge",
            "shield", "ender_pearl", "snowball", "egg", "fishing_rod", "firework_rocket",
            "totem_of_undying", "turtle_helmet", "spyglass", "arrow", "golden_apple",
            "leather_boots", "leather_leggings", "leather_chestplate", "leather_helmet",
            "chainmail_boots", "chainmail_leggings", "chainmail_chestplate", "chainmail_helmet",
            "iron_boots", "iron_leggings", "iron_chestplate", "iron_helmet",
            "golden_boots", "golden_leggings", "golden_chestplate", "golden_helmet",
            "diamond_boots", "diamond_leggings", "diamond_chestplate", "diamond_helmet",
            "netherite_boots", "netherite_leggings", "netherite_chestplate", "netherite_helmet", "elytra"
        )
        if (normalized !in modernSupported) return null
        return ItemStack(normalized, null, 1, 0)
    }

    private fun compareVersion(first: String, second: String): Int {
        val a = Regex("\\d+").findAll(first).take(3).mapNotNull { it.value.toIntOrNull() }.toList()
        val b = Regex("\\d+").findAll(second).take(3).mapNotNull { it.value.toIntOrNull() }.toList()
        for (i in 0 until 3) {
            val av = a.getOrElse(i) { 0 }
            val bv = b.getOrElse(i) { 0 }
            if (av != bv) return av.compareTo(bv)
        }
        return 0
    }

    private fun writePlayerData(
        world: File,
        uuid: UUID,
        minecraftVersion: String,
        playerName: String,
        inventory: List<ItemStack>
    ) {
        val legacy = compareVersion(minecraftVersion, "1.13") < 0
        val dataVersion = when {
            legacy -> when {
                minecraftVersion == "1.12" || minecraftVersion == "1.12.0" -> 1139
                minecraftVersion == "1.12.1" -> 1241
                else -> SOURCE_DATA_VERSION
            }
            else -> FLATTENED_PLAYER_DATA_VERSION
        }
        val playerBytes = writeNbtRoot {
            int("DataVersion", dataVersion)
            int("Dimension", 0)
            listDoubles("Pos", listOf(24.5, 64.0, 39.5))
            listDoubles("Motion", listOf(0.0, 0.0, 0.0))
            listFloats("Rotation", listOf(180f, 0f))
            float("FallDistance", 0f)
            byte("OnGround", 1)
            short("Air", 300)
            short("Fire", -1)
            float("Health", 20f)
            short("HurtTime", 0)
            short("DeathTime", 0)
            short("AttackTime", 0)
            listCompounds("Inventory", inventory.size) {
                for (stack in inventory) {
                    compoundPayload {
                        if (legacy) {
                            short("id", (stack.legacyId ?: 1))
                            short("Damage", stack.damage)
                        } else {
                            string("id", "minecraft:${stack.id}")
                        }
                        byte("Count", stack.count.toByte())
                        byte("Slot", stack.slot.toByte())
                    }
                }
            }
            int("SelectedItemSlot", 0)
            int("playerGameType", 1)
            int("previousPlayerGameType", 1)
            int("foodLevel", 20)
            float("foodSaturationLevel", 5f)
            float("foodExhaustionLevel", 0f)
            int("XpLevel", 0)
            int("XpTotal", 0)
            float("XpP", 0f)
            compound("abilities") {
                byte("invulnerable", 0)
                byte("mayfly", 1)
                byte("flying", 0)
                byte("instabuild", 1)
                byte("mayBuild", 1)
                float("walkSpeed", 0.1f)
                float("flySpeed", 0.05f)
            }
            listCompounds("EnderItems", 0) {}
        }
        val playerDataDirectories = if (usesNewPlayerDataDirectory(minecraftVersion)) {
            listOf(File(world, "players/data"), File(world, "playerdata"))
        } else {
            listOf(File(world, "playerdata"))
        }
        playerDataDirectories.forEach { directory ->
            if (!directory.mkdirs() && !directory.isDirectory) {
                throw IOException("Не удалось создать папку данных игрока в арене.")
            }
            val playerFile = File(directory, "$uuid.dat")
            val temporary = File(directory, "$uuid.dat.tmp")
            FileOutputStream(temporary).use { file ->
                GZIPOutputStream(file).use { it.write(playerBytes) }
            }
            if (!temporary.renameTo(playerFile)) {
                temporary.delete()
                throw IOException("Не удалось сохранить выбранное снаряжение игрока.")
            }
        }
    }

    private fun writeSessionLock(world: File) {
        DataOutputStream(FileOutputStream(File(world, "session.lock"))).use {
            it.writeLong(System.currentTimeMillis())
        }
    }

    private fun writeNbtRoot(content: NbtWriter.() -> Unit): ByteArray {
        val writer = NbtWriter()
        writer.startRoot()
        writer.content()
        writer.endCompound()
        return writer.toByteArray()
    }

    private class NbtWriter {
        private val buffer = ByteArrayOutputStream()
        private val out = DataOutputStream(buffer)

        fun startRoot() {
            out.writeByte(10)
            writeStringValue("")
        }

        fun endCompound() {
            out.writeByte(0)
        }

        fun compound(name: String, content: NbtWriter.() -> Unit) {
            header(10, name)
            content()
            endCompound()
        }

        fun compoundPayload(content: NbtWriter.() -> Unit) {
            content()
            endCompound()
        }

        fun byte(name: String, value: Int) { header(1, name); out.writeByte(value) }
        fun byte(name: String, value: Byte) { header(1, name); out.writeByte(value.toInt()) }
        fun short(name: String, value: Int) { header(2, name); out.writeShort(value) }
        fun int(name: String, value: Int) { header(3, name); out.writeInt(value) }
        fun long(name: String, value: Long) { header(4, name); out.writeLong(value) }
        fun float(name: String, value: Float) { header(5, name); out.writeFloat(value) }
        fun double(name: String, value: Double) { header(6, name); out.writeDouble(value) }
        fun byteArray(name: String, value: ByteArray) {
            header(7, name); out.writeInt(value.size); out.write(value)
        }
        fun string(name: String, value: String) {
            header(8, name); writeStringValue(value)
        }
        fun intArray(name: String, value: IntArray) {
            header(11, name); out.writeInt(value.size); value.forEach(out::writeInt)
        }
        fun listCompounds(name: String, count: Int, content: NbtWriter.() -> Unit) {
            header(9, name); out.writeByte(10); out.writeInt(count); content()
        }
        fun listDoubles(name: String, values: List<Double>) {
            header(9, name); out.writeByte(6); out.writeInt(values.size); values.forEach(out::writeDouble)
        }
        fun listFloats(name: String, values: List<Float>) {
            header(9, name); out.writeByte(5); out.writeInt(values.size); values.forEach(out::writeFloat)
        }

        private fun header(type: Int, name: String) {
            out.writeByte(type)
            writeStringValue(name)
        }
        private fun writeStringValue(value: String) {
            val encoded = value.toByteArray(Charsets.UTF_8)
            require(encoded.size <= 65535) { "NBT string is too long" }
            out.writeShort(encoded.size)
            out.write(encoded)
        }
        fun toByteArray(): ByteArray = buffer.toByteArray()
    }
}
