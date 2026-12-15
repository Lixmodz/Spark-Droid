#!/usr/bin/env python3
"""Apply the Spark-Droid portrait launcher overlay to the pinned nx2arm Android host.

This deliberately keeps nx2arm's namespace, application graph, services, Hilt setup and
landscape game Activity intact. It changes only the app label/launcher entry point and
adds a portrait front page that hands off to the existing host library.
"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "third_party" / "nx2arm" / "android" / "app" / "src" / "main"
MANIFEST = HOST / "AndroidManifest.xml"
STRINGS = HOST / "res" / "values" / "strings.xml"
BUILD = ROOT / "third_party" / "nx2arm" / "android" / "app" / "build.gradle.kts"
SOURCE = HOST / "java" / "com" / "nx" / "android" / "SparkLauncherActivity.kt"
PORT_SERVICE = HOST / "java" / "com" / "nx" / "android" / "PortService.kt"
EXPORT_SERVICE = HOST / "java" / "com" / "nx" / "android" / "ExportService.kt"
ENV_SOURCE = HOST / "java" / "com" / "nx" / "android" / "data" / "Env.kt"
ENV_BUILD_SOURCE = HOST / "java" / "com" / "nx" / "android" / "appstate" / "EnvBuildState.kt"
if not ENV_SOURCE.is_file():
    raise SystemExit("[spark-overlay] ERROR: upstream environment implementation is missing")
env_source = ENV_SOURCE.read_text(encoding="utf-8")
env_source, stamp_count = re.subn(
    r'if \(want\.isEmpty\(\)\) return',
    'if (want.isEmpty()) throw IOException("El APK no incluye el payload del Runtime (payload-stamp). Descarga la compilación full-payload.")',
    env_source,
    count=1,
)
if stamp_count != 1:
    raise SystemExit("[spark-overlay] ERROR: could not add the missing-runtime-payload diagnostic")
ENV_SOURCE.write_text(env_source, encoding="utf-8")

if "import java.util.concurrent.TimeUnit" not in env_source:
    env_source = env_source.replace(
        "import java.util.zip.GZIPInputStream",
        "import java.util.zip.GZIPInputStream\nimport java.util.concurrent.TimeUnit",
        1,
    )
env_source, check_count = re.subn(
    r'    private fun check\(\) \{[\s\S]*?\n    \}\n\n    /\*\* What the check said',
    '''    private fun check() {
        val p = startGuest(listOf("-c", "import sys, lz4.block, capstone, os; " +
                "print('guest ok', sys.version.split()[0], 'storage', 'yes' if os.access('/sdcard', os.R_OK) else 'no')"))
        val output = StringBuilder()
        val reader = Thread {
            runCatching {
                p.inputStream.bufferedReader().useLines { lines ->
                    lines.forEach { line -> output.append(line).append(System.lineSeparator()) }
                }
            }
        }.apply { isDaemon = true; start() }
        if (!p.waitFor(90, TimeUnit.SECONDS)) {
            p.destroyForcibly()
            reader.join(1500)
            throw IOException("La verificación del Runtime superó 90 segundos. Revisa el espacio libre y vuelve a intentarlo.")
        }
        reader.join(1500)
        val message = output.toString().trim()
        if (p.exitValue() != 0 || !message.contains("guest ok")) {
            Log.e(TAG, "the guest does not run (exit ${p.exitValue()}): ${message.take(400)}")
            throw IOException("El Runtime no superó la verificación (código ${p.exitValue()}): ${message.take(400)}")
        }
        lastCheck = message
        Log.i(TAG, "check: $message")
    }

    /** What the check said''',
    env_source,
    count=1,
)
if check_count != 1:
    raise SystemExit("[spark-overlay] ERROR: could not add the Runtime verification timeout")

# The interpreter patcher and globalization helper also launch guest processes. Bound those
# waits as well, otherwise the dialog can remain on "Instalando..." after extraction reached 99%.
env_source, patch_wait_count = re.subn(
    r'                val code = p\.waitFor\(\)\n                val tail = log\.readText\(\)',
    '''                if (!p.waitFor(120, TimeUnit.SECONDS)) {
                    p.destroyForcibly()
                    throw IOException("La preparación de intérpretes superó 120 segundos en ${t.name}.")
                }
                val code = p.exitValue()
                val tail = log.readText()''',
    env_source,
    count=1,
)
if patch_wait_count != 1:
    raise SystemExit("[spark-overlay] ERROR: could not add the interpreter-patching timeout")

env_source, globalization_count = re.subn(
    r'    private fun fixGlobalization\(\) \{[\s\S]*?\n    \}\n\n    /\*\*',
    """    private fun fixGlobalization() {
        val script = File(tool, "tools/fix_globalization.py")
        val sdk = File(tool, "toolchain/dotnet")
        if (!script.exists() || !sdk.isDirectory) return
        try {
            val p = startGuest(listOf(script.absolutePath, sdk.absolutePath))
            val output = StringBuilder()
            val reader = Thread {
                runCatching {
                    p.inputStream.bufferedReader().useLines { lines ->
                        lines.forEach { line -> output.append(line).append(System.lineSeparator()) }
                    }
                }
            }.apply { isDaemon = true; start() }
            if (!p.waitFor(120, TimeUnit.SECONDS)) {
                p.destroyForcibly()
                reader.join(1000)
                throw IOException("La configuración de .NET superó 120 segundos.")
            }
            reader.join(1500)
            Log.i(TAG, "globalization: ${output.toString().trim()}")
        } catch (e: Exception) {
            Log.e(TAG, "globalization: ${e.message}")
        }
    }

    /**""",
    env_source,
    count=1,
)
if globalization_count != 1:
    raise SystemExit("[spark-overlay] ERROR: could not add the globalization timeout")
ENV_SOURCE.write_text(env_source, encoding="utf-8")

if not ENV_BUILD_SOURCE.is_file():
    raise SystemExit("[spark-overlay] ERROR: nx2arm environment build state is missing")
env_build_source = ENV_BUILD_SOURCE.read_text(encoding="utf-8")
# Make Runtime installation a bounded, observable state transition. The upstream UI used
# a background thread but could leave running=true if a process check stalled or failed
# outside the normal Exception path; Spark-Droid must always publish a terminal state.
start_pattern = r'    fun start\(reason: String\) \{[\s\S]*?\n    \}\n\n    /\*\* The build is called again after a failure \*/'
start_replacement = """    @Synchronized
    fun start(reason: String) {
        if (running) return
        running = true
        progress = 0
        error = ""
        envCheck.preparing = true
        Log.i(TAG, "the environment's build starts ($reason)")
        thread(name = "env-build") {
            var failure: Throwable? = null
            try {
                env.rebuild { p ->
                    // 100% is reserved for the successful post-extraction validation below.
                    post { progress = p.coerceIn(0, 99) }
                }
                if (!env.ready) {
                    throw IllegalStateException("La extracción terminó, pero faltan componentes esenciales del Runtime.")
                }
                if (env.lastCheck.isBlank()) {
                    throw IllegalStateException("El Runtime no confirmó la prueba de Python y sus bibliotecas.")
                }
            } catch (t: Throwable) {
                failure = t
                Log.e(TAG, "the environment could not be built: ${t.message}", t)
            } finally {
                post {
                    running = false
                    if (failure == null) {
                        progress = 100
                        error = ""
                    } else {
                        progress = 0
                        error = failure?.message ?: failure?.javaClass?.simpleName ?: "Error desconocido al instalar el Runtime."
                    }
                    envCheck.preparing = false
                    envCheck.refresh()
                }
            }
        }
    }

    /** The build is called again after a failure */"""
