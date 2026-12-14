# Plan de migración del runtime nx2arm a Spark-Droid

> **Decisión vigente:** la estrategia de integración anterior de este documento queda reemplazada por [DECISION_HOST_UPSTREAM.md](DECISION_HOST_UPSTREAM.md). La base del APK final será el host Android upstream nx2arm; la interfaz vertical y el flujo SAF de Spark-Droid se migrarán a ese host. No se integrarán las dos aplicaciones como módulos instalables separados.

## Objetivo

Conservar el Launcher vertical de Spark-Droid y convertirlo en la interfaz principal del runtime nx2arm. El resultado buscado es una sola APK instalable, no un botón que abra otra aplicación ni una compilación que solo contenga el código fuente.

## Decisión de arquitectura

El submódulo upstream se mantiene fijado como fuente de referencia. No se añade como `implementation(project(...))`: upstream es una aplicación completa (`com.nx.arm`) con manifiesto, `Application`, Hilt, servicios, Compose, recursos y payload propios.

La ruta elegida es una migración controlada del host Android upstream hacia Spark-Droid:

1. Tomar como base técnica el módulo Android upstream porque ya contiene el ciclo de vida del entorno, el guest launcher, los servicios de port y el host Vulkan.
2. Trasladar la interfaz vertical y el flujo SAF/staging de Spark-Droid a esa aplicación, preservando `applicationId = com.lixmodz.sparkdroid` y el aspecto del Launcher.
3. Mantener los paquetes internos upstream inicialmente para reducir cambios de imports; renombrar paquetes solo si hay una razón técnica comprobada.
4. Integrar el perfil del juego y la selección de NSP/XCI/update/DLC mediante el inspector real, sin simular resultados.
5. Incorporar el payload completo y el pipeline oficial de empaquetado. Una compilación Gradle sin payload no se considera runtime integrado.
6. Habilitar el port experimental solo después de comprobar la inspección real y validar el entorno en un dispositivo ARM64.

## Inventario upstream que debe migrarse como conjunto

- Aplicación: `android/app/src/main`, incluido el manifiesto, `NxApp`, `MainActivity`, `PortService` y `ExportService`.
- Capas de datos/dominio/guest: `com.nx.android.data`, `domain`, `core`, `game`, `appstate` y los paquetes relacionados.
- Host nativo y JNI: `nxnative/`, las bibliotecas arm64 y el loader Vulkan.
- Inspector/porter: `porter/phone_cli.py`, `porter/phone_port.py` y módulos Python importados.
- Payload y toolchain: rootfs glibc, Python 3.13, clang/NDK, .NET runtime, herramientas C# precompiladas, glslc, módulos Python y hooks de Vulkan.
- Recursos y configuración: assets, recursos Android, perfiles y configs compatibles con la revisión fijada.

No se deben copiar clases aisladas hasta conocer sus dependencias y bindings Hilt. La migración por carpetas incompletas produciría una APK que compila parcialmente pero falla al preparar el entorno o ejecutar el guest.

## Construcción del runtime

El flujo oficial está en `third_party/nx2arm/packaging/android-apk/build_apk.sh`. Requiere, entre otros, `gh`, Python 3.11+, JDK 17, Android SDK/NDK y .NET SDK. El script descarga/prepara el rootfs, toolchain, payload, herramientas C# y loader Vulkan antes de ejecutar Gradle.

El build de CI actual de Spark-Droid ejecuta únicamente `assembleDebug`: sirve para validar el Launcher, pero no genera `payload.pkg`, no compila `libadrenotools.so` y no acredita que el guest pueda arrancar. El pipeline completo debe ser un job separado y explícito, con caché y artefactos versionados; no debe activarse hasta tener instaladas las herramientas y una fuente de payload reproducible.

## Restricciones y controles

- No cambiar el target SDK de forma automática. Upstream fija target 28 por la ejecución de binarios Linux dentro del directorio privado y las restricciones W^X que aparecen con target 29+. Hay que probar instalación, actualización y ejecución en Android actual antes de modificarlo.
- No incluir ni subir NSP/XCI, actualizaciones, DLC, firmware ni claves.
- Las claves, si la app las necesita, se seleccionan localmente por el usuario; nunca se registran en logs ni se envían a CI.
- Mantener avisos y cumplimiento GPL-3.0 para el código upstream y sus modificaciones.
- No habilitar «Jugar» por el mero hecho de compilar.
- El perfil `010035F022078000` de DRAGON BALL: Sparking! ZERO aparece como no validado para Android en la revisión upstream fijada. Todo primer intento debe quedar marcado como experimental, sin prometer compatibilidad ni FPS.

