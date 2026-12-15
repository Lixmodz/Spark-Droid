# Spark-Droid

Launcher Android vertical dedicado a **DRAGON BALL: Sparking! ZERO** (Nintendo Switch). Esta rama sustituye la base nx2arm por **DroidPlay Core**, el mismo motor que utiliza ComT-Deluxe.

> **Estado honesto:** el perfil específico del juego existe y el código Android de DroidPlay Core está presente. El perfil documenta pruebas de Sparking! ZERO en Mac, no en Android. Esta migración es una base de integración; todavía no demuestra que el juego arranque en el POCO F7 Ultra ni que la interfaz Spark-Droid ya controle el motor.

## Identidad del juego

| Campo | Valor |
|---|---|
| Juego | DRAGON BALL: Sparking! ZERO |
| Title ID | `010035F022078000` |
| Perfil | `vendor/droidplay-core/dm/games/010035F022078000` |
| Actualización de referencia del perfil | 2.0.76 (v327680) |
| Motor | DroidPlay Core |
| Motor gráfico | Vulkan |
| Arquitectura objetivo | arm64-v8a |
| Dispositivo de referencia | POCO F7 Ultra · Adreno 830 |

La versión 2.0.76 es la referencia que declara el perfil, no una exigencia confirmada para todas las revisiones ni una prueba de compatibilidad Android.

## Qué toma de ComT-Deluxe

- Submódulo DroidPlay Core fijado a un commit reproducible.
- Pipeline de compilación Android de `scripts/build_android_from_nsp.py`.
- Perfil dedicado de Sparking! ZERO y sus ajustes de Unreal Engine 5.1.1.
- Validación automatizada de la revisión upstream y de los archivos del perfil.
- Reglas BYOG: los archivos del juego y las claves permanecen fuera del repositorio.

## Qué se conserva de Spark-Droid

- Identidad de paquete `com.lixmodz.sparkdroid`.
- Launcher propio, vertical y con marca Spark-Droid.
- Selectores y estado local de los archivos.
- Diagnósticos explícitos: detectado, preparado y probado no son el mismo estado.

## Compatibilidad: lo que falta demostrar

El perfil upstream describe Sparking! ZERO hasta el combate tutorial contra Vegeta en **Mac**. No declara una prueba Android del juego. El perfil necesita cambios de memoria para Unreal, procesamiento de shaders inline en IoStore y correcciones NVN. El hecho de que DroidPlay tenga backend Android Vulkan no demuestra que todos esos cambios funcionen en Android para este título.

Por eso esta rama no marca el juego como «compatible» ni promete 60/120 FPS. La prueba decisiva será una compilación con archivos propios, instalación en el POCO F7 Ultra, arranque real, llegada al menú y prueba del tutorial.

## Seguridad y archivos

- No se incluyen ROMs, NSP/XCI, NUP, updates, DLC, firmware ni claves en Git.
- No se deben subir dumps ni claves a GitHub Actions.
- Las claves, si el formato de entrada las requiere, deben permanecer locales.
- Los artefactos de compilación no equivalen a una prueba de juego funcional.

## Compilar la base del launcher

La CI verifica el submódulo y el perfil y compila el launcher Spark-Droid por separado. Eso valida la app de interfaz, no el runtime completo ni el juego.

```bash
git clone --recurse-submodules -b migration/comt-deluxe-droidplay-sparking-zero https://github.com/Lixmodz/Spark-Droid.git
cd Spark-Droid
python3 scripts/verify_droidplay_contract.py
```

Para preparar el motor con archivos propios, el wrapper acepta un archivo NUP, archivos NSP/XCI individuales (resuelve su carpeta contenedora) o una carpeta con los paquetes y actualizaciones; para NSP/XCI se pasan las claves propias mediante --keys. También admite carpetas dump extraídas y ofrece --check para revisar dependencias. Si el perfil requiere descifrado Oodle con el teléfono, se puede usar --serial <ADB>; esto instala el helper separado org.nxnative.android, sin reemplazar Spark-Droid. También admite una carpeta dump extraída. Consulta [docs/COMPATIBILIDAD_DROIDPLAY_ANDROID.md](docs/COMPATIBILIDAD_DROIDPLAY_ANDROID.md). La compilación del motor requiere un host Linux x86_64 con las dependencias Android/NDK, .NET y Python que comprueba DroidPlay Core.

## Rama de migración

`migration/comt-deluxe-droidplay-sparking-zero` es una rama de trabajo independiente. No modifica `main`, no fusiona el PR anterior y no elimina la rama nx2arm existente en el historial.