env_build_source, start_count = re.subn(
    start_pattern,
    start_replacement,
    env_build_source,
    count=1,
)
if start_count != 1:
    raise SystemExit("[spark-overlay] ERROR: could not install the bounded Runtime state machine; pattern mismatch")
ENV_BUILD_SOURCE.write_text(env_build_source, encoding="utf-8")

def fail(message: str) -> None:
    print(f"[spark-overlay] ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)

if not MANIFEST.is_file() or not STRINGS.is_file() or not BUILD.is_file():
    fail("nx2arm host files are missing; initialize the pinned submodule first")

# Keep the single installed package identity requested for Spark-Droid. The Kotlin namespace
# remains com.nx.android because upstream source packages and generated R references use it.
build_gradle = BUILD.read_text(encoding="utf-8")
app_id_pattern = r'applicationId\s*=\s*"com\.nx\.arm"'
if not re.search(app_id_pattern, build_gradle):
    if 'applicationId = "com.lixmodz.sparkdroid"' not in build_gradle:
        fail("upstream applicationId changed; review package migration before building")
else:
    build_gradle, count = re.subn(app_id_pattern, 'applicationId = "com.lixmodz.sparkdroid"', build_gradle, count=1)
    if count != 1:
        fail("could not safely change the Android applicationId")
    BUILD.write_text(build_gradle, encoding="utf-8")

manifest = MANIFEST.read_text(encoding="utf-8")
strings = STRINGS.read_text(encoding="utf-8")

if 'android:name=".SparkLauncherActivity"' not in manifest:
    activity = re.search(
        r'(<activity\s+android:name="\.MainActivity"[^>]*>)([\s\S]*?)(</activity>)',
        manifest,
    )
    if not activity:
        fail("could not locate the upstream MainActivity declaration")
    body = activity.group(2)
    launcher_filter = re.compile(
        r'\s*<intent-filter>\s*<action android:name="android.intent.action.MAIN"\s*/>\s*'
        r'<category android:name="android.intent.category.LAUNCHER"\s*/>\s*</intent-filter>',
        re.MULTILINE,
    )
    updated_body, count = launcher_filter.subn("", body, count=1)
    if count != 1:
        fail("could not safely move the launcher intent away from MainActivity")
    manifest = manifest[:activity.start(2)] + updated_body + manifest[activity.end(2):]
    launcher = '''
        <!-- Spark-Droid owns the portrait entry screen; the upstream game Activity stays landscape. -->
        <activity
            android:name=".SparkLauncherActivity"
            android:screenOrientation="portrait"
            android:launchMode="singleTop"
            android:exported="true"
            android:label="@string/app_name">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
'''
    manifest = manifest.replace("</application>", launcher + "    </application>", 1)
    MANIFEST.write_text(manifest, encoding="utf-8")

if not re.search(r'<string name="app_name"[^>]*>.*?</string>', strings, re.DOTALL):
    fail("could not locate app_name in upstream strings.xml")
strings = re.sub(
    r'(<string name="app_name"[^>]*>).*?(</string>)',
    r'\1Spark-Droid\2',
    strings,
    count=1,
    flags=re.DOTALL,
)
STRINGS.write_text(strings, encoding="utf-8")

SOURCE.parent.mkdir(parents=True, exist_ok=True)
SOURCE.write_text("""package com.nx.android

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Build
import androidx.activity.ComponentActivity
import java.io.File
import java.util.concurrent.TimeUnit
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.TextButton
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.lifecycleScope
import com.nx.android.appstate.EnvBuildState
import com.nx.android.appstate.LibraryState
import com.nx.android.appstate.PortState
import com.nx.android.domain.porting.PortPhase
import com.nx.android.data.PrefsStore
import com.nx.android.domain.GameInspector
import com.nx.android.domain.GameRead
import com.nx.android.domain.environment.EnvironmentSetup
import com.nx.android.domain.environment.GuestProcessLauncher
import com.nx.android.domain.drivers.DriverRepository
import dagger.hilt.android.AndroidEntryPoint
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeout
import kotlinx.coroutines.flow.first
import androidx.compose.runtime.snapshotFlow
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin
import javax.inject.Inject

/** Portrait Spark-Droid screen with SAF staging and the real upstream porter inspector. */
@AndroidEntryPoint
class SparkLauncherActivity : ComponentActivity() {
    @Inject lateinit var gameInspector: GameInspector
    @Inject lateinit var prefs: PrefsStore
    @Inject lateinit var environmentSetup: EnvironmentSetup
    @Inject lateinit var envBuild: EnvBuildState
    @Inject lateinit var portState: PortState
    @Inject lateinit var libraryState: LibraryState
    @Inject lateinit var guestLauncher: GuestProcessLauncher
    @Inject lateinit var driverRepository: DriverRepository

    private var keysStatus by mutableStateOf("No se ha importado prod.keys.")
    private var driverStatus by mutableStateOf("No se ha importado un driver personalizado.")
    private var activeDriverLabel by mutableStateOf("Buscando driver Vulkan…")
    private var hardwareStatus by mutableStateOf("Analizando CPU y Vulkan…")
    private var status by mutableStateOf("Selecciona la carpeta que contiene tus archivos NSP/XCI.")
    private var selectedFolder by mutableStateOf<Uri?>(null)
    private var report by mutableStateOf("Todavía no se ha inspeccionado ningún archivo.")
    private var settingsOpen by mutableStateOf(false)
    private var preparationElapsed by mutableStateOf("Aún no se ha preparado el juego.")
    private var stagedGameFile by mutableStateOf<File?>(null)
    private var canPortGame by mutableStateOf(false)
    private var experimentalPort by mutableStateOf(false)
    private var isPorting by mutableStateOf(false)

    companion object {
        private const val TITLE_ID = "010035F022078000"
        private const val PREFS = "spark_launcher"
        private const val TREE_URI = "game_tree_uri"
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val folderPrefs = getSharedPreferences(PREFS, MODE_PRIVATE)
        selectedFolder = folderPrefs.getString(TREE_URI, null)?.let(Uri::parse)
        hardwareStatus = detectHardwareProfile()
        keysStatus = if (prefs.keys.isNotBlank() && File(prefs.keys).isFile) {
            "prod.keys ya está guardado y configurado."
        } else {
            "No se ha importado prod.keys."
        }
        // First install and updates: explicitly build when the environment is absent.
        if (!environmentSetup.ready) {
            envBuild.start("instalación inicial automática de Spark-Droid")
        } else {
            envBuild.startIfNeeded()
        }
        lifecycleScope.launch(Dispatchers.IO) {
            runCatching { driverRepository.ensureShipped() }
            runCatching { driverRepository.refresh() }.onSuccess { list -> runOnUiThread {
                activeDriverLabel = list.firstOrNull { it.shipped }?.label
                    ?: list.firstOrNull()?.label ?: "No hay driver instalado"
            } }
        }
        setContent {
            val keysPicker = rememberLauncherForActivityResult(
                contract = ActivityResultContracts.OpenDocument()
            ) { uri -> if (uri != null) importProdKeys(uri) }
            val driverPicker = rememberLauncherForActivityResult(
                contract = ActivityResultContracts.OpenDocument()
            ) { uri -> if (uri != null) importVulkanDriver(uri) }
            val folderPicker = rememberLauncherForActivityResult(
                contract = ActivityResultContracts.OpenDocumentTree()
            ) { uri ->
                if (uri != null) {
                    val flags = Intent.FLAG_GRANT_READ_URI_PERMISSION or
                        Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                    runCatching { contentResolver.takePersistableUriPermission(uri, flags) }
                    selectedFolder = uri
                    folderPrefs.edit().putString(TREE_URI, uri.toString()).apply()
                    status = "Carpeta seleccionada. Detectando Sparking! ZERO automáticamente…"
                    report = "Analizando archivos y actualizaciones de la carpeta."
                    stagedGameFile = null
                    canPortGame = false
                    inspectSelectedFolder()
                }
            }

            val sparkColors = darkColorScheme(
                primary = Color(0xFFFF8A24),
                onPrimary = Color(0xFF1A0B05),
                secondary = Color(0xFF42C8FF),
                onSecondary = Color(0xFF00131D),
                background = Color(0xFF070D18),
                surface = Color(0xFF111D30),
                onBackground = Color(0xFFF7F4EF),
                onSurface = Color(0xFFF7F4EF)
            )
            MaterialTheme(colorScheme = sparkColors) {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    color = Color(0xFF070D18)
                ) {
                    Column(
                        modifier = Modifier.fillMaxSize()
                            .background(Brush.verticalGradient(listOf(Color(0xFF07101F), Color(0xFF24101A), Color(0xFF07101F))))
                            .verticalScroll(rememberScrollState()).padding(20.dp),
                        verticalArrangement = Arrangement.Top
                    ) {
                        if (settingsOpen) {
                            Text("AJUSTES DE SPARK-DROID", color = Color(0xFFFFB13B), style = MaterialTheme.typography.headlineSmall)
                            Text("Configuración dedicada a Sparking! ZERO", color = Color.White)
                            Spacer(Modifier.height(18.dp))
                            Text("PROD.KEYS", color = Color(0xFF54D5FF), style = MaterialTheme.typography.titleMedium)
                            CloudActionButton(label = if (prefs.keys.isBlank()) "＋  Importar prod.keys" else "✓  Cambiar prod.keys", modifier = Modifier.fillMaxWidth(), onClick = { keysPicker.launch(arrayOf("text/plain", "application/octet-stream", "*/*")) })
                            Text(keysStatus, color = if (prefs.keys.isNotBlank() && File(prefs.keys).isFile) Color(0xFF77E6A2) else Color(0xFFFFC17A))
                            Spacer(Modifier.height(20.dp))
                            Text("DRIVER VULKAN", color = Color(0xFF54D5FF), style = MaterialTheme.typography.titleMedium)
                            CloudActionButton(label = "＋  Importar driver Vulkan (ZIP / SO)", modifier = Modifier.fillMaxWidth(), onClick = { driverPicker.launch(arrayOf("application/zip", "application/octet-stream", "*/*")) })
                            Text("Driver activo: $activeDriverLabel", color = Color(0xFF77E6A2))
                            Text(driverStatus, color = Color(0xFFFFC17A))
                            Spacer(Modifier.height(16.dp))
                            Text("DISPOSITIVO", color = Color(0xFF54D5FF), style = MaterialTheme.typography.titleMedium)
                            Text(hardwareStatus, color = Color(0xFFD5E6F5), style = MaterialTheme.typography.bodySmall)
                            Spacer(Modifier.height(22.dp))
                            CloudActionButton(label = "←  Volver al inicio", modifier = Modifier.fillMaxWidth(), onClick = { settingsOpen = false })
                        } else {
                            Box(modifier = Modifier.fillMaxWidth().height(286.dp).clip(androidx.compose.foundation.shape.RoundedCornerShape(24.dp))) {
                                Image(painter = painterResource(R.drawable.spark_droid_hero), contentDescription = "Sparking ZERO", modifier = Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
                                Box(modifier = Modifier.fillMaxSize().background(Brush.verticalGradient(listOf(Color.Transparent, Color(0xCC070D18), Color(0xFF070D18)))))
                                Column(modifier = Modifier.align(Alignment.BottomStart).padding(16.dp)) {
                                    Text("SPARK-DROID", color = Color(0xFFFFB13B), style = MaterialTheme.typography.headlineLarge)
                                    Text("DRAGON BALL: Sparking! ZERO", color = Color.White, style = MaterialTheme.typography.titleLarge)
                                    Text("LAUNCHER ANDROID · VULKAN", color = Color(0xFFFFD39A), style = MaterialTheme.typography.labelMedium)
                                }
                            }
                            Spacer(Modifier.height(18.dp))
                            Text("JUEGO", color = Color(0xFFFF9A32), style = MaterialTheme.typography.titleMedium)
                            CloudActionButton(label = if (selectedFolder == null) "＋  Seleccionar carpeta Game" else "✓  Cambiar carpeta Game", modifier = Modifier.fillMaxWidth(), onClick = { folderPicker.launch(selectedFolder) })
                            Text(selectedFolder?.toString() ?: "Ninguna carpeta del juego seleccionada")
                            Spacer(Modifier.height(12.dp))
                            CloudActionButton(label = if (isPorting) "Preparando Sparking! ZERO…" else "Preparar juego", enabled = selectedFolder != null && environmentSetup.ready && !isPorting, modifier = Modifier.fillMaxWidth(), onClick = { inspectSelectedFolder() })
                            Spacer(Modifier.height(8.dp))
                            CloudActionButton(label = if (isPorting) "Preparando Sparking! ZERO…" else "Continuar preparación", enabled = canPortGame && stagedGameFile != null && environmentSetup.ready && !isPorting, modifier = Modifier.fillMaxWidth(), onClick = { prepareGameWithNx2arm() })
                            if (isPorting) {
                                Spacer(Modifier.height(8.dp))
                                Text(
                                    if (portState.stageName.isNotBlank()) "Etapa ${portState.stageOf}/${portState.stages}: ${portState.stageName}"
                                    else "Iniciando el motor nx2arm…",
                                    color = Color(0xFF54D5FF)
                                )
                                LinearProgressIndicator(progress = portState.progress.coerceIn(0f, 1f), modifier = Modifier.fillMaxWidth())
                            }
                            Spacer(Modifier.height(16.dp))
                            Text("PREPARACIÓN", color = Color(0xFFFF9A32), style = MaterialTheme.typography.titleMedium)
                            Text(status, color = Color.White)
                            Text("Tiempo transcurrido: $preparationElapsed", color = Color(0xFF54D5FF))
                            if (isPorting) { Spacer(Modifier.height(8.dp)); LinearProgressIndicator(modifier = Modifier.fillMaxWidth()) }
                            Spacer(Modifier.height(12.dp))
                            Text("DETALLES Y REGISTRO", color = Color(0xFF54D5FF), style = MaterialTheme.typography.titleMedium)
                            Text(report, color = Color(0xFFD5E6F5), style = MaterialTheme.typography.bodySmall)
                            Spacer(Modifier.height(16.dp))
                            CloudActionButton(label = "⚙  Ajustes: prod.keys y driver", modifier = Modifier.fillMaxWidth(), onClick = { settingsOpen = true })
                        }
                    }
                }
                if (!environmentSetup.ready || envBuild.running || envBuild.error.isNotBlank()) {
                    AlertDialog(
                        onDismissRequest = { },
                        title = { Text("Instalación del Runtime") },
                        text = {
                            Column {
                                Text(
                                    when {
                                        envBuild.error.isNotBlank() -> "No se pudo preparar el Runtime. Revisa el error y vuelve a intentarlo."
                                        envBuild.running && envBuild.progress >= 99 -> "Extracción terminada. Verificando que Python y las bibliotecas del Runtime funcionen…"
                                         envBuild.running -> "Instalando los componentes de nx2arm. El porcentaje refleja la extracción real del paquete."
                                        else -> "El Runtime todavía no está listo. Pulsa instalar para preparar los componentes incluidos en la aplicación."
                                    }
                                )
                                if (envBuild.running) {
                                    Spacer(Modifier.height(12.dp))
                                    LinearProgressIndicator(
                                        progress = envBuild.progress.coerceIn(0, 100) / 100f,
                                        modifier = Modifier.fillMaxWidth()
                                    )
                                    Text("${envBuild.progress.coerceIn(0, 100)}%", modifier = Modifier.padding(top = 6.dp))
                                }
                                if (envBuild.error.isNotBlank()) {
                                    Spacer(Modifier.height(8.dp))
                                    Text(envBuild.error)
                                }
                            }
                        },
                        confirmButton = {
                            when {
                                envBuild.error.isNotBlank() -> TextButton(onClick = { envBuild.retry() }) { Text("Reintentar") }
                                !envBuild.running && !environmentSetup.ready -> TextButton(
                                    onClick = { envBuild.start("instalación inicial de Spark-Droid") }
                                ) { Text("Instalar Runtime") }
                                else -> TextButton(onClick = { }, enabled = false) { Text("Instalando…") }
                            }
                        }
                    )
                }
            }
        }
    }

    private fun detectHardwareProfile(): String {
        val soc = Build.SOC_MODEL.takeIf { it.isNotBlank() } ?: Build.HARDWARE
        val abis = Build.SUPPORTED_ABIS.joinToString(", ")
        val cores = Runtime.getRuntime().availableProcessors()
        val vulkan = packageManager.systemAvailableFeatures
            .firstOrNull { it.name == "android.hardware.vulkan.version" }?.version
        val vulkanText = if (vulkan != null && vulkan > 0) {
            val major = vulkan shr 22
            val minor = (vulkan shr 12) and 0x3ff
            val patch = vulkan and 0xfff
            "$major.$minor.$patch"
        } else {
            "No anunciado por Android"
        }
        val socLabel = when {
            soc.contains("SM8750", ignoreCase = true) || soc.contains("8 Elite", ignoreCase = true) ->
                "Snapdragon 8 Elite detectado"
            soc.isNotBlank() -> "SoC: $soc"
            else -> "SoC no identificado"
        }
        return listOf(
            socLabel,
            "CPU: $cores procesadores lógicos · ABI: $abis",
            "Vulkan: $vulkanText",
            "GPU: se comprobará mediante el runtime/driver; Android no expone siempre el nombre Adreno."
        ).joinToString(System.lineSeparator())
    }

    private fun importProdKeys(uri: Uri) {
        lifecycleScope.launch {
            keysStatus = "Importando prod.keys…"
            try {
                val saved = withContext(Dispatchers.IO) {
                    val dir = File(filesDir, "spark-droid-config").apply { mkdirs() }
                    val target = File(dir, "prod.keys")
                    val temp = File(dir, "prod.keys.tmp")
                    contentResolver.openInputStream(uri)?.use { input ->
                        temp.outputStream().use { output -> input.copyTo(output) }
                    } ?: error("No se pudo abrir el archivo seleccionado.")
                    require(temp.isFile && temp.length() > 0L) { "El archivo está vacío." }
                    require(temp.length() <= 5L * 1024 * 1024) { "El archivo supera el límite de 5 MB." }
                    require(temp.readText(Charsets.UTF_8).lineSequence().any { it.contains("=") }) {
                        "El archivo no parece tener el formato de texto prod.keys."
                    }
                    if (target.exists()) target.delete()
                    check(temp.renameTo(target)) { "No se pudo guardar prod.keys en el almacenamiento privado." }
                    target
                }
                prefs.writeKeys(saved.absolutePath)
                keysStatus = "prod.keys guardado y seleccionado."
            } catch (error: Exception) {
                keysStatus = "Error al importar prod.keys: " + (error.message ?: error.javaClass.simpleName)
            }
        }
    }

    private fun importVulkanDriver(uri: Uri) {
        lifecycleScope.launch {
            driverStatus = "Importando driver Vulkan…"
            try {
                val staged = withContext(Dispatchers.IO) {
                    val name = (uri.lastPathSegment ?: "driver.zip").substringAfterLast('/').substringAfterLast(':')
                    val ext = name.substringAfterLast('.', "").lowercase()
                    require(ext == "zip" || ext == "so") {
                        "Selecciona un paquete de driver .zip o una biblioteca .so."
                    }
                    val target = File(cacheDir, "spark-driver-import." + ext)
                    contentResolver.openInputStream(uri)?.use { input ->
                        target.outputStream().use { output -> input.copyTo(output) }
                    } ?: error("No se pudo abrir el driver seleccionado.")
                    require(target.length() > 0L) { "El archivo del driver está vacío." }
                    target
                }
                val result = withContext(Dispatchers.IO) { driverRepository.install(staged) }
                result.fold(
                    onSuccess = { driver ->
                        activeDriverLabel = driver.label
                        driverStatus = "Driver importado: " + driver.library.name
                    },
                    onFailure = { error ->
                        driverStatus = "No se pudo importar el driver: " + (error.message ?: error.javaClass.simpleName)
                    }
                )
                staged.delete()
            } catch (error: Exception) {
                driverStatus = "Error al importar driver Vulkan: " + (error.message ?: error.javaClass.simpleName)
            }
        }
    }

    private fun prepareGameWithNx2arm() {
        val game = stagedGameFile ?: return
        if (!canPortGame || !environmentSetup.ready || isPorting) return
        if (prefs.keys.isBlank() || !File(prefs.keys).isFile) {
            status = "Falta importar prod.keys desde Ajustes."
            report = "El motor no puede preparar el juego sin un archivo prod.keys válido."
            return
        }
        lifecycleScope.launch {
            isPorting = true
            val startedAt = android.os.SystemClock.elapsedRealtime()
            preparationElapsed = "0 s"
            status = "Iniciando el motor nx2arm integrado en Spark-Droid…"
            report = "Spark-Droid está enviando el juego al servicio interno de nx2arm."
            try {
                PortService.start(
                    this@SparkLauncherActivity,
                    game.absolutePath,
                    prefs.keys,
                    false,
                    false,
                    experimentalPort,
                    -1
                )
                withTimeout(20_000L) {
                    snapshotFlow { portState.phase }.first { it == PortPhase.RUNNING }
                }
                status = "nx2arm está preparando Sparking! ZERO dentro de Spark-Droid…"
                val terminal = withTimeout(6L * 60L * 60L * 1000L) {
                    while (portState.phase == PortPhase.RUNNING) {
                        val liveSeconds = (android.os.SystemClock.elapsedRealtime() - startedAt) / 1000
                        preparationElapsed = "${liveSeconds / 60} min ${liveSeconds % 60} s"
                        val liveLog = portState.log.takeLast(18).joinToString("\\n")
                        report = buildString {
                            appendLine("Etapa ${portState.stageOf}/${portState.stages}: ${portState.stageName}")
                            if (portState.stageStep.isNotBlank()) appendLine("Subproceso: ${portState.stageStep}")
                            if (portState.stageNote.isNotBlank()) appendLine("Actividad: ${portState.stageNote}")
                            if (liveLog.isNotBlank()) appendLine(liveLog)
                        }
                        kotlinx.coroutines.delay(1000)
                    }
                    portState.phase
                }
                val elapsed = (android.os.SystemClock.elapsedRealtime() - startedAt) / 1000
                preparationElapsed = "${elapsed / 60} min ${elapsed % 60} s"
                val output = portState.outPath
                val logTail = portState.log.takeLast(35).joinToString("\\n")
                if (terminal == PortPhase.DONE && output.isNotBlank() && File(output).exists()) {
                    libraryState.rescan()
                    status = "¡Sparking! ZERO está preparado y añadido automáticamente a Spark-Droid!"
                    report = buildString {
                        appendLine("Estado: preparación completada.")
                        appendLine("Paquete generado: $output")
                        appendLine("Tiempo total: $preparationElapsed")
                        if (logTail.isNotBlank()) appendLine(logTail)
                    }
                } else {
                    status = when (terminal) {
                        PortPhase.CANCELLED -> "La preparación fue cancelada."
                        PortPhase.INTERRUPTED -> "La preparación se interrumpió."
                        else -> "nx2arm no generó un paquete válido."
                    }
                    report = buildString {
                        appendLine("Estado: $terminal")
                        if (output.isNotBlank()) appendLine("Salida informada: $output")
                        if (logTail.isNotBlank()) appendLine(logTail)
                    }
                }
            } catch (error: Exception) {
                status = "No se pudo completar la preparación desde Spark-Droid."
                report = (error.message ?: error.javaClass.simpleName) +
                    "\\nComprueba el Runtime, prod.keys y el registro del motor."
            } finally {
                val elapsed = (android.os.SystemClock.elapsedRealtime() - startedAt) / 1000
                preparationElapsed = "${elapsed / 60} min ${elapsed % 60} s"
                isPorting = false
            }
        }
    }

    private fun inspectSelectedFolder() {
        val tree = selectedFolder ?: return
        lifecycleScope.launch {
            status = "Buscando archivos NSP/XCI en la carpeta…"
            report = "Preparando copia privada para el inspector."
            try {
                val staged = withContext(Dispatchers.IO) {
                    SparkGameStager.stage(this@SparkLauncherActivity, tree) { done, total ->
                        runOnUiThread {
                            status = if (total > 0L) {
                                "Copiando archivos: ${done / (1024 * 1024)} / ${total / (1024 * 1024)} MB"
                            } else {
                                "Copiando archivos: ${done / (1024 * 1024)} MB"
                            }
                        }
                    }
                }
                stagedGameFile = staged
                canPortGame = false
                status = "Archivos preparados. Ejecutando inspector nx2arm…"
                when (val result = gameInspector.inspect(staged.absolutePath, prefs.keys, "")) {
                    is GameRead.Failed -> {
                        status = when (result.kind) {
                            GameRead.Kind.ENV_NOT_READY -> "El entorno nx2arm todavía no está preparado."
                            GameRead.Kind.TIMEOUT -> "El inspector superó el tiempo límite."
                            GameRead.Kind.NO_ANSWER -> "El inspector no devolvió un resultado."
                            else -> "El inspector encontró un problema."
                        }
                        canPortGame = false
                        report = result.message.ifBlank { "No se recibió información del porter." }
                    }
                    is GameRead.Report -> {
                        val info = result.info
                        val matches = info.titleId.equals(TITLE_ID, ignoreCase = true)
                        experimentalPort = !info.supported && info.experimental
                        canPortGame = matches && (info.supported || info.experimental)
                        status = if (matches) "Title ID confirmado: coincide con Sparking! ZERO."
                            else "El contenido inspeccionado no coincide con el Title ID esperado."
                        report = buildString {
                            appendLine("Nombre: ${info.name.ifBlank { "No identificado" }}")
                            appendLine("Title ID detectado: ${info.titleId.ifBlank { "No disponible" }}")
                            appendLine("Perfil Android: ${info.status}")
                            appendLine("Compatible según perfil: ${info.supported}")
                            appendLine("Experimental: ${info.experimental}")
                            appendLine("Versión de paquete: ${info.packVersion.ifBlank { "No disponible" }}")
                            appendLine("Actualizaciones encontradas: ${info.updates.size}")
                            info.updates.forEach { appendLine("  • ${it.version} · ${it.name}") }
                            appendLine("DLC encontrados: ${info.dlc.size}")
                            if (info.reason.isNotBlank()) appendLine("Motivo: ${info.reason}")
                            if (!matches) appendLine("La ejecución queda bloqueada por discrepancia de identidad.")
                        }
                    }
                }
            } catch (error: Exception) {
                canPortGame = false
                status = "No se pudo preparar o inspeccionar la carpeta."
                report = error.message ?: error.javaClass.simpleName
            }
        }
    }
}

@androidx.compose.runtime.Composable
private fun CloudActionButton(
    label: String,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    onClick: () -> Unit
) {
    val burst = remember { Animatable(1f) }
    val scope = rememberCoroutineScope()
    Box(
        modifier = modifier.height(62.dp).clickable(enabled = enabled) {
            scope.launch {
                burst.snapTo(0f)
                burst.animateTo(1f, animationSpec = tween(520))
            }
            onClick()
        },
        contentAlignment = Alignment.Center
    ) {
        Canvas(Modifier.fillMaxSize()) {
            val cloud = Color(0xFF172D4B).copy(alpha = if (enabled) 1f else 0.48f)
            val w = size.width
            val h = size.height
            val corner = CornerRadius(22.dp.toPx(), 22.dp.toPx())
            drawRoundRect(cloud, Offset(w * 0.07f, h * 0.34f), Size(w * 0.86f, h * 0.56f), corner)
            drawCircle(cloud, h * 0.28f, Offset(w * 0.28f, h * 0.38f))
            drawCircle(cloud, h * 0.36f, Offset(w * 0.50f, h * 0.29f))
            drawCircle(cloud, h * 0.28f, Offset(w * 0.72f, h * 0.38f))
            drawRoundRect(
                Color(0xFF56D7FF).copy(alpha = if (enabled) 0.72f else 0.25f),
                Offset(w * 0.07f, h * 0.34f), Size(w * 0.86f, h * 0.56f),
                corner, style = Stroke(width = 1.4.dp.toPx())
            )
            val progress = burst.value
            if (progress < 1f && enabled) {
                val cx = w / 2f
                val cy = h / 2f
                val inner = 8.dp.toPx() + progress * 15.dp.toPx()
                repeat(18) { index ->
                    val angle = 2.0 * PI * index / 18.0
                    val outer = inner + (18.dp.toPx() * (1f - progress)) * if (index % 2 == 0) 1f else 0.68f
                    drawLine(
                        Color(0xFFFFD21F).copy(alpha = 1f - progress),
                        Offset(cx + cos(angle).toFloat() * inner, cy + sin(angle).toFloat() * inner),
                        Offset(cx + cos(angle).toFloat() * outer, cy + sin(angle).toFloat() * outer),
                        strokeWidth = (3.dp.toPx() * (1f - progress)).coerceAtLeast(0.5f)
                    )
                }
                drawCircle(Color(0xFFFFE45C).copy(alpha = 0.75f * (1f - progress)),
                    10.dp.toPx() * (1f - progress), Offset(cx, cy))
            }
        }
        Text(label, color = Color.White.copy(alpha = if (enabled) 1f else 0.55f),
            fontSize = 15.sp, style = MaterialTheme.typography.labelLarge)
    }
}

""", encoding="utf-8")
# Create a lightweight vector key-art backdrop for the portrait launcher.
hero_dir = HOST / "res" / "drawable"
hero_dir.mkdir(parents=True, exist_ok=True)
(hero_dir / "spark_droid_hero.xml").write_text("""<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="360dp" android:height="520dp"
    android:viewportWidth="360" android:viewportHeight="520">
    <path android:fillColor="#070D18" android:pathData="M0,0h360v520h-360z"/>
    <path android:fillColor="#30210B" android:fillAlpha="0.9" android:pathData="M0,0h180l-60,210L0,360z"/>
    <path android:fillColor="#082B54" android:fillAlpha="0.9" android:pathData="M360,0H180l60,210L360,360z"/>
    <path android:fillColor="#FFB21A" android:fillAlpha="0.7" android:pathData="M0,70L155,240L0,190z M0,230L170,300L0,300z M35,0L170,210L90,170z"/>
    <path android:fillColor="#36BFFF" android:fillAlpha="0.7" android:pathData="M360,70L205,240L360,190z M360,230L190,300L360,300z M325,0L190,210L270,170z"/>
    <path android:fillColor="#FFC52B" android:fillAlpha="0.28" android:pathData="M-20,300L180,180L90,520H0z"/>
    <path android:fillColor="#31BFFF" android:fillAlpha="0.28" android:pathData="M380,300L180,180L270,520H360z"/>
    <path android:fillColor="#F9A51A" android:fillAlpha="0.85" android:pathData="M48,270l28,-45 20,20 30,-56 10,52 34,25 -26,26 18,45 -44,-12 -30,42 -8,-48 -42,-12z"/>
    <path android:fillColor="#2A9FEA" android:fillAlpha="0.85" android:pathData="M312,270l-28,-45 -20,20 -30,-56 -10,52 -34,25 26,26 -18,45 44,-12 30,42 8,-48 42,-12z"/>
    <path android:fillColor="#171A28" android:pathData="M0,410L360,410V520H0z"/>
    <path android:fillColor="#FFCA48" android:fillAlpha="0.8" android:pathData="M0,390L180,360L90,430H0z"/>
    <path android:fillColor="#48C8FF" android:fillAlpha="0.8" android:pathData="M360,390L180,360L270,430H360z"/>
    <path android:fillColor="#FFFFFF" android:fillAlpha="0.35" android:pathData="M180,0L184,210L176,210z M0,320L180,280L180,286z M360,320L180,280L180,286z"/>
</vector>
""", encoding="utf-8")

# Route foreground-service notification taps to the Spark-Droid portrait screen.
for service_path in (PORT_SERVICE, EXPORT_SERVICE):
    if not service_path.is_file():
        fail(f"upstream notification service is missing: {service_path.name}")
    service = service_path.read_text(encoding="utf-8")
    service = service.replace(
        "Intent(this, MainActivity::class.java)",
        "Intent(this, SparkLauncherActivity::class.java)"
    )
    if service_path == PORT_SERVICE:
        service = service.replace(
            ".putExtra(MainActivity.EXTRA_TAB, 1)",
            '.putExtra("spark_notification_tab", 1)'
        ).replace(
            ".putExtra(MainActivity.EXTRA_BUILD_ID, port.buildId)",
            '.putExtra("spark_build_id", port.buildId)'
        )
    if "Intent(this, MainActivity::class.java)" in service:
        fail(f"notification still targets nx2arm MainActivity in {service_path.name}")
    service_path.write_text(service, encoding="utf-8")

STAGER = HOST / "java" / "com" / "nx" / "android" / "SparkGameStager.kt"
STAGER.write_text("""package com.nx.android

import android.content.Context
import android.net.Uri
import android.provider.DocumentsContract
import java.io.File
import java.io.FileOutputStream

/** SAF folder copier for the single-game launcher. Keeps relative paths and rejects unsafe paths. */
object SparkGameStager {
    private data class Item(val uri: Uri, val relativePath: String)
    private const val MAX_FILES = 500
    private const val MAX_DEPTH = 16

    fun stage(context: Context, tree: Uri, onProgress: (Long, Long) -> Unit): File {
        val items = collect(context, tree)
        require(items.isNotEmpty()) { "No se encontraron archivos NSP, XCI, NSZ o XCZ en la carpeta seleccionada." }
        val total = items.sumOf { sizeOf(context, it.uri) ?: 0L }
        val destination = File(context.filesDir, "spark-droid-source")
        if (destination.exists() && !destination.deleteRecursively()) {
            throw IllegalStateException("No se pudo limpiar la copia anterior.")
        }
        require(destination.mkdirs()) { "No se pudo crear el almacenamiento privado." }
        var copied = 0L
        try {
            val used = mutableSetOf<String>()
            items.forEachIndexed { index, item ->
                val segments = item.relativePath.split('/', '\\\\')
                    .filter { it.isNotBlank() && it != "." && it != ".." }
                    .map { it.replace(Regex("[^A-Za-z0-9._-]"), "_").take(120).ifBlank { "file" } }
                    .toMutableList()
                require(segments.isNotEmpty()) { "Ruta vacía en el proveedor de documentos." }
                var relative = segments.joinToString("/")
                if (!used.add(relative.lowercase())) {
                    val last = segments.last()
                    segments[segments.lastIndex] = "${last.substringBeforeLast('.', last)}_$index.${last.substringAfterLast('.', "nsp")}"
                    relative = segments.joinToString("/")
                    require(used.add(relative.lowercase())) { "Hay nombres de archivo duplicados." }
                }
                val output = File(destination, relative)
                require(output.canonicalPath.startsWith(destination.canonicalPath + File.separator)) {
                    "Ruta de destino no válida."
                }
                output.parentFile?.let { if (!it.exists() && !it.mkdirs()) error("No se pudo crear una subcarpeta.") }
                val input = context.contentResolver.openInputStream(item.uri)
                    ?: error("Android no pudo abrir ${item.relativePath}.")
                input.use { source ->
                    FileOutputStream(output).use { sink ->
                        val buffer = ByteArray(1024 * 1024)
                        while (true) {
                            val n = source.read(buffer)
                            if (n < 0) break
                            sink.write(buffer, 0, n)
                            copied += n
                            onProgress(copied, total)
                        }
                        sink.fd.sync()
                    }
                }
            }
            return destination
        } catch (e: Exception) {
            destination.deleteRecursively()
            throw e
        }
    }

    private fun collect(context: Context, tree: Uri): List<Item> {
        val result = mutableListOf<Item>()
        val visited = mutableSetOf<String>()
        fun visit(parentId: String, depth: Int, prefix: String) {
            require(depth <= MAX_DEPTH) { "La carpeta supera el límite de profundidad ($MAX_DEPTH)." }
            val children = DocumentsContract.buildChildDocumentsUriUsingTree(tree, parentId)
            val columns = arrayOf(
                DocumentsContract.Document.COLUMN_DOCUMENT_ID,
                DocumentsContract.Document.COLUMN_DISPLAY_NAME,
                DocumentsContract.Document.COLUMN_MIME_TYPE
            )
            context.contentResolver.query(children, columns, null, null, null)?.use { cursor ->
                val idCol = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DOCUMENT_ID)
                val nameCol = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_DISPLAY_NAME)
                val mimeCol = cursor.getColumnIndexOrThrow(DocumentsContract.Document.COLUMN_MIME_TYPE)
                while (cursor.moveToNext()) {
                    val id = cursor.getString(idCol) ?: continue
                    if (!visited.add(id)) continue
                    val name = cursor.getString(nameCol) ?: "archivo"
                    val path = if (prefix.isBlank()) name else "$prefix/$name"
                    if (cursor.getString(mimeCol) == DocumentsContract.Document.MIME_TYPE_DIR) {
                        visit(id, depth + 1, path)
                    } else if (name.substringAfterLast('.', "").lowercase() in setOf("nsp", "xci", "nsz", "xcz")) {
                        result += Item(DocumentsContract.buildDocumentUriUsingTree(tree, id), path)
                        require(result.size <= MAX_FILES) { "La carpeta contiene más de $MAX_FILES archivos NSP/XCI." }
                    }
                }
            } ?: error("Android no pudo leer el contenido de la carpeta.")
        }
        visit(DocumentsContract.getTreeDocumentId(tree), 0, "")
        return result
    }

    private fun sizeOf(context: Context, uri: Uri): Long? = runCatching {
        context.contentResolver.query(uri, arrayOf(android.provider.OpenableColumns.SIZE), null, null, null)?.use {
            if (it.moveToFirst() && !it.isNull(0)) it.getLong(0) else null
        }
    }.getOrNull()
}
""", encoding="utf-8")

print("[spark-overlay] Applied portrait Spark-Droid entry screen; upstream runtime components were left intact.")
