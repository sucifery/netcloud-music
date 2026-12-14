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

if "android.permission.INTERNET" not in text:
    text = text.replace(
        "<application",
        '<uses-permission android:name="android.permission.INTERNET"/>\n    <application',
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
