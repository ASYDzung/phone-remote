#!/usr/bin/env python3
"""
phone.py — CLI tool for AI to control the phone.

Usage:
    python3 phone.py tap 500 1000          Tap at x=500 y=1000
    python3 phone.py longpress 500 1000    Long press
    python3 phone.py swipe up              Swipe direction (up/down/left/right)
    python3 phone.py swipe 100 500 100 200 Swipe from (x1,y1) to (x2,y2)
    python3 phone.py type "hello world"    Type text
    python3 phone.py key back              Press key (back/home/recent/power/enter/delete/...)
    python3 phone.py back                  Shortcut: press Back
    python3 phone.py home                  Shortcut: press Home
    python3 phone.py enter                 Shortcut: press Enter
    python3 phone.py open com.app.name     Open app by package name
    python3 phone.py open chrome           Open app by keyword (fuzzy match)
    python3 phone.py url https://...       Open URL in browser
    python3 phone.py screenshot [file]     Save screenshot (default: Desktop)
    python3 phone.py scroll down 3         Scroll direction N times
    python3 phone.py info                  Show device info
    python3 phone.py apps                  List installed apps
    python3 phone.py screen                Screen size
    python3 phone.py devices               List connected devices
    python3 phone.py scrcpy                Launch scrcpy (smooth mirror)
    python3 phone.py scrcpy stop           Stop scrcpy
    python3 phone.py shell "ls /sdcard"    Run shell command on phone
    python3 phone.py notify                Pull down notifications
    python3 phone.py settings              Pull down quick settings
    python3 phone.py wake                  Wake screen
    python3 phone.py ui                    Read screen as numbered element list
    python3 phone.py tapon "Settings"       Tap element by text or #number, then check screen
    python3 phone.py find wifi             Find an element without tapping
    python3 phone.py wifi                  Show Wi-Fi IP and connection type
    python3 phone.py connect               Switch USB phone to Wi-Fi (tcpip 5555)
    python3 phone.py connect <ip:port>     Connect to Wi-Fi-paired phone
    python3 phone.py pair <ip:port> <code> Pair for wireless debugging (Android 11+)
    python3 phone.py usb                   Return to USB mode
    python3 phone.py sleep                 Turn off screen
"""

import sys
import os
import time
import subprocess
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adb_controller import ADBController

adb = ADBController()


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return

    cmd = sys.argv[1].lower()
    args = sys.argv[2:]

    commands = {
        "tap": cmd_tap,
        "longpress": cmd_longpress,
        "swipe": cmd_swipe,
        "type": cmd_type,
        "key": cmd_key,
        "back": lambda a: adb.named_key("back"),
        "home": lambda a: adb.named_key("home"),
        "recent": lambda a: adb.named_key("recent"),
        "enter": lambda a: adb.named_key("enter"),
        "open": cmd_open,
        "url": cmd_url,
        "screenshot": cmd_screenshot,
        "scroll": cmd_scroll,
        "info": cmd_info,
        "apps": cmd_apps,
        "screen": cmd_screen,
        "devices": cmd_devices,
        "scrcpy": cmd_scrcpy,
        "shell": cmd_shell,
        "notify": lambda a: adb.open_notifications(),
        "settings": lambda a: adb.open_quick_settings(),
        "wake": lambda a: adb.screen_on(),
        "sleep": lambda a: adb.screen_off(),
        "stop": cmd_force_stop,
        "install": cmd_install,
        "uninstall": cmd_uninstall,
        "pull": cmd_pull,
        "push": cmd_push,
        "ls": cmd_ls,
        "ui": cmd_ui,
        "tapon": cmd_tapon,
        "find": cmd_find,
        "wifi": cmd_wifi,
        "connect": cmd_connect,
        "pair": cmd_pair_wifi,
        "usb": lambda a: print(adb.usb_mode()),
    }

    fn = commands.get(cmd)
    if fn:
        fn(args)
    else:
        print(f"Unknown: {cmd}")
        print("Run with no args for help.")


# ── Basic input ──

def cmd_tap(args):
    x, y = int(args[0]), int(args[1])
    adb.tap(x, y)
    print(f"Tap ({x}, {y})")


def cmd_longpress(args):
    x, y = int(args[0]), int(args[1])
    dur = int(args[2]) if len(args) > 2 else 1000
    adb.long_press(x, y, dur)
    print(f"Long press ({x}, {y}) for {dur}ms")


