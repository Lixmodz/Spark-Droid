# Plan de migración del runtime nx2arm a Spark-Droid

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
