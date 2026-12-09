# SC Betty - developer guide

(Players: see README.md. This is the full guide for running SC Betty from source with Python.)

SC Betty is a read-only warning-tone and callout app for Star Citizen, like the warning
voice in a real jet ("PULL UP", "SINK RATE", missile tones).

It listens to the game's own local telemetry stream on this PC (127.0.0.1:2942) and plays
WAV files.

**Hard rules, built into the code:**
- It only ever **reads** the stream. It never sends commands to the game. The only call it
  makes is `TelemetryStream`, and there is a test that checks this.
- It only talks to **this PC**. Any other address in `settings.toml` is refused. The one
  exception is `Update Ships.bat`, which you run yourself to download the public ship list.
- It never touches the game's process or memory (Easy Anti-Cheat). The schema tool only reads
  `StarCitizen.exe` as a file on disk.

## 0. Everyday use: double-click `SC Betty.bat`

It opens the SC Betty window. The first time, it installs itself first (about a minute).

- **The light:** **GREEN** = game data is coming in. **RED** = no data. The line under it
  says why: the game isn't running, telemetry isn't switched on, or you haven't spawned yet.
  When green, it shows your ship, its size class, and "ground alerts OFF (reason)" if
  that applies.
- **MASTER VOLUME** (0–200 %) scales every alert at once, on top of each alert's own
  slider. **Reset audio** puts every alert back to 100 %, unmutes everything and sets the
  master to 100 %.
- **One row per alert:** **Mute**, a **volume slider** (0–200 %) and a **Test** button.
  Test always plays, even when muted, at the slider's volume. Your settings are saved in
  `ui_state.json` and also used by `Run Betty.bat`. Nothing is switched off in `settings.toml`
  right now. The window opens sized to fit above the taskbar; if the alerts don't all fit,
  their list scrolls (mouse wheel or scrollbar). Drag the window taller to see more at once.
