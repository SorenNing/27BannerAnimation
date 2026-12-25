#!/usr/bin/env python3
"""Build standalone 27BannerAnimation .deb for RootHide (arm64e) or Rootless (arm64)."""

import argparse
import gzip
import hashlib
import io
import json
import lzma
import os
import pathlib
import plistlib
import shutil
import struct
import subprocess
import tarfile

VERSION = "1.0.12"
PACKAGE_ID = "com.ning.27banneranimation"
PACKAGE_NAME = "27BannerAnimation"
ROOT = pathlib.Path(__file__).resolve().parent.parent


def run(cmd, cwd=None):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def check_macho(path: pathlib.Path, expected_subtype: int):
    raw = path.read_bytes()
    assert len(raw) >= 12 and raw[:4] == b"\xcf\xfa\xed\xfe", f"Not thin 64-bit Mach-O: {path}"
    cpu, sub = struct.unpack("<II", raw[4:12])
    assert cpu == 0x100000C, f"Unexpected cputype {hex(cpu)} for {path}"
    assert sub == expected_subtype, f"Unexpected cpusubtype {hex(sub)} != {hex(expected_subtype)} for {path}"
    return {"path": path.name, "cputype": hex(cpu), "cpusubtype": hex(sub), "bytes": len(raw)}


def tar_bytes(src_dir: pathlib.Path, mode: str) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode=f"w:{mode}", format=tarfile.GNU_FORMAT) as tf:
        for p in sorted(src_dir.rglob("*")):
            rel = "./" + p.relative_to(src_dir).as_posix()
            ti = tf.gettarinfo(str(p), arcname=rel)
            ti.uid = 0
            ti.gid = 0
            ti.uname = "root"
            ti.gname = "wheel"
            ti.mtime = 1700000000
            if p.is_file():
                with p.open("rb") as f:
                    tf.addfile(ti, f)
            else:
                tf.addfile(ti)
    return buf.getvalue()


def make_ar_member(name: str, data: bytes) -> bytes:
    hdr = (
        f"{name:<16}"
        f"{'1700000000':<12}"
        f"{'0':<6}"
        f"{'0':<6}"
        f"{'100644':<8}"
        f"{len(data):<10}"
        "`\n"
    ).encode("ascii")
    assert len(hdr) == 60
    pad = b"\n" if (len(data) & 1) else b""
    return hdr + data + pad


def build_deb(stage: pathlib.Path, control_text: str, out_deb: pathlib.Path):
    ctrl_dir = stage.parent / (stage.name + "-control")
    if ctrl_dir.exists():
        shutil.rmtree(ctrl_dir)
    ctrl_dir.mkdir(parents=True)
    (ctrl_dir / "control").write_text(control_text, encoding="utf-8")

    debian_bin = b"2.0\n"
    ctrl_tar = tar_bytes(ctrl_dir, "gz")
    data_tar = tar_bytes(stage, "xz")

    out_deb.parent.mkdir(parents=True, exist_ok=True)
    with out_deb.open("wb") as f:
        f.write(b"!<arch>\n")
        f.write(make_ar_member("debian-binary", debian_bin))
        f.write(make_ar_member("control.tar.gz", ctrl_tar))
        f.write(make_ar_member("data.tar.xz", data_tar))


