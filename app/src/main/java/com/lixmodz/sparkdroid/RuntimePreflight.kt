package com.lixmodz.sparkdroid

import android.content.Context
import android.os.Build
import java.io.File

/**
 * Static device checks only. These do not initialize DroidPlay Core, inspect a game dump,
 * build a host, or prove that Sparking! ZERO runs on Android.
 */
object RuntimePreflight {
    data class Check(val name: String, val passed: Boolean, val detail: String)

    fun inspect(context: Context): List<Check> {
        val arm64 = Build.SUPPORTED_ABIS.any { it == "arm64-v8a" }
        val vulkanLoader = File("/system/lib64/libvulkan.so").isFile ||
            File("/vendor/lib64/libvulkan.so").isFile
        val apiSupported = Build.VERSION.SDK_INT >= 28
        return listOf(
            Check(
                "ABI ARM64",
                arm64,
                if (arm64) "El dispositivo anuncia arm64-v8a." else "No se detectó arm64-v8a."
            ),
            Check(
                "Android API",
                apiSupported,
                "API \${Build.VERSION.SDK_INT}; DroidPlay Android requiere un dispositivo compatible."
            ),
            Check(
                "Loader Vulkan del sistema",
                vulkanLoader,
                if (vulkanLoader) "Se encontró una biblioteca Vulkan del sistema."
                else "No se encontró libvulkan.so en las rutas habituales."
            )
        )
    }
}
