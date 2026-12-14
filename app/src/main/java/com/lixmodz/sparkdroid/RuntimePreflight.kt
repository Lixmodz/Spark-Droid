package com.lixmodz.sparkdroid

import android.content.Context
import android.os.Build
import java.io.File

/**
 * Static checks only. A passing result does not prove that nx2arm's guest environment is initialized;
 * that requires the upstream EnvironmentSetup implementation, which is not integrated yet.
 */
object RuntimePreflight {
    data class Check(val name: String, val passed: Boolean, val detail: String)

    fun inspect(context: Context): List<Check> {
        val arm64 = Build.SUPPORTED_ABIS.any { it == "arm64-v8a" }
        val rootfs = File(context.filesDir, "rootfs")
        val tool = File(context.filesDir, "tool")
        val loader = File(context.applicationInfo.nativeLibraryDir, "libadrenotools.so")
        return listOf(
            Check(
                "ABI ARM64",
                arm64,
                if (arm64) "El dispositivo anuncia arm64-v8a." else "No se detectó arm64-v8a."
            ),
            Check(
                "Rootfs privado",
                rootfs.isDirectory,
                if (rootfs.isDirectory) "Existe: ${rootfs.absolutePath}" else "Falta: ${rootfs.absolutePath}"
            ),
            Check(
                "Herramientas del guest",
                tool.isDirectory,
                if (tool.isDirectory) "Existe: ${tool.absolutePath}" else "Falta: ${tool.absolutePath}"
            ),
            Check(
                "Loader Vulkan",
                loader.isFile,
                if (loader.isFile) "Existe: ${loader.absolutePath}" else "Falta: ${loader.absolutePath}"
            )
        )
    }
}
