#!/usr/bin/env python3
"""Build Spark-Droid for Sparking! ZERO from a local NUP or NSP/XCI package folder.

All game files and keys stay on the user's build host. Nothing is uploaded to CI.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

TITLE_ID = "010035F022078000"
PACKAGE_VERSION = "v327680"  # Sparking! ZERO 2.0.76
DISPLAY_VERSION = "2.0.76"
GAME_NAME = "DRAGON BALL: Sparking! ZERO"
HOST_NAME = f"libdmhost_{TITLE_ID}.so"
LOADER_NAME = "libnxloader.so"
DRIVER_LIBS = ("libadrenotools.so", "libhook_impl.so", "libmain_hook.so")


def run(command: list[str], *, cwd: Path, env: dict[str, str]) -> None:
    print("+", " ".join(map(str, command)), flush=True)
    subprocess.run(command, cwd=cwd, env=env, check=True)


def add_tree(archive: zipfile.ZipFile, source: Path, arc_prefix: str) -> None:
    if not source.is_dir():
        raise RuntimeError(f"Falta la carpeta requerida: {source}")
    for item in sorted(source.rglob("*")):
        if item.is_file():
            archive.write(item, (Path(arc_prefix) / item.relative_to(source)).as_posix())


def add_file(archive: zipfile.ZipFile, source: Path, arc_name: str) -> None:
    if not source.is_file():
        raise RuntimeError(f"Falta el archivo requerido: {source}")
    archive.write(source, arc_name)


def make_data_package(work: Path, output: Path) -> None:
    game = work / "extract" / PACKAGE_VERSION
    code = work / f"patched_android_{PACKAGE_VERSION}"
    font, spv, aoc = work / "font", work / "spv", work / "aoc"
    romfs = game / "RomFS.img"
    if not romfs.is_file():
        candidate = game / "RomFS"
        if candidate.is_dir():
            romfs = candidate
        else:
            raise RuntimeError(f"No se encontró RomFS para {PACKAGE_VERSION} en {game}")
    if not (game / "control.nacp").is_file():
        raise RuntimeError(f"Falta control.nacp en la extracción {game}")
    if not (code / "main.fixups.tsv").is_file():
        raise RuntimeError(f"Falta el código Android preparado: {code / 'main.fixups.tsv'}")
    if not font.is_dir():
        raise RuntimeError(f"Falta la carpeta de fuentes del motor: {font}")

    meta = {
        "title_id": TITLE_ID,
        "name": GAME_NAME,
        "version": PACKAGE_VERSION,
        "display": DISPLAY_VERSION,
        "romfs_bytes": romfs.stat().st_size if romfs.is_file() else None,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    temp_zip = output.with_suffix(output.suffix + ".partial")
    temp_zip.unlink(missing_ok=True)
    try:
        with zipfile.ZipFile(temp_zip, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
            manifest = json.dumps(meta, indent=2)
            archive.writestr("spark-droid-package.json", manifest)
            archive.writestr("game.json", manifest)
            archive.writestr("defaults.txt", "DM_LANG=en-US\\n")
            add_tree(archive, code, "code")
            add_tree(archive, font, "font")
            if spv.is_dir():
                add_tree(archive, spv, "spv")
            if aoc.is_dir():
                add_tree(archive, aoc, "aoc")
            if romfs.is_file():
                add_file(archive, romfs, "RomFS.img")
            else:
                add_tree(archive, romfs, "RomFS")
            for optional in ("icon.jpg", "control.nacp"):
                candidate = game / optional
                if candidate.is_file():
                    add_file(archive, candidate, optional)
        temp_zip.replace(output)
    except Exception:
        temp_zip.unlink(missing_ok=True)
        raise


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Compila Spark-Droid para Sparking! ZERO desde NUP o carpeta NSP/XCI."
    )
    ap.add_argument("--core", required=True, type=Path, help="checkout local de DroidPlay Core")
    ap.add_argument(
        "--input", required=True, type=Path,
        help="archivo .nup o carpeta con NSP/XCI, actualizaciones y DLC; también admite dump extraído",
    )
    ap.add_argument("--keys", type=Path, help="prod.keys propia; necesaria para NSP/XCI cifrados, no para NUP/dump")
    ap.add_argument("--sdk", type=Path, help="Android SDK")
    ap.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--output", type=Path, default=Path("build/spark-droid-runtime"))
    ap.add_argument("--package", default=PACKAGE_VERSION, help="versión exacta del perfil (predeterminada: v327680)")
    a = ap.parse_args()

    core = a.core.expanduser().resolve()
    source = a.input.expanduser().resolve()
    keys = a.keys.expanduser().resolve() if a.keys else None
    project = a.project.expanduser().resolve()
    output = a.output.expanduser().resolve()
    builder = core / "scripts" / "build_android_from_nsp.py"

    if not builder.is_file():
        ap.error(f"No existe el builder esperado: {builder}")
    if not source.exists():
        ap.error("No existe la entrada del juego.")
    if source.is_file() and source.suffix.lower() != ".nup":
        ap.error("Para NSP/XCI selecciona la carpeta que contiene los paquetes; un archivo individual .nup sí se admite.")
    if source.is_dir() and not any(source.iterdir()):
        ap.error("La carpeta de entrada está vacía.")
    if keys and not keys.is_file():
        ap.error(f"No existe el archivo de claves indicado: {keys}")
    if source.is_dir():
        package_files = [p for p in source.iterdir() if p.is_file() and p.suffix.lower() in {".nsp", ".xci", ".nup", ".nsz"}]
        is_dump = (source / "010035F022078000").is_dir() or any(p.is_dir() for p in source.iterdir())
        if package_files and not keys and not any(p.suffix.lower() == ".nup" for p in package_files):
            ap.error("La carpeta contiene NSP/XCI cifrados: indica --keys con tus propias prod.keys.")
        if not package_files and not is_dump:
            ap.error("No encontré NSP/XCI/NUP ni una estructura de dump reconocible en la carpeta.")
    if source.is_file() and source.suffix.lower() == ".nup" and keys:
        print("Aviso: prod.keys no se envían al builder cuando la entrada es NUP.", flush=True)
    if a.package != PACKAGE_VERSION:
        ap.error(f"Este perfil de Spark-Droid está fijado a {DISPLAY_VERSION} ({PACKAGE_VERSION}).")
    if not (core / "dm" / "games" / TITLE_ID).is_dir():
        ap.error(f"El checkout de DroidPlay Core no contiene el perfil {TITLE_ID}.")
    if not (project / "gradlew").is_file():
        ap.error(f"No se encontró gradlew en {project}.")

    output.mkdir(parents=True, exist_ok=True)
    xdg = output / "droidplay-data"
    xdg.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["XDG_DATA_HOME"] = str(xdg)
    env["NXNATIVE_JOURNAL"] = "0"
    env["TITLE_ID"] = TITLE_ID

    # Match the real upstream CLI: positional input, --title-id, -p/--package,
    # --no-push and -k/--keys. NSP/XCI are supplied as a folder, not a single file.
    command = [
        sys.executable, str(builder), str(source),
        "--title-id", TITLE_ID,
        "--package", PACKAGE_VERSION,
        "--no-push",
        "--progress", "json",
    ]
    is_nup = source.is_file() and source.suffix.lower() == ".nup"
    if keys and not is_nup:
        command += ["--keys", str(keys)]
    if a.sdk:
        command += ["--sdk", str(a.sdk.expanduser().resolve())]
    run(command, cwd=core, env=env)

    data_root = xdg / "nxnative" / "android"
    host = data_root / "hosts" / TITLE_ID / HOST_NAME
    loader = data_root / "loader" / LOADER_NAME
    if not host.is_file():
        raise RuntimeError(f"DroidPlay no produjo el host del juego: {host}")
    if not loader.is_file():
        raise RuntimeError(f"DroidPlay no produjo el loader Android: {loader}")

    jni = project / "app" / "src" / "main" / "jniLibs" / "arm64-v8a"
    jni.mkdir(parents=True, exist_ok=True)
    shutil.copy2(host, jni / HOST_NAME)
    shutil.copy2(loader, jni / LOADER_NAME)
    for library in DRIVER_LIBS:
        source_library = data_root / "loader" / library
        if not source_library.is_file():
            raise RuntimeError(f"DroidPlay no produjo la biblioteca Vulkan requerida: {source_library}")
        shutil.copy2(source_library, jni / library)

    work_root = source.parent if source.is_file() else source
    work = work_root / f"{TITLE_ID}_build"
    package_zip = output / "Spark-Droid-Sparking-Zero-2.0.76-data.zip"
    make_data_package(work, package_zip)

    run([str(project / "gradlew"), ":app:assembleDebug"], cwd=project, env=env)
    apk = project / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
    if not apk.is_file():
        raise RuntimeError("Gradle terminó sin producir app-debug.apk.")
    shutil.copy2(apk, output / "Spark-Droid-2.0.76-runtime.apk")
    print("APK construida:", output / "Spark-Droid-2.0.76-runtime.apk")
    print("Paquete de datos preparado:", package_zip)
    print("Instala la APK y después importa el ZIP desde Spark-Droid.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, subprocess.CalledProcessError, RuntimeError, zipfile.BadZipFile) as exc:
        print("[ERROR]", exc, file=sys.stderr)
        raise SystemExit(1)