## Criterios de aceptación por fase

| Fase | Aceptación |
|---|---|
| A. Fuente y CI | Submódulo fijado, clases y scripts críticos presentes, pruebas de sintaxis del empaquetador. |
| B. Host Android | La app conserva su identidad Spark-Droid, abre en vertical y prepara/verifica el entorno upstream. |
| C. Inspector | El usuario selecciona archivos propios; el inspector real devuelve JSON con Title ID, versión, base/update/DLC y errores. |
| D. Payload | APK incluye payload y bibliotecas arm64; primer inicio despliega y valida el entorno. |
| E. Port experimental | El porter termina, genera el data pack y deja logs reproducibles. |
| F. Ejecución | El host Vulkan inicia el juego y supera pruebas de estabilidad en el dispositivo objetivo. |

La fase A no implica que B–F estén completas.


## Compatibilidad comprobada entre los dos hosts

La revisión fijada de nx2arm declara actualmente:

- `namespace = com.nx.android` y `applicationId = com.nx.arm`.
- `minSdk = 28`, `targetSdk = 28`, `compileSdk = 37`.
- Activity principal bloqueada a `sensorLandscape`; también la pantalla de juego está en horizontal.
- Plugins Android Gradle 9.4.1, Kotlin Compose 2.4.20, KSP 2.3.6 y Hilt 2.60.1.
- ABI `arm64-v8a` únicamente.
- `NxApp` como clase `Application`, Hilt y servicios propios para portar/exportar.

Spark-Droid, en cambio, conserva el host ligero Kotlin/Views y un manifiesto/flujo vertical. Por tanto, copiar solamente `PortInspector.kt` o añadir el proyecto upstream como dependencia no resuelve la integración: el inspector necesita `GuestProcessLauncher`, `EnvironmentSetup`, `AppPaths`, bindings Hilt y el payload que despliega el guest.

### Secuencia de migración segura

1. Resolver primero la estrategia de Gradle: integrar el host upstream en el módulo app o trasladar sus fuentes y plugins al módulo Spark-Droid. No crear una segunda app instalable con `com.nx.arm`.
2. Adaptar el manifiesto upstream al identificador Spark-Droid y revisar authorities de providers, permisos, servicios, procesos y exported flags para evitar colisiones.
3. Reemplazar la Activity horizontal por una Activity que conserve la navegación vertical Spark-Droid, manteniendo las dependencias y ViewModels/servicios upstream requeridos.
4. Migrar la lógica de entorno completa y validar que el primer arranque despliega el payload y que `EnvironmentSetup` marca el entorno listo.
5. Conectar SAF de Spark-Droid al inspector upstream mediante copias/archivos locales compatibles, sin asumir que todo URI de SAF es una ruta Linux accesible.
6. Solo después conectar el porter y probar una ejecución real.

El paso 1 es bloqueante: no se debe producir una APK híbrida mezclando versiones de plugins incompatibles ni declarar el runtime integrado hasta completar y probar esa migración.


## Staging de carpetas SAF en Spark-Droid

La pantalla del Launcher ya puede recorrer una carpeta seleccionada mediante Storage Access Framework y localizar archivos NSP/XCI en subcarpetas. El recorrido:
- usa los URI concedidos por Android, sin convertirlos en rutas absolutas;
- limita la búsqueda a 500 archivos y 16 niveles de profundidad;
- evita volver a recorrer el mismo identificador de documento;
- combina los resultados con base/update/DLC elegidos individualmente y evita duplicar URI;
- muestra el número de archivos y el tamaño estimado antes de crear la copia privada;
- elimina la copia parcial si ocurre un error durante la transferencia.

Esto es únicamente staging de archivos. No extrae contenido, no combina paquetes, no valida Title ID ni versión y no ejecuta el porter. La carpeta privada resultante es la entrada prevista para `python -m porter.phone_cli inspect <carpeta> --json` una vez integrado el guest. La respuesta upstream incluye Title ID, base, actualizaciones, DLC, perfil, versiones detectadas, compatibilidad y motivo; la inspección no extrae ni convierte los paquetes. Esta llamada todavía no está conectada porque Spark-Droid aún no integra `EnvironmentSetup` ni `GuestProcessLauncher`. La copia conserva la ruta relativa de las subcarpetas seleccionadas (sanitizando cada segmento y evitando rutas fuera del destino), para no mezclar paquetes que tengan el mismo nombre en carpetas distintas. Los archivos elegidos individualmente quedan en la raíz de staging. Esto prepara mejor la entrada para el inspector, pero no se debe interpretar como un port completo.

