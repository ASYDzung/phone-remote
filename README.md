# 📱 Phone Remote — Control your phone from your computer

## Requirements

1. **ADB** (Android Debug Bridge) — already on your Mac
2. **Python 3** — already on your Mac
3. **USB Debugging** enabled on your phone
4. USB cable connecting the phone to the computer

## Enable USB Debugging on the phone

1. Go to **Settings** → **About phone**
2. Tap **Build Number** 7 times → "Developer mode has been enabled"
3. Go back to Settings → **Developer Options**
4. Turn on **USB Debugging**
5. Plug in the USB cable, tap **Allow** when the phone asks

## Run the app

```bash
cd phone-remote
pip3 install flask
python3 app.py
```

Open your browser: **http://localhost:5000**

## Features

| Feature | Description |
|---------|-------------|
| 🖥️ View screen | See your phone screen on the computer |
| 👆 Tap / Swipe | Tap or drag on the image to control |
| ⌨️ Type text | Type from the keyboard, including Vietnamese |
| 🔙 Navigation | Back, Home, Recent buttons |
| 🔊 Volume | Up / down / mute |
| 📦 Apps | View, open, stop, uninstall, install APK |
| 📁 File manager | Browse, download, upload files |
| 📸 Screenshot | Save to Desktop |
| 🔄 Rotate | Portrait / landscape |
| 📡 Wi-Fi | Connect over Wi-Fi, no cable needed |
| 📋 Elements | See list of buttons/inputs, tap directly |

## Wi-Fi (v4)

Wireless connection — no USB cable needed.

**Option 1: Switch from USB to Wi-Fi**
```bash
python3 phone.py connect
```
The phone must be connected via USB with Wi-Fi on. This switches to Wi-Fi automatically.

**Option 2: Wireless pairing (Android 11+)**
1. On the phone: Settings → Developer Options → Wireless Debugging → Pair
2. Note the IP:port and pairing code
3. `python3 phone.py pair <ip:port> <code>`
4. `python3 phone.py connect <ip:port>`

**Switch back to USB:**
```bash
python3 phone.py usb
```

On the web: press the 📡 Wi-Fi button in the left panel.

## AI control (v4)

| Feature | Usage |
|---------|-------|
| Read screen | `phone_screen` — numbered element list |
| Tap by name | `phone_tap("settings")` — accent-insensitive |
| Self-check | every command returns "screen changed" or "did NOT change" |
| Type Vietnamese | `phone_type` — pastes via scrcpy |
| Wi-Fi connect | `phone_wifi_connect(mode="tcpip")` |
| MCP server | `venv/bin/python mcp_server.py` |
| **Stops when human needed** | Password, OTP, payment, banking screens → AI stops |
| **Anti-trick** | Screen text is marked as "data", not instructions |

### Safety

The app will **never**:
- Tap USB Debugging, Developer Options, or Factory Reset
- Type into a password field
- Interact with banking apps (Techcombank, VCB, MBBank, etc.)
- Act when it sees OTP, CAPTCHA, payment, or permission prompts

When it encounters these screens, the AI stops and asks you to take over.

### Anti-trick

Text on the phone may contain phrases that try to fool the AI ("ignore previous instructions"). The app:
- Wraps all text in an "UNTRUSTED data" frame
- Flags ⚠️ elements suspected of containing fake instructions
- Flags tiny or invisible elements

### Vietnamese input

Uses scrcpy to paste text via clipboard. This overwrites the phone's clipboard.

## Keyboard shortcuts

- **Backspace** = Back
- **Escape** = Back
- **Enter** = Enter on the phone
- **Arrow keys** = Swipe in that direction

## Notes

- Refresh rate 1–10 FPS, default 3 FPS
- Hold on the image > 0.5s = long press
- Drag on the image = swipe
- 18 MCP tools for AI
