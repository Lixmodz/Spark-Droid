#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
host = root / "third_party/nx2arm/android/app/src/main"
java = host / "java/com/nx/android"
launcher = java / "SparkLauncherActivity.kt"
stager = java / "SparkGameStager.kt"

def fail(message):
    print("[spark-engine] " + message, file=sys.stderr)
    raise SystemExit(1)

if not launcher.is_file() or not stager.is_file():
    fail("Run apply_spark_droid_overlay.py first")

src = launcher.read_text(encoding="utf-8")
src = src.replace(
    "import androidx.compose.foundation.layout.Column\n",
    "import androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.layout.Row\n"
)
src = src.replace(
    "import kotlinx.coroutines.withTimeout\n",
    "import kotlinx.coroutines.withTimeout\nimport kotlinx.coroutines.withTimeoutOrNull\nimport kotlinx.coroutines.delay\n"
)
src = src.replace("import com.nx.android.appstate.EnvBuildState\n",
                  "import com.nx.android.appstate.EnvBuildState\nimport com.nx.android.data.AppLog\nimport com.nx.android.data.GameLog\n")
src = src.replace("    @Inject lateinit var gameInspector: GameInspector\n",
                  "    @Inject lateinit var gameInspector: GameInspector\n    @Inject lateinit var sparkEngine: SparkEngine\n")
src = src.replace('    private var settingsOpen by mutableStateOf(false)\n',
                  '    private var selectedSection by mutableStateOf("Inicio")\n    private var gameReady by mutableStateOf(false)\n    private var gamePackPath by mutableStateOf("")\n    private var gameStateText by mutableStateOf("Juego todavía no preparado.")\n    private var gameRunning by mutableStateOf(false)\n    private var engineLogs by mutableStateOf("Todavía no hay registros de ejecución.")\n')
if "private var selectedSection" not in src:
    fail("Could not add section state")

init = "        hardwareStatus = detectHardwareProfile()\n"
src = src.replace("        super.onCreate(savedInstanceState)\n", "        super.onCreate(savedInstanceState)\n        AppLog.init(this)\n", 1)
if init not in src:
    fail("Could not find launcher initialization")
src = src.replace(init, init + "        libraryState.rescan()\n        refreshPreparedGame()\n", 1)

start = src.find("                        if (settingsOpen) {")
if start < 0:
    fail("Could not find settings branch")
boundary = src.find("\n                    }\n                }\n                if (!environmentSetup.ready", start)
if boundary < 0:
    fail("Could not find screen boundary")
end = src.rfind("\n                        }", start, boundary)
if end < 0:
    fail("Could not find screen branch end")
end += len("\n                        }")

