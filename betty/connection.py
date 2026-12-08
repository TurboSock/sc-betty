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
    """Status: WAITING (no game) -> CONNECTED (server up) ; fps = frames per second."""

    def __init__(self, schema, host="127.0.0.1", port=2942, retry_s=3.0):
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
            self.status = "CONNECTED"
            log.info("connected to the game at %s", self.target)
            stream = self._channel.unary_stream(
                self.schema.method_path,
                request_serializer=self.schema.Request.SerializeToString,
                response_deserializer=self.schema.Response.FromString)
            try:
                for msg in stream(self.schema.Request()):
                    t = time.time()
                    self.frame_count += 1
                    self._times.append(t)
                    try:
                        self.frames.put_nowait((t, frame_to_dict(msg)))
                    except queue.Full:
                        pass            # main loop fell behind; drop rather than lag
            except grpc.RpcError as e:
                if not self._stop.is_set():
                    log.info("stream ended (%s) - waiting for the game", e.code().name)
            finally:
                self._channel.close()
            self.status = "WAITING"
            self._stop.wait(self.retry_s)
