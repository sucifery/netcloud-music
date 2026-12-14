"""Patch the generated iOS project for NetCloud Music.

Run after `flutter create --platforms=android,ios .`:
- display name "NetCloud Music"
- App Transport Security allows plain-HTTP Navidrome servers
  (home-network servers often have no HTTPS)
"""
import pathlib
import plistlib
import sys

plist_path = pathlib.Path("ios/Runner/Info.plist")
if not plist_path.exists():
    sys.exit(f"not found: {plist_path} (run flutter create first)")

with plist_path.open("rb") as fh:
    plist = plistlib.load(fh)

plist["CFBundleDisplayName"] = "NetCloud Music"
plist["NSAppTransportSecurity"] = {"NSAllowsArbitraryLoads": True}

with plist_path.open("wb") as fh:
    plistlib.dump(plist, fh)

print("patched", plist_path)