ui = '''                        when (selectedSection) {
                            "Configuración" -> {
                                Text("CONFIGURACIÓN", color = Color(0xFFFFB13B), style = MaterialTheme.typography.headlineSmall)
                                Text("Ajustes dedicados a Sparking! ZERO", color = Color.White)
                                Spacer(Modifier.height(18.dp))
                                Text("PROD.KEYS", color = Color(0xFF54D5FF), style = MaterialTheme.typography.titleMedium)
                                CloudActionButton(label = if (prefs.keys.isBlank()) "＋  Importar prod.keys" else "✓  Cambiar prod.keys", modifier = Modifier.fillMaxWidth(), onClick = { keysPicker.launch(arrayOf("text/plain", "application/octet-stream", "*/*")) })
                                Text(keysStatus, color = if (prefs.keys.isNotBlank() && File(prefs.keys).isFile) Color(0xFF77E6A2) else Color(0xFFFFC17A))
                                Spacer(Modifier.height(18.dp))
                                Text("DRIVER VULKAN", color = Color(0xFF54D5FF), style = MaterialTheme.typography.titleMedium)
                                CloudActionButton(label = "＋  Importar driver Vulkan (ZIP / SO)", modifier = Modifier.fillMaxWidth(), onClick = { driverPicker.launch(arrayOf("application/zip", "application/octet-stream", "*/*")) })
                                Text("Driver activo: $activeDriverLabel", color = Color(0xFF77E6A2))
                                Text(driverStatus, color = Color(0xFFFFC17A))
                            }
                            "Preparar juego" -> {
                                Text("PREPARAR JUEGO", color = Color(0xFFFFB13B), style = MaterialTheme.typography.headlineSmall)
                                Text("Selecciona la carpeta del juego base y su actualización, si corresponde.", color = Color.White)
                                Spacer(Modifier.height(12.dp))
                                CloudActionButton(label = if (selectedFolder == null) "＋  Seleccionar carpeta Game" else "✓  Cambiar carpeta Game", modifier = Modifier.fillMaxWidth(), onClick = { folderPicker.launch(selectedFolder) })
                                Text(selectedFolder?.toString() ?: "Ninguna carpeta seleccionada", color = Color(0xFFD5E6F5), style = MaterialTheme.typography.bodySmall)
                                Spacer(Modifier.height(12.dp))
                                CloudActionButton(label = "Inspeccionar juego", enabled = selectedFolder != null && environmentSetup.ready && !isPorting, modifier = Modifier.fillMaxWidth(), onClick = { inspectSelectedFolder() })
                                CloudActionButton(label = if (isPorting) "Preparando…" else "Iniciar preparación", enabled = canPortGame && stagedGameFile != null && environmentSetup.ready && !isPorting, modifier = Modifier.fillMaxWidth(), onClick = { prepareGameWithNx2arm() })
                                Spacer(Modifier.height(12.dp))
                                Text("ESTADO", color = Color(0xFFFF9A32), style = MaterialTheme.typography.titleMedium)
                                Text(status, color = Color.White)
                                Text("Tiempo: $preparationElapsed", color = Color(0xFF54D5FF))
                                if (isPorting) {
                                    Text("Etapa " + portState.stageOf + "/" + portState.stages + ": " + portState.stageName, color = Color(0xFF54D5FF))
                                    if (portState.stageStep.isNotBlank()) Text("Subproceso: " + portState.stageStep, color = Color(0xFFD5E6F5), style = MaterialTheme.typography.bodySmall)
                                    if (portState.stageNote.isNotBlank()) Text("Actividad: " + portState.stageNote, color = Color(0xFFD5E6F5), style = MaterialTheme.typography.bodySmall)
                                    LinearProgressIndicator(progress = portState.progress.coerceIn(0f, 1f), modifier = Modifier.fillMaxWidth())
                                }
                                Text(report, color = Color(0xFFD5E6F5), style = MaterialTheme.typography.bodySmall)
                            }
                            "Diagnóstico" -> {
                                Text("DIAGNÓSTICO", color = Color(0xFFFFB13B), style = MaterialTheme.typography.headlineSmall)
                                Text("Runtime: " + if (environmentSetup.ready) "LISTO" else if (envBuild.running) "INSTALANDO" else "NO LISTO", color = if (environmentSetup.ready) Color(0xFF77E6A2) else Color(0xFFFFC17A))
                                if (envBuild.error.isNotBlank()) Text(envBuild.error, color = Color(0xFFFF8A8A))
                                Text(hardwareStatus, color = Color(0xFFD5E6F5), style = MaterialTheme.typography.bodySmall)
                                Text(gameStateText, color = if (gameReady) Color(0xFF77E6A2) else Color(0xFFFFC17A))
                                if (gamePackPath.isNotBlank()) Text("Paquete: $gamePackPath", color = Color(0xFFD5E6F5), style = MaterialTheme.typography.bodySmall)
                                Text(status, color = Color.White)
                                Text(report, color = Color(0xFFD5E6F5), style = MaterialTheme.typography.bodySmall)
                                Text("REGISTROS DE EJECUCIÓN", color = Color(0xFF54D5FF), style = MaterialTheme.typography.titleMedium)
                                Text(engineLogs, color = Color(0xFFD5E6F5), style = MaterialTheme.typography.bodySmall)
                                CloudActionButton(label = "Actualizar diagnóstico y logs", modifier = Modifier.fillMaxWidth(), onClick = { refreshPreparedGame(); refreshEngineLogs() })
                            }
                            else -> {
                                Box(modifier = Modifier.fillMaxWidth().height(286.dp).clip(androidx.compose.foundation.shape.RoundedCornerShape(24.dp))) {
                                    Image(painter = painterResource(R.drawable.spark_droid_hero), contentDescription = "Sparking ZERO", modifier = Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
                                    Box(modifier = Modifier.fillMaxSize().background(Brush.verticalGradient(listOf(Color.Transparent, Color(0xCC070D18), Color(0xFF070D18)))))
                                    Column(modifier = Modifier.align(Alignment.BottomStart).padding(16.dp)) {
                                        Text("SPARK-DROID", color = Color(0xFFFFB13B), style = MaterialTheme.typography.headlineLarge)
                                        Text("DRAGON BALL: Sparking! ZERO", color = Color.White, style = MaterialTheme.typography.titleLarge)
                                    }
                                }
                                Spacer(Modifier.height(18.dp))
                                Text(gameStateText, color = if (gameReady) Color(0xFF77E6A2) else Color(0xFFFFC17A))
                                CloudActionButton(label = if (gameRunning) "●  JUEGO EN EJECUCIÓN" else "▶  JUGAR", enabled = gameReady && !isPorting && !gameRunning, modifier = Modifier.fillMaxWidth(), onClick = { launchPreparedGame() })
                                if (!gameReady) Text("Prepara el juego desde la sección Preparar.", color = Color(0xFFD5E6F5))
                            }
                        }
                        Row(horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth().padding(top = 16.dp)) {
                            TextButton(onClick = { selectedSection = "Inicio" }) { Text("Inicio") }
                            TextButton(onClick = { selectedSection = "Preparar juego" }) { Text("Preparar") }
                            TextButton(onClick = { selectedSection = "Configuración" }) { Text("Configuración") }
                            TextButton(onClick = { selectedSection = "Diagnóstico" }) { Text("Diagnóstico") }
                        }'''
