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

El pipeline reutiliza extracción, reescritura de módulos, compilación del host ARM64, shaders SPIR-V y empaquetado. Requiere un host de compilación Linux x86_64 y las dependencias enumeradas por `--check` (Python, .NET, Android SDK/NDK, CMake y herramientas nativas).

Que exista el backend Android no demuestra que el perfil específico de Sparking! ZERO ya esté validado en Android. Se deben revisar especialmente el tamaño de memoria reservado, el reemplazo del asignador Unreal, los shaders inline y el comportamiento de la cola NVN.

## Estado de la migración del launcher

Esta rama cambia la referencia del submódulo a DroidPlay Core y conserva el proyecto Android Spark-Droid. El launcher aún no está conectado al ciclo de vida del host DroidPlay: los selectores y el staging no deben confundirse con una importación/compilación real. El botón de ejecución debe permanecer bloqueado hasta integrar el inspector, la preparación y el arranque real.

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
- Launcher Spark-Droid ya integrado con el host: **pendiente**.
- Juego funcional en el POCO F7 Ultra: **pendiente de prueba real**.

No se deben prometer 60 ni 120 FPS. Los valores del perfil provienen de las pruebas Mac, no de un benchmark Android.
