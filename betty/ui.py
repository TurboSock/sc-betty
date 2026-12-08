"""SC Betty - the window.

  - a light: GREEN = game data is coming in, RED = it isn't
  - one row per alert: Mute, a volume slider (0-200 %), and a Test button
  - a Record button: records everything the game sends, until you press it again

Your volumes and mutes are saved in ui_state.json and also used by Run Betty.bat.
The game connection, the alert engine and the sound all run exactly as in Run Betty.bat,
on a background thread; the window only shows things and passes on your clicks.
"""
import logging
import os
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

from . import config

log = logging.getLogger("betty")

GREEN, RED, GREY = "#2ecc40", "#e8412c", "#9a9a9a"
NICE = {"pull_up": "Pull up", "terrain": "Terrain", "missile": "Missile warning",
        "chaff": "Chaff, flares", "lock": "Missile lock", "sink_rate": "Sink rate",
        "too_low_gear": "Too low, gear", "proximity": "Proximity", "hit": "Under attack",
        "decoupled": "Decoupled", "bingo_fuel": "Bingo fuel", "bingo_quantum": "Bingo quantum",
        "boost_low": "Boost low", "boost_ready": "Boost ready", "chaff_low": "Chaff low",
        "chaff_out": "Bingo chaff", "flares_low": "Flares low", "flares_out": "Bingo flares",
        "coupled": "Coupled", "weapon_inop": "Weapon INOP (size, name)",
        "drives_damaged": "Primary drives damaged", "drives_critical": "Primary drives critical",
        "gear_up": "Landing gear up", "gear_down": "Landing gear down",
        "touchdown": "Touchdown", "takeoff": "Takeoff",
        "quantum_on": "Quantum drive engaged", "quantum_jump": "Quantum jump",
        "quantum_complete": "Quantum travel complete", "quantum_off": "Quantum drive disengaged",
        "systems": "Systems online / offline",
        "atmo_enter": "Entering atmosphere", "atmo_leave": "Leaving atmosphere",
        "surfaces_warning": "Warning, control surfaces", "vtol_on": "VTOL on", "vtol_off": "VTOL off",
        "wings_out": "Control surface extended", "wings_in": "Control surface retracted"}


class Worker:
    """Runs the game connection + alert engine (same as Run Betty.bat) in the background."""

    def __init__(self, settings, conn, state, engine, recorder):
        self.settings, self.conn, self.state = settings, conn, state
        self.engine, self.recorder = engine, recorder
        self.last_frame = 0.0
        self.running = True
        self.error = None
        self.thread = threading.Thread(target=self._run, name="betty-engine", daemon=True)

    def start(self):
        self.thread.start()
        return self

    def _run(self):
        try:
            while self.running:
                item = self.conn.get(timeout=0.05)
                now = time.time()
                if item:
                    t, frame = item
                    self.last_frame = t
                    self.state.update(frame, t)
                    self.recorder.add(t, frame)
                else:
                    self.state.tick(now)
                self.engine.tick(self.state, now)
        except Exception as e:                       # show it in the window instead of dying silently
            log.exception("engine stopped")
            self.error = e