src = src[:start] + ui + src[end:]

src = src.replace('''                PortService.start(
                    this@SparkLauncherActivity,
                    game.absolutePath,
                    prefs.keys,
                    false,
                    false,
                    experimentalPort,
                    -1
                )''',
'''                sparkEngine.startPreparation(this@SparkLauncherActivity, game.absolutePath, prefs.keys, experimentalPort)''')
src = src.replace('''                stagedGameFile = staged
                canPortGame = false
                status = "Archivos preparados. Ejecutando inspector nx2arm…"
                when (val result = gameInspector.inspect(staged.absolutePath, prefs.keys, "")) {''',
'''                val candidate = SparkGameStager.primaryGameFile(staged)
                    ?: error("No se encontró un archivo base NSP/XCI/NSZ/XCZ en la carpeta seleccionada.")
                stagedGameFile = candidate
                canPortGame = false
                status = "Archivo base detectado: " + candidate.name + ". Ejecutando inspector nx2arm…"
                when (val result = sparkEngine.inspect(candidate.absolutePath, prefs.keys)) {''')
src = src.replace('''                    libraryState.rescan()
                    status = "¡Sparking! ZERO está preparado y añadido automáticamente a Spark-Droid!"''',
'''                    libraryState.rescan()
                    val registeredPack = withTimeoutOrNull(20_000L) {
                        snapshotFlow { sparkEngine.preparedPack() }.first { it != null }
                    }
                    gameReady = registeredPack != null
                    gamePackPath = registeredPack?.absolutePath.orEmpty()
                    gameStateText = if (gameReady) "Sparking! ZERO está preparado y registrado." else "Esperando confirmación de la biblioteca."
                    status = gameStateText''')
if "sparkEngine.startPreparation(" not in src or "launchPreparedGame()" not in src:
    fail("The launcher is not connected to SparkEngine")

insert = src.find("    private fun detectHardwareProfile(): String {")
if insert < 0:
    fail("Could not find helper insertion point")
