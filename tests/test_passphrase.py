"""Star Citizen 5.0 passphrase: finding it, and logging in to a fake game server on 127.0.0.1."""
import os
import tempfile
import time
import unittest
from concurrent import futures

import grpc
import helpers

from betty import passphrase, schema

APP = os.path.dirname(helpers.HERE)


def fake_game(attrs=None, user_cfg=None):
    """A folder that looks like ...\\StarCitizen with LIVE\\Bin64\\StarCitizen.exe and a profile."""
    root = tempfile.mkdtemp()
    live = os.path.join(root, "LIVE")
    os.makedirs(os.path.join(live, "Bin64"))
    open(os.path.join(live, "Bin64", "StarCitizen.exe"), "wb").close()
    prof = os.path.join(live, "user", "client", "0", "Profiles", "default")
    os.makedirs(prof)
    with open(os.path.join(prof, "attributes.xml"), "w", encoding="utf-8") as f:
        f.write('<Attributes Version="35">\n <Attr name="AudioMasterVolume" value="1"/>\n')
        for k, v in (attrs or {}).items():
            f.write(f' <Attr name="{k}" value="{v}"/>\n')
        f.write("</Attributes>\n")
    if user_cfg is not None:
        with open(os.path.join(live, "user.cfg"), "w", encoding="utf-8") as f:
            f.write(user_cfg)
    return root


class TestFinding(unittest.TestCase):
    def setUp(self):
        self._saved = passphrase.saved_path
        d = tempfile.mkdtemp()
        passphrase.saved_path = lambda: os.path.join(d, "passphrase.txt")
        passphrase._dirs.clear()

    def tearDown(self):
        passphrase.saved_path = self._saved

    def test_reads_game_profile(self):
        root = fake_game({"GameTelemetryEnabled": "1", "GameTelemetryPassphrase": "abc-123&amp;x"})
        self.assertEqual(passphrase.candidates(root), [("game profile", "abc-123&x")])
        self.assertTrue(passphrase.telemetry_enabled_in_game(root))

    def test_option_off_and_unknown(self):
        self.assertFalse(passphrase.telemetry_enabled_in_game(fake_game({"GameTelemetryEnabled": "0"})))
        self.assertIsNone(passphrase.telemetry_enabled_in_game(fake_game()))

    def test_user_cfg_first_then_profile_then_pasted(self):
        root = fake_game({"GameTelemetryPassphrase": "prof"},
                         user_cfg="r_displayinfo = 0\nserver.game.telemetry.passphrase = cfgpass\n")
        passphrase.save("pasted")
        self.assertEqual([s for s, _ in passphrase.candidates(root)], ["user.cfg", "game profile", "pasted"])

    def test_bad_passphrases_refused(self):
        self.assertFalse(passphrase.sendable(" lead"))
        self.assertFalse(passphrase.sendable("x" * 129))
        self.assertFalse(passphrase.sendable("tab\there"))
        with self.assertRaises(ValueError):
            passphrase.save("é")
        passphrase.save("")                     # empty = forget, never an error
        self.assertIsNone(passphrase.from_saved())


class FakeServer:
    """Serves only TelemetryStream on 127.0.0.1, like the game: wrong passphrase = UNAUTHENTICATED."""

    def __init__(self, sch, password):
        self.sch, self.password, self.seen = sch, password, []
        self.server = grpc.server(futures.ThreadPoolExecutor(max_workers=4))
        method = sch.method_path.rsplit("/", 1)[-1]
        handler = grpc.unary_stream_rpc_method_handler(
            self.stream, request_deserializer=sch.Request.FromString,
            response_serializer=sch.Response.SerializeToString)
        self.server.add_generic_rpc_handlers(
            (grpc.method_handlers_generic_handler(schema.SERVICE, {method: handler}),))
        self.port = self.server.add_insecure_port("127.0.0.1:0")
        self.server.start()

    def stream(self, request, context):
        auth = dict(context.invocation_metadata()).get("authorization")
        self.seen.append(auth)
        if auth != f"Bearer {self.password}":
            context.abort(grpc.StatusCode.UNAUTHENTICATED,
                          "Missing or wrong telemetry passphrase. Send 'authorization: Bearer <passphrase>'.")
        for _ in range(3):
            yield self.sch.Response()
            time.sleep(0.05)

    def stop(self):
        self.server.stop(0)


def wait_for(cond, seconds=8):
    end = time.time() + seconds
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


class TestLogin(unittest.TestCase):
    def setUp(self):
        self.sch = schema.load_schema(schema.find_schema_file(os.path.join(APP, "schema"), "auto"))

    def test_good_passphrase_gets_frames(self):
        srv = FakeServer(self.sch, "s3cret")
        from betty.connection import TelemetryConnection
        c = TelemetryConnection(self.sch, port=srv.port, retry_s=0.2,
                                passphrases=lambda: [("game profile", "s3cret")]).start()
        try:
            self.assertTrue(wait_for(lambda: c.frame_count >= 3))
            self.assertEqual(c.passphrase_source, "game profile")
            self.assertIn("Bearer s3cret", srv.seen)
        finally:
            c.stop(); srv.stop()

    def test_wrong_one_is_skipped_for_the_next(self):
        srv = FakeServer(self.sch, "right")
        from betty.connection import TelemetryConnection
        c = TelemetryConnection(self.sch, port=srv.port, retry_s=0.2,
                                passphrases=lambda: [("user.cfg", "old"), ("pasted", "right")]).start()
        try:
            self.assertTrue(wait_for(lambda: c.frame_count >= 3))
            self.assertEqual(c.passphrase_source, "pasted")
        finally:
            c.stop(); srv.stop()

    def test_status_when_refused_or_missing(self):
        srv = FakeServer(self.sch, "right")
        from betty.connection import TelemetryConnection
        bad = TelemetryConnection(self.sch, port=srv.port, retry_s=0.2,
                                  passphrases=lambda: [("pasted", "nope")]).start()
        none = TelemetryConnection(self.sch, port=srv.port, retry_s=0.2).start()
        try:
            self.assertTrue(wait_for(lambda: bad.status == "WRONG_PASSPHRASE"))
            self.assertTrue(wait_for(lambda: none.status == "NO_PASSPHRASE"))
            self.assertEqual(bad.frame_count + none.frame_count, 0)
        finally:
            bad.stop(); none.stop(); srv.stop()


if __name__ == "__main__":
    unittest.main()
