# Plan técnico — Spark-Droid

## 1. Perfil del juego

- Nombre: DRAGON BALL: Sparking! ZERO
- Title ID: `010035F022078000`
- Versión de referencia: `2.0.76`
- Estado en el checklist público de nx2Arm consultado para esta base: pendiente, no marcado como jugable.
- 60 FPS: objetivo de perfil, no resultado medido.

## 2. Entrada de archivos

El CLI de nx2Arm describe dos formas de entrada:
- Un dump combinado NSP/XCI que ya contiene base, actualización y DLC.
- Una carpeta de juego que contiene los archivos del juego base, updates y DLC.

Por tanto, Spark-Droid debe permitir seleccionar una carpeta de entrada o un dump combinado compatible. Si el usuario selecciona base, update y DLC como archivos separados, la app debe verificar si el pipeline acepta esa disposición. No debe concatenarlos ni renombrarlos como si fueran un único dump.

La interfaz mostrará:
- Juego base: no seleccionado / detectado / validado.
- Actualización: no detectada / detectada / validada.
- DLC: lista individual con estado de detección y validación.
- Conflictos: Title ID distinto, versión no identificada, contenido duplicado o estructura incompleta.

## 3. Flujo de preparación

1. El usuario elige los archivos propios mediante el selector de Android.
2. El validador obtiene metadatos disponibles sin modificar los archivos originales.
3. El inspector del motor determina qué contenido reconoce realmente.
4. Se presenta un resumen antes de iniciar el proceso.
5. El pipeline autorizado genera el paquete de datos en almacenamiento privado de la app.
6. Se valida que el paquete final tenga los componentes requeridos.
7. Se guarda un log detallado y se habilita "Jugar" solo si el resultado es válido.

No se implementará lógica propia para eludir cifrado, DRM o controles de acceso. El procesamiento se delegará al pipeline legítimo y documentado, usando los archivos y credenciales de propiedad del usuario.

## 4. Diagnóstico del dispositivo

Datos de referencia compartidos por el usuario:
- POCO F7 Ultra.
- Snapdragon 8 Elite.
- GPU Adreno 830.
- 16 GB RAM.
- Android 17 / API 37 (según diagnóstico reciente compartido).

El ZIP de diagnóstico revisado anteriormente registraba:
- Title ID `010035F022078000`.
- Versión `2.0.76`.
- Vulkan/Turnip inicializados.
- Proceso del juego iniciado y actividad de frames durante la sesión registrada.
- GPU reportada en ese log: Adreno 740, no Adreno 830.

Ese ZIP es evidencia de una sesión previa en otro entorno de GPU; no demuestra compatibilidad en el POCO F7 Ultra ni reemplaza los archivos del juego.

## 5. Pruebas de aceptación

- [ ] APK se instala y abre sin cierre inesperado.
- [ ] Selector permite elegir carpeta/dump sin permisos amplios innecesarios.
- [ ] El inspector identifica el Title ID esperado.
- [ ] Update 2.0.76 se identifica y su estado queda visible.
- [ ] Cada DLC se lista individualmente solo cuando el motor lo detecta.
- [ ] Los errores muestran causa y log exportable.
- [ ] La recopilación termina y valida el paquete resultante.
- [ ] El motor inicia el juego sin bucle de relanzamiento.
- [ ] Se supera la pantalla inicial y se llega al menú principal.
- [ ] Se comprueba una partida y la estabilidad antes de declarar jugable.
- [ ] FPS y temperatura se miden; 60 FPS no se anuncian como garantizados.

## 6. Separación de estados

Usar estados inequívocos:
- `NOT_SELECTED`
- `SELECTED`
- `DETECTED`
- `VALIDATED`
- `PROCESSING`
- `PROCESSED`
- `RUNTIME_TESTED`
- `FAILED`

No convertir automáticamente `DETECTED` en `VALIDATED` ni `PROCESSED` en `RUNTIME_TESTED`.

## 7. Integración del motor

Antes de portar código:
1. Fijar commit/tag exacto de nx2Arm/nx2android.
2. Revisar licencia GPL-3.0 y avisos de terceros.
3. Identificar módulos Android, pipeline de port, host/runtime, Vulkan y gestión de drivers.
4. Confirmar cómo el pipeline acepta actualizaciones y DLC por separado.
5. Documentar cambios de Spark-Droid y mantener avisos de copyright.
