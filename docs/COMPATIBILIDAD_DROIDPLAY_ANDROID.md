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

Esta rama cambia la referencia del submódulo a DroidPlay Core y conserva el proyecto Android Spark-Droid. El selector de juego base y el explorador de carpetas ya admiten `.nup`; los selectores separados de actualización y DLC siguen limitados a NSP/XCI. El staging solo copia el contenedor sin modificarlo: no extrae, no convierte a ExeFS/RomFS y no compila el juego.

La inspección del código upstream confirma el puente que falta: el APK del motor incluye un `NativeActivity` (`GameActivity`) que carga `libnxloader.so`; el loader lee el extra de Intent `game` (Title ID de 16 dígitos) y abre `libdmhost_<Title ID>.so`. El host Android espera los archivos del juego bajo el directorio externo privado de la app, en `games/<Title ID>/`, y escribe `log.txt` y `env.txt` allí. La integración debe añadir esa actividad nativa y sus bibliotecas al paquete `com.lixmodz.sparkdroid`, conservar `MainActivity` como launcher vertical y pasar el Title ID validado al iniciar `GameActivity`. No basta con copiar el APK genérico upstream, porque su manifiesto y su actividad Launcher pertenecen al paquete `org.nxnative.android`.

La rama ya declara una `android.app.NativeActivity` en proceso separado `:game`, en horizontal, con `android.app.lib_name=nxloader`. Gradle incluye `app/src/main/jniLibs` como origen de bibliotecas nativas. El launcher conserva su actividad principal vertical y añade una comprobación de presencia de `libnxloader.so` y `libdmhost_010035F022078000.so`; solo intenta abrir NativeActivity cuando ambas están empaquetadas. La actividad pasa el extra `game=010035F022078000`, que el loader upstream espera.

Esto prepara el punto de entrada, pero **no incorpora todavía los binarios**: deben generarse con el builder de DroidPlay Core en un host Linux x86_64 y colocarse en `app/src/main/jniLibs/arm64-v8a/` antes de que el APK pueda arrancar el host. Tampoco se ha implementado aún el traspaso del staging a `Android/data/com.lixmodz.sparkdroid/files/games/010035F022078000/`; el host necesita allí el árbol de módulos reescritos y RomFS. Por eso el botón sigue fallando de forma segura cuando faltan las bibliotecas, y aunque estén presentes todavía hará falta preparar el contenido.

El launcher aún no está conectado al ciclo de vida del host DroidPlay: los selectores y el staging no deben confundirse con una importación/compilación real. El botón de ejecución debe permanecer bloqueado hasta integrar el inspector, la preparación y el arranque real.

No se debe reemplazar la interfaz Spark-Droid por la interfaz genérica upstream. La integración final deberá conservar el paquete `com.lixmodz.sparkdroid`, el launcher vertical y su biblioteca propia, conectando los servicios del motor por debajo.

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

Se añadió `scripts/build_spark_droid_android.py`. El wrapper:
- fija el Title ID `010035F022078000`;
- fija el paquete upstream `v327680`, referencia del perfil para 2.0.76;
- solo acepta un contenedor `.nup` como archivo o una carpeta de paquetes;
- exige que el usuario proporcione sus propios archivos y `prod.keys` en la máquina de compilación;
- ejecuta el builder upstream con `--no-push`, usa un directorio de datos aislado y copia las dos bibliotecas ARM64 a `app/src/main/jniLibs/arm64-v8a/`;
- compila Spark-Droid con Gradle y copia el APK de depuración a la carpeta de salida.

Ejemplo (Linux x86_64, desde el repositorio Spark-Droid):

```bash
python3 scripts/build_spark_droid_android.py \
  --core ./vendor/droidplay-core \
  --input /ruta/a/tu-dump.nup \
  --keys /ruta/privada/prod.keys \
  --sdk "$ANDROID_HOME"
```

El wrapper **no** sube el dump ni las claves. El builder upstream debe confirmar que el contenido corresponde al Title ID y a `v327680`; si esa versión no está presente, la compilación debe detenerse.

**Límite pendiente:** el wrapper prepara e incorpora las bibliotecas nativas, pero todavía no instala el árbol de datos generado por el builder en el directorio privado de Spark-Droid. Por ello, el APK resultante no debe considerarse todavía una versión jugable. Falta el importador del paquete de datos y la comprobación real del menú principal en el POCO F7 Ultra.
