#!/usr/bin/env python3
"""Build the Spark-Droid ARM64 runtime for one exact game/version.

The user's own dump and keys stay on the build machine. This wrapper never uploads
them, never installs DroidPlay's generic launcher, and never accepts another title
or package version. It stages the native libraries for Spark-Droid's Gradle build.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

TITLE_ID = "010035F022078000"
PACKAGE_VERSION = "v327680"  # profile package for Sparking! ZERO 2.0.76
HOST_NAME = f"libdmhost_{TITLE_ID}.so"
LOADER_NAME = "libnxloader.so"


def run(command: list[str], *, cwd: Path, env: dict[str, str]) -> None:
    print("+", " ".join(map(str, command)), flush=True)
    subprocess.run(command, cwd=cwd, env=env, check=True)


def find_unique(root: Path, name: str) -> Path:
    matches = [p for p in root.rglob(name) if p.is_file()]
    if len(matches) != 1:
        raise RuntimeError(f"Se esperaba exactamente un {name} dentro de {root}; encontrados: {len(matches)}")
    return matches[0]


def main() -> int:
    ap = argparse.ArgumentParser(description="Compila Spark-Droid solo para Sparking! ZERO 2.0.76")
    ap.add_argument("--core", required=True, type=Path, help="checkout local de DroidPlay Core")
    ap.add_argument("--input", required=True, type=Path, help="dump propio .nup o carpeta de paquetes")
    ap.add_argument("--keys", required=True, type=Path, help="prod.keys propia")
    ap.add_argument("--sdk", type=Path, help="Android SDK")
    ap.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--output", type=Path, default=Path("build/spark-droid-runtime"))
    a = ap.parse_args()

    core = a.core.expanduser().resolve()
    source = a.input.expanduser().resolve()
    keys = a.keys.expanduser().resolve()
    project = a.project.expanduser().resolve()
    output = a.output.expanduser().resolve()
    builder = core / "scripts" / "build_android_from_nsp.py"

    if not builder.is_file():
        ap.error(f"No existe el builder esperado: {builder}")
    if not source.exists() or not keys.is_file():
        ap.error("El archivo/carpeta de entrada y prod.keys deben existir localmente.")
    if source.is_file() and source.suffix.lower() != ".nup":
        ap.error("Esta configuración solo admite un contenedor .nup como entrada.")
    if not (core / "dm" / "games" / TITLE_ID).is_dir():
        ap.error(f"El checkout de DroidPlay Core no contiene el perfil {TITLE_ID}.")
    if not (project / "gradlew").is_file():
        ap.error(f"No se encontró gradlew en {project}.")

    output.mkdir(parents=True, exist_ok=True)
    core_data = output / "droidplay-data"
    core_data.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["XDG_DATA_HOME"] = str(core_data)
    env["NXNATIVE_JOURNAL"] = "0"

    command = [sys.executable, str(builder), str(source), "-k", str(keys),
               "--title-id", TITLE_ID, "--package", PACKAGE_VERSION, "--no-push"]
    if a.sdk:
        command += ["--sdk", str(a.sdk.expanduser().resolve())]
    run(command, cwd=core, env=env)

    data_root = core_data / "nxnative" / "android"
    host = find_unique(data_root, HOST_NAME)
    loader = find_unique(data_root, LOADER_NAME)
    jni = project / "app" / "src" / "main" / "jniLibs" / "arm64-v8a"
    jni.mkdir(parents=True, exist_ok=True)
    shutil.copy2(host, jni / HOST_NAME)
    shutil.copy2(loader, jni / LOADER_NAME)

    print("Runtime nativo copiado a:", jni)
    print("IMPORTANTE: el contenido del juego aún debe empaquetarse/instalarse en")
    print(f"Android/data/com.lixmodz.sparkdroid/files/games/{TITLE_ID}/.")
    print("Este paso no genera una APK funcional por sí solo; ejecuta Gradle y verifica el resultado.")
    run([str(project / "gradlew"), ":app:assembleDebug"], cwd=project, env=env)
    apk = project / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
    if not apk.is_file():
        raise RuntimeError("Gradle terminó sin producir app-debug.apk.")
    shutil.copy2(apk, output / "Spark-Droid-2.0.76-runtime.apk")
    print("APK construida:", output / "Spark-Droid-2.0.76-runtime.apk")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        print("[ERROR]", exc, file=sys.stderr)
        raise SystemExit(1)
