# Compatibilidad de Sparking! ZERO con DroidPlay Core en Android

## Resultado de la investigación

El commit fijado de DroidPlay Core contiene un perfil específico para el Title ID `010035F022078000`:

- Unreal Engine 5.1.1.
- Contenedores IoStore y PAK cifrados.
- Shaders inline que deben separarse y traducirse a SPIR-V.
- Ajustes especiales de memoria para el asignador FMallocBinned3.
- Ajuste NVN para evitar un bloqueo en la cola GPU.
- Perfil de referencia para la versión 2.0.76 (v327680).

El informe del perfil documenta el arranque y el combate tutorial contra Vegeta en Mac. No documenta una ejecución Android de este juego. El perfil no debe etiquetarse como compatible Android hasta realizar la prueba en un teléfono.

## Entradas aceptadas: mismo flujo que ComT-Deluxe

El builder upstream es `vendor/droidplay-core/scripts/build_android_from_nsp.py`. Su interfaz real acepta:

- **Carpeta con NSP/XCI**: incluye el juego base y la actualización requerida. Se necesitan las `prod.keys` propias mediante `--keys`.
- **Archivo NUP**: se procesa directamente y no requiere `prod.keys`.
- **Carpeta dump extraída**: no requiere claves.

El wrapper de Spark-Droid acepta un NUP individual o una carpeta con un único NUP. Para NSP/XCI admite tanto un archivo individual (resuelve automáticamente su carpeta contenedora) como una carpeta con el juego base y sus actualizaciones. En ambos casos NSP/XCI requiere `--keys`. También admite una carpeta dump extraída. No mezcles NUP y NSP/XCI en la misma carpeta. El comando `--check` ejecuta la comprobación de dependencias del builder upstream sin procesar archivos del juego.

El wrapper llama al CLI real con la entrada posicional, `--title-id 010035F022078000`, `--package v327680` y `--progress json`. Sin `--serial` añade `--no-push` y no instala el launcher genérico. Con `--serial <ADB>` no usa `--no-push`: permite al builder upstream usar el POCO para el descifrado Oodle de Unreal y, como parte de ese procedimiento, instala/actualiza la app auxiliar `org.nxnative.android` y copia temporalmente los datos del juego a su almacenamiento. **Ese modo solo funciona si el teléfono está conectado por ADB al mismo host que ejecuta el constructor; un runner hospedado de GitHub Actions no puede ver el USB de tu POCO.** Spark-Droid conserva su paquete e interfaz propios; no se fusionan. Las claves solo se pasan cuando la entrada es NSP/XCI. La compilación se ejecuta en un host Linux x86_64 compatible con las dependencias upstream; el launcher Android no descifra ni convierte los paquetes por sí mismo.

**Importante para Sparking! ZERO:** el perfil describe shaders inline Oodle y paquetes Unreal Oodle. En Linux, es probable que el build necesite el modo asistido con `--serial`, salvo que los datos Oodle ya se hayan decodificado en una compilación Mac compatible. La nueva tarea `prepare-runtime-toolchain` de GitHub Actions instala y verifica las dependencias del constructor sin recibir archivos del juego; esto demuestra que la nube tiene las herramientas, pero no procesa NSP/XCI/NUP ni resuelve por sí sola la etapa Oodle que necesita el teléfono. No se debe considerar completado el build si esa etapa falla.

## Perfil y versión

El perfil fijado es 2.0.76 (v327680). La carpeta de entrada debe contener esa versión, ya sea como actualización aplicada al juego base o como paquete NUP compatible. El builder informa si no encuentra la versión solicitada. No se debe cambiar automáticamente a otra versión sin comprobar el perfil correspondiente.

## Qué produce el wrapper

