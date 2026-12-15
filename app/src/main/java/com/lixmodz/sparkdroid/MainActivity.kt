package com.lixmodz.sparkdroid

import android.app.Activity
import android.app.AlertDialog
import android.app.ProgressDialog
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.OpenableColumns
import android.view.View
import android.widget.*
import android.graphics.Color
import android.graphics.Typeface

class MainActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var baseLabel: TextView
    private lateinit var updateLabel: TextView
    private lateinit var dlcLabel: TextView
    private lateinit var folderLabel: TextView
    private lateinit var log: TextView
    private var base: Uri? = null
    private var update: Uri? = null
    private var gameFolder: Uri? = null
    private val dlcs = mutableListOf<Uri>()

    companion object {
        private const val BASE = 10
        private const val UPDATE = 11
        private const val DLC = 12
        private const val FOLDER = 13
        private const val PREPARED_PACKAGE = 14
        private const val PREFS = "spark_droid_selection"
        private const val TITLE_ID = "010035F022078000"
        private const val VERSION = "2.0.76"
        private val GAME_EXTENSIONS = setOf("nsp", "xci", "nup")
        private val UPDATE_DLC_EXTENSIONS = setOf("nsp", "xci")
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = Color.rgb(8, 13, 25)
        window.navigationBarColor = Color.rgb(8, 13, 25)
        createUi()
        restoreSelection()
        addLog("Spark-Droid iniciado · " + TITLE_ID + " · perfil " + VERSION)
        addLog("Motor DroidPlay Core: compilación host e importación ZIP integradas parcialmente; compatibilidad del juego aún pendiente de prueba real.")
    }

    private fun createUi() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(18), dp(16), dp(18), dp(20))
            setBackgroundColor(Color.rgb(8, 13, 25))
        }
        val scroll = ScrollView(this)
        val body = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        scroll.addView(body)
        body.addView(label("SPARK-DROID", 28, Color.WHITE, true))
        body.addView(label("DRAGON BALL: Sparking! ZERO", 17, Color.rgb(104, 220, 255), true))
        body.addView(label("Nintendo Switch · ARM64 · Vulkan", 13, Color.LTGRAY))
        body.addView(card("PERFIL", "Title ID de referencia: " + TITLE_ID + "\nVersión de referencia: " + VERSION + "\n60 FPS: referencia del perfil, no benchmark"))
        body.addView(card("COMPATIBILIDAD", "Perfil DroidPlay Core específico encontrado. El perfil reporta pruebas en Mac hasta el tutorial; Sparking! ZERO en Android aún no está verificado. La prueba en este dispositivo será experimental."))
        body.addView(card("FORMATOS COMPATIBLES", "Spark-Droid admite NSP y XCI del juego base, actualizaciones y DLC; también admite un contenedor NUP. El builder de DroidPlay procesa una carpeta con NSP/XCI y tus propias prod.keys, o un NUP sin claves, en un equipo Linux compatible. Después genera un ZIP preparado que importas aquí. El teléfono solo selecciona y almacena los archivos: no descifra ni convierte los paquetes."))
        status = label("Estado: esperando archivos", 14, Color.YELLOW, true)
        body.addView(status)
        body.addView(section("ARCHIVOS DEL JUEGO"))
        baseLabel = label("Juego base: no seleccionado", 14, Color.LTGRAY); body.addView(baseLabel)
        body.addView(button("Seleccionar base NSP / XCI / NUP") { pick(BASE) })
        updateLabel = label("Actualización: no seleccionada", 14, Color.LTGRAY); body.addView(updateLabel)
        body.addView(button("Seleccionar actualización") { pick(UPDATE) })
        dlcLabel = label("DLC: ninguno seleccionado", 14, Color.LTGRAY); body.addView(dlcLabel)
        body.addView(button("Añadir uno o varios DLC") { pick(DLC) })
        body.addView(button("Borrar lista de DLC") {
            dlcs.clear()
            saveSelection()
            refreshLabels()
            addLog("Lista de DLC limpiada.")
        })
        folderLabel = label("Carpeta del juego: no seleccionada", 14, Color.LTGRAY); body.addView(folderLabel)
        body.addView(button("Seleccionar carpeta del juego") { pickFolder() })
        body.addView(section("VALIDACIÓN"))
        body.addView(label("La selección de archivos no confirma Title ID, versión, integridad ni compatibilidad. La inspección real requiere integrar el pipeline de DroidPlay Core, su entorno de compilación y el puente Android. Consulta docs/COMPATIBILIDAD_DROIDPLAY_ANDROID.md.", 13, Color.LTGRAY))
        body.addView(button("Diagnóstico estático del motor") { diagnoseRuntime() })
        body.addView(button("Comprobar selección") { validate() })
        body.addView(button("Preparar copia local · usa espacio adicional") { prepareLocalCopy() })
        body.addView(button("Importar paquete preparado para Android (.zip)") { pickPreparedPackage() })
        body.addView(button("Comprobar runtime nativo ARM64") { inspectNativeRuntime() })
        body.addView(button("Iniciar juego · experimental") { launchNativeGame() })
        body.addView(section("REGISTRO"))
        log = label("", 12, Color.rgb(190, 205, 225)); body.addView(log)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
    }

    private fun pick(kind: Int) {
        val title = when (kind) {
            BASE -> "Seleccionar dump propio del juego base"
            UPDATE -> "Seleccionar archivo propio de actualización"
            else -> "Seleccionar uno o varios archivos propios de DLC"
        }
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "*/*"
            putExtra(Intent.EXTRA_TITLE, title)
            if (kind == DLC) putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)
        }
        startActivityForResult(i, kind)
    }

    private fun pickPreparedPackage() {
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "application/zip"
            putExtra(Intent.EXTRA_TITLE, "Paquete preparado de Sparking! ZERO 2.0.76")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)
        }
        startActivityForResult(i, PREPARED_PACKAGE)
    }

    private fun importPreparedPackage(uri: Uri) {
        status.text = "Estado: importando y validando paquete preparado…"
        val progress = ProgressDialog(this).apply {
            setTitle("Importando Sparking! ZERO")
            setMessage("Validando y copiando los datos preparados…")
            setProgressStyle(ProgressDialog.STYLE_HORIZONTAL)
            isIndeterminate = true
            setCancelable(false)
            show()
        }
        Thread {
            try {
                val installed = PreparedPackageInstaller.install(this, uri) { copied, _ ->
                    runOnUiThread {
                        // El ZIP no siempre declara tamaños descomprimidos; conservar el progreso indeterminado.
                        progress.setMessage(String.format(java.util.Locale.US, "Importados %.2f GB…",
                            copied / (1024.0 * 1024.0 * 1024.0)))
                    }
                }
                runOnUiThread {
                    progress.dismiss()
                    status.text = "Estado: datos preparados instalados · 2.0.76"
                    addLog("Paquete validado e instalado en: " + installed.absolutePath)
                    addLog("Se verificaron Title ID, versión, code/main.fixups.tsv, game.json y RomFS.")
                    addLog("Ahora comprueba las bibliotecas nativas ARM64 antes de intentar iniciar.")
                }
            } catch (error: Exception) {
                runOnUiThread {
                    progress.dismiss()
                    status.text = "Estado: importación rechazada"
                    addLog("No se instaló el paquete: " + (error.message ?: error.javaClass.simpleName))
                }
            }
        }.start()
    }

    private fun pickFolder() {
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE).apply {
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)
        }
        startActivityForResult(i, FOLDER)
    }

    @Deprecated("Platform document picker")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (resultCode != RESULT_OK || data == null) return
        val selected = mutableListOf<Uri>()
        data.data?.let { selected.add(it) }
        data.clipData?.let { clip ->
            for (index in 0 until clip.itemCount) selected.add(clip.getItemAt(index).uri)
        }
        if (selected.isEmpty()) {
            addLog("Android no devolvió ningún archivo ni carpeta; selección cancelada.")
            return
        }

        selected.distinct().forEach { uri ->
            try {
                contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION)
            } catch (_: Exception) {
                addLog("Aviso: Android no permitió conservar el permiso para " + name(uri) + ".")
            }
        }

        when (requestCode) {
            BASE -> {
                val uri = selected.first()
                if (!hasSupportedExtension(uri)) {
                    addLog("Formato no admitido para la base: " + name(uri) + ". Usa NSP, XCI o NUP.")
                    return
                }
                base = uri
                addLog("Base seleccionada: " + name(uri))
                if (extension(uri) == "nup") addLog("NUP reconocido como contenedor único. Para prepararlo, usa el builder de DroidPlay Core en un equipo compatible y después importa aquí el ZIP resultante.")
            }
            UPDATE -> {
                val uri = selected.first()
                if (extension(uri) !in UPDATE_DLC_EXTENSIONS) {
                    addLog("Formato no admitido para la actualización: " + name(uri) + ". Usa NSP o XCI; NUP se selecciona como paquete base.")
                    return
                }
                update = uri
                addLog("Actualización seleccionada: " + name(uri))
            }
            DLC -> {
                val accepted = selected.filter { extension(it) in UPDATE_DLC_EXTENSIONS }
                val rejected = selected.size - accepted.size
                accepted.forEach { if (!dlcs.contains(it)) dlcs.add(it) }
                addLog("DLC añadidos: " + accepted.size + ". Total: " + dlcs.size + ".")
                if (rejected > 0) addLog(rejected.toString() + " archivo(s) omitido(s): formato distinto de NSP/XCI; NUP solo se admite como paquete base.")
            }
            FOLDER -> {
                gameFolder = selected.first()
                addLog("Carpeta seleccionada: " + gameFolder.toString())
            }
            PREPARED_PACKAGE -> {
                importPreparedPackage(selected.first())
                return
            }
        }
        saveSelection()
        refreshLabels()
        status.text = "Estado: archivos seleccionados; contenido aún sin verificar"
    }

    private fun nativeLibraryPath(name: String): java.io.File =
        java.io.File(applicationInfo.nativeLibraryDir, name)

    private fun inspectNativeRuntime() {
        val required = listOf(
            "libnxloader.so",
            "libdmhost_$TITLE_ID.so",
            "libadrenotools.so",
            "libhook_impl.so",
            "libmain_hook.so"
        )
        val missing = required.filter { library -> !nativeLibraryPath(library).isFile }
        required.forEach { library ->
            val file = nativeLibraryPath(library)
            addLog((if (file.isFile) "[OK] " else "[FALTA] ") + library + ": " + file.absolutePath)
        }
        if (missing.isEmpty()) {
            status.text = "Estado: bibliotecas nativas presentes; falta validar datos del juego"
            addLog("Bibliotecas encontradas. Esto no confirma que el host arranque ni que el contenido esté preparado.")
        } else {
            status.text = "Estado: runtime nativo incompleto"
            addLog("No se inicia el juego: faltan bibliotecas ARM64: " + missing.joinToString())
        }
    }

    private fun launchNativeGame() {
        val requiredLibraries = listOf(
            "libnxloader.so",
            "libdmhost_$TITLE_ID.so",
            "libadrenotools.so",
            "libhook_impl.so",
            "libmain_hook.so"
        )
        val missingLibraries = requiredLibraries.filter { !nativeLibraryPath(it).isFile }
        if (missingLibraries.isNotEmpty()) {
            status.text = "Estado: runtime nativo incompleto"
            addLog("Inicio cancelado: faltan bibliotecas ARM64: " + missingLibraries.joinToString())
            return
        }

        // DroidPlay reads the prepared game below the app-specific external files directory.
        // Never start a NativeActivity with only the libraries: that would be a false launch.
        val gameRoot = java.io.File(getExternalFilesDir(null), "games/$TITLE_ID")
        val code = java.io.File(gameRoot, "code")
        val gameJson = java.io.File(gameRoot, "game.json")
        val romfsImage = java.io.File(gameRoot, "RomFS.img")
        val romfsFolder = java.io.File(gameRoot, "RomFS")
        if (!gameRoot.isDirectory || !code.isDirectory || !gameJson.isFile ||
            (!romfsImage.isFile && !romfsFolder.isDirectory)) {
            status.text = "Estado: faltan datos preparados para 2.0.76"
            addLog("Inicio cancelado: faltan code/, game.json o RomFS.img/RomFS en " + gameRoot.absolutePath)
            addLog("Importa el ZIP generado por scripts/build_spark_droid_android.py para instalar los datos preparados.")
            return
        }

        val intent = Intent(this, android.app.NativeActivity::class.java).apply {
            putExtra("game", TITLE_ID)
        }
        addLog("Solicitando NativeActivity para Sparking! ZERO · versión fijada 2.0.76.")
        startActivity(intent)
    }

    private fun diagnoseRuntime() {
        val checks = RuntimePreflight.inspect(this)
        val passed = checks.count { it.passed }
        addLog("Diagnóstico estático del runtime: $passed/${checks.size} comprobaciones presentes.")
        checks.forEach { check ->
            addLog((if (check.passed) "[OK] " else "[FALTA] ") + check.name + ": " + check.detail)
        }
        addLog("Este diagnóstico solo comprueba datos estáticos del dispositivo; no inicializa ni valida el runtime DroidPlay Core.")
        status.text = "Estado: diagnóstico estático $passed/${checks.size}; motor aún no integrado"
    }

    private fun validate() {
        if (base == null && gameFolder == null) {
            status.text = "Estado: falta el juego base o su carpeta"
            addLog("Validación: selecciona el archivo base NSP/XCI/NUP o una carpeta que contenga el juego.")
            return
        }
        if (base != null && !hasSupportedExtension(base!!)) {
            status.text = "Estado: formato de base no admitido"
            return
        }
        if (update != null && extension(update!!) !in UPDATE_DLC_EXTENSIONS) {
            status.text = "Estado: formato de actualización no admitido"
            return
        }
        val summary = "Base: " + (base?.let { describe(it) } ?: "no seleccionada") +
            " · Update: " + (update?.let { describe(it) } ?: "no seleccionada") +
            " · DLC: " + dlcs.size + " · Carpeta: " + if (gameFolder == null) "no" else "sí"
        status.text = "Estado: selección básica correcta; identidad pendiente"
        addLog(summary)
        addLog("Pendiente: inspección interna de Title ID/versión, validación de update/DLC e integración del motor.")
    }

    private fun prepareLocalCopy() {
        val selectedFiles = mutableListOf<GameFileStager.StagedFile>()
        base?.let { selectedFiles.add(GameFileStager.StagedFile("base", it, name(it))) }
        update?.let { selectedFiles.add(GameFileStager.StagedFile("update", it, name(it))) }
        dlcs.forEachIndexed { index, uri ->
            selectedFiles.add(GameFileStager.StagedFile("dlc_${index + 1}", uri, name(uri)))
        }
        if (selectedFiles.isEmpty() && gameFolder == null) {
            AlertDialog.Builder(this).setTitle("Falta el juego")
                .setMessage("Selecciona un archivo NSP/XCI/NUP o una carpeta que contenga archivos compatibles.")
                .setPositiveButton("Aceptar", null).show()
            return
        }

        status.text = "Estado: examinando archivos seleccionados…"
        addLog("Buscando archivos NSP/XCI/NUP en la selección. No se modifica el contenido original.")
        Thread {
            try {
                val folderFiles = gameFolder?.let {
                    GameFileStager.collectFolderFiles(this, it)
                } ?: emptyList()
                val knownUris = selectedFiles.map { it.uri.toString() }.toSet()
                val uniqueFolderFiles = folderFiles.filter { it.uri.toString() !in knownUris }
                val allFiles = selectedFiles + uniqueFolderFiles
                if (allFiles.isEmpty()) throw IllegalStateException(
                    "No se encontraron archivos NSP/XCI/NUP en la selección."
                )
                val total = GameFileStager.estimateBytes(this, allFiles) ?: -1L
                runOnUiThread { confirmLocalCopy(allFiles, total, uniqueFolderFiles.size) }
            } catch (error: Exception) {
                runOnUiThread {
                    status.text = "Estado: no se pudieron examinar los archivos"
                    addLog("Error al examinar la carpeta: " + (error.message ?: error.javaClass.simpleName))
                }
            }
        }.start()
    }

    private fun confirmLocalCopy(
        files: List<GameFileStager.StagedFile>,
        total: Long,
        folderCount: Int
    ) {
        val amount = if (total >= 0L) String.format(
            java.util.Locale.US, "%.2f GB", total / (1024.0 * 1024.0 * 1024.0)
        ) else "tamaño no disponible"
        val message = "Se copiarán ${files.size} archivo(s) NSP/XCI/NUP (incluidos ${folderCount} encontrados " +
            "dentro de la carpeta). Se creará una segunda copia privada de aproximadamente $amount. " +
            "No se combinan, convierten ni validan los archivos. ¿Continuar?"
        AlertDialog.Builder(this).setTitle("Preparar archivos localmente")
            .setMessage(message)
            .setNegativeButton("Cancelar", null)
            .setPositiveButton("Copiar") { _, _ -> startLocalCopy(files, total) }
            .show()
    }

    private fun startLocalCopy(files: List<GameFileStager.StagedFile>, total: Long) {
        val progress = ProgressDialog(this).apply {
            setTitle("Preparando archivos")
            setMessage("Copiando archivos al almacenamiento privado…")
            setProgressStyle(ProgressDialog.STYLE_HORIZONTAL)
            isIndeterminate = total <= 0L
            max = 100
            setCancelable(false)
            show()
        }
        Thread {
            try {
                val folder = GameFileStager.copy(this, files) { copied, expected ->
                    runOnUiThread {
                        if (expected > 0L) {
                            progress.isIndeterminate = false
                            progress.progress = ((copied * 100L) / expected).toInt().coerceIn(0, 100)
                            progress.setMessage("Copiado: " + String.format(java.util.Locale.US, "%.2f / %.2f GB",
                                copied / (1024.0 * 1024.0 * 1024.0), expected / (1024.0 * 1024.0 * 1024.0)))
                        }
                    }
                }
                runOnUiThread {
                    progress.dismiss()
                    status.text = "Estado: copia local preparada; contenido sin verificar"
                    addLog("Copia local creada: " + folder.absolutePath)
                    addLog("La copia es solo staging; todavía no hay inspector ni motor integrado.")
                    if (files.any { extension(it.uri) == "nup" }) addLog("Se copió un NUP sin modificar. Esta copia no lo convierte; el procesamiento se realiza en el equipo de compilación con DroidPlay Core.")
                }
            } catch (error: Exception) {
                runOnUiThread {
                    progress.dismiss()
                    status.text = "Estado: no se pudo preparar la copia"
                    addLog("Error al copiar: " + (error.message ?: error.javaClass.simpleName))
                }
            }
        }.start()
    }

    private fun restoreSelection() {
        val prefs = getSharedPreferences(PREFS, MODE_PRIVATE)
        base = parseUri(prefs.getString("base", null))
        update = parseUri(prefs.getString("update", null))
        gameFolder = parseUri(prefs.getString("folder", null))
        dlcs.clear()
        prefs.getStringSet("dlcs", emptySet())?.forEach { parseUri(it)?.let(dlcs::add) }
        refreshLabels()
        if (base != null || update != null || dlcs.isNotEmpty() || gameFolder != null) {
            addLog("Selección anterior restaurada desde el almacenamiento de la app.")
        }
    }

    private fun saveSelection() {
        getSharedPreferences(PREFS, MODE_PRIVATE).edit()
            .putString("base", base?.toString())
            .putString("update", update?.toString())
            .putString("folder", gameFolder?.toString())
            .putStringSet("dlcs", dlcs.map { it.toString() }.toSet())
            .apply()
    }

    private fun parseUri(value: String?): Uri? = if (value.isNullOrBlank()) null else runCatching { Uri.parse(value) }.getOrNull()

    private fun refreshLabels() {
        if (!::baseLabel.isInitialized) return
        baseLabel.text = "Juego base: " + (base?.let { describe(it) } ?: "no seleccionado")
        updateLabel.text = "Actualización: " + (update?.let { describe(it) } ?: "no seleccionada")
        dlcLabel.text = if (dlcs.isEmpty()) "DLC: ninguno seleccionado" else "DLC: " + dlcs.size + " archivo(s)"
        folderLabel.text = "Carpeta del juego: " + (gameFolder?.toString() ?: "no seleccionada")
    }

    private fun extension(uri: Uri): String = name(uri).substringAfterLast('.', "").lowercase()

    private fun hasSupportedExtension(uri: Uri): Boolean = extension(uri) in GAME_EXTENSIONS

    private fun describe(uri: Uri): String {
        val size = sizeBytes(uri)
        return if (size == null || size < 0) name(uri) else name(uri) + " (" + formatSize(size) + ")"
    }

    private fun sizeBytes(uri: Uri): Long? {
        return try {
            contentResolver.query(uri, arrayOf(OpenableColumns.SIZE), null, null, null)?.use {
                if (it.moveToFirst() && !it.isNull(0)) it.getLong(0) else null
            }
        } catch (_: Exception) { null }
    }

    private fun formatSize(bytes: Long): String {
        val gb = bytes / (1024.0 * 1024.0 * 1024.0)
        val mb = bytes / (1024.0 * 1024.0)
        return if (gb >= 1.0) String.format(java.util.Locale.US, "%.2f GB", gb)
        else String.format(java.util.Locale.US, "%.1f MB", mb)
    }

    private fun name(uri: Uri): String {
        var result = uri.lastPathSegment ?: "archivo"
        try {
            contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use {
                if (it.moveToFirst()) result = it.getString(0) ?: result
            }
        } catch (_: Exception) {}
        return result
    }

    private fun addLog(s: String) { if (::log.isInitialized) log.append("• " + s + "\n") }
    private fun section(s: String) = label(s, 12, Color.rgb(104, 220, 255), true)
    private fun card(title: String, body: String): View {
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(12), dp(10), dp(12), dp(10))
            setBackgroundColor(Color.rgb(19, 29, 49))
        }
        box.addView(label(title, 12, Color.rgb(104, 220, 255), true))
        box.addView(label(body, 14, Color.WHITE))
        box.layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(12) }
        return box
    }
    private fun button(s: String, action: () -> Unit) = Button(this).apply {
        text = s; isAllCaps = false; setTextColor(Color.WHITE)
        setBackgroundTintList(android.content.res.ColorStateList.valueOf(Color.rgb(27, 93, 133)))
        setOnClickListener { action() }
        layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(7) }
    }
    private fun label(s: String, size: Int, color: Int, bold: Boolean = false) = TextView(this).apply {
        text = s; textSize = size.toFloat(); setTextColor(color)
        if (bold) setTypeface(typeface, Typeface.BOLD)
        setPadding(0, dp(5), 0, dp(5))
    }
    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()
}
