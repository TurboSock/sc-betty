"""The telemetry passphrase (new in Star Citizen 5.0) - READ ONLY.

From 5.0 the game only sends telemetry to programs that show its passphrase. You switch the feed on
in the game (Options > Comms, FOIP, VR & Head Tracking > Game Telemetry = Yes); the game then makes a
passphrase and keeps it in your game profile. SC Betty sends it with every connection as
'authorization: Bearer <passphrase>' - to this PC only (127.0.0.1).

Where SC Betty looks, in order (the first one the game accepts is used):
  1. user.cfg in the game folder:  server.game.telemetry.passphrase = ...   (if you set one there,
     the game uses it)
  2. your game profile (USER\\Client\\0\\Profiles\\default\\attributes.xml), where the game saves it
  3. passphrase.txt next to SC Betty - what you pasted with "Set passphrase" in the window

Nothing here writes to the game. Only passphrase.txt (SC Betty's own file) is ever written.
"""
import glob
import logging
import os
import re

from . import config, gamefind

log = logging.getLogger("betty")

MAX_LEN = 128
CVAR = "server.game.telemetry.passphrase"


def sendable(p):
    """The game accepts up to 128 printable ASCII characters with no space at either end."""
    return bool(p) and len(p) <= MAX_LEN and p == p.strip() and all(32 <= ord(c) < 127 for c in p)


_dirs = {}


def channel_dir(game_folder="", channel="LIVE"):
    """The LIVE folder. Looked up once (it's asked every few seconds), again only if it vanished."""
    key = (game_folder, channel)
    d = _dirs.get(key)
    if not d or not os.path.isdir(d):
        exe = gamefind.find_exe(channel, game_folder)
        d = os.path.dirname(os.path.dirname(exe)) if exe else None
        if d:
            _dirs[key] = d
    return d


def _profiles(chan_dir):
    pattern = os.path.join(chan_dir, "user", "client", "*", "Profiles", "*", "attributes.xml")
    return sorted(glob.glob(pattern), key=os.path.getmtime, reverse=True)


def profile_attrs(chan_dir):
    """{name: value} of the telemetry settings in the newest game profile ({} if none)."""
    if not chan_dir:
        return {}
    for path in _profiles(chan_dir):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
        except OSError:
            continue
        attrs = dict(re.findall(r'<Attr\s+name="(GameTelemetry\w*)"\s+value="([^"]*)"', text))
        if attrs:
            return attrs
    return {}


def _unescape(v):
    return (v.replace("&quot;", '"').replace("&apos;", "'").replace("&lt;", "<")
             .replace("&gt;", ">").replace("&amp;", "&"))


def from_profile(chan_dir):
    for name, value in profile_attrs(chan_dir).items():
        if "passphrase" in name.lower() and "regenerate" not in name.lower():
            v = _unescape(value)
            if sendable(v):
                return v
    return None


def from_user_cfg(chan_dir):
    if not chan_dir:
        return None
    try:
        with open(os.path.join(chan_dir, "user.cfg"), encoding="utf-8", errors="replace") as f:
            for line in f:
                m = re.match(r"\s*" + re.escape(CVAR) + r"\s*=\s*(.*?)\s*$", line, re.I)
                if m:
                    v = m.group(1).strip().strip('"')
                    if sendable(v):
                        return v
    except OSError:
        pass
    return None


def saved_path():
    return config.app_path("passphrase.txt")


def from_saved():
    try:
        with open(saved_path(), encoding="utf-8") as f:
            v = f.read().strip()
        return v if sendable(v) else None
    except OSError:
        return None


def save(value):
    """Keep a pasted passphrase in passphrase.txt (SC Betty's folder). Empty = forget it."""
    value = (value or "").strip()
    if not value:
        try:
            os.remove(saved_path())
        except OSError:
            pass
        return
    if not sendable(value):
        raise ValueError("A passphrase is up to 128 normal keyboard characters (A-Z, 0-9, symbols).")
    with open(saved_path(), "w", encoding="utf-8") as f:
        f.write(value)


def candidates(game_folder="", channel="LIVE"):
    """[(source, passphrase)] in the order to try, without repeats."""
    d = channel_dir(game_folder, channel)
    out, seen = [], set()
    for source, value in (("user.cfg", from_user_cfg(d)), ("game profile", from_profile(d)),
                          ("pasted", from_saved())):
        if value and value not in seen:
            seen.add(value)
            out.append((source, value))
    return out


def telemetry_enabled_in_game(game_folder="", channel="LIVE"):
    """True / False from the game profile's Game Telemetry option, None if the profile doesn't say."""
    v = profile_attrs(channel_dir(game_folder, channel)).get("GameTelemetryEnabled")
    if v is None:
        return None
    return v.strip() not in ("0", "", "false", "False")
