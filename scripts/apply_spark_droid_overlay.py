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

def fail(message: str) -> None:
    print(f"[spark-overlay] ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)

if not MANIFEST.is_file() or not STRINGS.is_file() or not BUILD.is_file():
    fail("nx2arm host files are missing; initialize the pinned submodule first")

# Keep the single installed package identity requested for Spark-Droid. The Kotlin namespace
# remains com.nx.android because upstream source packages and generated R references use it.
build_gradle = BUILD.read_text(encoding="utf-8")
app_id_pattern = r'applicationId\\s*=\\s*"com\\.nx\\.arm"'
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
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

/** Portrait Spark-Droid front page. The upstream host remains the runtime owner. */
class SparkLauncherActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            val folderPrefs = getSharedPreferences("spark_launcher", MODE_PRIVATE)\n            var selectedFolder by remember { mutableStateOf(folderPrefs.getString("game_tree_uri", null)?.let(Uri::parse)) }
            val folderPicker = rememberLauncherForActivityResult(
                contract = ActivityResultContracts.OpenDocumentTree()
            ) { uri ->
                if (uri != null) {
                    val flags = Intent.FLAG_GRANT_READ_URI_PERMISSION or
                        Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                    runCatching {
                        contentResolver.takePersistableUriPermission(uri, flags)
                    }
                    selectedFolder = uri\n                    folderPrefs.edit().putString("game_tree_uri", uri.toString()).apply()
                }
            }

            MaterialTheme {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    color = MaterialTheme.colorScheme.background
                ) {
                    Column(
                        modifier = Modifier
                            .fillMaxSize()
                            .verticalScroll(rememberScrollState())
                            .padding(24.dp),
                        verticalArrangement = Arrangement.Center
                    ) {
                        Text("SPARK-DROID", style = MaterialTheme.typography.headlineLarge)
                        Spacer(Modifier.height(8.dp))
                        Text(
                            "DRAGON BALL: Sparking! ZERO",
                            style = MaterialTheme.typography.titleLarge
                        )
                        Spacer(Modifier.height(8.dp))
                        Text("Nintendo Switch · 010035F022078000")
                        Spacer(Modifier.height(24.dp))
                        Text(
                            "Selecciona la carpeta de tus archivos locales del juego. " +
                                "Esta pantalla solo conserva el acceso SAF; todavía no confirma " +
                                "que el contenido sea válido ni que el juego pueda ejecutarse."
                        )
                        Spacer(Modifier.height(16.dp))
                        Button(
                            onClick = { folderPicker.launch(selectedFolder) },
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text(if (selectedFolder == null) "Seleccionar carpeta del juego" else "Cambiar carpeta")
                        }
                        Spacer(Modifier.height(8.dp))
                        Text(selectedFolder?.toString() ?: "Carpeta: no seleccionada")
                        Spacer(Modifier.height(24.dp))
                        Button(
                            onClick = {
                                startActivity(Intent(this@SparkLauncherActivity, MainActivity::class.java))
                            },
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text("Abrir motor nx2arm")
                        }
                        Spacer(Modifier.height(12.dp))
                        Text(
                            "El motor se mantiene como componente interno de esta misma aplicación. " +
                                "La selección de carpeta aún debe conectarse al inspector y al proceso de preparación."
                        )
                    }
                }
            }
        }
    }
}
""", encoding="utf-8")
print("[spark-overlay] Applied portrait Spark-Droid entry screen; upstream runtime components were left intact.")
