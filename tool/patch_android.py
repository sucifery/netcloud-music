"""Patch the generated Android project for NetCloud Music.

Run after `flutter create --platforms=android,ios .`:
- app label "NetCloud Music"
- INTERNET permission (streaming from a Navidrome server)
- cleartext traffic allowed (many Navidrome servers run on plain HTTP
  on a home network)
"""
import pathlib
import re
import sys

manifest = pathlib.Path("android/app/src/main/AndroidManifest.xml")
if not manifest.exists():
    sys.exit(f"not found: {manifest} (run flutter create first)")

text = manifest.read_text()

for perm in (
    "android.permission.INTERNET",
    "android.permission.ACCESS_NETWORK_STATE",
    "android.permission.WAKE_LOCK",
):
    if perm not in text:
        text = text.replace(
            "<application",
            f'<uses-permission android:name="{perm}"/>\n    <application',
            1,
        )

text = re.sub(r'android:label="[^"]*"', 'android:label="NetCloud Music"', text, count=1)

if "usesCleartextTraffic" not in text:
    text = text.replace(
        "<application",
        '<application android:usesCleartextTraffic="true"',
        1,
    )

manifest.write_text(text)
print("patched", manifest)


# --- Nonaktifkan lintVital (sering crash di plugin saat build release) ---
for _gradle_file, _snippet in (
    (
        pathlib.Path("android/build.gradle.kts"),
        "\nsubprojects {\n    tasks.configureEach {\n"
        '        if (name.startsWith("lintVital")) enabled = false\n    }\n}\n',
    ),
    (
        pathlib.Path("android/build.gradle"),
        "\nsubprojects {\n    tasks.configureEach { task ->\n"
        '        if (task.name.startsWith("lintVital")) task.enabled = false\n    }\n}\n',
    ),
):
    if _gradle_file.exists():
        _content = _gradle_file.read_text(encoding="utf-8")
        if "lintVital" not in _content:
            _gradle_file.write_text(_content + _snippet, encoding="utf-8")
            print("patched", _gradle_file, "(lintVital off)")
        break

# --- Pakai JDK 21 di CI ----------------------------------------------------
# Workflow memasang Java 17, tapi toolchain Android terbaru dari Flutter
# stable terbukti jalan dengan JDK 21. Runner GitHub sudah menyediakan
# JDK 21; arahkan JAVA_HOME ke sana untuk step build berikutnya lewat
# GITHUB_ENV, tanpa perlu mengubah file workflow.
import os as _os

_jdk21 = _os.environ.get("JAVA_HOME_21_X64")
_github_env = _os.environ.get("GITHUB_ENV")
if _jdk21 and _github_env and pathlib.Path(_jdk21).exists():
    with open(_github_env, "a", encoding="utf-8") as _fh:
        _fh.write(f"JAVA_HOME={_jdk21}\n")
    print("CI JAVA_HOME ->", _jdk21)


# --- Foreground service: musik tidak patah/berhenti saat buka app lain ---
# WebView di latar belakang gampang dibekukan Android/OEM. Foreground
# service mediaPlayback + partial wake lock menjaga proses tetap hidup
# selama aplikasi berjalan, seperti aplikasi musik pada umumnya.
_text = manifest.read_text()
for _perm in (
    "android.permission.FOREGROUND_SERVICE",
    "android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK",
    "android.permission.POST_NOTIFICATIONS",
):
    if _perm not in _text:
        _text = _text.replace(
            "<application",
            f'<uses-permission android:name="{_perm}"/>\n    <application',
            1,
        )
if "PlaybackService" not in _text:
    _text = _text.replace(
        "</application>",
        '        <service android:name=".PlaybackService" '
        'android:exported="false" '
        'android:foregroundServiceType="mediaPlayback"/>\n    </application>',
        1,
    )
manifest.write_text(_text)

_main_activities = list(
    pathlib.Path("android/app/src/main").rglob("MainActivity.kt")
)
if _main_activities:
    _main = _main_activities[0]
    _main_text = _main.read_text(encoding="utf-8")
    _pkg = re.search(r"^package\s+([\w.]+)", _main_text, re.M)
    if _pkg and "PlaybackService" not in _main_text:
        _service = _main.parent / "PlaybackService.kt"
        _service.write_text(
            f"""package {_pkg.group(1)}

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import android.os.PowerManager

class PlaybackService : Service() {{
    private var wakeLock: PowerManager.WakeLock? = null

    override fun onCreate() {{
        super.onCreate()
        val channelId = "netcloud_playback"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {{
            val channel = NotificationChannel(
                channelId,
                "Pemutaran musik",
                NotificationManager.IMPORTANCE_LOW
            )
            channel.description = "Menjaga musik tetap berjalan di latar belakang"
            val manager = getSystemService(NotificationManager::class.java)
            manager?.createNotificationChannel(channel)
        }}
        val launchIntent = packageManager.getLaunchIntentForPackage(packageName)
        val pendingIntent = PendingIntent.getActivity(
            this, 0, launchIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {{
            Notification.Builder(this, channelId)
        }} else {{
            @Suppress("DEPRECATION")
            Notification.Builder(this)
        }}
        val notification = builder
            .setContentTitle("NetCloud Music")
            .setContentText("Musik tetap berjalan di latar belakang")
            .setSmallIcon(android.R.drawable.ic_media_play)
            .setContentIntent(pendingIntent)
            .setOngoing(true)
            .setCategory(Notification.CATEGORY_SERVICE)
            .build()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {{
            startForeground(
                1, notification,
                ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK
            )
        }} else {{
            startForeground(1, notification)
        }}
        val powerManager = getSystemService(POWER_SERVICE) as PowerManager
        wakeLock = powerManager.newWakeLock(
            PowerManager.PARTIAL_WAKE_LOCK, "NetCloudMusic:playback"
        ).apply {{ setReferenceCounted(false); acquire() }}
    }}

    override fun onStartCommand(
        intent: Intent?, flags: Int, startId: Int
    ): Int = START_STICKY

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {{
        wakeLock?.let {{ if (it.isHeld) it.release() }}
        super.onDestroy()
    }}
}}
""",
            encoding="utf-8",
        )
        _main_text = _main_text.replace(
            "import io.flutter.embedding.android.FlutterActivity",
            "import android.content.Intent\n"
            "import android.os.Build\n"
            "import android.os.Bundle\n"
            "import io.flutter.embedding.android.FlutterActivity",
            1,
        )
        _had_body = bool(
            re.search(r"class MainActivity\s*:\s*FlutterActivity\(\)\s*\{", _main_text)
        )
        _main_text = re.sub(
            r"class MainActivity\s*:\s*FlutterActivity\(\)\s*\{?",
            """class MainActivity : FlutterActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        try {
            val intent = Intent(this, PlaybackService::class.java)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                startForegroundService(intent)
            } else {
                startService(intent)
            }
        } catch (_: Exception) {
        }
        if (Build.VERSION.SDK_INT >= 33) {
            requestPermissions(
                arrayOf(android.Manifest.permission.POST_NOTIFICATIONS), 1
            )
        }
    }
""",
            _main_text,
            count=1,
        )
        if not _had_body:
            _main_text = _main_text.rstrip() + "\n}\n"
        _main.write_text(_main_text, encoding="utf-8")
        print("patched foreground playback service")
