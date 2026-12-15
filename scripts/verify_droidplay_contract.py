#!/usr/bin/env python3
"""Verify Spark-Droid's pinned DroidPlay Core source and Sparking! ZERO profile."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "vendor" / "droidplay-core"
EXPECTED = "f9c4792d9a86ba67381562739c069f40d037943f"
GAME_ID = "010035F022078000"

def require(ok: bool, message: str) -> None:
    if not ok:
        raise SystemExit("FAIL: " + message)
    print("OK: " + message)

require(UPSTREAM.is_dir(), "submodule vendor/droidplay-core inicializado")
actual = subprocess.check_output(
    ["git", "-C", str(UPSTREAM), "rev-parse", "HEAD"], text=True
).strip()
require(actual == EXPECTED, f"DroidPlay Core fijado en {EXPECTED}")

profile = UPSTREAM / "dm" / "games" / GAME_ID
game_tsv = profile / "game.tsv"
profile_readme = profile / "README.md"
builder = UPSTREAM / "scripts" / "build_android_from_nsp.py"
android_loader = UPSTREAM / "dm" / "android" / "loader.c"
android_build = UPSTREAM / "dm" / "android" / "CMakeLists.txt"
apk_builder = UPSTREAM / "dm" / "android" / "tools" / "build_apk.py"

for path, label in (
    (game_tsv, "perfil game.tsv de Sparking! ZERO"),
    (profile_readme, "informe de compatibilidad del perfil"),
    (builder, "pipeline Android build_android_from_nsp.py"),
    (android_loader, "loader Android nativo"),
    (android_build, "CMake del host Android"),
    (apk_builder, "empaquetador APK Android"),
):
    require(path.is_file(), label + " presente")

tsv = game_tsv.read_text(encoding="utf-8")
report = profile_readme.read_text(encoding="utf-8")
require("title_id\t" + GAME_ID in tsv, "Title ID del perfil coincide")
require("build\tv327680\t2.0.76" in tsv, "perfil de referencia 2.0.76")
require("shader_groups\tGlobalShaderCache=global #Engine/=engine #SparkingZERO/=game" in tsv,
        "grupos de shaders Unreal declarados")
require("Unreal Engine 5.1.1" in report, "perfil identifica Unreal Engine 5.1.1")
require("plays on the Mac" in report, "informe identifica la prueba Mac")
require("no IPA has been built" in report, "informe no declara prueba iOS terminada")
require("f9c4792d9a86ba67381562739c069f40d037943f" in (ROOT / "config" / "game.json").read_text(encoding="utf-8"),
        "config Spark-Droid fija la misma revisión")

manifest = (ROOT / "app" / "src" / "main" / "AndroidManifest.xml").read_text(encoding="utf-8")
gradle = (ROOT / "app" / "build.gradle.kts").read_text(encoding="utf-8")
main = (ROOT / "app" / "src" / "main" / "java" / "com" / "lixmodz" / "sparkdroid" / "MainActivity.kt").read_text(encoding="utf-8")
require('applicationId = "com.lixmodz.sparkdroid"' in gradle, "identidad propia de Spark-Droid conservada")
require('android:screenOrientation="portrait"' in manifest, "launcher vertical conservado")
require("DroidPlay Core" in main, "launcher informa del motor seleccionado")

stager = (ROOT / "app" / "src" / "main" / "java" / "com" / "lixmodz" / "sparkdroid" / "GameFileStager.kt").read_text(encoding="utf-8")
preflight = (ROOT / "app" / "src" / "main" / "java" / "com" / "lixmodz" / "sparkdroid" / "RuntimePreflight.kt").read_text(encoding="utf-8")
require('"nup"' in main and '"nup"' in stager, "NUP admitido como paquete base y al explorar carpetas")
require("UPDATE_DLC_EXTENSIONS" in main, "NUP separado de selectores de update/DLC")
manifest = (ROOT / "app" / "src" / "main" / "AndroidManifest.xml").read_text(encoding="utf-8")
gradle = (ROOT / "app" / "build.gradle.kts").read_text(encoding="utf-8")
require('android:name="android.app.NativeActivity"' in manifest, "NativeActivity Android declarada")
require('android:name="android.app.lib_name" android:value="nxloader"' in manifest, "NativeActivity carga libnxloader")
require('android:process=":game"' in manifest and 'android:screenOrientation="sensorLandscape"' in manifest, "host aislado en proceso horizontal")
require('jniLibs.srcDir("src/main/jniLibs")' in gradle, "Gradle incluye bibliotecas ARM64 del motor")
require("private fun launchNativeGame()" in main and 'putExtra("game", TITLE_ID)' in main, "launcher pasa Title ID al loader nativo")
require('libadrenotools.so' in main and 'libhook_impl.so' in main and 'libmain_hook.so' in main,
        "launcher inspecciona y exige bibliotecas auxiliares Vulkan antes de iniciar")

require("no descifra ni convierte los paquetes" in main, "la UI aclara que los paquetes se procesan en el host de compilación")
require("API ${Build.VERSION.SDK_INT}" in preflight, "diagnóstico muestra el número real de Android API")
require("aún pendiente" in main or "todavía está pendiente" in main or "todavía falta" in main or "aún falta" in main,
        "launcher no presenta la integración como terminada")

wrapper = (ROOT / "scripts" / "build_spark_droid_android.py").read_text(encoding="utf-8")
require('TITLE_ID = "010035F022078000"' in wrapper, "wrapper fija exclusivamente Sparking! ZERO")
require('PACKAGE_VERSION = "v327680"' in wrapper, "wrapper fija exclusivamente el paquete 2.0.76")
require('"--title-id", TITLE_ID' in wrapper and '"--package", PACKAGE_VERSION' in wrapper and '"--no-push"' in wrapper,
        "builder usa los argumentos reales del CLI upstream, con Title ID/versión y sin instalar la app genérica")
require('".nup"' in wrapper and '".nsp"' in wrapper and '".xci"' in wrapper and '"--keys"' in wrapper,
        "wrapper admite NUP y carpetas NSP/XCI con claves locales cuando corresponde")
require('"--progress", "json"' in wrapper, "builder emite progreso estructurado")
require('libdmhost_' in wrapper and 'libnxloader.so' in wrapper and 'DRIVER_LIBS' in wrapper,
        "wrapper incorpora host, loader y bibliotecas auxiliares Vulkan ARM64")
require("def resolve_input(" in wrapper and '"--check"' in wrapper and 'PACKAGE_EXTENSIONS = {".nsp", ".xci", ".nup"}' in wrapper,
        "wrapper normaliza NUP, NSP/XCI y ofrece comprobación de dependencias")
require("def make_builder_command(" in wrapper and '"--serial", serial' in wrapper and '"--no-push"' in wrapper,
        "wrapper separa el modo sin teléfono del modo Oodle asistido por ADB")
require('return folder, "packages"' in wrapper and 'return source, "nup"' in wrapper,
        "archivos individuales NSP/XCI se resuelven a su carpeta y NUP se procesa sin claves")
require('hosts" / TITLE_ID / HOST_NAME' in wrapper and 'loader" / LOADER_NAME' in wrapper,
        "wrapper toma host y loader desde las rutas reales de la biblioteca DroidPlay")
require("Spark-Droid-Sparking-Zero-2.0.76-data.zip" in wrapper and "spark-droid-package.json" in wrapper,
        "builder exporta un ZIP de datos con manifiesto")
installer = (ROOT / "app" / "src" / "main" / "java" / "com" / "lixmodz" / "sparkdroid" / "PreparedPackageInstaller.kt").read_text(encoding="utf-8")
require("PreparedPackageInstaller.install" in main, "launcher conecta el importador ZIP")
require('optString("title_id") != TITLE_ID' in installer and 'optString("version") != VERSION' in installer,
        "importador valida Title ID y versión exactos")
require('code/main.fixups.tsv' in installer and 'RomFS.img' in installer,
        "importador valida código Android y RomFS antes de instalar")
require('normalized.split(\'/\').any { it == ".." || it == "." }' in installer,
        "importador bloquea rutas ZIP inseguras")

require('val gameRoot = java.io.File(getExternalFilesDir(null), "games/$TITLE_ID")' in main,
        "launcher comprueba el directorio de datos privado del juego")
require('(!romfsImage.isFile && !romfsFolder.isDirectory)' in main,
        "launcher bloquea el inicio si no hay RomFS preparado")
print("PASS: contrato y wrapper 2.0.76 verificados. Esto NO certifica que Sparking! ZERO funcione en Android.")
