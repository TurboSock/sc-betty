"""The window's parts: per-alert volume / mute, the on/off recorder, saved settings, and the
window itself (built hidden, with a fake engine - no game, no sound)."""
import json
import os
import tempfile
import time
import unittest

from helpers import frame, hold, run

from betty import config
from betty.recorder import Recorder
from betty.sound import FakePlayer, MixerPlayer


class TestMuteAndVolume(unittest.TestCase):
    def test_muted_alert_is_silent_and_does_not_block_others(self):
        # sink rate muted: PULL UP must still speak straight away
        e, p, _ = run([])
        p.set_mute("sink_rate", True)
        from helpers import field_map, settings
        from betty.state import GameState
        state = GameState(field_map())
        for t, f in hold(frame(radar=120, vs=-60), 0, 3):
            state.update(f, t)
            e.tick(state, t)
        said = [c[2] for c in p.calls if c[1] == "play"]
        self.assertIn("pull_up", said)
        self.assertNotIn("sink_rate", said)

    def test_mixer_volume_and_mute_per_alert(self):
        d = tempfile.mkdtemp()
        import struct
        import wave
        with wave.open(os.path.join(d, "a.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
            w.writeframes(struct.pack("<4h", *[8192] * 4))          # level 0.25
        m = MixerPlayer(d, os.path.join(d, "cache"), start_stream=False, rate=8000)
        m.loop("missile", "a.wav", 0)
        m.set_volume("missile", 2.0)
        self.assertAlmostEqual(float(m.render(1)[0, 0]), 0.5, places=3)
        m.set_mute("missile", True)
        self.assertEqual(float(m.render(1)[0, 0]), 0.0)               # muted at once...
        m.set_mute("missile", False)
        self.assertAlmostEqual(float(m.render(1)[0, 0]), 0.5, places=3)  # ...and back at once
        m.set_master(0.5)                                            # master scales it
        self.assertAlmostEqual(float(m.render(1)[0, 0]), 0.25, places=3)
        m.set_master(1.0)
        m.set_mute("chaff", True)
        m.play_once("chaff", "a.wav", 0)
        self.assertIsNone(m.voice_name)                              # muted callout never starts


class TestRecorder(unittest.TestCase):
    def test_start_add_stop(self):
        d = tempfile.mkdtemp()
        rec = Recorder(os.path.join(d, "Recorder"), "test.desc")
        rec.add(1.0, frame())                       # not recording yet: ignored
        self.assertFalse(rec.active)
        path = rec.start()
        for t, f in hold(frame(radar=500), 10, 1):
            rec.add(t, f)
        out, summary = rec.stop()
        self.assertEqual(out, path)
        lines = open(path, encoding="utf-8").read().splitlines()
        self.assertIn("_meta", json.loads(lines[0]))
        self.assertEqual(len(lines), 1 + 20)
        fields = json.load(open(summary, encoding="utf-8"))
        self.assertEqual(fields["frames"], 20)
        self.assertIn("vehicle.state.flight.instruments.radar_altitude", fields["fields"])
        self.assertEqual(rec.stop(), (None, None))  # stopping twice is harmless

    def test_recording_replays(self):
        from betty.replay import read_frames
        d = tempfile.mkdtemp()
        rec = Recorder(d)
        rec.start()
        for t, f in hold(frame(), 0, 1):
            rec.add(t, f)
        path, _ = rec.stop()
        self.assertEqual(len(list(read_frames(path))), 20)

    def test_recorder_folder_setting(self):
        self.assertEqual(config.load_settings()["recorder"]["folder"], "Recorder")


class TestSavedUiState(unittest.TestCase):
    def test_round_trip(self):
        real = config.ui_state_path
        d = tempfile.mkdtemp()
        config.ui_state_path = lambda: os.path.join(d, "ui_state.json")
        try:
            self.assertEqual(config.load_ui_state(), {"volumes": {}, "mutes": [], "master": 100})
            config.save_ui_state({"volumes": {"missile": 180}, "mutes": ["chaff"], "master": 70})
            self.assertEqual(config.load_ui_state(), {"volumes": {"missile": 180}, "mutes": ["chaff"], "master": 70})
        finally:
            config.ui_state_path = real


class FakeConn:
    status, target = "CONNECTED", "127.0.0.1:2942"

    def fps(self, now):
        return 17.0

    def stop(self):
        pass


class TestWindow(unittest.TestCase):
    def test_light_and_controls(self):
        import tkinter as tk
        from helpers import settings
        from betty.ui import GREEN, RED, BettyWindow, Worker
        st = settings()
        e, p, s = run(hold(frame(misl="MAJOR_ON", model="ANVL_Lightning_F8C"), 0, 1))
        rec = Recorder(tempfile.mkdtemp())
        worker = Worker(st, FakeConn(), s, e, rec)          # not started: no thread
        root = tk.Tk()
        root.withdraw()
        saved = []
        real_save = config.save_ui_state
        config.save_ui_state = saved.append
        try:
            win = BettyWindow(root, st, worker, p, {"volumes": {}, "mutes": [], "master": 100})
            win.refresh()
            self.assertEqual(win.light.itemcget(win.dot, "fill"), RED)        # no recent data
            worker.last_frame = time.time()
            win.refresh()
            self.assertEqual(win.light.itemcget(win.dot, "fill"), GREEN)      # data coming in
            self.assertIn("Missile warning", win.alerts_now.cget("text"))
            win.on_mute("chaff", True)
            self.assertIn("chaff", p.mutes)
            win.on_volume("missile", *(win.rows["missile"][1], tk.Label(root)), 150)
            self.assertEqual(p.volumes["missile"], 1.5)
            self.assertTrue(saved)
            # master slider scales everything; Reset audio puts it all back
            win.on_master(50)
            self.assertEqual(p.master, 0.5)
            self.assertAlmostEqual(p.gain("missile"), 0.75)      # 150 % x 50 %
            self.assertEqual(p.gain("chaff"), 0.0)               # still muted
            win.reset_audio()
            self.assertEqual(p.master, 1.0)
            self.assertEqual(p.gain("missile"), 1.0)
            self.assertEqual(p.gain("chaff"), 1.0)
            self.assertFalse(win.rows["chaff"][0].get())
            self.assertEqual(win.rows["missile"][1].get(), 100)
            self.assertEqual(saved[-1], {"volumes": {}, "mutes": [], "master": 100})
            win.toggle_recording()
            self.assertTrue(rec.active)
            win.refresh()
            self.assertEqual(win.rec_button.cget("text"), "Stop recording")
            win.toggle_recording()
            self.assertFalse(rec.active)
        finally:
            config.save_ui_state = real_save
            root.destroy()


if __name__ == "__main__":
    unittest.main()