class BettyWindow:
    def __init__(self, root, settings, worker, player, ui_state):
        self.root, self.settings, self.worker, self.player = root, settings, worker, player
        self.ui_state = ui_state
        root.title("SC Betty")
        root.resizable(False, False)
        set_icon(root)
        pad = {"padx": 10, "pady": 4}

        # ---------------------------------------------------------------- status
        top = ttk.Frame(root)
        top.grid(row=0, column=0, sticky="we", **pad)
        self.light = tk.Canvas(top, width=34, height=34, highlightthickness=0)
        self.light.grid(row=0, column=0, rowspan=2, padx=(0, 10))
        self.dot = self.light.create_oval(3, 3, 31, 31, fill=RED, outline="")
        self.status = ttk.Label(top, text="Starting...", font=("Segoe UI", 11, "bold"))
        self.status.grid(row=0, column=1, sticky="w")
        self.detail = ttk.Label(top, text="", foreground="#555")
        self.detail.grid(row=1, column=1, sticky="w")
        self.alerts_now = ttk.Label(root, text="", font=("Segoe UI", 10, "bold"), foreground=RED)
        self.alerts_now.grid(row=1, column=0, sticky="w", padx=10)

        # ---------------------------------------------------------------- game telemetry switch
        sw = ttk.Frame(top)                       # right under the light, where a new player looks first
        sw.grid(row=2, column=1, sticky="w", pady=(4, 0))
        self.switch_text = ttk.Label(sw, text="", foreground="#555")
        self.switch_text.grid(row=0, column=0, sticky="w")
        self.switch_button = ttk.Button(sw, text="Switch game telemetry on", command=self.telemetry_on)
        self.switch_button.grid(row=0, column=1, padx=8)
        self._show_switch()

        # ---------------------------------------------------------------- alerts
        box = ttk.LabelFrame(root, text=" Alerts ")
        box.grid(row=2, column=0, sticky="we", **pad)
        # Master: scales every alert at once (on top of each alert's own slider)
        ttk.Label(box, text="MASTER VOLUME", font=("Segoe UI", 9, "bold"), width=26).grid(
            row=0, column=0, sticky="w", padx=6, pady=(4, 2))
        self.master_var = tk.IntVar(value=int(round(ui_state.get("master", 100))))
        self.master_val = ttk.Label(box, text=f"{self.master_var.get()} %", width=6)
        self.master_scale = ttk.Scale(box, from_=0, to=200, length=180,
                                      command=lambda v: self.on_master(float(v)))
        self.master_scale.set(self.master_var.get())
        self.master_scale.grid(row=0, column=2, padx=6, pady=(4, 2))
        self.master_val.grid(row=0, column=3)
        ttk.Button(box, text="Reset audio", command=self.reset_audio).grid(
            row=0, column=4, columnspan=2, sticky="w", padx=6, pady=(4, 2))
        ttk.Separator(box).grid(row=1, column=0, columnspan=6, sticky="we", pady=4)
        ttk.Label(box, text="Alert").grid(row=2, column=0, sticky="w", padx=6)
        ttk.Label(box, text="Mute").grid(row=2, column=1)
        ttk.Label(box, text="Volume").grid(row=2, column=2)
        self.rows = {}
        for i, name in enumerate(settings["engine"]["priority"], start=3):
            self._alert_row(box, i, name)

        # ---------------------------------------------------------------- recorder
        rec = ttk.LabelFrame(root, text=" Recorder - everything the game sends ")
        rec.grid(row=3, column=0, sticky="we", **pad)
        self.rec_button = ttk.Button(rec, text="Start recording", command=self.toggle_recording, width=18)
        self.rec_button.grid(row=0, column=0, padx=6, pady=6)
        self.rec_dot = tk.Canvas(rec, width=16, height=16, highlightthickness=0)
        self.rec_dot.grid(row=0, column=1)
        self.rec_dot_id = self.rec_dot.create_oval(2, 2, 14, 14, fill=GREY, outline="")
        self.rec_text = ttk.Label(rec, text=f"Saves to {worker.recorder.folder}", foreground="#555")
        self.rec_text.grid(row=0, column=2, sticky="w", padx=6)
        ttk.Button(rec, text="Open folder", command=self.open_folder).grid(row=0, column=3, padx=6)

        root.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()

    def _alert_row(self, box, row, name):
        cfg = self.settings["alerts"][name]
        enabled = cfg.get("enabled", True)
        label = NICE.get(name, name) + ("  (loops)" if cfg.get("loop") else "")
        ttk.Label(box, text=label, width=26).grid(row=row, column=0, sticky="w", padx=6)
        mute = tk.BooleanVar(value=name in self.ui_state["mutes"])
        vol = tk.IntVar(value=int(round(self.ui_state["volumes"].get(name, 100))))
        cb = ttk.Checkbutton(box, variable=mute, command=lambda: self.on_mute(name, mute.get()))
        cb.grid(row=row, column=1)
        val = ttk.Label(box, text=f"{vol.get()} %", width=6)
        scale = ttk.Scale(box, from_=0, to=200, length=180,
                          command=lambda v: self.on_volume(name, vol, val, float(v)))
        scale.set(vol.get())
        scale.grid(row=row, column=2, padx=6)
        val.grid(row=row, column=3)
        test = ttk.Button(box, text="Test", width=6, command=lambda: self.test_sound(name))
        test.grid(row=row, column=4, padx=6, pady=1)
        if not enabled:
            for w in (cb, scale, test):
                w.state(["disabled"])
            ttk.Label(box, text="off in settings.toml", foreground=GREY).grid(row=row, column=5, padx=4)
        self.rows[name] = (mute, vol, scale)

    # ---------------------------------------------------------------- user actions
    def on_mute(self, name, muted):
        self.player.set_mute(name, muted)
        mutes = set(self.ui_state["mutes"])
        mutes.add(name) if muted else mutes.discard(name)
        self.ui_state["mutes"] = sorted(mutes)
        config.save_ui_state(self.ui_state)

    def on_volume(self, name, var, label, value):
        value = int(round(value))
        if value == var.get() and label.cget("text") == f"{value} %":
            return
        var.set(value)
        label.configure(text=f"{value} %")
        self.player.set_volume(name, value / 100)
        self.ui_state["volumes"][name] = value
        config.save_ui_state(self.ui_state)

    def on_master(self, value):
        value = int(round(value))
        self.master_var.set(value)
        self.master_val.configure(text=f"{value} %")
        self.player.set_master(value / 100)
        if self.ui_state.get("master") != value:
            self.ui_state["master"] = value
            config.save_ui_state(self.ui_state)

    def reset_audio(self):
        """Every alert back to 100 %, nothing muted, master 100 %."""
        for name, (mute, vol, scale) in self.rows.items():
            mute.set(False)
            self.player.set_mute(name, False)
            scale.set(100)
            self.player.set_volume(name, 1.0)
            vol.set(100)
        self.master_scale.set(100)
        self.ui_state.update(volumes={}, mutes=[], master=100)
        self.player.set_master(1.0)
        config.save_ui_state(self.ui_state)

    def test_sound(self, name):
        cfg = self.settings["alerts"][name]
        was_muted = name in self.player.mutes
        self.player.set_mute(name, False)            # Test always plays, at the slider's volume
        sound = cfg["sound"]
        if name == "weapon_inop":   # play a real sample sentence: "Size 5, M7A, INOP"
            sound = ["weapons/size_5.wav", "weapons/m7a.wav", "weapons/inop.wav"]
        self.player.play_once(name, sound, time.time())
        self.player.set_mute(name, was_muted)

    def toggle_recording(self):
        rec = self.worker.recorder
        if rec.active:
            path, summary = rec.stop()
            self.rec_text.configure(text=f"Saved {rec.frames} frames -> {os.path.basename(path)}")
        else:
            rec.start()

    def open_folder(self):
        os.makedirs(self.worker.recorder.folder, exist_ok=True)
        os.startfile(self.worker.recorder.folder)

    def close(self):
        if self.worker.recorder.active:
            self.worker.recorder.stop()
        self.worker.running = False
        self.worker.conn.stop()
        try:
            self.player.stop()
            if hasattr(self.player, "close"):
                self.player.close()
        finally:
            self.root.destroy()

    # ---------------------------------------------------------------- telemetry switch
    def _show_switch(self):
        from . import telemetry_switch
        if telemetry_switch.is_on():
            self.switch_text.configure(text="Game telemetry switch: ON")
            self.switch_button.grid_remove()
        else:
            self.switch_text.configure(text="Game telemetry switch: OFF")
            self.switch_button.grid()

    def telemetry_on(self):
        from . import telemetry_switch
        if not messagebox.askokcancel(
                "SC Betty",
                "This sets the Windows setting GRPC_CLIENT_SERVER_ENABLED=true for your user, which makes "
                "Star Citizen send its telemetry to this PC only (127.0.0.1).\n\n"
                "It doesn't change any game files. You can undo it any time in Windows "
                "(Edit environment variables for your account).\n\nSwitch it on?"):
            return
        try:
            telemetry_switch.switch_on()
        except OSError as e:
            messagebox.showerror("SC Betty", f"Could not switch it on: {e}")
            return
        self._show_switch()
        messagebox.showinfo("SC Betty", "Done.\n\nNow fully quit the RSI Launcher (also from the tray icon "
                                        "by the clock), start it again, and launch the game.")

    # ---------------------------------------------------------------- the 4x-a-second update
    def refresh(self):
        w, now = self.worker, time.time()
        receiving = now - w.last_frame < 2.0
        self.light.itemconfigure(self.dot, fill=GREEN if receiving else RED)
        if w.error:
            self.status.configure(text="Engine error - see logs\\betty.log")
            self.detail.configure(text=str(w.error)[:80])
        elif receiving:
            self.status.configure(text=f"Receiving game data   {w.conn.fps(now):.0f} frames/s")
            e = w.engine
            ship = f"{e.ship_model} ({e.ship_class})" if e.ship_model else "not in a ship"
            ground = f"  |  ground alerts OFF ({e.ground_off})" if e.ground_off else ""
            mute = "  |  landing mute" if e.muted else ""
            self.detail.configure(text=f"{ship}{ground}{mute}")
        elif w.conn.status == "CONNECTED":
            self.status.configure(text="No game data")
            self.detail.configure(text="Game found - spawn your character to start the data")
        else:
            self.status.configure(text="No game data")
            from . import telemetry_switch
            self.detail.configure(text="Game not running" if telemetry_switch.is_on()
                                  else "Telemetry switch is OFF - press the button below")
        active = [NICE.get(a, a) for a in w.engine.active_alerts()] if receiving else []
        self.alerts_now.configure(text=("ACTIVE: " + ", ".join(active)) if active else "")

        rec = w.recorder
        if rec.active:
            mins, secs = divmod(int(now - rec.started), 60)
            self.rec_button.configure(text="Stop recording")
            self.rec_dot.itemconfigure(self.rec_dot_id, fill=RED if int(now * 2) % 2 else "#7a1d12")
            self.rec_text.configure(text=f"Recording  {mins}:{secs:02d}   {rec.frames} frames   "
                                         f"{os.path.basename(rec.path)}")
        else:
            self.rec_button.configure(text="Start recording")
            self.rec_dot.itemconfigure(self.rec_dot_id, fill=GREY)
        self.root.after(250, self.refresh)