- **Recorder:** **Start recording** saves everything the game sends until you press
  **Stop recording**, into `Recorder\` (`rec_<date>_<time>.jsonl`, plus a
  `_fields.json` summary). **Open folder** opens it. Closing the window stops and saves a
  running recording. Recordings replay with `Replay.bat`.
- Close the window to stop SC Betty.

---

## 1. Install (once)

1. You need Python 3.11. Get it from python.org.
2. Double-click **`Install.bat`**. It makes a private Python folder (`.venv`) and installs
   2–3 packages. This takes about a minute.
3. Optional: double-click **`Run Tests.bat`**. It should end with `OK`.
4. Copy `public_sounds\missile.wav` and `public_sounds\lock.wav` into `sounds\`. The repository
   keeps those two names out of `sounds\` so everyone can use their own tones there. Without
   them, the missile and lock warnings play a beep. (The release zip already has them.)

## 2. Switch the game's telemetry on (once)

The telemetry server is off by default. SC Betty does not change your system, so you do this
yourself:

1. Press **Start**, type **"environment variables"**, and open
   **"Edit environment variables for your account"**.
2. In the top box ("User variables"), click **New...**
   - Variable name: `GRPC_CLIENT_SERVER_ENABLED`
   - Variable value: `true`
   - Click OK, then OK.
3. **Quit the RSI Launcher completely**, including the tray icon by the clock
   (right-click it, then Quit). Then start it again. The game only picks up the setting when
   it's launched from a fresh launcher.
4. Possibly also needed: in `<your Star Citizen folder>\LIVE\` create a text file
   called `user.cfg` containing this line:
   ```
   server.game.telemetry.enabled = 1
   ```
   On LIVE 4.10.201 this was **not** needed. The env var alone worked on 2026-11-25, and that
   setting name isn't even in the LIVE 4.10 exe. It exists in the 5.0 PTU build. It's harmless
   to add.

To undo: delete the environment variable (and `user.cfg` if you made one), then restart the
launcher.

The stream only starts **after your character spawns**. In the menus SC Betty shows
`CONNECTED 0 frames/s`.

## 3. Record what LIVE sends (do this first)

1. Start Star Citizen and spawn.
2. Double-click **`Record.bat`**. It records 10 minutes, counted from the first frame. For
   another length, run it from a terminal: `Record.bat --minutes 20`.
3. While it waits it shows `WAITING`. Once data arrives it shows `CONNECTED  17.0 frames/s`.
4. **Ctrl+C** stops early. The file is kept.

You get two files in `Recorder\`:
- `rec_<date>_<time>.jsonl`: every frame, one per line
- `rec_<date>_<time>_fields.json`: which fields showed up, and up to 10 example values each.
  **This is the file to read** to see what the game really sends.

Tip: write down the times of the things you do (gear down, missile lock, a hard dive). That
makes the recording much easier to check against the alerts.

## 4. Replay a recording (no game needed)

- **Drag a `.jsonl` file onto `Replay.bat`.** It plays back in real time with sounds.
- Double-click `Replay.bat` with no file and it replays the newest recording.
- From a terminal:
  - `Replay.bat Recorder\rec_....jsonl --speed 4` plays 4× faster
  - `Replay.bat Recorder\rec_....jsonl --fast` runs instantly and silently, and just lists
    when each alert went on and off

The 2026-11-25 test flight replays too:
`Replay.bat "Recorder\rec_20261125_164901.jsonl" --fast`

## 5. Live callouts

Double-click **`Run Betty.bat`**. Every 2 seconds it prints a status line:
```
CONNECTED  17.0 frames/s | ANVL_Lightning_F8C (small) | radar alt 220m vs -43m/s impact 5.1s speed 140m/s gear RETRACTED | alerts: sink_rate
```
It shows the ship model and its size class, and "impact" = seconds to impact (only while
descending faster than 5 m/s). Alerts also print as `ALERT ON  sink_rate` / `ALERT off sink_rate`. Everything is logged in
`logs\betty.log`.

## 6. Sound files

Put WAV files in the **`sounds\`** folder with these names:

| file | alert | plays |
|---|---|---|
| `pull_up.wav` | very close to impact (seconds, by ship size) | repeats every 2 s |
| `terrain.wav` | prox light on, low and fast | repeats every 3 s |
| `missile.wav` | missile inbound | **loops** until it clears (background layer) |
| `chaff_flares.wav` | missile inbound | spoken **over** the missile warning: at the start, again 2 s later, then quiet |
| `lock.wav` | someone has a lock on you | **loops** until it clears (background layer) |
| `sink_rate.wav` | getting close to impact (seconds, by ship size) | repeats every 3 s |
| `too_low_gear.wav` | low, slow, gear up | repeats every 5 s |
| `proximity.wav` | PROX light on for 1 s and the ground is NOT the reason (another ship, station, asteroid). Quiet when low or heading into the ground | once, 10 s cooldown |
| `under_attack.wav` | "Under attack": the first hit of a **new** fight | only after 3 min with no hits; every hit restarts the clock |
| `decoupled.wav` | you switched to decoupled (coupled steady 8 s, then off; engines on, not landed) | once |
| `coupled.wav` | you switched back to coupled, only after a real "Decoupled" (not on boarding or spawn) | once |
| `weapons\size_N.wav` + `weapons\<name>.wav` + `weapons\inop.wav` | a gun was lost: "Size 2, Tarantula, INOP". A gun counts as lost when it stays powered but NOT ready for 5 s while another gun is still ready. Names come from `weapon_names.toml`; an unknown gun says `weapon.wav` and is logged once | once per gun |
| `primary_drives_damaged.wav` | THR light MINOR for 1.5 s (seen after hits) | once, 60 s cooldown |
| `primary_drives_critical.wav` | THR light MAJOR after "damaged", or MAJOR for 8+ s. Quantum jumps blink THR MAJOR for up to 5 s, and those are ignored | once, 60 s cooldown |
| `landing_gear_up.wav` / `landing_gear_down.wav` | gear fully retracted / deployed (not on boarding) | once |
| `entering_atmosphere.wav` / `leaving_atmosphere.wav` | air density above 0 / exactly 0, held for 2 s (not on spawn) | once |
| `warning_control_surfaces.wav` | "Warning, control surfaces deployed": wings out + gear down + PROX light | once, 20 s cooldown |
| `quantum_engaged.wav` / `quantum_jump.wav` / `quantum_complete.wav` / `quantum_disengaged.wav` | quantum mode on → jump starts → jump ends → quantum mode off (replaces the game's ship voice) | once each |
| `systems\systems_online.wav` / `systems_offline.wav` | 3+ ship systems switching together (power up / power down) | once |
| `systems\<system>.wav` + `systems\online.wav` / `offline.wav` | one system switched: power_plant, engines, shields, weapons, life_support, sensors, coolers | once each |
| `vtol_on.wav` / `vtol_off.wav` | VTOL switched on / off (not when you get into a ship) | once |
| `control_surface_extended.wav` / `control_surface_retracted.wav` | wings out / folded. Corsair: its size-5 wing guns appear or disappear (`ship_classes.toml` `[wing_guns]`); other ships: the game's "transformation" field | once |
| `bingo_fuel.wav` | hydrogen under 25 % | once |
| `bingo_quantum.wav` | quantum fuel under 25 %. **Silent on LIVE 4.10**: the game always sends 0 | once |
| `boost_low.wav` | the game's "boost critical" flag (25 % reserve) | once, 10 s cooldown |
| `boost_ready.wav` | boost usable again: the game's "critical" flag switches off as it recharges past 25 % (off for 1 s) | once |
| `chaff_low.wav` / `bingo_chaff.wav` | chaff (= NOISE) at 25 % of what the ship started with / none left | once |
| `flares_low.wav` / `bingo_flares.wav` | flares (= DECOY) at 25 % / none left | once |

The status callouts speak once when something changes. Until you add their
WAV files they play the fallback beep; mute them in the window if that annoys you.

- Use plain **WAV** files (16-bit PCM is safest). Keep them short, and trim any silence at the
  start for the fastest response.
- For the two looping sounds, make the file one clean repeat (for example tone + gap), so it
  loops smoothly.
- **Two layers.** The looping warnings (missile, lock) play in the background, and the spoken
  callouts ("PULL UP", "Chaff, flares", ...) play **on top**, so a callout never cuts the missile
  warning off. Only one loop and one voice play at a time, each the most urgent of its kind.
  If "PULL UP" and "Chaff, flares" both want to speak, "PULL UP" goes first.
- **Volume per layer:** `[sound] loop_volume` and `voice_volume` in `settings.toml`. Your
  missile and lock clips are about 20 dB quieter than the voice clips; raise `loop_volume`
  if they get lost.
- **Output:** your default Windows playback device, through WASAPI (measured 22 ms delay on
  the RODECaster). If the mixer can't start, SC Betty falls back to Windows' simple player,
  which only plays one sound at a time.
- **"Chaff, flares" settings** are in `[alerts.chaff]`: `repeat_seconds = 2`, `max_plays = 2`
  (per missile warning; 0 = no limit), `enabled`. It never plays for a lock, only for a
  missile.
- If a file is missing, you get a beep and a note in the log.
- `sounds\` is in `.gitignore`, so your sound files are never shared.
- **`Check Setup.bat`** lists which sound files it found.
- **`Test Sounds.bat`** plays each switched-on alert's sound once, most urgent first, through
  SC Betty's own player. It finishes with a **layer demo**: the missile warning with
  "Chaff, flares" on top, the way it will sound in flight. It's the quickest way to check
  volume and that every file plays.
- **Installed 2026-11-28** from the original voice masters.
  The originals were not changed. `missile.wav` and `lock.wav` were converted from 24-bit
  to 16-bit, and the rest were copied as-is. `chaff_flares.wav` is there too, but no alert
  is used by the `chaff` alert.

## 7. Tuning

- **`settings.toml`** holds every threshold, with units: altitudes, vertical speeds, speeds,
  confirm delays, cooldowns, priority order, the landing mute and the spike filter.
- **Confirm delays:** `pull_up` and `terrain` wait **0.3 s**. Every other alert waits 1.5 s.
  The two fast alerts can be that quick because they use a **spike-filtered** radar altitude
  (`[spike_filter]`): a reading that suddenly jumps more than 50 % (and more than 20 m) away
  from the last 5 good readings is ignored, unless the new level holds for 0.5 s. A level that
  holds is real, for example flying over a cliff edge. So a smooth dive calls out in about
  0.3 s, and a sudden real drop in about 0.8 s.
- **Switching an alert off:** put `enabled = false` under that alert in `settings.toml`. It
  goes completely silent (no beep either), and the code stays in place. **`proximity` and
  `hit` are switched off right now** (2026-11-28). Change them to `enabled = true` to turn
  them back on.
- **Sink rate and pull up use seconds to impact.** Seconds to impact = radar altitude ÷
  descent speed. For example, 220 m up coming down at 43 m/s is 5.1 s. It's only worked out
  when radar altitude is a real reading and you're descending faster than 5 m/s
  (`[time_to_impact]`), so hovering or drifting down never alarms. The landing mute (gear
  down + slow) still silences both.
- **Ship size decides the seconds** (`[ship_classes]` in `settings.toml`):

  | class | sink rate | pull up | examples |
  |---|---|---|---|
  | small | 3 s + stopping height (35 m/s²) | 1.5 s + stopping height | F8C, Gladius, Arrow |
  | medium | 4 s + stopping height (25 m/s²) | 2 s + stopping height | Cutlass, and **any ship not listed** |
  | heavy | 5 s + stopping height (18 m/s²) | 2.5 s + stopping height | Caterpillar, C2, Hull C, Corsair |

- **Ship sizes are automatic.** `data\ships.json` holds the official RSI ship-matrix list
  (258 ships, downloaded 2026-11-28): snub/small → small, medium → medium, large/capital →
  heavy. Betty matches the feed's model name to it sensibly, even when the words are in a
  different order or use different words, for example `CRUS_Starlifter_C2` → "C2 Hercules" and
  `ANVL_Hornet_F7C_Mk2` → "F7C Hornet Mk II". The log says which entry it picked. A ship it
  can't match is medium, and the log says once: `unknown ship model 'XXXX' - using medium.
  Add it to ship_classes.toml`.
- **`Update Ships.bat`** downloads a fresh list when CIG adds ships. **This is the only part
  of SC Betty that uses the internet**, and it only runs when you start it. The old list is
  kept as `data\ships.json.bak`.
- **`Show My Fleet.bat`** prints, for every ship in `my_fleet.txt`, the class Betty would use,
  its sink-rate / pull-up seconds, the ship-list entry it matched, and why (official size or
  your override). Names that only partly match are flagged `CHECK`. Edit `my_fleet.txt` to add
  ships.
- **`ship_classes.toml` = your overrides.** They always beat the automatic size. Right now:
  Asgard → medium (official Large), Vulture → medium (official Small), RAFT → medium
  (already Medium; pinned), Captured Vanduul Scythe → small (official Medium), MOTH → heavy
  (official Medium). Overrides also apply to whatever ship-list entry their name
  matches, so they still work if the real feed name is a little different.
- **Ground alerts OFF** (sink rate, pull up, too low gear, terrain), shown as
  `ground alerts OFF (reason)` in the status line:
  - on foot, in EVA, or seated but not as the pilot (gunner, crew)
  - the feed says GROUND, GRAVLEV (hover) or BOAT
  - the ship list says it's a ground vehicle (no size, size "vehicle", or type "ground")
  - it's in `ship_classes.toml` `[no_ground_alerts]`. That list is a backup to the feed: all
    ground vehicles (ROC, ROC-DS, Ursa incl. Medivac, Nova, Spartan, Lynx, Cyclone, Storm,
    Ballista, Centurion, Mule, PTV, STV, MTC, Ranger, G12, ATLS, MDC) plus the hover bikes (X1,
    Nox, Dragonfly, Pulse, HoverQuad). Entries are normal ship names; "Ursa" covers every Ursa.
    The ship matrix calls **ROC, Cyclone, Mule, PTV, STV and MTC "Medium" ships**, so this list
    is what catches them if the feed doesn't say GROUND.
  - the vehicle sends no flight data

  **Lock and missile alerts stay on in everything.**
- **`field_map.toml`** says where each value lives in the game's data. If a patch renames a
  field, fix it here. `Show Fields.bat` lists every field the current schema has.

## 8. After a game patch

1. Close the game.
2. Double-click **`Extract Schema.bat`**. It reads `StarCitizen.exe` (as a file) and saves
   `schema\sc_telemetry_LIVE_<version>.desc`. SC Betty always uses the newest `.desc` in that
   folder. For PTU: `Extract Schema.bat --exe "<your Star Citizen folder>\PTU\Bin64\StarCitizen.exe"`
3. Double-click **`Check Setup.bat`**. Every field should say `OK`. A `MISSING` field means
   the patch renamed or moved it, so look it up with `Show Fields.bat` and fix
   `field_map.toml`.
4. Other options: drop a `.desc` file made by another tool into `schema\`, or `.proto` files
   in their import folders (`schema\sc\game\telemetry\v1\*.proto`, the layout
   `sc_make_proto` produces). If there's no `.desc`, SC Betty compiles the `.proto` files
   itself.

If a mapped field never shows up while the game is sending data, SC Betty logs it once and
switches off only the alerts that need it. It keeps running.

---

## What is measured vs. what is a guess

From the 2026-11-25 LIVE 4.10 recording (22 min, F8C) and the 2026-11-28 checks:

**Measured:**
- Port 2942, about 17 frames/s, the stream starts after you spawn.
- Ship data stops when you leave the seat. After 2 s SC Betty treats ship values as
  "unknown", so nothing fires.
- The game leaves zeros out of a frame. SC Betty fills them back in from `field_map.toml`, and
  its recordings write them out in full.
- Radar altitude is metres above ground: about 3 m parked, 3.4e38 in space (read as "no
  reading").
- Vertical speed is m/s, positive = climbing. It matched the altitude change in 3880 of 3880
  samples.
- Gear states, the PROX light (MINOR_ON / MAJOR_ON near pads and on approach) and the HIT
  light (MAJOR_FLASHING in combat) all move as expected.
- **Replaying that flight** (`--fast`, F8C = small: sink rate under 8 s, pull up under 4 s):
  `hit` fires during combat. On the final approach:
  - 1110.0 s: 216 m at 43 m/s = **5.0 s to impact**
  - 1111.1 s: `terrain` (PROX light on, about 190 m, 121 m/s)
  - 1111.2 s: **`sink_rate`** (under 8 s since about 1109.7 s, plus the 1.5 s confirm)
  - 1111.9 s: **`pull_up`** (under 4 s from about 1111.6 s, plus the 0.3 s confirm). The descent
    kept tightening: 3.8 s at 146 m, then **1.7 s at 42 m, still coming down at 24 m/s with
    the gear up**.
  - 1115.4 s: both stop, when the gear is down and speed drops under 40 m/s (landing mute).

  PROX at takeoff and touchdown is correctly silenced by the landing mute.
- **Radar altitude glitch:** once in 22 minutes it jumped 2179 → 338 m for 5 frames (0.25 s
  from first to last) and came back to 2163 m. The spike filter ignores it, and tests replay
  this exact real excerpt (`tests\data\f8c_radar_glitch_1108s.jsonl`). The other big jumps
  in that flight were **real** and stayed, for example 2144 → 291 m at 1109.2 s when the ground
  rose under the ship. The filter accepts those after 0.5 s.
- **Replaying that flight** with the 0.3 s terrain confirm, `terrain` also fires once on the
  steep final approach: PROX light on for 0.9 s at about 190 m and 120 m/s. The rule's
  conditions were really met. If that feels like a false alarm for a deliberate approach,
  raise `[alerts.terrain] speed_above_mps` or lower `below_m`.

**Confirmed in Arena Commander (2026-11-28, `Recorder\rec_20261128_204153.jsonl`):**
- Telemetry works in Arena Commander, the same as in the PU.
- **Missile light: MINOR_ON = locked, MAJOR_ON → MAJOR_FLASHING = missile fired.** Lock to
  missile took 0.9 s, and the light went back to NOMINAL once the missile was beaten.
  Lock, missile and "Chaff, flares" all fired correctly.
- Two dives at up to 325 m/s were called out in time: "PULL UP" came 4.8 s before the crash.
- **The Idris-P's pilot seat** reports seat `Seat_CoPilot` and crew role `UNSPECIFIED`. So
  UNSPECIFIED counts as "may be the pilot", and only GUNNER / CREW switch ground alerts off.
- Countermeasure counts (decoy / noise) are in the feed and go down when used.

**Weapons test (stock F8C, 2026-11-28, `Recorder
ec_20261128_213618.jsonl`):**
- **The feed can't tell when guns are dry or overheated.** The Tarantulas overheated (about 290
  shots) and ran completely dry ("Ballistics dry" in game), and the lasers were drained, all
  while every gun kept reporting "powered, ready to fire". So there's no "weapons dry" callout;
  the game says it already.
- Countermeasures count down cleanly: 48 flares in 41 s, then 5 chaff. Flares low / Bingo
  flares / Chaff low / Bingo chaff fire with the game's own alerts.
- Decoupled, Coupled, Boost low / ready and Proximity all confirmed working.

**Damage tests (Corsair, 2026-11-28):**
- **Shields shot down are NOT visible on LIVE 4.10.** The game said "Shield critical" then
  "Shields down", while the shield switches stayed on and the SHLD light stayed NOMINAL. Only
  shields you switch off yourself show (both shield switches off + SHLD light OFF). The
  shield level arrives with 5.0.
- **A damaged gun is visible:** that gun goes "powered, NOT ready" and stays that way, and the
  WPN light goes MAJOR_ON. The feed names the exact gun (e.g. `BEHR_LaserCannon_S4_…12057`)
  but not where it is on the ship.
- **THR light:** MINOR_ON after hits, MAJOR_ON after a heavy impact, so most likely thruster damage.
- A crash showed **393 g** on the G-meter.

**Free flight (Corsair, 2026-11-28 23:04, `Recorder
ec_20261128_230458.jsonl`):**
- **Speed is m/s, confirmed:** 66 s at a steady 128–133 m/s on the HUD = 127.5–133.2 in the feed.
- **Sink rate / pull up were too eager low down:** 12–22 m/s dips at 120–180 m in a heavy ship
  counted as "8–11 s to impact". Now they also need a real descent: **sink rate ≥ 40 m/s,
  pull up ≥ 50 m/s** (`min_descent_mps`), and the class times are shorter: **small 6 / 3 s,
  medium 8 / 4 s, heavy 10 / 6 s** (tightened twice on 2026-11-28).
- **Faster = earlier (fourth tuning, 2026-11-29):** the warning height is now
  `descent x seconds + descent² / (2 x braking)`. The second part is the height needed to STOP,
  which grows with the square of the descent speed. Per class (`[ship_classes]`): small 3 s / 1.5 s
  + braking 35 m/s², medium 4 / 2 + 25, heavy 5 / 2.5 + 18 (braking measured in your pull-outs:
  F8C 27–77, Corsair ~19). F8C at 192 m/s now gets "Pull up" at ~750 m.
- **Sink rate = a steep, fast dive (third tuning, 23:50):** falling **≥ 60 m/s** and **≥ 30°
  nose-down** (real dives: 70–80° at 215–330 m/s; a fast approach was 17°). Both sink rate and
  pull up stay quiet when you're **already braking out**: if, at the current braking, you'd stop
  before the ground with 20 % to spare (`braking_margin`). Your 23:26 dive (61°, 142 m/s, pulled
  out at 165 m) now gets one "Sink rate" and no "Pull up".
- **Betty reads `settings.toml` only when it starts.** After any change, close and reopen
  SC Betty.
- **Terrain fired while climbing** with the PROX light on. Now it needs **PROX + low + fast +
  descending ≥ 10 m/s** (`vs_below_mps`). Trade-off: perfectly level flight into a cliff won't
  call "terrain".
- **"Control surface retracted" now waits 2 s:** the wing guns vanish as folding starts.
- **Ground impact:** 1,087 g at 23:16:47.97, speed 166 → 19 m/s, then a "dead" event. A
  survivable crash earlier was 393 g.
- **Ground vehicles like the Spartan send NO vehicle data**, only seat and weapons. Betty now
  treats "no vehicle data" as a ship change, so the last ship's countermeasures and wing guns
  can't trigger false "Bingo" or "Control surface" calls.

**PU, Ironclad (2026-11-29, `Recorder
ec_20261129_000635.jsonl`):**
- **Coupled / Decoupled use YOUR setting** (`ifcs_coupled.enabled`). The other value (`active`)
  is what the flight computer is doing, and the game forces it to coupled during quantum
  travel. That gave a false "Coupled" at the jump and "Decoupled" on arrival.
- **Station hangars** have air and a floor but no planet (altitude = none). "Deploy landing
  gear" and "Entering / leaving atmosphere" now only apply **near a planet or moon**.
- **Quantum fuel is still always 0 on LIVE**, even during a jump, so there's no jump-range or
  post-jump quantum percentage. Hydrogen is reported.
- In quantum travel the feed's **speed freezes** at its last value (110 m/s for the whole jump).

**PU trip, F8C Everus Harbor → microTech → New Babbage, then Valkyrie (2026-11-29, `Recorder
ec_20261129_002227.jsonl`):**
- During a **quantum jump the THR light sits on MAJOR for the whole trip**, with the QDRV light on.
  Drive warnings are now off while the quantum drive is engaged.
- **Coupled / Decoupled** = any change of your setting that holds 1 s (flicks are ignored), no
  matter how you started.
- **"Deploy landing gear" only while descending.** Hovering in a planet hangar with the gear up is quiet.
- The game retracts VTOL by itself when a Valkyrie's engines come on, so "VTOL off" is real.
- Every power switch (engines, shields, weapons, life support, sensors, coolers) shows in the feed.

**Guesses, waiting on real recordings:**
1. (Missile and lock: confirmed, see above.)
2. **Speed unit.** Confirmed m/s (2026-11-28).
3. **All thresholds** are starting placeholders: the seconds per ship size, and the 5 m/s
   minimum descent. On the real F8C approach `pull_up` fires for about 3.5 s. Whether that's
   right or too eager for a deliberate fast landing is your call: lower `pull_up_seconds` for
   `small`, or raise the landing mute's `speed_below_mps`.
   Ship names: only the F8C's feed name (`ANVL_Lightning_F8C`) has been seen. The ship-list
   matching is tested on plausible names, and the log shows what each real ship matched.
   The ground-vehicle types GROUND / GRAVLEV are in the schema but haven't been seen yet.
   The ROC is listed as a "Medium" ship in the matrix, so it relies on the feed saying
   GROUND.
   The spike filter's numbers come from only **one** real glitch (0.25 s). A glitch longer
   than 0.5 s would get through the filter, and would then still need the 0.3 s confirm.
4. **The PROX light's meaning.** It came on near pads. Whether it also lights near terrain at
   speed decides how useful `terrain` and `proximity` are.
5. **The terrain fall-back** (no radar altitude: "near a planet + descending") is flagged
   APPROXIMATE. In the test flight radar altitude was always there inside an atmosphere, so
   the fall-back may rarely be used.
6. **Ships without landing gear** or with odd gear: `too_low_gear` stays quiet if the gear
   state is unknown.
7. **The PTU/5.0 schema** adds fields (shields, hull health, master mode). The stream was
   broken on PTU 5.0.202.35026 when we tried it, so SC Betty is built and tested on LIVE 4.10
   only.

## Files

```
SC Betty.bat                                              THE LAUNCHER - opens the window
Install.bat / Run Betty.bat / Record.bat / Replay.bat     console versions
Extract Schema.bat / Check Setup.bat / Show Fields.bat    after a patch
Update Ships.bat                                          refresh official ship sizes (internet)
Show My Fleet.bat                                         class Betty uses for each of your ships
Test Sounds.bat                                           hear every alert sound
Run Tests.bat                                             202 tests
settings.toml   every threshold        field_map.toml   where each value lives
ship_classes.toml   your size overrides + no-ground-alerts list + wing guns
weapon_names.toml   feed gun name -> spoken name clip (for "Size 2, Tarantula, INOP")
my_fleet.txt        your ships, for Show My Fleet.bat
data\ships.json     official ship sizes (Update Ships.bat)
schema\         the game's schema      sounds\          your WAVs (not shared)
Recorder\       your recordings        logs\betty.log   what happened
ui_state.json   volumes / mutes from the window
betty\          the program:
  connection.py   connect + reconnect (read-only)    recorder.py / replay.py
  state.py        merges frames, field map, missing-field handling
  rules.py        one small function per alert       engine.py   confirm, mute, cooldown, priority
  filters.py      radar-altitude spike filter        ships.py    ship sizes + name matching
  update_ships.py the only internet code (ship list download)
  sound.py        two-layer mixer, fallback player, beep
  ui.py           the window
  signals.py      memory for status callouts (boost ready, fuel armed, countermeasure max)       schema.py / extract_schema.py
tests\          unit tests, a made-up sample flight, and a real glitch excerpt
```
