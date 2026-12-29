"""Build the public download: release\\SC-Betty-<version>-windows.zip

    .venv\Scripts\python.exe build_release.py 1.1 [https://github.com/<user>/sc-betty]

What goes in: SC Betty.exe (no Python needed), the settings files, the ship/weapon tables, the
schema for the current LIVE build, all voice sounds, and the ORIGINAL synth warning tones from
public_sounds\\ (your own sounds\\missile.wav / lock.wav are never shipped).
What never goes in: recordings, logs, ui_state.json (your volumes), my_fleet.txt, HANDOFF.md.
"""
import glob
import os
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PRIVATE_SOUNDS = {"missile.wav", "lock.wav"}          # replaced by public_sounds\


def run(cmd):
    print(">", " ".join(cmd))
    subprocess.check_call(cmd, cwd=HERE)


def offline_readme(text, url):
    """README for inside the zip: no picture, and no links that only work on GitHub."""
    import re
    text = re.sub(r"<img [^>]*>\n*", "", text)
    if url:
        url = url.rstrip("/")
        text = text.replace("](../../releases)", f"]({url}/releases)").replace("](../../issues)", f"]({url}/issues)")
        text = text.replace("](DEVELOPER.md)", f"]({url}/blob/main/DEVELOPER.md)")
    else:
        text = text.replace("[Releases](../../releases)", "the Releases page of SC Betty's GitHub project")
        text = text.replace("Open an [issue](../../issues)", "Open an issue on SC Betty's GitHub project")
        text = text.replace("see [DEVELOPER.md](DEVELOPER.md)", "see DEVELOPER.md on SC Betty's GitHub project")
        text = re.sub(r"\[([^\]]+)\]\(\.\./\.\./issues\)", r"\1 (Issues tab of SC Betty's GitHub project)", text)
    return text


def main(version, url=""):
    build, dist = os.path.join(HERE, "build"), os.path.join(HERE, "dist")
    shutil.rmtree(build, ignore_errors=True)
    shutil.rmtree(dist, ignore_errors=True)
    run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed",
         "--name", "SC Betty", "--icon", os.path.join(HERE, "art", "sc_betty.ico"),
         "--exclude-module", "grpc_tools", "--exclude-module", "pytest",
         "--distpath", dist, "--workpath", build, "--specpath", build,
         os.path.join(HERE, "launcher.pyw")])
    app = os.path.join(dist, "SC Betty")

    for name in ("settings.toml", "field_map.toml", "ship_classes.toml", "weapon_names.toml",
                 "sc_betty.ico", "LICENSE", "CREDITS.md"):
        shutil.copy2(os.path.join(HERE, name), app)
    with open(os.path.join(HERE, "README.md"), encoding="utf-8") as f:
        readme = offline_readme(f.read(), url)
    with open(os.path.join(app, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme)
    os.makedirs(os.path.join(app, "data"))
    shutil.copy2(os.path.join(HERE, "data", "ships.json"), os.path.join(app, "data"))
    os.makedirs(os.path.join(app, "schema"))
    for f in glob.glob(os.path.join(HERE, "schema", "sc_telemetry_LIVE_*.desc")):
        shutil.copy2(f, os.path.join(app, "schema"))

    src, dst = os.path.join(HERE, "sounds"), os.path.join(app, "sounds")
    for root, _, files in os.walk(src):
        rel = os.path.relpath(root, src)
        for f in files:
            if not f.lower().endswith(".wav") or (rel == "." and f in PRIVATE_SOUNDS):
                continue
            os.makedirs(os.path.join(dst, rel), exist_ok=True)
            shutil.copy2(os.path.join(root, f), os.path.join(dst, rel, f))
    for f in glob.glob(os.path.join(HERE, "public_sounds", "*.wav")):
        shutil.copy2(f, dst)

    # safety net: nothing personal may be in the package
    bad = [p for p in glob.glob(os.path.join(app, "**", "*"), recursive=True)
           if os.path.basename(p) in ("ui_state.json", "my_fleet.txt", "HANDOFF.md", "betty.log", "passphrase.txt")
           or os.sep + "Recorder" + os.sep in p + os.sep or os.sep + "logs" + os.sep in p + os.sep]
    if bad:
        raise SystemExit(f"personal files in the package, stopping: {bad}")

    os.makedirs(os.path.join(HERE, "release"), exist_ok=True)
    out = os.path.join(HERE, "release", f"SC-Betty-{version}-windows.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(app):
            for f in files:
                full = os.path.join(root, f)
                z.write(full, os.path.join("SC Betty", os.path.relpath(full, app)))
    print(f"\nRelease: {out}  ({os.path.getsize(out) / 1e6:.1f} MB)")


if __name__ == "__main__":
    # build_release.py <version> [https://github.com/<user>/sc-betty]
    main(sys.argv[1] if len(sys.argv) > 1 else "dev", sys.argv[2] if len(sys.argv) > 2 else "")