def cmd_swipe(args):
    directions = {
        "up": lambda w, h: (w // 2, h * 3 // 4, w // 2, h // 4),
        "down": lambda w, h: (w // 2, h // 4, w // 2, h * 3 // 4),
        "left": lambda w, h: (w * 3 // 4, h // 2, w // 4, h // 2),
        "right": lambda w, h: (w // 4, h // 2, w * 3 // 4, h // 2),
    }

    if args[0].lower() in directions:
        w, h = adb.screen_size()
        x1, y1, x2, y2 = directions[args[0].lower()](w, h)
        adb.swipe(x1, y1, x2, y2, 300)
        print(f"Swipe {args[0]}")
    else:
        x1, y1, x2, y2 = int(args[0]), int(args[1]), int(args[2]), int(args[3])
        dur = int(args[4]) if len(args) > 4 else 300
        adb.swipe(x1, y1, x2, y2, dur)
        print(f"Swipe ({x1},{y1}) -> ({x2},{y2})")


def cmd_type(args):
    text = " ".join(args)
    adb.input_text(text)
    print(f"Typed: {text}")


def cmd_key(args):
    adb.named_key(args[0])
    print(f"Key: {args[0]}")


# ── Apps ──

def cmd_open(args):
    target = " ".join(args).lower()

    # If it looks like a package name (has dots), launch directly
    if "." in target and " " not in target:
        ok = adb.launch_app(target)
        print(f"{'Opened' if ok else 'Failed'}: {target}")
        return

    # Otherwise fuzzy-match from installed apps
    apps = adb.list_apps(third_party=False)
    packages = [a["package"] for a in apps]

    # Common shortcuts
    shortcuts = {
        "chrome": "com.android.chrome",
        "youtube": "com.google.android.youtube",
        "camera": "com.sec.android.app.camera",
        "gallery": "com.sec.android.gallery3d",
        "phone": "com.samsung.android.dialer",
        "messages": "com.samsung.android.messaging",
        "settings": "com.android.settings",
        "maps": "com.google.android.apps.maps",
        "gmail": "com.google.android.gm",
        "calendar": "com.google.android.calendar",
        "clock": "com.sec.android.app.clockpackage",
        "calculator": "com.sec.android.app.popupcalculator",
        "files": "com.sec.android.app.myfiles",
        "store": "com.android.vending",
        "play": "com.android.vending",
        "spotify": "com.spotify.music",
        "telegram": "org.telegram.messenger",
        "whatsapp": "com.whatsapp",
        "facebook": "com.facebook.katana",
        "instagram": "com.instagram.android",
        "twitter": "com.twitter.android",
        "tiktok": "com.zhiliaoapp.musically",
        "zalo": "com.zing.zalo",
    }

    pkg = shortcuts.get(target)
    if not pkg:
        # Fuzzy search in package list
        matches = [p for p in packages if target in p.lower()]
        if matches:
            pkg = matches[0]
        else:
            print(f"App not found: {target}")
            # Show suggestions
            close = [p for p in packages if any(w in p.lower() for w in target.split())]
            if close:
                print("Similar:")
                for p in close[:5]:
                    print(f"  {p}")
            return

    ok = adb.launch_app(pkg)
    print(f"{'Opened' if ok else 'Failed'}: {pkg}")


def cmd_url(args):
    url = args[0] if args else ""
    if not url:
        print("Usage: phone.py url https://example.com")
        return
    if not url.startswith("http"):
        url = "https://" + url
    adb._run(["shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", url])
    print(f"Opening: {url}")


def cmd_force_stop(args):
    adb.force_stop(args[0])
    print(f"Stopped: {args[0]}")


def cmd_install(args):
    result = adb.install_apk(args[0])
    print(result)


def cmd_uninstall(args):
    result = adb.uninstall_app(args[0])
    print(result)


# ── Screenshot ──

def cmd_screenshot(args):
    png = adb.screenshot()
    if not png:
        print("Failed to capture screenshot")
        return

    if args:
        path = args[0]
    else:
        ts = time.strftime("%Y%m%d_%H%M%S")
        desktop = os.path.expanduser("~/Desktop")
        path = os.path.join(desktop, f"phone_{ts}.png")

    with open(path, "wb") as f:
        f.write(png)
    print(f"Saved: {path}")


# ── Scroll ──

def cmd_scroll(args):
    direction = args[0] if args else "down"
    count = int(args[1]) if len(args) > 1 else 1
    w, h = adb.screen_size()

    moves = {
        "down": (w // 2, h * 2 // 3, w // 2, h // 3),
        "up": (w // 2, h // 3, w // 2, h * 2 // 3),
        "left": (w * 2 // 3, h // 2, w // 3, h // 2),
        "right": (w // 3, h // 2, w * 2 // 3, h // 2),
    }

    coords = moves.get(direction, moves["down"])
    for i in range(count):
        adb.swipe(*coords, 250)
        if count > 1:
            time.sleep(0.3)
    print(f"Scrolled {direction} x{count}")


# ── Info ──

def cmd_info(args):
    info = adb.device_info()
    for k, v in info.items():
        print(f"  {k}: {v}")


def cmd_apps(args):
    third = True
    if args and args[0] == "all":
        third = False
    apps = adb.list_apps(third_party=third)
    for a in apps:
        print(f"  {a['package']}")
    print(f"\n  Total: {len(apps)}")


def cmd_screen(args):
    w, h = adb.screen_size()
    print(f"{w}x{h}")


def cmd_devices(args):
    devices = adb.devices()
    if not devices:
        print("No devices connected")
        return
    for d in devices:
        print(f"  {d['serial']}  ({d['model']})")


# ── scrcpy ──

def cmd_scrcpy(args):
    if args and args[0] == "stop":
        subprocess.run(["pkill", "-f", "scrcpy"], capture_output=True)
        print("scrcpy stopped")
        return

    # Check if already running
    result = subprocess.run(["pgrep", "-f", "scrcpy"], capture_output=True)
    if result.returncode == 0:
        print("scrcpy is already running")
        return

    # Launch scrcpy with good defaults
    cmd = [
        "scrcpy",
        "--window-title=Phone Remote",
        "--stay-awake",
        "--turn-screen-off",
        "--shortcut-mod=lalt",
    ]

    if args:
        cmd.extend(args)

    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("scrcpy started (smooth mirror)")


# ── Shell ──

def cmd_shell(args):
    command = " ".join(args)
    result = adb._run(["shell"] + command.split(), timeout=15)
    print(result)


# ── Files ──

def cmd_ls(args):
    path = args[0] if args else "/sdcard/"
    files = adb.list_files(path)
    for f in files:
        icon = "📁" if f["is_dir"] else "📄"
        size = f["size"] if not f["is_dir"] else ""
        print(f"  {icon} {f['name']:40s} {size}")
    print(f"\n  {len(files)} items in {path}")


def cmd_pull(args):
    if len(args) < 1:
        print("Usage: phone.py pull /sdcard/file.txt [local_path]")
        return
    remote = args[0]
    local = args[1] if len(args) > 1 else os.path.basename(remote)
    result = adb.pull_file(remote, local)
    print(result)


def cmd_push(args):
    if len(args) < 2:
        print("Usage: phone.py push local_file /sdcard/dest")
        return
    result = adb.push_file(args[0], args[1])
    print(result)


# ── Screen reading ──

def cmd_ui(args):
    print(adb.screen_summary())


def cmd_tapon(args):
    query = " ".join(args)
    before = adb.screen_signature()
    try:
        e = adb.tap_element(query)
    except PermissionError as ex:
        print(f"Blocked: {ex}")
        return
    if not e:
        print(f"Not found: {query}")
        print(adb.screen_summary())
        return
    changed, elements = adb.wait_for_change(before)
    print(f"Tapped #{e['index']} '{adb.element_label(e)}' -> "
          f"{'screen changed' if changed else 'screen did NOT change'}")
    print(adb.screen_summary(elements))


def cmd_find(args):
    e = adb.find_element(" ".join(args))
    if e:
        print(f"#{e['index']} '{adb.element_label(e)}' @({e['x']},{e['y']})")
    else:
        print("Not found")


def cmd_wifi(args):
    ip = adb.wifi_ip()
    devices = adb.devices()
    print(f"  Wi-Fi IP: {ip or '(not found)'}")
    for d in devices:
        marker = " <-" if d["serial"] == adb.current_device else ""
        print(f"  {d['serial']} ({d['type']}){marker}")


def cmd_connect(args):
    if not args:
        ip = adb.wifi_ip()
        if not ip:
            print("No Wi-Fi IP. Is Wi-Fi on?")
            return
        result = adb.tcpip_mode(5555)
        print(f"tcpip: {result}")
        time.sleep(1)
        addr = f"{ip}:5555"
        result = adb.connect_wifi(addr)
        print(f"connect {addr}: {result}")
    else:
        result = adb.connect_wifi(args[0])
        print(f"connect {args[0]}: {result}")


def cmd_pair_wifi(args):
    if len(args) < 2:
        print("Usage: phone.py pair <ip:port> <code>")
        return
    result = adb.pair_wifi(args[0], args[1])
    print(f"pair: {result}")



if __name__ == "__main__":
    main()
