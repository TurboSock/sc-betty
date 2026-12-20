"""Connection to the game's telemetry stream - READ ONLY, localhost only.

A background thread connects to 127.0.0.1:2942, reads frames and puts them in a queue.
If the game isn't running (or closes), it waits and tries again forever.
The main program takes frames from the queue whenever it likes.

HARD RULE: the only call made is TelemetryStream (see schema.ALLOWED_METHODS).
No TriggerGameAction, no other RPC, no stub object that could make one.
"""
import logging
import queue
import threading
import time

import grpc
from google.protobuf.json_format import MessageToDict

from .config import LOCAL_HOSTS
from .schema import ALLOWED_METHODS

log = logging.getLogger("betty")


def frame_to_dict(msg):
    """Decode a frame to plain Python data. Zeros inside a sent section are kept (printed)."""
    return MessageToDict(msg, preserving_proto_field_name=True,
                         always_print_fields_with_no_presence=True)


class TelemetryConnection:
    """Status: WAITING (no game) -> CONNECTED (server up) ; fps = frames per second.

    Star Citizen 5.0+ also needs the telemetry passphrase. `passphrases` is a function that returns
    [(source, passphrase)] to try (see passphrase.py); it is asked again on every attempt, so a new
    passphrase from the game is picked up without restarting SC Betty. Extra statuses:
      NO_PASSPHRASE     the game wants one and SC Betty has none
      WRONG_PASSPHRASE  the game refused every passphrase SC Betty has
      GAME_NO_PASSPHRASE  the game hasn't made its passphrase yet
    """

    def __init__(self, schema, host="127.0.0.1", port=2942, retry_s=3.0, passphrases=None):
        if host not in LOCAL_HOSTS:
            raise ValueError("SC Betty only connects to this PC (127.0.0.1)")
        method = schema.method_path.rsplit("/", 1)[-1]
        if method not in ALLOWED_METHODS:
            raise RuntimeError(f"refusing to call {method}: SC Betty is read-only")
        self.schema = schema
        self.target = f"{host}:{port}"
        self.retry_s = retry_s
        self.frames = queue.Queue(maxsize=2000)
        self.status = "WAITING"
        self.passphrases = passphrases or (lambda: [])
        self.passphrase_source = None   # where the accepted passphrase came from
        self._good = None               # the passphrase the game last accepted
        self.frame_count = 0
        self._times = []                # receive times in the last few seconds (for fps)
        self._stop = threading.Event()
        self._channel = None
        self._thread = threading.Thread(target=self._run, name="telemetry", daemon=True)

    def start(self):
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()
        if self._channel:
            self._channel.close()       # also breaks out of a blocking stream read

    def fps(self, now=None):
        now = now or time.time()
        recent = [t for t in self._times if now - t <= 3.0]
        self._times = recent
        return len(recent) / 3.0

    def get(self, timeout):
        """Next (time, frame_dict), or None if nothing arrived within `timeout` seconds."""
        try:
            return self.frames.get(timeout=timeout)
        except queue.Empty:
            return None

    # ------------------------------------------------------------------ thread
    def _order(self):
        """Passphrases to try: the one that worked last time first, then the rest. [None] = none."""
        try:
            found = list(self.passphrases())
        except Exception as e:                  # a broken profile file must never stop Betty
            log.warning("could not look up the telemetry passphrase: %s", e)
            found = []
        found.sort(key=lambda sp: sp[1] != self._good)
        return found or [(None, None)]

    def _run(self):
        while not self._stop.is_set():
            self._channel = grpc.insecure_channel(self.target)
            try:
                grpc.channel_ready_future(self._channel).result(timeout=2)
            except grpc.FutureTimeoutError:
                self._channel.close()
                self.status = "WAITING"
                self._stop.wait(self.retry_s)
                continue
            outcome = None
            tries = self._order()
            for source, phrase in tries:
                outcome = self._stream(source, phrase)
                if outcome != "UNAUTHENTICATED" or self._stop.is_set():
                    break
                self._stop.wait(1.5)            # the game locks out quick bursts of wrong tries
            self._channel.close()
            if outcome == "UNAUTHENTICATED":
                self.status = "WRONG_PASSPHRASE" if tries[0][1] else "NO_PASSPHRASE"
                self._stop.wait(max(self.retry_s, 5))
            elif outcome == "NO_PASSPHRASE_YET":
                self.status = "GAME_NO_PASSPHRASE"
                self._stop.wait(self.retry_s)
            else:
                self.status = "WAITING"
                self._stop.wait(self.retry_s)

    def _stream(self, source, phrase):
        """Read frames until the stream ends. Returns why it ended:
        'UNAUTHENTICATED', 'NO_PASSPHRASE_YET', or another gRPC code name / None."""
        stream = self._channel.unary_stream(
            self.schema.method_path,
            request_serializer=self.schema.Request.SerializeToString,
            response_deserializer=self.schema.Response.FromString)
        metadata = (("authorization", f"Bearer {phrase}"),) if phrase else None
        call = stream(self.schema.Request(), metadata=metadata)

        def accepted():
            if self.status != "CONNECTED":
                self.status = "CONNECTED"
                self._good, self.passphrase_source = phrase, source
                log.info("connected to the game at %s (passphrase: %s)", self.target,
                         source or "none needed")

        # The game sends nothing until you spawn, and refuses a wrong passphrase at once - so a
        # stream still open after 2 s counts as accepted ("spawn your character" in the window).
        timer = threading.Timer(2.0, lambda: call.is_active() and accepted())
        timer.daemon = True
        timer.start()
        try:
            for msg in call:
                accepted()
                t = time.time()
                self.frame_count += 1
                self._times.append(t)
                try:
                    self.frames.put_nowait((t, frame_to_dict(msg)))
                except queue.Full:
                    pass            # main loop fell behind; drop rather than lag
            return None
        except grpc.RpcError as e:
            code = e.code()
            details = (e.details() or "") if hasattr(e, "details") else ""
            if code == grpc.StatusCode.UNAUTHENTICATED:
                log.info("the game refused the passphrase from %s", source or "(none)")
                if phrase == self._good:
                    self._good = None
                return "UNAUTHENTICATED"
            if code == grpc.StatusCode.UNAVAILABLE and "passphrase" in details.lower():
                return "NO_PASSPHRASE_YET"
            if code == grpc.StatusCode.RESOURCE_EXHAUSTED:
                self._stop.wait(1.5)            # too many wrong tries: the game asks for a 1 s pause
            if not self._stop.is_set():
                log.info("stream ended (%s) - waiting for the game", code.name)
            return code.name
        finally:
            timer.cancel()
