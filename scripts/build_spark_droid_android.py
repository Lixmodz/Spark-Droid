#!/usr/bin/env python3
"""Build Spark-Droid for Sparking! ZERO from local game files.

Inputs are processed only on the user's Linux build host. Game files and keys
must never be committed or uploaded to CI.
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
PACKAGE_EXTENSIONS = {".nsp", ".xci", ".nup"}


def run(command: list[str], *, cwd: Path, env: dict[str, str]) -> None:
    print("+", " ".join(map(str, command)), flush=True)
    subprocess.run(command, cwd=cwd, env=env, check=True)


def resolve_input(source: Path, keys: Path | None) -> tuple[Path, str]:
    """Return (builder input, kind); NSP/XCI file picks resolve to their parent folder."""
    source = source.expanduser().resolve()
    if not source.exists():
        raise ValueError(f"No existe la entrada: {source}")
    if source.is_file():
        suffix = source.suffix.lower()
        if suffix == ".nup":
            if keys:
                print("Aviso: las claves no se pasan al builder para un NUP.", flush=True)
            return source, "nup"
        if suffix in {".nsp", ".xci"}:
            folder = source.parent
            if not any(p.is_file() and p.suffix.lower() in {".nsp", ".xci"} for p in folder.iterdir()):
                raise ValueError("La carpeta contenedora no tiene paquetes NSP/XCI.")
            if not keys:
                raise ValueError("NSP/XCI requiere --keys con tus propias prod.keys.")
            return folder, "packages"
        raise ValueError("Formato individual no admitido. Usa NSP, XCI o NUP.")

    if not source.is_dir():
        raise ValueError("La entrada no es un archivo ni una carpeta.")
    package_files = [p for p in source.iterdir()
                     if p.is_file() and p.suffix.lower() in PACKAGE_EXTENSIONS]
    nups = [p for p in package_files if p.suffix.lower() == ".nup"]
    encrypted = [p for p in package_files if p.suffix.lower() in {".nsp", ".xci"}]
    if nups:
        if len(package_files) != 1:
            raise ValueError("No mezcles NUP con NSP/XCI en la misma carpeta. Selecciona el NUP o la carpeta de paquetes.")
        if keys:
            print("Aviso: las claves no se pasan al builder para un NUP.", flush=True)
        return source, "nup"
    if encrypted:
        if not keys:
            raise ValueError("La carpeta contiene NSP/XCI cifrados: indica --keys con tus propias prod.keys.")
        return source, "packages"
    if any(p.is_dir() for p in source.iterdir()):
        # The upstream dump scanner performs the authoritative structure validation.
        return source, "dump"
    raise ValueError("No encontré NSP/XCI/NUP ni carpetas de un dump extraído.")


def make_builder_command(builder: Path, source: Path, input_kind: str, keys: Path | None,
                         sdk: Path | None, serial: str | None) -> list[str]:
    command = [
        sys.executable, str(builder), str(source),
        "--title-id", TITLE_ID,
        "--package", PACKAGE_VERSION,
        "--progress", "json",
    ]
    if serial:
        # DroidPlay Core uses the connected Android device to decode Unreal/Oodle data.
        # In this mode upstream installs its helper app separately from Spark-Droid.
        command += ["--serial", serial]
    else:
        command += ["--no-push"]
    if keys and input_kind == "packages":
        command += ["--keys", str(keys)]
    if sdk:
        command += ["--sdk", str(sdk.expanduser().resolve())]
    return command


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
            archive.writestr("defaults.txt", "DM_LANG=en-US\n")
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
        description="Compila Spark-Droid para Sparking! ZERO con el pipeline de DroidPlay Core."
    )
    ap.add_argument("--core", required=True, type=Path, help="checkout local de DroidPlay Core")
    ap.add_argument("--input", type=Path, help="archivo NSP/XCI/NUP o carpeta de paquetes/dump")
    ap.add_argument("--keys", type=Path, help="prod.keys propia; solo se usa para NSP/XCI")
    ap.add_argument("--sdk", type=Path, help="Android SDK")
    ap.add_argument("--serial", help="serial ADB del teléfono; activa el descifrado Oodle asistido por Android y la instalación del helper DroidPlay")
    ap.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--output", type=Path, default=Path("build/spark-droid-runtime"))
    ap.add_argument("--package", default=PACKAGE_VERSION, help="versión exacta del perfil (v327680)")
    ap.add_argument("--check", action="store_true", help="ejecuta la comprobación de dependencias upstream y termina")
    a = ap.parse_args()

    core = a.core.expanduser().resolve()
    project = a.project.expanduser().resolve()
    output = a.output.expanduser().resolve()
    builder = core / "scripts" / "build_android_from_nsp.py"
    if not builder.is_file():
        ap.error(f"No existe el builder esperado: {builder}")
    if not (core / "dm" / "games" / TITLE_ID).is_dir():
        ap.error(f"El checkout de DroidPlay Core no contiene el perfil {TITLE_ID}.")

    env = os.environ.copy()
    env["XDG_DATA_HOME"] = str((output / "droidplay-data").resolve())
    env["NXNATIVE_JOURNAL"] = "0"
    env["TITLE_ID"] = TITLE_ID

    if a.check:
        command = [sys.executable, str(builder), "--check"]
        if a.sdk:
            command += ["--sdk", str(a.sdk.expanduser().resolve())]
        run(command, cwd=core, env=env)
        return 0

    if a.input is None:
        ap.error("--input es obligatorio salvo que uses --check.")
    if a.package != PACKAGE_VERSION:
        ap.error(f"Este perfil está fijado a {DISPLAY_VERSION} ({PACKAGE_VERSION}).")
    if not (project / "gradlew").is_file():
        ap.error(f"No se encontró gradlew en {project}.")

    keys = a.keys.expanduser().resolve() if a.keys else None
    if keys and not keys.is_file():
        ap.error(f"No existe el archivo de claves indicado: {keys}")
    try:
        source, input_kind = resolve_input(a.input, keys)
    except ValueError as error:
        ap.error(str(error))

    output.mkdir(parents=True, exist_ok=True)
    Path(env["XDG_DATA_HOME"]).mkdir(parents=True, exist_ok=True)

    command = make_builder_command(
        builder, source, input_kind, keys, a.sdk, a.serial
    )
    run(command, cwd=core, env=env)

    data_root = Path(env["XDG_DATA_HOME"]) / "nxnative" / "android"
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
