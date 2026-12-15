# Compatibilidad de Sparking! ZERO con DroidPlay Core en Android

## Resultado de la investigación

El commit fijado de DroidPlay Core contiene un perfil específico para el Title ID `010035F022078000`:

- Unreal Engine 5.1.1.
- Contenedores IoStore y PAK cifrados.
- Shaders inline que deben separarse y traducirse a SPIR-V.
- Ajustes especiales de memoria para el asignador FMallocBinned3.
- Ajuste NVN para evitar un bloqueo en la cola GPU.
- Perfil de referencia para la versión 2.0.76 (v327680).

El informe del perfil documenta el arranque y el combate tutorial contra Vegeta en **Mac**. No documenta una ejecución Android de este juego. El perfil no debe etiquetarse como compatible Android hasta realizar la prueba en un teléfono.

## Qué ofrece el backend Android

DroidPlay Core sí contiene backend Android Vulkan, loader nativo, empaquetador APK y herramientas de traducción de shaders. Su builder es:

`vendor/droidplay-core/scripts/build_android_from_nsp.py`

El pipeline reutiliza extracción, reescritura de módulos, compilación del host ARM64, shaders SPIR-V y empaquetado. Acepta una carpeta NSP/XCI o un contenedor `.nup` como entrada; el NUP se procesa en el host de compilación, no se convierte dentro del launcher Android. Requiere un host de compilación Linux x86_64 y las dependencias enumeradas por `--check` (Python, .NET, Android SDK/NDK, CMake y herramientas nativas).

Que exista el backend Android no demuestra que el perfil específico de Sparking! ZERO ya esté validado en Android. Se deben revisar especialmente el tamaño de memoria reservado, el reemplazo del asignador Unreal, los shaders inline y el comportamiento de la cola NVN.

## Estado de la migración del launcher

Esta rama conserva el launcher propio de Spark-Droid, el paquete `com.lixmodz.sparkdroid` y la actividad principal vertical. La actividad nativa del motor se declara en proceso separado y horizontal, con `android.app.lib_name=nxloader`; el launcher pasa el Title ID `010035F022078000` al loader. No se instala ni se sustituye la interfaz por el launcher genérico upstream.

El builder upstream real acepta `.nup` directamente y no requiere `prod.keys` para ese formato. El wrapper de Spark-Droid fija el Title ID y la versión `v327680` (2.0.76), ejecuta DroidPlay Core con `--no-push`, recoge el host y el loader desde las rutas reales de la biblioteca DroidPlay y prepara un ZIP local con:
- `code/`: módulos reescritos para Android;
- `RomFS.img` o `RomFS/`;
- `font/`, `spv/` y `aoc/` cuando el builder los haya generado;
- `game.json`, `defaults.txt` y los metadatos de identificación.

El ZIP incluye `spark-droid-package.json`, con Title ID y versión. El paquete se crea en el equipo de compilación y no se sube al repositorio ni a CI. El wrapper compila además el APK propio de Spark-Droid con las bibliotecas ARM64 en `app/src/main/jniLibs/arm64-v8a/`.

En Android, Spark-Droid ya ofrece **Importar paquete preparado para Android (.zip)**. El importador extrae en un directorio temporal, rechaza rutas ZIP inseguras, comprueba el Title ID y la versión exactos, verifica `code/main.fixups.tsv`, `game.json` y RomFS, y solo entonces activa el contenido bajo `Android/data/com.lixmodz.sparkdroid/files/games/010035F022078000/`. Si falla la validación, no sustituye los datos instalados.

El selector y la copia local de NSP/XCI/NUP siguen siendo funciones de staging; no deben confundirse con el procesamiento del juego. El procesamiento del NUP se realiza en el equipo de compilación. El botón de inicio también comprueba que estén presentes las bibliotecas nativas y los datos preparados antes de abrir NativeActivity.

**Límites actuales:** todavía no se ha ejecutado el builder con el NUP propio del usuario en un host compatible; por tanto, no existe aún un ZIP real comprobado ni un APK de runtime probado. La presencia de un perfil upstream tampoco garantiza que este juego arranque en Android. Además, el builder puede necesitar datos de shaders/Oodle que requieren pasos adicionales descritos por upstream; si el proceso falla, se deben conservar y revisar sus logs en vez de dar por terminada la compilación.

## Plan de validación obligatorio

1. Verificar el submódulo y el perfil exacto con `python3 scripts/verify_droidplay_contract.py`.
2. Ejecutar `build_android_from_nsp.py --check` en un host compatible.
3. Preparar únicamente archivos propios del usuario; no subir NSP/XCI, NUP, DLC ni claves al repositorio o a CI.
4. Compilar el perfil y revisar todos los eventos de progreso y logs, sin declarar éxito por la mera creación del APK.
5. Instalar en el POCO F7 Ultra y comprobar que abre, muestra el menú principal y permite completar el tutorial.
6. Registrar versión exacta, GPU/driver, temperatura, memoria, FPS, errores y resultado de cada prueba.

## Resultado que se puede afirmar hoy

- Perfil del juego encontrado: **sí**.
- Código de backend Android Vulkan: **sí**.
- Perfil Sparking! ZERO probado en Android: **no demostrado**.
- Selector y staging de NUP en Spark-Droid: **admitido como copia local, sin conversión**.
- Launcher Spark-Droid ya integrado con el host: **pendiente**.
- Juego funcional en el POCO F7 Ultra: **pendiente de prueba real**.

No se deben prometer 60 ni 120 FPS. Los valores del perfil provienen de las pruebas Mac, no de un benchmark Android.


## Compilación fijada para Sparking! ZERO 2.0.76

El wrapper es `scripts/build_spark_droid_android.py`. Ejemplo para un host Linux x86_64 con DroidPlay Core y Android SDK ya preparados:

```bash
python3 scripts/build_spark_droid_android.py \
  --core ./vendor/droidplay-core \
  --input /ruta/a/tu-dump.nup \
  --sdk "$ANDROID_HOME"
```

No se pasa `--keys` al usar un NUP. Si el juego requiere descifrar shaders Oodle que no están ya preparados en el host, se puede conectar un Android con depuración USB y ejecutar con `--serial NUMERO_DE_DISPOSITIVO`. **Ese modo instala temporalmente la app upstream `org.nxnative.android` como herramienta auxiliar y copia allí los datos para poder extraerlos**; no reemplaza Spark-Droid, pero deja esa app auxiliar instalada. El wrapper extrae los datos y crea el ZIP para el launcher propio.

El wrapper genera dos archivos locales en `build/spark-droid-runtime/`: `Spark-Droid-2.0.76-runtime.apk` y `Spark-Droid-Sparking-Zero-2.0.76-data.zip`. Instala la APK y luego importa el ZIP desde el launcher. La compilación y la exportación aún deben probarse con el NUP propio; no se considera funcional hasta que el juego abra el menú principal en el POCO.

