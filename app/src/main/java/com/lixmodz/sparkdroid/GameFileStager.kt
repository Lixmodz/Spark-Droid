package com.lixmodz.sparkdroid

import android.content.Context
import android.net.Uri
import android.provider.DocumentsContract
import android.provider.OpenableColumns
import java.io.File
import java.io.FileOutputStream

/** Copies selected SAF documents to app-private storage; it does not inspect or convert them. */
object GameFileStager {
    data class StagedFile(
        val role: String,
        val uri: Uri,
        val name: String,
        /** Relative path within a selected folder; individual picks default to the root. */
        val relativePath: String = name
    )

    private val supportedExtensions = setOf("nsp", "xci", "nup")
    private const val MAX_FOLDER_FILES = 500
    private const val MAX_FOLDER_DEPTH = 16

    /**
     * Recursively lists NSP/XCI/NUP documents from a SAF tree while retaining their relative folder path.
     * Limits protect against unexpectedly huge trees and provider loops.
     */
    fun collectFolderFiles(context: Context, treeUri: Uri): List<StagedFile> {
        val result = mutableListOf<StagedFile>()
        val visited = mutableSetOf<String>()

        fun visit(parentDocumentId: String, depth: Int, parentPath: String) {
            require(depth <= MAX_FOLDER_DEPTH) {
                "La carpeta supera el límite de profundidad ($MAX_FOLDER_DEPTH)."
            }
            val childrenUri = DocumentsContract.buildChildDocumentsUriUsingTree(treeUri, parentDocumentId)
            val columns = arrayOf(
                DocumentsContract.Document.COLUMN_DOCUMENT_ID,
                DocumentsContract.Document.COLUMN_DISPLAY_NAME,
                DocumentsContract.Document.COLUMN_MIME_TYPE
            )
            context.contentResolver.query(childrenUri, columns, null, null, null)?.use { cursor ->
                val idColumn = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DOCUMENT_ID)
                val nameColumn = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DISPLAY_NAME)
                val mimeColumn = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_MIME_TYPE)
                while (cursor.moveToNext()) {
                    val documentId = cursor.getString(idColumn) ?: continue
                    if (!visited.add(documentId)) continue
                    val displayName = cursor.getString(nameColumn) ?: "archivo"
                    val mime = cursor.getString(mimeColumn)
                    val relativePath = if (parentPath.isBlank()) displayName else "$parentPath/$displayName"
                    if (mime == DocumentsContract.Document.MIME_TYPE_DIR) {
                        visit(documentId, depth + 1, relativePath)
                    } else {
                        val extension = displayName.substringAfterLast('.', "").lowercase()
                        if (extension in supportedExtensions) {
                            val documentUri = DocumentsContract.buildDocumentUriUsingTree(treeUri, documentId)
                            result.add(
                                StagedFile(
                                    role = "folder_${result.size + 1}",
                                    uri = documentUri,
                                    name = displayName,
                                    relativePath = relativePath
                                )
                            )
                            require(result.size <= MAX_FOLDER_FILES) {
                                "La carpeta contiene más de $MAX_FOLDER_FILES archivos NSP/XCI."
                            }
                        }
                    }
                }
            } ?: throw IllegalStateException("Android no pudo leer el contenido de la carpeta seleccionada.")
        }

        val rootId = DocumentsContract.getTreeDocumentId(treeUri)
        visit(rootId, 0, "")
        return result
    }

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
        val usedPaths = mutableSetOf<String>()
        try {
            files.forEachIndexed { index, item ->
                // Preserve relative folder structure for the upstream scanner, but sanitize every segment.
                val segments = item.relativePath.split('/', '\\')
                    .filter { it.isNotBlank() && it != "." && it != ".." }
                    .map { it.replace(Regex("[^A-Za-z0-9._-]"), "_").take(120).ifBlank { "archivo" } }
                    .toMutableList()
                if (segments.isEmpty()) segments.add("game-file.nsp")
                var relative = segments.joinToString("/")
                if (!usedPaths.add(relative.lowercase())) {
                    val last = segments.last()
                    val stem = last.substringBeforeLast('.', last)
                    val ext = last.substringAfterLast('.', "")
                    segments[segments.lastIndex] = stem + "_" + item.role + "_" + index +
                        (if (ext.isNotBlank()) ".$ext" else "")
                    relative = segments.joinToString("/")
                    require(usedPaths.add(relative.lowercase())) { "Hay rutas duplicadas incluso después de renombrar." }
                }
                val output = File(destination, relative)
                require(output.canonicalPath.startsWith(destination.canonicalPath + File.separator)) {
                    "La ruta de destino no es válida."
                }
                output.parentFile?.let { parent ->
                    if (!parent.exists() && !parent.mkdirs()) {
                        throw IllegalStateException("No se pudo crear una subcarpeta de destino.")
                    }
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
