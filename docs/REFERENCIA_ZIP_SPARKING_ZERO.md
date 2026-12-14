# Referencia técnica: ZIP de diagnóstico de Sparking! ZERO

## Identificación recuperada

Este documento registra los datos del ZIP de diagnóstico que el usuario compartió anteriormente. El adjunto original no está actualmente disponible en el repositorio ni en la Library de esta sesión; por eso los datos siguientes se conservan como referencia histórica y deberán cotejarse con el ZIP original antes de convertirlos en configuración del runtime.

- Juego: DRAGON BALL: Sparking! ZERO (Nintendo Switch)
- Title ID: `010035F022078000`
- Versión reportada: `2.0.76`
- Archivos de diagnóstico reportados: 92
- Tamaño total reportado: 7.67 GB
- Motor reportado: Unreal Engine
- API gráfica reportada: Vulkan con Turnip
- Objetivo de perfil reportado: 60 FPS (no es una garantía ni un benchmark de Spark-Droid)

## Archivos de diagnóstico identificados

- `log.txt`
- `env.txt`
- `nx2a-data.json`
- `shaders.dmsv`
- `vk_pipeline_cache.bin`
- `vk_pipelines.bin`
- `nintendo_ext.ttf`

El ZIP se describió como diagnóstico/datos de ejecución. No se identificó como un volcado completo del juego ni como un paquete que contenga RomFS/ExeFS. Los 92 archivos y 7.67 GB son valores reportados por el diagnóstico, no el contenido incluido en el ZIP.

## Métricas reportadas en ese entorno

- GPU: Adreno 740
- Duración observada: más de 13 minutos
- Frame time p50: 33.18 ms
- Frame time p95: 42.37 ms
- VRAM aproximada: 2.3 GB

Estas métricas pertenecen al dispositivo del ZIP. No deben copiarse como valores de referencia de rendimiento del POCO F7 Ultra, cuya GPU es Adreno 830.

## Cómo debe usarse en Spark-Droid

1. Usar `nx2a-data.json` y `env.txt` para conocer el formato y las capacidades que el runtime de origen expone, una vez que el ZIP original esté disponible para inspección.
2. Usar `log.txt` como referencia de secuencia de inicialización y diagnóstico, no como prueba de que el mismo flujo ya funciona en Spark-Droid.
3. Tratar los archivos de caché de shaders/pipelines como datos específicos del entorno de origen. No asumir que son portables entre GPU, driver, versión de Vulkan o compilación.
4. No fijar Adreno 740, 60 FPS, versión 2.0.76 ni compatibilidad como requisitos obligatorios del dispositivo destino sin validación.
5. Mantener el perfil Android del juego como experimental hasta que el inspector upstream reconozca los archivos y el port/runtime complete una ejecución real en el POCO F7 Ultra.

## Separación de responsabilidades

- El ZIP de diagnóstico sirve para estudiar configuración, logs y artefactos de ejecución.
- El submódulo nx2arm aporta el código fuente del host, porter y runtime.
- Los archivos del juego deben ser seleccionados localmente por el usuario. No se incluyen en Git, CI ni APK.
- La presencia de un perfil o de cachés no equivale a compatibilidad ni a una ejecución funcional.

## Pendiente para cerrar esta referencia

Cuando el ZIP original vuelva a estar adjunto, inspeccionar directamente el JSON, el log y el entorno; registrar sus claves/campos reales, versiones exactas de Vulkan/driver y nombres de artefactos sin inventar valores. No reutilizar los datos de Adreno 740 como configuración del Adreno 830.
