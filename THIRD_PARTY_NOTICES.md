# Third-party engine notice

## nx2arm upstream source

Spark-Droid tracks [zFitness/nx2arm](https://github.com/zFitness/nx2arm) as a Git submodule at `third_party/nx2arm`, pinned to commit `ac679f3aa1a3d6b41d590e409c692a04e8734bf5` from branch `arm-quick`.

The upstream Android app declares **GPL-3.0-or-later** in its `android/NOTICE.md`. The source remains in its own submodule so its license and history are not obscured. Any future redistribution of upstream-derived source or binaries must retain the applicable GPL license text, copyright notices, third-party notices, and corresponding-source obligations.

The submodule pin is source tracking only. The upstream runtime, payload, native libraries and Android services are **not yet linked into the Spark-Droid APK**. The current APK build remains the launcher foundation only. See `docs/INTEGRACION_NX2ARM.md`.

No game files, updates, DLC, firmware, or keys are included.