## Nueva validación automatizada del host upstream

El workflow ahora separa tres responsabilidades:

- `verify-upstream`: comprueba el pin exacto y la presencia/sintaxis de los componentes fuente.
- `upstream-host-smoke`: ejecuta el Gradle Wrapper propio de nx2arm con `-PnoPayload` para comprobar que su host Android compila sin descargar/embutir el payload de cientos de MB. El APK resultante es solo un artefacto de diagnóstico upstream (`com.nx.arm`), no es Spark-Droid y no se debe instalar como la versión del Launcher.
- `build`: sigue compilando la APK del Launcher Spark-Droid por separado.

Esta prueba reduce el riesgo de comenzar la migración desde un host upstream que ni siquiera compila, pero no integra sus fuentes en la APK de Spark-Droid. Si el smoke build falla, primero se corrige o documenta el bloqueo upstream; si pasa, el siguiente cambio debe ser la migración de manifiesto, dependencias y servicios al módulo final, no enlazar dos APKs.


## Auditoría de integración de la revisión upstream fijada

Auditoría de árbol realizada sobre `zFitness/nx2arm@ac679f3aa1a3d6b41d590e409c692a04e8734bf` (conteos de archivos del árbol Git, no estimaciones):

| Área | Archivos |
|---|---:|
| Kotlin Android en `android/app/src/main` | 250 |
| Java Android | 1 |
| Recursos Android | 9 |
| Assets Android | 22 |
| Módulos Python bajo `porter/` | 29 |
| Fuentes/headers C Android bajo `nxnative/dm/android` | 79 |
| Fuentes/headers nativos C/C++/ASM en `nxnative/` | 507 |

### Bloqueos de compatibilidad confirmados

| Elemento | Spark-Droid actual | nx2arm fijado | Consecuencia |
|---|---|---|---|
| Android Gradle Plugin | 8.7.3 | 9.4.1 | Hay que actualizar plugin y validar el wrapper antes de migrar fuentes. |
| Gradle Wrapper | 8.9 | 9.8.0 | No se puede usar el wrapper actual con el plugin upstream. |
| Kotlin | 2.0.21 | Compose plugin 2.4.20 | Requiere alinear plugin y compilador Compose. |
| KSP / Hilt | No configurados | KSP 2.3.6 / Hilt 2.60.1 | Deben añadirse junto con módulos y bindings; copiar servicios aislados no compila. |
| compileSdk | 35 | 37 | Debe instalarse SDK 37. |
| minSdk / targetSdk | 26 / 35 | 28 / 28 | La migración debe revisar el mínimo y conservar target 28 mientras se valida W^X del guest. |
| UI/orientación | Views, vertical | Compose, sensorLandscape | La Activity principal upstream no se puede conservar tal cual; hay que trasladar su lógica a la navegación vertical. |
| Application | Activity simple | `NxApp` + Hilt | Requiere migrar `Application`, inyección y módulos. |
| ABI | Sin runtime nativo empaquetado | arm64-v8a + loader Vulkan | Faltan NDK, bibliotecas JNI y empaquetado legacy de JNI. |

### Hallazgo sobre el inspector

El inspector no es un ejecutable Kotlin independiente. `PortInspector`/ `PortRunner` dependen del entorno invitado, `EnvironmentSetup`, `GuestProcessLauncher`, rutas privadas y los módulos Python del porter. El modo Android se implementa en `porter/phone_cli.py` y `porter/phone_port.py`; este último importa el pipeline, perfiles, parser NSP/XCI, toolchain y utilidades compartidas. Por tanto, la siguiente integración útil debe ser una unidad vertical completa (entorno + invocación Python + salida JSON), no copiar únicamente una clase de inspector.

### Decisión para el siguiente cambio

No se modifica todavía la versión de Gradle ni el manifiesto del Launcher: un salto directo a AGP 9.4.1/Gradle 9.8.0, target 28 y Hilt cambia la base de compilación y el comportamiento de instalación al mismo tiempo. Primero se prepara un módulo de host aislado con sus plugins y wrapper compatibles, o se migra el host en un cambio único con una CI de aceptación. No se mezcla a medias el host Compose con el Launcher Views ni se crea un segundo applicationId. El botón de ejecución sigue bloqueado hasta que esa unidad compile, despliegue entorno e inspeccione un dump local de prueba.


## Diagnóstico estático añadido al Launcher

