# SC Betty

<img src="art/sc_betty.png" width="96" align="right" alt="SC Betty icon">

**A cockpit warning voice for Star Citizen.** SC Betty listens to the game's own telemetry and
calls out what a real jet's warning voice would: *"Pull up"*, *"Sink rate"*, *"Terrain"*,
missile and lock tones, *"Bingo fuel"*, *"Size 3, Omnisky, INOP"*, quantum drive and
ship-systems calls, and more. You can turn off the in-game ship voice and let Betty take over.

Made by **TurboSock**. Free, non-commercial fan project.

> **Not affiliated with Cloud Imperium Games or Roberts Space Industries.** Star Citizen®,
> Roberts Space Industries® and Cloud Imperium® are trademarks of Cloud Imperium Rights LLC.

---

## How SC Betty gets its data (and Easy Anti-Cheat)

SC Betty uses the **telemetry feed built into Star Citizen**: a local port, `127.0.0.1:2942`,
that the game opens when the `GRPC_CLIENT_SERVER_ENABLED` setting is on.

- It **only reads**. It never sends commands to the game.
- It **never touches the game process or its memory**. It doesn't inject anything and needs no mods.
- It **only talks to your own PC**. It refuses any other address. The one exception is the
  optional ship-list update, which downloads the public RSI ship matrix.
- To learn your game version, it reads `StarCitizen.exe` **as a file on disk**, the same way
  copying the file would.

Cloud Imperium hasn't published a statement about third-party apps that use this feed, so
**SC Betty can't promise anything about Easy Anti-Cheat or your account.** It stays out of the
game's way as described above. Use it at your own risk.

## Install

1. Download `SC-Betty-<version>-windows.zip` from
   [Releases](../../releases) and **unzip it** anywhere, for example `Documents\SC Betty`.
2. Double-click **`SC Betty.exe`**. No Python or installer is needed.
   - If Windows SmartScreen says "Windows protected your PC", click **More info → Run anyway**.
     That warning appears because the app is new and unsigned, not because anything is wrong.
3. **First time only:** if the window says *"Game telemetry switch: OFF"*, click
   **Switch game telemetry on**. Then **fully quit the RSI Launcher**, including its tray icon
   by the clock, and start it again.
   (The button sets the Windows user variable `GRPC_CLIENT_SERVER_ENABLED=true`. Star Citizen
   needs it to switch its telemetry on. You can remove it any time under *Edit environment
   variables for your account*.)
4. Launch Star Citizen and spawn in. The light turns **green** when data is coming in.
5. Optional: in the game, switch off the ship computer voice so you don't hear two voices.

## Using it

- **Green light** = receiving game data. **Red** = no data. The line under the light says why.
- **Master volume** plus a **mute**, **volume slider** and **Test** button for every callout.
  Your choices are remembered.
- **Recorder** saves everything the game sends, which helps with bug reports.
  **Open folder** shows the files.
- **After a game patch:** SC Betty notices the new version on its next start and reads the new
  telemetry layout from the game files. That takes about a minute, once.
- **Game not found?** Open `settings.toml`, find `[game]`, and set
  `folder = 'D:\Your\Path\StarCitizen'` (the folder that contains `LIVE`).

## What it calls out

| Group | Callouts |
|---|---|
| Ground | Pull up, Sink rate, Terrain, Too low gear / Deploy landing gear, Proximity |
| Combat | Missile warning tone, Missile lock tone, Chaff flares, Under attack, Flares/Chaff low, Bingo flares/chaff, *Size N, \<gun\>, INOP*, Primary drives damaged/critical |
| Status | Coupled / Decoupled, Boost low / ready, Bingo fuel, Landing gear up/down, Touchdown, Takeoff, VTOL on/off, Control surfaces, Entering/Leaving atmosphere |
| Ship voice | Quantum drive engaged / jump / travel complete / disengaged, all systems or each system online/offline |

Every threshold, such as sink-rate timing per ship size or confirm delays, is in `settings.toml`
with comments. Ship sizes come from the RSI ship matrix and `ship_classes.toml`.

## Known limits

- Built for **Star Citizen LIVE 4.10**. The 5.0 builds on PTU change how telemetry is switched on,
  so expect an SC Betty update when 5.0 reaches LIVE.
- The game doesn't send everything yet: no target locks of your own, kills, shield or hull health,
  ammo, or heat. When it does, Betty can learn new calls.

## Reporting a problem

Open an [issue](../../issues) and include:
- what you heard, or didn't hear, and roughly when
- the ship you were flying
- `logs\betty.log`, and a recording if you made one (**Recorder → Start recording**)

## Credits & license

See [CREDITS.md](CREDITS.md) and [LICENSE](LICENSE). Code: MIT. Voice and tones: CC BY 4.0.
Developers: see [DEVELOPER.md](DEVELOPER.md) to run from source.