helpers = '''    override fun onResume() {
        super.onResume()
        if (this::sparkEngine.isInitialized) {
            val active = sparkEngine.isGameRunning(this)
            if (gameRunning && !active) gameStateText = "El proceso del juego terminó. Revisa los registros."
            gameRunning = active
            refreshEngineLogs()
        }
    }

    private fun refreshEngineLogs() {
        lifecycleScope.launch {
            engineLogs = withContext(Dispatchers.IO) {
                val parts = mutableListOf<String>()
                val app = AppLog.text(120)
                if (app.isNotBlank()) parts += listOf("--- AppLog ---", app).joinToString(System.lineSeparator())
                val pack = gamePackPath.takeIf { it.isNotBlank() }?.let(::File)
                if (pack != null && pack.isDirectory) {
                    GameLog.logs(pack).forEach { pair ->
                        parts += listOf("--- " + pair.first + " ---", pair.second.readLines().takeLast(120).joinToString(System.lineSeparator())).joinToString(System.lineSeparator())
                    }
                }
                parts.joinToString(System.lineSeparator().repeat(2)).ifBlank { "Todavía no hay registros de ejecución del juego." }
            }
        }
    }

    private fun refreshPreparedGame() {
        libraryState.rescan()
        lifecycleScope.launch {
            val pack = withTimeoutOrNull(12_000L) {
                snapshotFlow { sparkEngine.preparedPack() }.first { it != null }
            }
            gameReady = pack != null
            gamePackPath = pack?.absolutePath.orEmpty()
            gameRunning = sparkEngine.isGameRunning(this@SparkLauncherActivity)
            gameStateText = if (gameRunning) "Sparking! ZERO está ejecutándose."
                else if (pack != null) "Sparking! ZERO está preparado. Puedes jugar."
                else "No se encontró un paquete preparado de Sparking! ZERO."
        }
    }

    private fun launchPreparedGame() {
        lifecycleScope.launch {
            try {
                val pack = withTimeoutOrNull(12_000L) {
                    snapshotFlow { sparkEngine.preparedPack() }.first { it != null }
                } ?: error("La biblioteca no contiene un paquete preparado de Sparking! ZERO.")
                gamePackPath = pack.absolutePath
                sparkEngine.launchGame(this@SparkLauncherActivity)
                gameStateText = "Solicitando el inicio a nx2arm…"
                gameRunning = withTimeoutOrNull(20_000L) {
                    while (!sparkEngine.isGameRunning(this@SparkLauncherActivity)) delay(250)
                    true
                } ?: false
                gameStateText = if (gameRunning) "Proceso de juego activo. La carga del motor continúa en GameActivity."
                    else "No se confirmó el proceso de juego. Revisa los registros de Diagnóstico."
                refreshEngineLogs()
            } catch (error: Exception) {
                gameReady = false
                gameStateText = "No se pudo iniciar: " + (error.message ?: error.javaClass.simpleName)
            }
        }
    }

'''
src = src[:insert] + helpers + src[insert:]
launcher.write_text(src, encoding="utf-8")

# Avoid copying a selected folder when it is an ordinary shared-storage volume.
stage = stager.read_text(encoding="utf-8")
stage = stage.replace('''        val items = collect(context, tree)
        require(items.isNotEmpty())''',
'''        resolveSharedTree(tree)?.let { direct ->
            if (direct.isDirectory && direct.canRead() && direct.list() != null) return direct
        }
        val items = collect(context, tree)
        require(items.isNotEmpty())''')
anchor = "    private fun collect(context: Context, tree: Uri): List<Item> {"
primary = '''    fun primaryGameFile(root: File): File? {
        val files = root.walkTopDown().filter { file ->
            file.isFile && file.extension.lowercase() in setOf("nsp", "xci", "nsz", "xcz")
        }.toList()
        val likelyBase = files.filterNot { file ->
            val name = file.name.lowercase()
            name.contains("update") || name.contains("patch") || name.contains("dlc")
        }
        return (likelyBase.ifEmpty { files }).maxByOrNull { it.length() }
    }

'''
if "fun primaryGameFile(root: File)" not in stage:
    if anchor not in stage:
        fail("Could not locate stager traversal")
    stage = stage.replace(anchor, primary + anchor, 1)