1. Ejecuta el builder de DroidPlay Core sin instalar ni reemplazar el launcher genérico upstream.
2. Recoge el host ARM64, loader y bibliotecas Vulkan auxiliares de la biblioteca local de DroidPlay.
3. Recoge el código reescrito, RomFS, fuentes, shaders SPIR-V y contenido adicional disponible.
4. Crea `Spark-Droid-Sparking-Zero-2.0.76-data.zip`, con manifiesto, `game.json` y `defaults.txt`.
5. Compila la APK propia de Spark-Droid.

El ZIP se importa desde la opción **Importar paquete preparado para Android (.zip)** del launcher. El importador valida Title ID, versión, código y RomFS antes de activar los datos.

## Requisitos y límites

- Host de compilación Linux x86_64 con Python y módulos requeridos, .NET SDK 10, Android SDK/NDK, CMake y herramientas descritas por DroidPlay Core.
- NSP/XCI cifrados requieren las claves locales propias. No se copian al APK, ZIP ni repositorio.
- Para descifrado Oodle asistido, conecta el POCO por ADB y usa `--serial <serial>`; esto instala/actualiza el helper separado `org.nxnative.android`. Spark-Droid conserva `com.lixmodz.sparkdroid`.
- Si no se quiere instalar el helper, solo puede continuarse cuando el pipeline no necesite decodificación Oodle en el teléfono (por ejemplo, con los datos ya decodificados por una compilación Mac compatible).
- Los archivos del juego, actualizaciones, DLC, firmware y claves no se suben a GitHub ni a Actions.
- Los paquetes muy grandes necesitan espacio suficiente en el host y en el POCO.
- La decodificación de shaders Oodle puede requerir pasos adicionales del pipeline upstream. El wrapper no debe declarar terminado el proceso si el builder se detiene por esa etapa.
- La existencia del backend Vulkan y del perfil no demuestra que Sparking! ZERO arranque en Android. La prueba decisiva sigue siendo alcanzar el menú principal y validar el tutorial en el POCO F7 Ultra.

## Estado de validación

- Perfil de Sparking! ZERO encontrado: sí.
- Backend Android Vulkan en DroidPlay Core: sí.
- Wrapper con entradas NUP y carpetas NSP/XCI/dump: implementado en la rama de migración.
- Ejecución real del wrapper con paquetes propios: pendiente.
- APK runtime compilada con bibliotecas del juego: pendiente de esa ejecución.
- Juego probado en el POCO F7 Ultra: pendiente.

No se deben prometer 60 ni 120 FPS. Los datos de rendimiento del perfil proceden de pruebas Mac, no de un benchmark Android.

## Compilación

Para un NUP:

```bash
python3 scripts/build_spark_droid_android.py \
  --core ./vendor/droidplay-core \
  --input /ruta/a/tu-juego.nup \
  --sdk "$ANDROID_HOME"
```

Si el builder se detiene porque necesita decodificar Oodle con el teléfono, vuelve a ejecutar con el dispositivo conectado y su serial ADB:

```bash
python3 scripts/build_spark_droid_android.py \
  --core ./vendor/droidplay-core \
  --input /ruta/a/tu-juego.nup \
  --serial TU_SERIAL_ADB \
  --sdk "$ANDROID_HOME"
```

Ese modo instala el helper DroidPlay separado para realizar la etapa Oodle; no reemplaza Spark-Droid.

Para NSP/XCI, puedes pasar un archivo individual (el wrapper toma su carpeta contenedora) o la carpeta que contiene los paquetes y tus propias claves:

```bash
python3 scripts/build_spark_droid_android.py \
  --core ./vendor/droidplay-core \
  --input /ruta/a/la/carpeta-del-juego \
  --keys /ruta/privada/prod.keys \
  --sdk "$ANDROID_HOME"
```

Para un dump ya extraído, pasa la carpeta del dump sin `--keys`.

El resultado se guarda localmente en `build/spark-droid-runtime/`. La compilación real debe revisarse y probarse; la mera existencia de la APK no certifica compatibilidad.
