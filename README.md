# Spark-Droid

Launcher Android dedicado a **DRAGON BALL: Sparking! ZERO** (Nintendo Switch), basado en el enfoque ARM64 nativo de nx2Arm/nx2android.

> **Estado: FUNDACIÓN DEL PROYECTO — todavía no hay APK funcional ni motor integrado.**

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

## Estado actual

- [x] Repositorio creado.
- [x] Perfil objetivo y Title ID documentados.
- [x] Requisitos de diagnóstico inicial registrados.
- [ ] Auditoría completa del pipeline y sus formatos de entrada.
- [ ] Integración del motor Android ARM64.
- [ ] Interfaz del launcher.
- [ ] Detección y validación de base, update y DLC.
- [ ] APK compilable.
- [ ] Prueba real en dispositivo.