def build(scheme: str, out_dir: pathlib.Path):
    if scheme == "roothide":
        arch = "arm64e"
        deb_arch = "iphoneos-arm64e"
        expected_sub = 0x80000002
        prefix = pathlib.Path("")
        depends = "mobilesubstrate, preferenceloader, firmware (>= 15.0), roothide (>= 0.0.1)"
    elif scheme == "rootless":
        arch = "arm64"
        deb_arch = "iphoneos-arm64"
        expected_sub = 0x0
        prefix = pathlib.Path("var/jb")
        depends = "mobilesubstrate, preferenceloader, firmware (>= 15.0)"
    else:
        raise SystemExit(f"Unsupported scheme: {scheme}")

    sdk = subprocess.check_output(["xcrun", "--sdk", "iphoneos", "--show-sdk-path"], text=True).strip()
    clang = subprocess.check_output(["xcrun", "--sdk", "iphoneos", "--find", "clang"], text=True).strip()

    build_dir = out_dir / f"build-{scheme}"
    stage = build_dir / "stage"
    if build_dir.exists():
        shutil.rmtree(build_dir)
    dylib_dir = stage / prefix / "Library/MobileSubstrate/DynamicLibraries"
    prefs_bundle = stage / prefix / "Library/PreferenceBundles/BannerAnimation27Prefs.bundle"
    prefs_loader = stage / prefix / "Library/PreferenceLoader/Preferences"
    for d in (dylib_dir, prefs_bundle, prefs_loader):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Compile BannerAnimation27.dylib
    tweak_out = dylib_dir / "BannerAnimation27.dylib"
    roothide_link = ["-L", str(ROOT / "tools/stubs"), "-Wl,-needed-lroothide"] if scheme == "roothide" else []
    run([
        clang,
        "-isysroot", sdk,
        "-arch", arch,
        "-miphoneos-version-min=15.0",
        "-dynamiclib",
        "-fobjc-arc",
        "-fno-ptrauth-objc-class-ro",
        "-Os",
        "-fvisibility=hidden",
        "-Wall", "-Wextra",
        "-install_name", f"@rpath/BannerAnimation27.dylib",
        "-framework", "UIKit",
        "-framework", "QuartzCore",
        "-framework", "CoreGraphics",
        "-framework", "CoreFoundation",
        "-framework", "Foundation",
        *roothide_link,
        "-I", str(ROOT / "src"),
        str(ROOT / "src/NB27Banner.m"),
        str(ROOT / "src/NB27Compact.m"),
        "-o", str(tweak_out),
    ])

    # 2. Filter plist (SpringBoard only)
    filter_plist = {"Filter": {"Bundles": ["com.apple.springboard"]}}
    (dylib_dir / "BannerAnimation27.plist").write_bytes(plistlib.dumps(filter_plist, fmt=plistlib.FMT_XML))

    # 3. Compile BannerAnimation27Prefs bundle binary
    prefs_bin = prefs_bundle / "BannerAnimation27Prefs"
    run([
        clang,
        "-isysroot", sdk,
        "-arch", arch,
        "-miphoneos-version-min=15.0",
        "-bundle",
        "-fobjc-arc",
        "-fno-ptrauth-objc-class-ro",
        "-Os",
        "-Wall", "-Wextra",
        "-F", str(ROOT / "prefs/linker"),
        "-framework", "UIKit",
        "-framework", "CoreGraphics",
        "-framework", "Foundation",
        "-framework", "CoreFoundation",
        "-framework", "Preferences",
        str(ROOT / "prefs/NB27SARootListController.m"),
        "-o", str(prefs_bin),
    ])

    # 4. Copy preference resources & PreferenceLoader entry
    shutil.copytree(ROOT / "prefs/Resources", prefs_bundle, dirs_exist_ok=True)
    shutil.copy2(ROOT / "prefs/entry.plist", prefs_loader / "BannerAnimation27.plist")

    # 5. Strip, ad-hoc sign, strict verify & check Mach-O headers
    machos = []
    for bin_path in (tweak_out, prefs_bin):
        run(["strip", "-x", str(bin_path)])
        run(["codesign", "--force", "--sign", "-", "--timestamp=none", str(bin_path)])
        run(["codesign", "--verify", "--strict", str(bin_path)])
        info = check_macho(bin_path, expected_sub)
        info["signature"] = "strict-pass"
        machos.append(info)

    # 6. Build .deb with pure Python ar writer
    installed_kb = max(1, sum(p.stat().st_size for p in stage.rglob("*") if p.is_file()) // 1024 + 1)
    control_text = (
        f"Package: {PACKAGE_ID}\n"
        f"Name: {PACKAGE_NAME}\n"
        f"Version: {VERSION}\n"
        f"Architecture: {deb_arch}\n"
        f"Description: 独立版 iOS 27 通知横幅弹性进出场动画与收起指示条，支持自定义弹性、时长与停留倍率。\n"
        f"Maintainer: Ning\n"
        f"Author: Ning\n"
        f"Homepage: https://github.com/SorenNing/27BannerAnimation\n"
        f"Section: Tweaks\n"
        f"Depends: {depends}\n"
        f"Installed-Size: {installed_kb}\n"
    )
    deb_name = f"{PACKAGE_ID}_{VERSION}_{deb_arch}.deb"
    out_deb = out_dir / deb_name
    build_deb(stage, control_text, out_deb)

    deb_bytes = out_deb.read_bytes()
    deb_sha = hashlib.sha256(deb_bytes).hexdigest()
    ver = {
        "status": "passed",
        "scheme": scheme,
        "arch": deb_arch,
        "version": VERSION,
        "deb": deb_name,
        "bytes": len(deb_bytes),
        "sha256": deb_sha,
        "mach_o": machos,
    }
    (out_dir / f"verification-{scheme}.json").write_text(json.dumps(ver, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(ver, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scheme", choices=["roothide", "rootless"], required=True)
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()
    build(args.scheme, pathlib.Path(args.out).resolve())


if __name__ == "__main__":
    main()
