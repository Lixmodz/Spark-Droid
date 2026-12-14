# Decisión técnica: host Android de nx2arm como base de Spark-Droid

Fecha: 2026-12-14  
Estado: aceptada para la siguiente fase de integración  
Revisión upstream evaluada: `zFitness/nx2arm@ac679f3aa1a3d6b41d590e409c692a04e8734bf5`

## Contexto verificado

Spark-Droid es actualmente una aplicación Android Views pequeña, con AGP 8.7.3, Kotlin Android 2.0.21 y Gradle 8.9. El host nx2arm es otra aplicación completa, no una librería: usa AGP 9.4.1, Kotlin Compose 2.4.20, KSP 2.3.6, Hilt 2.60.1 y Gradle 9.8. Su manifiesto registra `NxApp`, servicios, providers y una Activity de juego en proceso separado. El runtime depende además del payload preparado por `packaging/android-apk/build_apk.sh`.

Por tanto, no es seguro copiar unas pocas clases al módulo actual ni añadir nx2arm como dependencia Android. Tampoco es razonable mantener dos aplicaciones instalables: Spark-Droid debe conservar una sola identidad `com.lixmodz.sparkdroid`.

## Decisión

Usar el host Android upstream nx2arm como base técnica del único APK final y trasladar a ese host la experiencia de Spark-Droid.

Esto invierte el orden de la migración anterior: en vez de llevar cientos de componentes nx2arm al pequeño módulo Spark-Droid, se conserva el ciclo de vida, DI, servicios, host Vulkan y empaquetado de nx2arm, y se incorpora el launcher Spark-Droid como pantalla principal vertical.

## Reglas obligatorias

1. Mantener `applicationId = com.lixmodz.sparkdroid`; nunca publicar ni instalar `com.nx.arm` como segunda app.
2. Mantener el launcher principal en vertical. La Activity de juego podrá usar la orientación que requiera el host.
3. Conservar `NxApp`, Hilt, `EnvironmentSetup`, `GuestProcessLauncher`, `AppPaths`, servicios y providers necesarios; adaptar authorities y acciones al nuevo applicationId.
4. Trasladar la selección SAF y el staging local de Spark-Droid a la nueva pantalla, pasando rutas privadas al inspector. No entregar URI SAF directamente al guest como si fueran rutas Linux.
5. Mantener el payload y el loader Vulkan en el pipeline oficial. `-PnoPayload` sirve solo para smoke test y no es una APK jugable.
6. Revisar los permisos y el target SDK de upstream sin elevarlos a ciegas: el host documenta restricciones W^X al ejecutar binarios del guest.
7. Mantener los avisos y licencias GPL-3.0 de nx2arm y sus dependencias.
8. No habilitar «Jugar» hasta que el primer arranque confirme entorno listo, el inspector devuelva identidad del juego y una prueba en dispositivo confirme el flujo de ejecución.

## Fases de implementación

### H1. Host único de integración
- Crear una rama de integración desde la revisión upstream fijada.
- Cambiar la identidad instalable a Spark-Droid y revisar authorities, providers, intents y permisos.
- Mantener las Activities y servicios upstream necesarios, sin quitar Hilt ni el proceso de juego.
- Añadir una Activity vertical Spark-Droid como launcher.

### H2. Migración de la interfaz y archivos
- Trasladar selectores SAF de base, update, DLC y carpeta.
- Conservar permisos persistentes y staging seguro con jerarquía de carpetas.
- Añadir pantalla de diagnóstico que muestre el estado real de `EnvironmentSetup`, no comprobaciones estáticas.

### H3. Inspector real
- Ejecutar `porter.phone_cli inspect <ruta-local> --json` a través de `GuestProcessLauncher`.
- Analizar JSON, errores, timeout y logs.
- Comprobar Title ID `010035F022078000`, versión y correspondencia entre base/update/DLC sin inventar resultados.

### H4. Payload y dispositivo
- Construir APK con el empaquetador oficial y payload completo.
- Verificar despliegue del entorno y loader Vulkan.
- Probar inspección y port experimental en ARM64.
- Mantener compatibilidad del juego como no confirmada hasta superar pruebas reales.

## Riesgos y criterios de parada

- Si el host upstream no compila con el applicationId cambiado, no se continúa con UI ni se genera una APK candidata.
- Si faltan artefactos del payload, el resultado se etiqueta explícitamente como host smoke sin runtime.
- Si la migración rompe el arranque vertical o la Activity de juego, se revierte el cambio antes de conectar el porter.
- El perfil upstream de Sparking! ZERO es una referencia no validada para Android; no demuestra que el juego arranque ni garantiza 60 FPS.

## Estado al aceptar esta decisión

La verificación de fuentes, el build de Spark-Droid y el smoke build upstream `-PnoPayload` han pasado en CI. Esto confirma que ambos proyectos compilan por separado en CI; todavía no existe un host combinado ni una APK con payload nx2arm.
