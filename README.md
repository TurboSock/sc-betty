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
that the game opens when **Game Telemetry** is switched on in its options (Star Citizen 5.0+).
The game protects the feed with a **passphrase**. You give it to SC Betty once (see Install);
SC Betty sends it only to your own PC.

- It **only reads**. It never sends commands to the game.
- It **never touches the game process or its memory**. It doesn't inject anything and needs no mods.
- It **only talks to your own PC**. It refuses any other address. The one exception is the
  optional ship-list update, which downloads the public RSI ship matrix.
- To learn your game version, it reads `StarCitizen.exe` **as a file on disk**, the same way
  copying the file would.

From 5.0 Cloud Imperium publishes this feed for companion apps and hardware (the Star Citizen SDK
and its Developer Terms). SC Betty keeps to those rules: it only reads, keeps your data on your PC,
and never triggers game actions. It still can't promise anything about your account - use it at
your own risk.

## Install

1. Download `SC-Betty-<version>-windows.zip` from
   [Releases](../../releases) and **unzip it** anywhere, for example `Documents\SC Betty`.
2. Double-click **`SC Betty.exe`**. No Python or installer is needed.
   - If Windows SmartScreen says "Windows protected your PC", click **More info → Run anyway**.
     That warning appears because the app is new and unsigned, not because anything is wrong.
3. **First time only, in the game:** open **Options → Comms, FOIP, VR & Head Tracking**, scroll
   to the end and set **Game Telemetry** to **Yes**. Leave *Local Services Access* on **Local Only**
   (the feed is not encrypted). Leave *Game Telemetry Actions* off - SC Betty doesn't use it.
4. **First time only, the passphrase:** on the same options page the game shows a
   **Game Telemetry Passphrase** (three words, like `word-word-word`). In SC Betty click
   **Set passphrase...**, type or paste it exactly, and press OK. The light turns **green** a few
   seconds later. SC Betty remembers it in `passphrase.txt` next to SC Betty, on your PC only.
   - If you press **Regenerate Passphrase** in the game, the old one stops working: the window will
     say *Passphrase refused*. Do this step again with the new one.
   - SC Betty also looks for the passphrase in your game settings by itself, but the game only saves
     it there later (for example after you quit), so the first time you usually need to enter it.
5. Spawn in. The light is **green** when data is coming in.
6. Optional: in the game, switch off the ship computer voice so you don't hear two voices.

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

- Built for **Star Citizen 5.0** (LIVE 5.0.205). 4.10 still works without a passphrase.
- 5.0 also sends shields, hull health, quantum travel and location - SC Betty doesn't use them yet.
  It still doesn't send your own target locks, kills, ammo or heat.

## Reporting a problem

Open an [issue](../../issues) and include:
- what you heard, or didn't hear, and roughly when
- the ship you were flying
- `logs\betty.log`, and a recording if you made one (**Recorder → Start recording**)

## Credits & license

See [CREDITS.md](CREDITS.md) and [LICENSE](LICENSE). Code: MIT. Voice and tones: CC BY 4.0.
Developers: see [DEVELOPER.md](DEVELOPER.md) to run from source.
