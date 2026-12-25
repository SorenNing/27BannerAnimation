#!/usr/bin/env python3
"""Static contract checks for standalone 27BannerAnimation."""

import pathlib
import plistlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXPECTED_DOMAIN = "com.ning.27banneranimation"
EXPECTED_VERSION = "1.0.10"

# 1. Check build.py version matches Info.plist
build_py = (ROOT / "tools/build.py").read_text(encoding="utf-8")
assert f'VERSION = "{EXPECTED_VERSION}"' in build_py
info = plistlib.loads((ROOT / "prefs/Resources/Info.plist").read_bytes())
assert info["CFBundleShortVersionString"] == EXPECTED_VERSION
assert info["CFBundleVersion"] == EXPECTED_VERSION
assert info["NSPrincipalClass"] == "NB27SARootListController"

# 2. Check Root.plist & entry.plist
root_plist = plistlib.loads((ROOT / "prefs/Resources/Root.plist").read_bytes())
keys = [x.get("key") for x in root_plist["items"] if "key" in x]
assert keys == [
    "BannerAnimationEnabled",
    "BannerOriginMode",
    "BannerElasticity",
    "BannerTransitionScale",
    "BannerDwellScale",
], keys
for item in root_plist["items"]:
    if "defaults" in item:
        assert item["defaults"] == EXPECTED_DOMAIN
    if "PostNotification" in item:
        assert item["PostNotification"] == f"{EXPECTED_DOMAIN}/changed"

entry = plistlib.loads((ROOT / "prefs/entry.plist").read_bytes())["entry"]
assert entry["bundle"] == "BannerAnimation27Prefs"
assert entry["detail"] == "NB27SARootListController"

# 3. Check standalone sources use independent domain & prefixed ObjC classes
banner_m = (ROOT / "src/NB27Banner.m").read_text(encoding="utf-8")
compact_m = (ROOT / "src/NB27Compact.m").read_text(encoding="utf-8")
assert f'NB27Domain=@"{EXPECTED_DOMAIN}"' in banner_m
assert f'"{EXPECTED_DOMAIN}/changed"' in banner_m
assert f'"{EXPECTED_DOMAIN}.compact.opacity"' in compact_m
assert "@interface NB27SASession" in banner_m
assert "@interface NB27SAPose" in banner_m
assert "@interface NB27SACompactWindow" in compact_m
assert "@interface NB27SACompactWatch" in compact_m

# 4. Check C static forward declarations in prefs controller
prefs_m = (ROOT / "prefs/NB27SARootListController.m").read_text(encoding="utf-8")
assert f'kNB27SADomain = @"{EXPECTED_DOMAIN}"' in prefs_m
assert f'kNB27SAChanged = @"{EXPECTED_DOMAIN}/changed"' in prefs_m

print("PASS: standalone 27BannerAnimation source & plist contracts verified")
