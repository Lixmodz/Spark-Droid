# Spark-Droid

Launcher Android dedicado a **DRAGON BALL: Sparking! ZERO** (Nintendo Switch), basado en el enfoque ARM64 nativo de nx2Arm/nx2android.

> **Estado: base del launcher y host upstream compilados en CI; el runtime completo todavía no está integrado y el juego no está validado.**

## Objetivo

Crear una aplicación Android vertical para preparar, validar, recopilar y ejecutar una instalación local del juego, sin alojar ni distribuir contenido del juego ni claves.

### Perfil objetivo

| Campo | Valor |
|---|---|
| Juego | DRAGON BALL: Sparking! ZERO |
| Title ID | `010035F022078000` |
| Versión de referencia | `2.0.76` |
| Arquitectura Android | `arm64-v8a` |
| API gráfica | Vulkan |
| GPU de referencia del usuario | Qualcomm Adreno 830 |
| Objetivo de rendimiento | 60 FPS (objetivo, no garantía) |

La lista de compatibilidad de nx2Arm marca este perfil como pendiente (`[ ]`). La versión 2.0.76 y los 60 FPS son datos del perfil de referencia, no una prueba de que el juego ya funcione en Android.

## Flujo previsto

1. Seleccionar el dump propio del juego base o una carpeta que contenga los archivos admitidos.
2. Seleccionar opcionalmente la actualización y el contenido adicional propio.
3. Inspeccionar Title ID, versiones y contenido detectado.
4. Mostrar por separado el estado del juego base, update y cada DLC.
5. Ejecutar el pipeline ARM64 compatible y generar el paquete de datos.
6. Validar el paquete y guardar logs de compilación y ejecución.
7. Iniciar el juego únicamente cuando las comprobaciones requeridas hayan pasado.

nx2Arm documenta que una carpeta de juego o un dump combinado NSP/XCI puede contener el juego base, updates y DLC; el CLI también enumera por separado las actualizaciones y los DLC detectados. Spark-Droid debe verificar el comportamiento exacto del pipeline antes de prometer compatibilidad con archivos separados.

## Principios

- No incluir ROMs, NSP/XCI, actualizaciones, DLC, claves ni firmware en Git.
- No solicitar ni almacenar claves en el repositorio; la configuración sensible permanece local en el dispositivo.
- No mostrar "compatible" solo porque se haya reconocido el nombre o Title ID.
- Diferenciar **detectado**, **validado**, **procesado** y **probado en ejecución**.
- No declarar el juego funcional hasta superar una prueba real de arranque y llegar al menú principal.
- Mantener el launcher vertical; la sesión de juego podrá usar la orientación que requiera el motor.

## Motor y licencias

El candidato técnico es nx2Arm, basado en nx2android. Antes de integrar o modificar su código se debe conservar su licencia y avisos, revisar dependencias y separar claramente el código original de Spark-Droid. No se copiará contenido de juegos.

## Estado actual verificado

- [x] Repositorio y submódulo nx2arm fijados a una revisión reproducible.
- [x] Launcher vertical Spark-Droid con identidad `com.lixmodz.sparkdroid`.
- [x] Selectores SAF para base, update, DLC y carpeta.
- [x] Staging local con jerarquía de carpetas, límites y limpieza ante error.
- [x] Diagnóstico estático que no se presenta como comprobación real del guest.
- [x] Auditoría automatizada de interfaces críticas del host upstream.
- [x] CI: `verify-upstream` correcto.
- [x] CI: APK de la base Spark-Droid compilada.
- [x] CI: host Android upstream compilado con `-PnoPayload` (solo smoke test, no runtime).
- [x] Referencia de los datos recuperados del ZIP documentada en [docs/REFERENCIA_ZIP_SPARKING_ZERO.md](docs/REFERENCIA_ZIP_SPARKING_ZERO.md).
- [ ] Migrar el host upstream completo al único paquete Spark-Droid.
- [ ] Integrar EnvironmentSetup, GuestProcessLauncher, servicios, inspector y runner.
- [ ] Empaquetar rootfs, toolchain, Python, .NET, loader Vulkan y bibliotecas ARM64 en el pipeline final.
- [ ] Conectar la inspección real de base, update y DLC.
- [ ] Portar y validar el perfil Android de Sparking! ZERO.
- [ ] Prueba real en el POCO F7 Ultra, con evidencia de llegada al menú principal.

La ejecución CI `49351304634` terminó correctamente el 14-12-2026 sobre el commit `2b3674fa`. Sus tres trabajos (`verify-upstream`, `build` y `upstream-host-smoke`) finalizaron correctamente. El artefacto `Spark-Droid-debug` es la base del launcher; `nx2arm-upstream-host-smoke-only` es una APK upstream separada, sin payload, usada únicamente para comprobar que el host original compila. Una segunda ejecución del mismo commit (`49351320056`) tuvo un fallo transitorio al resolver el plugin Kotlin Compose durante el smoke test upstream, aunque la verificación de fuentes y el build Spark-Droid sí pasaron. Ninguno de esos artefactos demuestra que Sparking! ZERO arranque en Android.
