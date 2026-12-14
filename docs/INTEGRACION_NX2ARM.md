# Estado de integración de nx2arm

## Hallazgos verificados

- El upstream `zFitness/nx2arm`, rama `arm-quick`, incluye un flujo Android basado en `porter.phone_cli`.
- El inspector real se ejecuta como `python -m porter.phone_cli inspect <archivo-o-carpeta> --json`.
- El flujo admite un archivo NSP/XCI o una carpeta con los archivos del juego. El escáner busca base, actualizaciones y DLC en esa carpeta.
- El comando de port es `python -m porter.phone_cli port <archivo-o-carpeta> -k <ruta-de-keys> --app`.
- El modo Android necesita el entorno Linux invitado, Python 3.13, toolchain ARM64/NDK, clang, .NET runtime, herramientas C# precompiladas, host Vulkan y bibliotecas auxiliares. No es solo una dependencia Gradle.
- El paquete upstream describe un payload comprimido de alrededor de 178 MB dentro del APK y unos 553 MB desplegados, además de herramientas y bibliotecas nativas.
- El build completo se prepara mediante `packaging/android-apk/build_apk.sh`; el build Gradle simple no crea ese payload.

## Estado específico de DRAGON BALL: Sparking! ZERO

En `docs/PORT_CHECKLIST.md` de upstream, el registro:

`DRAGON BALL: Sparking! ZERO · 010035F022078000 · 2.0.76 · 60 fps`

aparece sin marcar (`[ ]`). El propio documento explica que una fila sin marcar tiene perfil, pero no tiene el archivo de configuración Android `android.tsv`. Por tanto:

- Hay un perfil de juego reconocido por el porter.
- No hay una portabilidad Android confirmada para este juego en esa rama.
- El dato de 60 fps es una referencia del perfil, no una prueba de rendimiento.
- Solo se podría intentar un port experimental si el pipeline y el entorno estuvieran integrados; no debe anunciarse como compatible.

## Decisiones de integración

1. Mantener bloqueado el botón de ejecución mientras no exista un entorno real y verificable.
2. No mostrar como validado el Title ID o la versión solo por el nombre del archivo.
3. No incorporar dumps, actualizaciones, DLC ni archivos de claves al repositorio.
4. No copiar el código upstream sin conservar su licencia GPL-3.0 y los avisos correspondientes.
5. Antes de activar el inspector, integrar el payload oficial compatible y las clases Android de entorno/proceso; después conectar el SAF a una copia local legible por el proceso invitado.
6. La prueba de aceptación será el resultado JSON del inspector y, más adelante, una ejecución real con logs. Compilar la APK no demuestra compatibilidad del juego.

## Bloqueo actual

Spark-Droid todavía es una interfaz Android independiente. No contiene el payload, el intérprete invitado, el porter Python, el host nativo ni el servicio de entorno de nx2arm. La integración completa no se puede resolver añadiendo únicamente una llamada Kotlin a `porter.phone_cli`.


## Avance de preparación local (commit de la rama)

- `GameFileStager.kt` copia explícitamente los NSP/XCI elegidos a una carpeta privada de la app.
- Conserva los nombres y extensiones de los dumps para que el escáner upstream pueda reconocerlos; si hay nombres repetidos, añade un sufijo antes de la extensión.
- La copia es opt-in, avisa del espacio adicional, comprueba el espacio disponible y muestra progreso.
- El resultado es una carpeta con los archivos seleccionados. Esa carpeta es la entrada prevista para `porter.phone_cli inspect <carpeta> --json` y después para el comando `port`, una vez que el entorno invitado esté integrado.
- El selector de carpeta SAF todavía no recorre ni copia su contenido. Por ahora deben seleccionarse los archivos NSP/XCI individuales.
- No se ejecuta todavía el inspector: la APK no incluye Python, payload, guest launcher ni el runtime requerido. No se muestra un resultado ficticio.

### Siguiente requisito para integración real

Incorporar el payload Android upstream de forma reproducible y compatible con GPL-3.0, incluyendo su proceso de extracción/verificación y las clases que gestionan el rootfs y el guest process. Después, conectar la ruta de la carpeta preparada al inspector y decodificar su JSON en la interfaz. El build Gradle actual solo produce el launcher y no puede validar por sí solo el runtime.
