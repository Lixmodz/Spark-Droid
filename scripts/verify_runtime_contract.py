#!/usr/bin/env python3
"""Fail-fast compatibility contract for the pinned nx2arm host and Spark-Droid shell."""
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "third_party" / "nx2arm"
EXPECTED_UPSTREAM = "ac679f3aa1a3d6b41d590e409c692a04e8734bf5"

def read(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"FAIL: falta el archivo requerido: {path.relative_to(ROOT)}")
    return path.read_text(encoding="utf-8")

def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit("FAIL: " + message)
    print("OK: " + message)

actual = subprocess.check_output(
    ["git", "-C", str(UPSTREAM), "rev-parse", "HEAD"], text=True
).strip()
require(actual == EXPECTED_UPSTREAM, f"nx2arm está fijado en {EXPECTED_UPSTREAM}")

up_build = read(UPSTREAM / "android/app/build.gradle.kts")
up_manifest = read(UPSTREAM / "android/app/src/main/AndroidManifest.xml")
spark_build = read(ROOT / "app/build.gradle.kts")
spark_manifest = read(ROOT / "app/src/main/AndroidManifest.xml")
spark_main = read(ROOT / "app/src/main/java/com/lixmodz/sparkdroid/MainActivity.kt")
preflight = read(ROOT / "app/src/main/java/com/lixmodz/sparkdroid/RuntimePreflight.kt")
zip_reference = read(ROOT / "docs/REFERENCIA_ZIP_SPARKING_ZERO.md")

require('id("com.android.application")' in up_build, "nx2arm conserva su plugin Android application")
require(re.search(r"compileSdk\s*=\s*37\b", up_build) is not None, "nx2arm requiere compileSdk 37")
require(re.search(r"minSdk\s*=\s*28\b", up_build) is not None, "nx2arm conserva minSdk 28")
require(re.search(r"targetSdk\s*=\s*28\b", up_build) is not None, "nx2arm conserva targetSdk 28 por su contrato W^X")
require('"arm64-v8a"' in up_build, "nx2arm declara ABI arm64-v8a")
for plugin in (
    'id("org.jetbrains.kotlin.plugin.compose")',
    'id("com.google.devtools.ksp")',
    'id("com.google.dagger.hilt.android")',
):
    require(plugin in up_build, f"plugin host requerido presente: {plugin}")
for component in (
    ".NxApp", ".MainActivity", ".PortService", ".ExportService",
    ".game.GameActivity", "NxFilesProvider", "ShizukuProvider",
):
    require(component in up_manifest, f"componente de manifiesto upstream detectado: {component}")
for rel in (
    "android/app/src/main/java/com/nx/android/NxApp.kt",
    "android/app/src/main/java/com/nx/android/domain/environment/EnvironmentSetup.kt",
    "android/app/src/main/java/com/nx/android/domain/environment/GuestProcessLauncher.kt",
    "android/app/src/main/java/com/nx/android/data/PortInspector.kt",
    "porter/phone_cli.py",
    "porter/phone_port.py",
    "packaging/android-apk/build_apk.sh",
):
    require((UPSTREAM / rel).is_file(), f"dependencia crítica upstream presente: {rel}")

# Verify the actual runtime hand-off contracts, not just that similarly named files exist.
environment = read(UPSTREAM / "android/app/src/main/java/com/nx/android/domain/environment/EnvironmentSetup.kt")
guest = read(UPSTREAM / "android/app/src/main/java/com/nx/android/domain/environment/GuestProcessLauncher.kt")
inspector = read(UPSTREAM / "android/app/src/main/java/com/nx/android/data/PortInspector.kt")
runner = read(UPSTREAM / "android/app/src/main/java/com/nx/android/data/PortRunner.kt")
paths = read(UPSTREAM / "android/app/src/main/java/com/nx/android/core/storage/AppPaths.kt")
packager = read(UPSTREAM / "packaging/android-apk/build_apk.sh")

for token in ("val ready: Boolean", "val lastCheck: String", "fun needsRebuild()", "fun rebuild(", "fun patchInterpreters()"):
    require(token in environment, f"EnvironmentSetup conserva contrato: {token}")
for token in ("fun guestEnv()", "fun guest(args: List<String>"):
    require(token in guest, f"GuestProcessLauncher conserva contrato: {token}")
for token in ('"inspect", gameFile, "--json"', "TIMEOUT_MS = 90_000L", "environment.ready"):
    require(token in inspector, f"PortInspector conserva ejecución JSON/timeout: {token}")
for token in ('"port", gameFile', '"--progress", "json", "--app"', "fun doctor("):
    require(token in runner, f"PortRunner conserva contrato de ejecución: {token}")
for token in ("val rootfs =", "val tool =", "val configs =", "val ports =", "val runtimes =", "val mods ="):
    require(token in paths, f"AppPaths conserva ruta privada: {token}")
for token in ("build_toolchain.py", "build_assets.py", "build_adrenotools.py", "payload-arm64.tar.gz", "Python 3.11+"):
    require(token in packager, f"pipeline de APK incluye requisito de runtime: {token}")


for token in (
    "`010035F022078000`",
    "`2.0.76`",
    "`nx2a-data.json`",
    "`log.txt`",
    "`env.txt`",
    "`shaders.dmsv`",
    "`vk_pipeline_cache.bin`",
    "`vk_pipelines.bin`",
    "Adreno 740",
    "Adreno 830",
    "no es una garantía",
):
    require(token in zip_reference, f"referencia del ZIP Sparking! ZERO documentada: {token}")

require('applicationId = "com.lixmodz.sparkdroid"' in spark_build,
        "applicationId final sigue siendo com.lixmodz.sparkdroid")
require('android:screenOrientation="portrait"' in spark_manifest,
        "Launcher Spark-Droid sigue en vertical")
require('android:name=".MainActivity"' in spark_manifest,
        "manifiesto Spark-Droid conserva su MainActivity")
require('applicationId = "com.nx.arm"' not in spark_build,
        "no se crea una segunda identidad instalable com.nx.arm")
require("motor no integrado" in spark_main.lower(),
        "la acción de jugar sigue bloqueada mientras falta el motor")
require('button("Diagnóstico estático del motor")' in spark_main,
        "Launcher expone el diagnóstico estático del runtime")
require(
    "EnvironmentSetup" in preflight
    and "does not prove" in preflight
    and "Static checks only" in preflight,
    "preflight declara que las comprobaciones son estáticas y no sustituyen EnvironmentSetup",
)
print("PASS: contrato de migración verificado. Esto NO certifica payload, inspección ni ejecución del juego.")