Se añadió una acción de diagnóstico que comprueba cuatro prerrequisitos observables desde la APK final: ABI `arm64-v8a`, directorio privado `files/rootfs`, directorio `files/tool` y presencia de `libadrenotools.so` en el directorio nativo de la aplicación. El resultado se escribe en el registro de Spark-Droid.

Estas comprobaciones solo indican si existen los elementos esperados. No inspeccionan su integridad, no ejecutan procesos Linux y no sustituyen `EnvironmentSetup.ready`. El diagnóstico se mantiene deliberadamente separado del botón Jugar, que sigue bloqueado hasta integrar el host real.


## Contrato confirmado del runtime upstream (auditoría de código)

Se revisaron las implementaciones reales de `EnvironmentSetup`, `GuestProcessLauncher`, `PortInspector`, `PortRunner` y `AppPaths` en el pin upstream. El contrato mínimo que Spark-Droid debe integrar es:

- `EnvironmentSetup`: expone `ready` y `lastCheck`; además `needsRebuild()`, `rebuild(onProgress)` y `patchInterpreters()`. No basta con comprobar que existan las carpetas `rootfs` y `tool`: el entorno debe declarar que está preparado y poder reconstruirse.
- `GuestProcessLauncher`: expone `guestEnv()` y `guest(args, extra)`. Es la frontera que inicia Python dentro del Linux guest; no se debe reemplazar por `Runtime.exec("python")` del Android host.
- `AppPaths`: define las rutas privadas compartidas (`rootfs`, `tool`, `configs`, `home`, `nx2a`, `tmp`, `ports`, `work`, `runtimes` y `mods`). Spark-Droid debe usar una única instancia coherente para staging, entorno, perfiles y salida.
- `PortInspector`: exige `environment.ready == true`, ejecuta `-m porter.phone_cli inspect <ruta> --json` en el guest, puede pasar una ruta de claves seleccionada localmente y aplica un timeout de 90 segundos. La salida JSON se decodifica con `GameInfoJson`; errores, timeout y entorno no listo son estados distintos.
- `PortRunner`: inicia `-m porter.phone_cli port ... --progress json --app`, administra el proceso, combina stdout/stderr, propaga el código de salida y permite cancelar. La pantalla no debe tratar la creación del proceso como éxito: solo un código de salida correcto y la salida final esperada pueden marcar el port como completado.

### Pipeline de empaquetado: dependencias no opcionales

La inspección del script `packaging/android-apk/build_apk.sh` confirma que el APK funcional necesita preparar, antes de Gradle, el rootfs ARM64, toolchain/NDK y glslc, árbol de herramientas Python, herramientas C# precompiladas y loader Vulkan `libadrenotools.so`. El script usa además `gh`, Python 3.11+ y un JDK compatible. La opción `--no-payload` omite deliberadamente el entorno y solo sirve para compilar el host si el dispositivo ya tiene el payload desplegado; no es un modo de distribución funcional.

### Orden de implementación obligatorio

1. **Base de compilación**: alinear wrapper, AGP, Kotlin/Compose, KSP y Hilt con la revisión upstream en un cambio aislado; mantener una sola app y conservar `com.lixmodz.sparkdroid`.
2. **Host y manifiesto**: integrar `NxApp`, módulos Hilt, servicios, providers, permisos y bibliotecas JNI; revisar cada componente y mantener la Activity/flujo visual Spark-Droid en vertical.
3. **Entorno real**: incorporar el instalador/desplegador de payload y `EnvironmentSetup`; añadir un diagnóstico que ejecute una comprobación real del guest, no solo `File.exists()`.
4. **Inspector real**: conectar la carpeta privada staging con `PortInspector`; mostrar Title ID, base, updates, DLC, perfil, estado Android y motivo devuelto por el JSON. No mostrar compatibilidad inferida por extensión o nombre.
5. **Port y salida**: conectar `PortRunner`, progreso/cancelación, código de salida y ubicación del resultado. Mantener Jugar deshabilitado hasta completar esta fase.
6. **Prueba de dispositivo**: instalar la APK Spark-Droid resultante en ARM64, comprobar primer despliegue, ejecutar inspector y después un caso de port de prueba permitido. La compilación CI no sustituye esta prueba.

**Estado al cierre de esta auditoría:** el Launcher conserva selección y staging SAF, y el CI comprueba el host fuente upstream por separado. Ninguna de las interfaces anteriores está todavía integrada en Spark-Droid; el inspector, el guest y el port siguen pendientes. No se cambia el estado del botón Jugar.
