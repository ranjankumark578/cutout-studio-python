"""Adds Chaquopy (Python on Android) to the generated android/ project.
Run AFTER tool/patch_android.py:  python3 tool/patch_chaquopy.py
Copies python/cutout_fix.py into the app and writes the Kotlin bridge (MethodChannel "cutout/fix")."""
import pathlib, re, sys

CHAQUOPY = '17.2.0'     # 16.x crashes on Gradle 9 (VersionNumber); 17.x supports Android Gradle plugin 8.x and 9.x
PYTHON = '3.11'
ABIS = ['arm64-v8a', 'armeabi-v7a', 'x86_64']

A = pathlib.Path('android')
app = A / 'app'

# 1) settings: declare the plugin version
settings = next((p for p in (A / 'settings.gradle.kts', A / 'settings.gradle') if p.exists()), None)
if settings is None:
    sys.exit('settings.gradle(.kts) not found')
s = settings.read_text()
kts = settings.suffix == '.kts'
if 'com.chaquo.python' not in s:
    m = re.search(r'^([ \t]*)id\s*\(?\s*"com\.android\.application"\s*\)?\s+version[^\n]*$', s, re.M)
    if not m:
        sys.exit('could not find the com.android.application line in ' + settings.name)
    line = (f'{m.group(1)}id("com.chaquo.python") version "{CHAQUOPY}" apply false' if kts
            else f'{m.group(1)}id "com.chaquo.python" version "{CHAQUOPY}" apply false')
    s = s[:m.end()] + '\n' + line + s[m.end():]
    settings.write_text(s)

# 2) app module: apply plugin, ABI filters, Python config
gradle = next((p for p in (app / 'build.gradle.kts', app / 'build.gradle') if p.exists()), None)
if gradle is None:
    sys.exit('app/build.gradle(.kts) not found')
g = gradle.read_text()
kts = gradle.suffix == '.kts'
if 'com.chaquo.python' not in g:
    m = re.search(r'^([ \t]*)id\s*\(?\s*"com\.android\.application"\s*\)?[ \t]*$', g, re.M)
    if not m:
        sys.exit('could not find the com.android.application plugin line in ' + gradle.name)
    plug = f'{m.group(1)}id("com.chaquo.python")' if kts else f'{m.group(1)}id "com.chaquo.python"'
    g = g[:m.end()] + '\n' + plug + g[m.end():]

    abis_kts = ', '.join(f'"{a}"' for a in ABIS)
    ndk = (f'ndk {{ abiFilters += listOf({abis_kts}) }}' if kts
           else 'ndk { abiFilters ' + ', '.join(f'"{a}"' for a in ABIS) + ' }')
    m = re.search(r'defaultConfig\s*\{', g)
    if not m:
        sys.exit('defaultConfig block not found')
    g = g[:m.end()] + '\n        ' + ndk + g[m.end():]

    if kts:
        g += f'''
chaquopy {{
    defaultConfig {{
        version = "{PYTHON}"
        pip {{
            install("numpy")
            install("scipy")
            install("pillow")
        }}
    }}
}}
'''
    else:
        g += f'''
chaquopy {{
    defaultConfig {{
        version = "{PYTHON}"
        pip {{
            install "numpy"
            install "scipy"
            install "pillow"
        }}
    }}
}}
'''
    # Chaquopy needs minSdk >= 24
    g = re.sub(r'minSdk\s*=\s*flutter\.minSdkVersion', 'minSdk = maxOf(24, flutter.minSdkVersion)', g)
    gradle.write_text(g)

# 3) the Python source
py = app / 'src/main/python'
py.mkdir(parents=True, exist_ok=True)
(py / 'cutout_fix.py').write_text(pathlib.Path('python/cutout_fix.py').read_text())

# 4) Kotlin bridge: keep the generated package line, replace the class body
ma = next(iter((app / 'src/main').rglob('MainActivity.kt')), None)
if ma is None:
    sys.exit('MainActivity.kt not found (Java template?)')
pkg = re.search(r'^package\s+([\w.]+)', ma.read_text(), re.M).group(1)
ma.write_text(f'''package {pkg}

import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import kotlin.concurrent.thread

class MainActivity : FlutterActivity() {{
    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {{
        super.configureFlutterEngine(flutterEngine)
        if (!Python.isStarted()) Python.start(AndroidPlatform(this))
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "cutout/fix")
            .setMethodCallHandler {{ call, result ->
                if (call.method != "fix") {{
                    result.notImplemented()
                    return@setMethodCallHandler
                }}
                val cutout = call.argument<ByteArray>("cutout")!!
                val original = call.argument<ByteArray>("original")!!
                val regions = call.argument<String>("regions")!!
                thread {{                                   // never block the UI thread
                    try {{
                        val out = Python.getInstance().getModule("cutout_fix")
                            .callAttr("fix", cutout, original, regions)
                            .toJava(ByteArray::class.java)
                        runOnUiThread {{ result.success(out) }}
                    }} catch (e: Exception) {{
                        runOnUiThread {{ result.error("FIX_FAILED", e.message, null) }}
                    }}
                }}
            }}
    }}
}}
''')
print('chaquopy patched')
