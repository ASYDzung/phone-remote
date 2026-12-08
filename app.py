#!/usr/bin/env python3
"""Phone Remote Control — web server with scrcpy integration."""

import os
import io
import time
import signal
import shutil
import subprocess
import tempfile
from pathlib import Path

from flask import (
    Flask, render_template, jsonify, request,
    Response, send_file, send_from_directory
)
from werkzeug.utils import secure_filename

from adb_controller import ADBController

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024  # 500MB max upload
UPLOAD_DIR = Path(__file__).parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

adb = ADBController()
scrcpy_process = None


# ── Pages ──

@app.route("/")
def index():
    return render_template("index.html")


# ── Device ──

@app.route("/api/devices")
def api_devices():
    return jsonify({"devices": adb.devices()})


@app.route("/api/select-device", methods=["POST"])
def api_select_device():
    data = request.json or {}
    adb.select_device(data.get("serial"))
    return jsonify({"ok": True})


@app.route("/api/info")
def api_info():
    try:
        return jsonify(adb.device_info())
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Screen ──

@app.route("/api/screen")
def api_screen():
    try:
        png = adb.screenshot()
        if not png:
            return jsonify({"error": "No data"}), 500
        return Response(png, mimetype="image/png",
                        headers={"Cache-Control": "no-store"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/screen-size")
def api_screen_size():
    w, h = adb.screen_size()
    return jsonify({"width": w, "height": h})


# ── Input ──

@app.route("/api/tap", methods=["POST"])
def api_tap():
    d = request.json
    adb.tap(int(d["x"]), int(d["y"]))
    return jsonify({"ok": True})


@app.route("/api/long-press", methods=["POST"])
def api_long_press():
    d = request.json
    adb.long_press(int(d["x"]), int(d["y"]), int(d.get("duration", 1000)))
    return jsonify({"ok": True})


@app.route("/api/swipe", methods=["POST"])
def api_swipe():
    d = request.json
    adb.swipe(int(d["x1"]), int(d["y1"]),
              int(d["x2"]), int(d["y2"]),
              int(d.get("duration", 300)))
    return jsonify({"ok": True})


@app.route("/api/key", methods=["POST"])
def api_key():
    d = request.json
    adb.named_key(d["key"])
    return jsonify({"ok": True})


@app.route("/api/text", methods=["POST"])
def api_text():
    d = request.json
    text = d.get("text", "")
    if text:
        adb.input_text(text)
    return jsonify({"ok": True})


# ── Quick actions ──

@app.route("/api/notifications", methods=["POST"])
def api_notifications():
    adb.open_notifications()
    return jsonify({"ok": True})


@app.route("/api/quick-settings", methods=["POST"])
def api_quick_settings():
    adb.open_quick_settings()
    return jsonify({"ok": True})


@app.route("/api/screen-on", methods=["POST"])
def api_screen_on():
    adb.screen_on()
    return jsonify({"ok": True})


@app.route("/api/screen-off", methods=["POST"])
def api_screen_off():
    adb.screen_off()
    return jsonify({"ok": True})


@app.route("/api/rotate", methods=["POST"])
def api_rotate():
    d = request.json or {}
    auto = d.get("auto", True)
    orientation = int(d.get("orientation", 0))
    adb.rotate_screen(auto=auto, orientation=orientation)
    adb._screen_size = None  # Reset cached size
    return jsonify({"ok": True})


# ── Apps ──

@app.route("/api/apps")
def api_apps():
    third = request.args.get("third_party", "true") == "true"
    return jsonify({"apps": adb.list_apps(third_party=third)})


@app.route("/api/launch", methods=["POST"])
def api_launch():
    d = request.json
    ok = adb.launch_app(d["package"])
    return jsonify({"ok": ok})


@app.route("/api/force-stop", methods=["POST"])
def api_force_stop():
    d = request.json
    adb.force_stop(d["package"])
    return jsonify({"ok": True})


@app.route("/api/install", methods=["POST"])
def api_install():
    if "file" not in request.files:
        return jsonify({"error": "No file"}), 400
    f = request.files["file"]
    name = secure_filename(f.filename or "app.apk")
    path = UPLOAD_DIR / name
    f.save(str(path))
    result = adb.install_apk(str(path))
    path.unlink(missing_ok=True)
    return jsonify({"result": result})


@app.route("/api/uninstall", methods=["POST"])
def api_uninstall():
    d = request.json
    result = adb.uninstall_app(d["package"])
    return jsonify({"result": result})


# ── Files ──

@app.route("/api/files")
def api_files():
    path = request.args.get("path", "/sdcard/")
    return jsonify({"path": path, "files": adb.list_files(path)})


@app.route("/api/pull")
def api_pull():
    remote = request.args.get("path", "")
    if not remote:
        return jsonify({"error": "No path"}), 400
    name = os.path.basename(remote)
    local = str(UPLOAD_DIR / secure_filename(name))
    adb.pull_file(remote, local)
    if os.path.exists(local):
        return send_file(local, as_attachment=True, download_name=name)
    return jsonify({"error": "Pull failed"}), 500


@app.route("/api/push", methods=["POST"])
def api_push():
    if "file" not in request.files:
        return jsonify({"error": "No file"}), 400
    dest = request.form.get("path", "/sdcard/")
    f = request.files["file"]
    name = secure_filename(f.filename or "file")
    local = UPLOAD_DIR / name
    f.save(str(local))
    result = adb.push_file(str(local), dest + name)
    local.unlink(missing_ok=True)
    return jsonify({"result": result})


@app.route("/api/delete-file", methods=["POST"])
def api_delete_file():
    d = request.json
    result = adb.delete_file(d["path"])
    return jsonify({"result": result})


# ── Save screenshot locally ──

@app.route("/api/save-screenshot", methods=["POST"])
def api_save_screenshot():
    png = adb.screenshot()
    if not png:
        return jsonify({"error": "No data"}), 500
    ts = time.strftime("%Y%m%d_%H%M%S")
    desktop = Path.home() / "Desktop"
    path = desktop / f"phone_screenshot_{ts}.png"
    path.write_bytes(png)
    return jsonify({"ok": True, "path": str(path)})


# ── scrcpy management ──

@app.route("/api/scrcpy/start", methods=["POST"])
def api_scrcpy_start():
    global scrcpy_process

    if not shutil.which("scrcpy"):
        return jsonify({"error": "scrcpy not installed. Run: brew install scrcpy"}), 400

    # Check if already running
    if scrcpy_process and scrcpy_process.poll() is None:
        return jsonify({"ok": True, "status": "already_running"})

    d = request.json or {}
    cmd = ["scrcpy", "--window-title=Phone Remote", "--stay-awake"]

    if d.get("turn_screen_off"):
        cmd.append("--turn-screen-off")
    if d.get("max_fps"):
        cmd.extend(["--max-fps", str(d["max_fps"])])
    if d.get("max_size"):
        cmd.extend(["--max-size", str(d["max_size"])])
    if d.get("record"):
        ts = time.strftime("%Y%m%d_%H%M%S")
        cmd.extend(["--record", str(Path.home() / "Desktop" / f"phone_record_{ts}.mp4")])

    if adb.current_device:
        cmd.extend(["--serial", adb.current_device])

    scrcpy_process = subprocess.Popen(
        cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    return jsonify({"ok": True, "pid": scrcpy_process.pid})


@app.route("/api/scrcpy/stop", methods=["POST"])
def api_scrcpy_stop():
    global scrcpy_process
    if scrcpy_process and scrcpy_process.poll() is None:
        scrcpy_process.terminate()
        scrcpy_process.wait(timeout=5)
        scrcpy_process = None
    else:
        subprocess.run(["pkill", "-f", "scrcpy"], capture_output=True)
    return jsonify({"ok": True})


@app.route("/api/scrcpy/status")
def api_scrcpy_status():
    running = False
    if scrcpy_process and scrcpy_process.poll() is None:
        running = True
    else:
        result = subprocess.run(["pgrep", "-f", "scrcpy"], capture_output=True)
        running = result.returncode == 0
    return jsonify({"running": running})


# ── Open URL on phone ──

@app.route("/api/open-url", methods=["POST"])
def api_open_url():
    d = request.json
    url = d.get("url", "")
    if not url.startswith("http"):
        url = "https://" + url
    adb._run(["shell", "am", "start", "-a",
              "android.intent.action.VIEW", "-d", url])
    return jsonify({"ok": True})


# ── Wi-Fi ──

@app.route("/api/wifi/status")
def api_wifi_status():
    devices = adb.devices()
    current_type = "usb"
    for d in devices:
        if d["serial"] == adb.current_device:
            current_type = d["type"]
    wifi_ip = ""
    try:
        wifi_ip = adb.wifi_ip()
    except Exception:
        pass
    return jsonify({"type": current_type, "ip": wifi_ip, "devices": devices})


@app.route("/api/wifi/tcpip", methods=["POST"])
def api_wifi_tcpip():
    wifi_ip = adb.wifi_ip()
    if not wifi_ip:
        return jsonify({"error": "No Wi-Fi IP found"}), 400
    result = adb.tcpip_mode(5555)
    time.sleep(1)
    addr = f"{wifi_ip}:5555"
    conn = adb.connect_wifi(addr)
    ok = "connected" in conn.lower()
    return jsonify({"ok": ok, "result": f"{result} | {conn}", "addr": addr})


@app.route("/api/wifi/connect", methods=["POST"])
def api_wifi_connect():
    d = request.json or {}
    addr = d.get("addr", "")
    if not addr:
        return jsonify({"error": "No address"}), 400
    result = adb.connect_wifi(addr)
    return jsonify({"ok": "connected" in result.lower(), "result": result})


@app.route("/api/wifi/usb", methods=["POST"])
def api_wifi_usb():
    result = adb.usb_mode()
    return jsonify({"ok": True, "result": result})


# ── Elements ──

@app.route("/api/elements")
def api_elements():
    try:
        elements = adb.ui_elements()
        return jsonify({"elements": elements})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    print("\n📱 Phone Remote Control v2 — with scrcpy")
    print("   Web:    http://localhost:5000")
    print("   CLI:    python3 phone.py --help")
    print("   scrcpy: smooth real-time mirror\n")
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