resolver = '''    private fun resolveSharedTree(tree: Uri): File? = runCatching {
        val parts = DocumentsContract.getTreeDocumentId(tree).split(':', limit = 2)
        val volume = parts.firstOrNull().orEmpty()
        val relative = parts.getOrElse(1) { "" }.trimStart('/')
        val root = if (volume.equals("primary", true)) File("/storage/emulated/0") else File("/storage", volume)
        val resolved = File(root, relative).canonicalFile
        require(resolved.path == root.canonicalPath || resolved.path.startsWith(root.canonicalPath + File.separator))
        resolved.takeIf { it.isDirectory && it.canRead() }
    }.getOrNull()

'''
if "private fun resolveSharedTree" not in stage:
    if anchor not in stage:
        fail("Could not locate stager traversal")
    stage = stage.replace(anchor, resolver + anchor, 1)

# Preserve the staged fallback across launches if the same SAF selection remains selected.
stage = stage.replace('''        val total = items.sumOf { sizeOf(context, it.uri) ?: 0L }
        val destination = File(context.filesDir, "spark-droid-source")
        if (destination.exists() && !destination.deleteRecursively()) {''',
'''        val total = items.sumOf { sizeOf(context, it.uri) ?: 0L }
        val destination = File(context.filesDir, "spark-droid-source")
        val signature = (tree.toString() + items.joinToString("|") { it.relativePath + ":" + (sizeOf(context, it.uri) ?: -1L) }).hashCode().toString()
        val marker = File(destination, ".spark-source-index")
        if (destination.isDirectory && marker.isFile && marker.readText() == signature &&
            destination.walkTopDown().any { it.isFile && it.extension.lowercase() in setOf("nsp", "xci", "nsz", "xcz") }) {
            onProgress(total, total)
            return destination
        }
        if (destination.exists() && !destination.deleteRecursively()) {''')
stage = stage.replace('''            return destination
        } catch (e: Exception) {''',
'''            marker.writeText(signature)
            return destination
        } catch (e: Exception) {''', 1)
stager.write_text(stage, encoding="utf-8")

(java / "SparkEngine.kt").write_text("""package com.nx.android

import android.app.Activity
import android.content.Context
import com.nx.android.appstate.LibraryState
import com.nx.android.data.Player
import com.nx.android.domain.GameInspector
import com.nx.android.domain.GameRead
import com.nx.android.domain.Ported
import com.nx.android.domain.environment.EnvironmentSetup
import java.io.File
import javax.inject.Inject
import javax.inject.Singleton

/** Spark-Droid facade over nx2arm's actual inspector, PortService, library and Player launch path. */
@Singleton
class SparkEngine @Inject constructor(
    private val inspector: GameInspector,
    private val environment: EnvironmentSetup,
    private val library: LibraryState,
) {
    companion object {
        const val TITLE_ID = "010035F022078000"
        const val GAME_NAME = "DRAGON BALL: Sparking! ZERO"
    }

    suspend fun inspect(sourcePath: String, keysPath: String): GameRead =
        inspector.inspect(sourcePath, keysPath, "")

    fun startPreparation(context: Context, sourcePath: String, keysPath: String, experimental: Boolean) {
        check(environment.ready) { "El Runtime nx2arm todavía no está listo." }
        check(File(sourcePath).isFile) { "No se encuentra el archivo base seleccionado." }
        check(File(keysPath).isFile) { "No se encuentra prod.keys." }
        PortService.start(context, sourcePath, keysPath, false, false, experimental, -1)
    }

    fun preparedPort(): Ported? {
        val entry = library.visible().firstOrNull { it.titleId.equals(TITLE_ID, ignoreCase = true) } ?: return null
        return library.portOf(entry)
    }

    fun preparedPack(): File? = preparedPort()?.pack?.takeIf { it.isDirectory }

    fun launchGame(activity: Activity) {
        val port = preparedPort() ?: error("La biblioteca no contiene un paquete preparado de Sparking! ZERO.")
        var accepted = false
        Player.run(activity, port, GAME_NAME) { accepted = it }
        check(accepted) { "nx2arm no aceptó la solicitud de inicio." }
    }

    fun isGameRunning(context: Context): Boolean = Player.playProcessAlive(context)
}
""", encoding="utf-8")

print("[spark-engine] Added dedicated sections, real nx2arm preparation/library/game launch, and no-copy shared-storage access.")
