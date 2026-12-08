"""Type any Unicode text on the phone through scrcpy's clipboard paste, with nothing installed."""

import os
import random
import re
import shutil
import socket
import struct
import subprocess
import time
from pathlib import Path
from typing import Optional

DEVICE_JAR = "/data/local/tmp/scrcpy-server.jar"
MSG_SET_CLIPBOARD = 9
DEVICE_NAME_LENGTH = 64


def _find_server() -> Optional[Path]:
    candidates = [os.environ.get("SCRCPY_SERVER_PATH", "")]
    exe = shutil.which("scrcpy")
    if exe:
        real = Path(os.path.realpath(exe))
        candidates += [str(real.parent.parent / "share" / "scrcpy" / "scrcpy-server"),
                       str(real.parent / "scrcpy-server")]
    candidates += ["/opt/homebrew/share/scrcpy/scrcpy-server",
                   "/usr/local/share/scrcpy/scrcpy-server"]
    for c in candidates:
        if c and Path(c).is_file():
            return Path(c)
    return None


def _scrcpy_version() -> Optional[str]:
    try:
        out = subprocess.run(["scrcpy", "--version"], capture_output=True,
                             timeout=10).stdout.decode()
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"scrcpy\s+(\S+)", out)
    return m.group(1) if m else None


class ScrcpyTyper:
    def __init__(self, adb_path: str, serial: Optional[str]):
        self.adb_path = adb_path
        self.serial = serial
        self.proc: Optional[subprocess.Popen] = None
        self.sock: Optional[socket.socket] = None
        self.port: Optional[int] = None

    def _adb(self, *args, timeout=30):
        cmd = [self.adb_path] + (["-s", self.serial] if self.serial else []) + list(args)
        return subprocess.run(cmd, capture_output=True, timeout=timeout)

    def alive(self) -> bool:
        return self.sock is not None and self.proc is not None and self.proc.poll() is None

    def start(self):
        if self.alive():
            return
        self.close()
        server = _find_server()
        version = _scrcpy_version()
        if not server or not version:
            raise RuntimeError("scrcpy is not installed on this computer")

        r = self._adb("push", str(server), DEVICE_JAR, timeout=60)
        if r.returncode != 0:
            raise RuntimeError("could not copy scrcpy-server: " + r.stderr.decode(errors="replace"))

        scid = "%08x" % random.randint(1, 0x7FFFFFFF)
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        r = self._adb("forward", f"tcp:{self.port}", f"localabstract:scrcpy_{scid}")
        if r.returncode != 0:
            raise RuntimeError("adb forward failed: " + r.stderr.decode(errors="replace"))

        cmd = [self.adb_path] + (["-s", self.serial] if self.serial else []) + [
            "shell", f"CLASSPATH={DEVICE_JAR}", "app_process", "/",
            "com.genymobile.scrcpy.Server", version,
            f"scid={scid}", "log_level=warn", "tunnel_forward=true",
            "video=false", "audio=false", "control=true",
        ]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

        deadline = time.time() + 10
        while time.time() < deadline:
            if self.proc.poll() is not None:
                err = self.proc.stderr.read().decode(errors="replace") if self.proc.stderr else ""
                raise RuntimeError("scrcpy-server stopped: " + err.strip()[:300])
            s = socket.create_connection(("127.0.0.1", self.port), timeout=2)
            try:
                s.settimeout(2)
                if s.recv(1) == b"\x00":
                    name = b""
                    while len(name) < DEVICE_NAME_LENGTH:
                        chunk = s.recv(DEVICE_NAME_LENGTH - len(name))
                        if not chunk:
                            break
                        name += chunk
                    s.settimeout(None)
                    self.sock = s
                    return
            except (socket.timeout, ConnectionError):
                pass
            s.close()
            time.sleep(0.2)
        self.close()
        raise RuntimeError("could not connect to scrcpy-server")

    def paste(self, text: str):
        data = text.encode("utf-8")
        msg = struct.pack(">BQ?I", MSG_SET_CLIPBOARD, 0, True, len(data)) + data
        for attempt in range(2):
            try:
                self.start()
                self.sock.sendall(msg)
                return
            except (OSError, RuntimeError):
                self.close()
                if attempt == 1:
                    raise

    def close(self):
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
        self.sock = None
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None
        if self.port:
            self._adb("forward", "--remove", f"tcp:{self.port}")
            self.port = None
