# Estado de integración de nx2arm

## Fuente upstream fijada

El repositorio incorpora `zFitness/nx2arm` como submódulo Git en `third_party/nx2arm`, fijado al commit:

`ac679f3aa1a3d6b41d590e409c692a04e8734bf5` (rama upstream `arm-quick`).

Para clonar el código upstream junto con Spark-Droid:

```bash
git clone --recurse-submodules https://github.com/Lixmodz/Spark-Droid.git
```

Si ya se clonó sin submódulos:

```bash
git submodule update --init --recursive
```

El submódulo fija una revisión reproducible del código fuente y conserva su historial/licencia; **no significa que nx2arm ya esté enlazado al APK Spark-Droid**.

## Hallazgos verificados

- El upstream incluye un flujo Android basado en `porter.phone_cli`.
- El inspector real se ejecuta como `python -m porter.phone_cli inspect <archivo-o-carpeta> --json`.
- El escáner acepta un NSP/XCI o una carpeta con archivos de juego; al escanear carpeta busca base, actualizaciones y DLC.
- El comando de port upstream es `python -m porter.phone_cli port <archivo-o-carpeta> -k <ruta-de-keys> --app`. La app no debe solicitar, distribuir ni subir claves al repositorio.
- El modo Android necesita un entorno Linux invitado, Python 3.13, toolchain ARM64/NDK, clang, .NET runtime, herramientas C# precompiladas, host Vulkan y bibliotecas auxiliares.
- El payload upstream se documenta como aproximadamente 178 MB comprimido dentro del APK y 553 MB desplegado.
- El build completo se prepara con `packaging/android-apk/build_apk.sh`; un build Gradle aislado no crea el payload.

## Incompatibilidad de integración detectada

El módulo upstream no se puede añadir directamente como `implementation(project(...))` al módulo actual:

- upstream es una aplicación Android completa (`com.nx.arm`, namespace `com.nx.android`), no una librería Android.
- usa Android Gradle Plugin 9.4.1, Kotlin Compose 2.4.20, KSP y Hilt; Spark-Droid usa una configuración Gradle/AGP distinta.
- el manifiesto, servicios, clases de aplicación, recursos y dependencias upstream forman parte de su propio ciclo de vida.
- el pipeline de payload compila herramientas nativas y C# fuera de Gradle; no basta con copiar las clases Kotlin.
- upstream declara minSdk 28 y targetSdk 28 deliberadamente por la ejecución de binarios Linux dentro del directorio privado de la app. Spark-Droid debe revisar esa decisión antes de intentar ejecutar el guest.

Por eso se fija el código upstream como submódulo antes de empezar una migración controlada. No se ha mezclado el manifiesto ni se ha reemplazado la interfaz vertical de Spark-Droid.

## Estado de DRAGON BALL: Sparking! ZERO

En `docs/PORT_CHECKLIST.md` del upstream fijado aparece:

`DRAGON BALL: Sparking! ZERO · 010035F022078000 · 2.0.76 · 60 fps`

sin marcar (`[ ]`). Eso significa que existe una referencia/perfil, pero no una configuración Android `android.tsv` validada.

- El perfil no demuestra que el juego arranque.
- 60 fps es un dato del perfil, no un benchmark.
- La compatibilidad Android no está confirmada.
- No se debe habilitar «Jugar» hasta integrar el runtime y verificar el resultado real.

## Estado de Spark-Droid

- Launcher Android vertical independiente.
- Selectores SAF para base NSP/XCI, update, DLC y carpeta.
- Permisos URI persistentes.
- Preparación local optativa de archivos seleccionados y de carpetas SAF, con comprobación de espacio, progreso y limpieza en caso de error.
- El recorrido de carpetas SAF busca NSP/XCI en subcarpetas, limita el escaneo a 500 archivos y 16 niveles y conserva la jerarquía relativa durante la copia.
- Los nombres y extensiones se conservan (sanitizando segmentos de ruta) para facilitar la inspección upstream.
- El inspector real todavía no está conectado. No se muestra un resultado ficticio.

## Contrato de entrada/salida del inspector upstream

La revisión fijada expone `python -m porter.phone_cli inspect <archivo-o-carpeta> --json`. Para la integración de Spark-Droid, el candidato de entrada es la carpeta privada devuelta por `GameFileStager.copy(...)`, no el URI SAF original: el proceso Linux invitado necesita una ruta local legible. El inspector escanea esa carpeta y devuelve JSON con `title_id`, `base`, `updates[]`, `dlc[]`, `profile`, `android`, `versions[]`, `pack`, `supported`, `reason`, `compressed[]` y `experimental`. La inspección no extrae ni convierte paquetes. Si el dump no contiene un ticket o etiqueta de Title ID, upstream puede necesitar una ruta local de claves seleccionada por el usuario; no se deben registrar sus contenidos ni incorporarlas al repositorio. Spark-Droid aún no tiene el guest launcher ni `EnvironmentSetup`, por lo que este contrato describe la integración pendiente y no una función ya disponible.

## Referencia del ZIP de diagnóstico del juego

Los datos recuperados del ZIP anterior están documentados en [REFERENCIA_ZIP_SPARKING_ZERO.md](REFERENCIA_ZIP_SPARKING_ZERO.md). La referencia identifica `010035F022078000`, versión `2.0.76`, los archivos de log/entorno/JSON y las cachés Vulkan. También registra que las métricas proceden de Adreno 740, no del Adreno 830 del dispositivo destino. El ZIP original no está disponible en los archivos de esta sesión, así que esos datos aún deben cotejarse con el adjunto antes de extraer parámetros concretos. Las cachés de shaders/pipelines no se deben asumir portables entre GPUs o drivers.

## Ruta de integración pendiente

1. Migrar las clases upstream necesarias de entorno, guest launcher, inspector, runner, almacenamiento y servicio, adaptando los paquetes y el ciclo de vida a Spark-Droid.
2. Incorporar el pipeline oficial de construcción del payload, toolchain, .NET y bibliotecas nativas en CI; validar hashes y procedencia de los artefactos.
3. Mantener las licencias GPL-3.0 y todos los avisos de componentes redistribuidos.
4. Adaptar el target SDK y la política de ejecución con pruebas reales; no elevarlo a ciegas, porque Android aplica restricciones W^X a binarios en el almacenamiento privado.
5. Conectar el directorio preparado al inspector real y mostrar su JSON, errores y logs.
6. Solo después de una inspección satisfactoria, habilitar el intento de port; el perfil de Sparking! ZERO sigue siendo experimental/no validado.

No se incluyen juegos, actualizaciones, DLC, firmware ni claves. La compilación del launcher no equivale a una prueba del motor ni del juego.


## Última verificación CI

El commit `2b3674fa35d68d87e0c46795e6766eb1accd3f49` pasó la ejecución `49351304634` el 14-12-2026:

- `verify-upstream`: correcto.
- `build`: correcto; compila el APK del launcher Spark-Droid.
- `upstream-host-smoke`: correcto; compila el host original nx2arm con `-PnoPayload`.

Una segunda ejecución del mismo commit (`49351320056`) falló únicamente en la resolución del plugin Kotlin Compose durante el smoke test upstream; los trabajos de verificación de fuentes y build del launcher pasaron. La existencia de una ejecución completa correcta confirma que el host upstream puede compilarse en CI, pero no elimina la necesidad de resolver y probar el empaquetado del payload.

Los artefactos de ambas compilaciones no deben confundirse: el host smoke es una APK independiente y sin payload; no se puede instalar como si fuera Spark-Droid ni demuestra que el runtime invitado esté listo.
