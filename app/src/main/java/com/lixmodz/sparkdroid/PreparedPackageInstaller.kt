package com.lixmodz.sparkdroid

import android.content.Context
import android.net.Uri
import org.json.JSONObject
import java.io.BufferedInputStream
import java.io.BufferedOutputStream
import java.io.File
import java.io.FileOutputStream
import java.util.zip.ZipInputStream

/**
 * Installs a host-prepared Spark-Droid data package. The package is produced on a
 * desktop build host; this importer never decrypts, converts or patches game files.
 */
object PreparedPackageInstaller {
    private const val TITLE_ID = "010035F022078000"
    private const val VERSION = "v327680"
    private const val MANIFEST = "spark-droid-package.json"
    private const val MAX_UNPACKED_BYTES = 100L * 1024L * 1024L * 1024L

    fun install(
        context: Context,
        uri: Uri,
        onProgress: (Long, Long) -> Unit
    ): File {
        val base = context.getExternalFilesDir(null)
            ?: throw IllegalStateException("Android no proporcionó almacenamiento privado externo.")
        val games = File(base, "games")
        if (!games.exists() && !games.mkdirs()) {
            throw IllegalStateException("No se pudo crear la carpeta de juegos.")
        }
        val staging = File(games, ".spark-import-${System.currentTimeMillis()}")
        if (!staging.mkdirs()) throw IllegalStateException("No se pudo crear la carpeta temporal.")
        var unpacked = 0L
        var total = -1L
        try {
            val input = context.contentResolver.openInputStream(uri)
                ?: throw IllegalStateException("Android no pudo abrir el ZIP seleccionado.")
            ZipInputStream(BufferedInputStream(input)).use { zip ->
                while (true) {
                    val entry = zip.nextEntry ?: break
                    val normalized = entry.name.replace('\\\\', '/')
                    if (normalized.startsWith("/") || normalized.split('/').any { it == ".." || it == "." }) {
                        throw IllegalStateException("El ZIP contiene una ruta no permitida: ${entry.name}")
                    }
                    if (normalized.isBlank()) {
                        zip.closeEntry()
                        continue
                    }
                    val target = File(staging, normalized)
                    val rootPath = staging.canonicalPath + File.separator
                    if (!target.canonicalPath.startsWith(rootPath)) {
                        throw IllegalStateException("Ruta fuera del paquete: ${entry.name}")
                    }
                    if (entry.isDirectory) {
                        if (!target.exists() && !target.mkdirs()) {
                            throw IllegalStateException("No se pudo crear ${entry.name}")
                        }
                    } else {
                        target.parentFile?.let { if (!it.exists() && !it.mkdirs()) {
                            throw IllegalStateException("No se pudo crear la carpeta de ${entry.name}")
                        } }
                        BufferedOutputStream(FileOutputStream(target)).use { output ->
                            val buffer = ByteArray(1024 * 1024)
                            while (true) {
                                val count = zip.read(buffer)
                                if (count < 0) break
                                unpacked += count
                                if (unpacked > MAX_UNPACKED_BYTES) {
                                    throw IllegalStateException("El paquete supera el límite de seguridad de 100 GiB.")
                                }
                                output.write(buffer, 0, count)
                                onProgress(unpacked, total)
                            }
                        }
                    }
                    zip.closeEntry()
                }
            }

            val manifestFile = File(staging, MANIFEST)
            if (!manifestFile.isFile) throw IllegalStateException("Falta $MANIFEST en la raíz del ZIP.")
            val manifest = JSONObject(manifestFile.readText(Charsets.UTF_8))
            if (manifest.optString("title_id") != TITLE_ID) {
                throw IllegalStateException("El paquete no corresponde a Sparking! ZERO ($TITLE_ID).")
            }
            if (manifest.optString("version") != VERSION) {
                throw IllegalStateException("Versión no admitida. Spark-Droid requiere 2.0.76 ($VERSION).")
            }

            val gameJsonFile = File(staging, "game.json")
            if (!gameJsonFile.isFile) throw IllegalStateException("Falta game.json.")
            val gameJson = JSONObject(gameJsonFile.readText(Charsets.UTF_8))
            if (gameJson.optString("title_id") != TITLE_ID || gameJson.optString("version") != VERSION) {
                throw IllegalStateException("Los datos internos de game.json no coinciden con el paquete esperado.")
            }
            if (!File(staging, "code/main.fixups.tsv").isFile) {
                throw IllegalStateException("Falta code/main.fixups.tsv; el código no parece preparado para Android.")
            }
            if (!File(staging, "RomFS.img").isFile && !File(staging, "RomFS").isDirectory) {
                throw IllegalStateException("Falta RomFS.img o la carpeta RomFS.")
            }

            val destination = File(games, TITLE_ID)
            val backup = File(games, ".$TITLE_ID-backup")
            deleteRecursively(backup)
            if (destination.exists() && !destination.renameTo(backup)) {
                throw IllegalStateException("No se pudo respaldar la instalación anterior.")
            }
            if (!staging.renameTo(destination)) {
                if (backup.exists()) backup.renameTo(destination)
                throw IllegalStateException("No se pudo activar el paquete importado.")
            }
            deleteRecursively(backup)
            return destination
        } catch (error: Exception) {
            deleteRecursively(staging)
            throw error
        }
    }

    private fun deleteRecursively(file: File) {
        if (file.isDirectory) file.listFiles()?.forEach { deleteRecursively(it) }
        file.delete()
    }
}