def set_icon(root):
    ico = config.app_path("sc_betty.ico")
    if os.path.isfile(ico):
        try:
            root.iconbitmap(default=ico)
        except tk.TclError:
            pass


def run_ui(settings, field_map, make_state, make_engine, make_player, get_schema, connect):
    """Build everything (same parts as Run Betty.bat) and open the window."""
    from .recorder import Recorder
    root = tk.Tk()
    root.title("SC Betty")
    set_icon(root)
    wait = ttk.Label(root, text="  Checking your Star Citizen version...  \n"
                                "  (after a game patch this takes about a minute, once)  ", padding=20)
    wait.grid()
    root.update()
    try:
        ui_state = config.load_ui_state()
        schema = get_schema(settings)
        wait.destroy()
        state = make_state(settings, field_map, schema)
        player = make_player(settings)
        engine = make_engine(settings, player)
        conn = connect(settings, schema)
        recorder = Recorder(config.app_path(settings["recorder"]["folder"]), os.path.basename(schema.source))
        worker = Worker(settings, conn, state, engine, recorder).start()
    except Exception as e:
        log.exception("SC Betty could not start")
        root.withdraw()
        messagebox.showerror("SC Betty", f"SC Betty could not start:\n\n{e}\n\nDetails in logs\\betty.log")
        root.destroy()
        return 1
    BettyWindow(root, settings, worker, player, ui_state)
    root.mainloop()
    return 0
