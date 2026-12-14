package com.lixmodz.sparkdroid

import android.content.Context
import android.net.Uri
import android.provider.OpenableColumns
import java.io.File
import java.io.FileOutputStream

/** Copies selected SAF documents to app-private storage; it does not inspect or convert them. */
object GameFileStager {
    data class StagedFile(val role: String, val uri: Uri, val name: String)

    fun estimateBytes(context: Context, files: List<StagedFile>): Long? {
        var total = 0L
        for (file in files) {
            val size = try {
                context.contentResolver.query(file.uri, arrayOf(OpenableColumns.SIZE), null, null, null)?.use {
                    if (it.moveToFirst() && !it.isNull(0)) it.getLong(0) else null
                }
            } catch (_: Exception) { null } ?: return null
            if (size < 0L) return null
            total += size
        }
        return total
    }

    fun copy(context: Context, files: List<StagedFile>, onProgress: (Long, Long) -> Unit): File {
        require(files.isNotEmpty()) { "No hay archivos para preparar." }
        val total = estimateBytes(context, files) ?: -1L
        val available = context.filesDir.usableSpace
        if (total >= 0L && total > available * 0.90) {
            throw IllegalStateException("Espacio insuficiente. Se necesitan aproximadamente " +
                formatBytes(total) + " y hay " + formatBytes(available) + " disponibles.")
        }

        val destination = File(context.filesDir, "staged-${System.currentTimeMillis()}")
        if (!destination.mkdirs()) throw IllegalStateException("No se pudo crear la carpeta interna.")
        var copied = 0L
        try {
            files.forEachIndexed { index, item ->
                // Keep original dump names/extensions so the upstream NSP scanner can identify them.
                val safeName = item.name.replace(Regex("[^A-Za-z0-9._-]"), "_")
                    .take(120).ifBlank { "game-file.nsp" }
                val original = File(safeName)
                var output = File(destination, safeName)
                if (output.exists()) {
                    val stem = original.nameWithoutExtension
                    val ext = original.extension
                    output = File(destination, stem + "_" + item.role + "_" + index +
                        (if (ext.isNotBlank()) ".$ext" else ""))
                }
                val input = context.contentResolver.openInputStream(item.uri)
                    ?: throw IllegalStateException("Android no pudo abrir ${item.name}.")
                input.use { source ->
                    FileOutputStream(output).use { sink ->
                        val buffer = ByteArray(1024 * 1024)
                        while (true) {
                            val count = source.read(buffer)
                            if (count < 0) break
                            sink.write(buffer, 0, count)
                            copied += count
                            onProgress(copied, total)
                        }
                        sink.fd.sync()
                    }
                }
            }
            return destination
        } catch (error: Exception) {
            destination.deleteRecursively()
            throw error
        }
    }

    private fun formatBytes(bytes: Long): String {
        val gb = bytes / (1024.0 * 1024.0 * 1024.0)
        return if (gb >= 1.0) "%.2f GB".format(java.util.Locale.US, gb)
        else "%.1f MB".format(java.util.Locale.US, bytes / (1024.0 * 1024.0))
    }
}
