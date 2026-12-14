package com.lixmodz.sparkdroid

import android.app.Activity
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
    private lateinit var log: TextView
    private var base: Uri? = null
    private var update: Uri? = null
    private val dlcs = mutableListOf<Uri>()

    companion object {
        private const val BASE = 10
        private const val UPDATE = 11
        private const val DLC = 12
        private const val FOLDER = 13
        private const val TITLE_ID = "010035F022078000"
        private const val VERSION = "2.0.76"
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = Color.rgb(8, 13, 25)
        window.navigationBarColor = Color.rgb(8, 13, 25)
        createUi()
        addLog("Spark-Droid iniciado · " + TITLE_ID + " · perfil " + VERSION)
        addLog("Motor nx2Arm pendiente: esta versión solo registra selecciones.")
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
        body.addView(card("PERFIL", "Title ID: " + TITLE_ID + "\nVersión de referencia: " + VERSION + "\nObjetivo 60 FPS (no garantizados)"))
        status = label("Estado: esperando archivos", 14, Color.YELLOW, true)
        body.addView(status)
        body.addView(section("ARCHIVOS DEL JUEGO"))
        baseLabel = label("Juego base: no seleccionado", 14, Color.LTGRAY); body.addView(baseLabel)
        body.addView(button("Seleccionar NSP / XCI base") { pick(BASE) })
        updateLabel = label("Actualización: no seleccionada", 14, Color.LTGRAY); body.addView(updateLabel)
        body.addView(button("Seleccionar actualización") { pick(UPDATE) })
        dlcLabel = label("DLC: ninguno seleccionado", 14, Color.LTGRAY); body.addView(dlcLabel)
        body.addView(button("Añadir DLC") { pick(DLC) })
        body.addView(button("Seleccionar carpeta del juego") { pickFolder() })
        body.addView(section("VALIDACIÓN"))
        body.addView(label("La base registra los archivos elegidos, pero aún no inspecciona metadatos internos ni recopila contenido. La detección real de Title ID, versión y DLC requiere integrar el inspector y motor compatibles.", 13, Color.LTGRAY))
        body.addView(button("Comprobar selección") { validate() })
        body.addView(button("Preparar / Jugar · motor pendiente") {
            status.text = "Estado: motor no integrado"
            addLog("Inicio bloqueado: falta integrar y validar nx2Arm.")
        })
        body.addView(section("REGISTRO"))
        log = label("", 12, Color.rgb(190, 205, 225)); body.addView(log)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
    }

    private fun pick(kind: Int) {
        val title = when (kind) {
            BASE -> "Seleccionar dump propio del juego base"
            UPDATE -> "Seleccionar archivo propio de actualización"
            else -> "Seleccionar archivo propio de DLC"
        }
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "*/*"
            putExtra(Intent.EXTRA_TITLE, title)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)
        }
        startActivityForResult(i, kind)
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
        if (resultCode != RESULT_OK || data?.data == null) return
        val uri = data.data!!
        try { contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION) } catch (_: Exception) {}
        when (requestCode) {
            BASE -> { base = uri; baseLabel.text = "Juego base: " + name(uri); addLog("Base seleccionada: " + name(uri)) }
            UPDATE -> { update = uri; updateLabel.text = "Actualización: " + name(uri); addLog("Update seleccionada: " + name(uri)) }
            DLC -> { dlcs.add(uri); dlcLabel.text = "DLC seleccionados: " + dlcs.size; addLog("DLC añadido: " + name(uri)) }
            FOLDER -> addLog("Carpeta seleccionada: " + uri.toString())
        }
        status.text = "Estado: selección registrada; metadatos sin verificar"
    }

    private fun validate() {
        if (base == null) {
            status.text = "Estado: falta el juego base"
            addLog("Validación: selecciona primero el juego base.")
            return
        }
        status.text = "Estado: selección registrada; identidad pendiente"
        addLog("Resumen: base=" + name(base!!) + "; update=" + (update?.let { name(it) } ?: "no seleccionada") + "; DLC=" + dlcs.size)
        addLog("No se declara compatibilidad hasta inspeccionar el contenido.")
    }

    private fun name(uri: Uri): String {
        var result = uri.lastPathSegment ?: "archivo"
        contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use {
            if (it.moveToFirst()) result = it.getString(0) ?: result
        }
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
