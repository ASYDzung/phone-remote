import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adb_controller import ADBController

TEXT = "Xin chào Việt Nam đẹp quá"

adb = ADBController()
adb.select_device(adb.devices()[0]["serial"])
adb.screen_on()
adb.launch_app("com.android.chrome")
time.sleep(2.5)

elements = adb.ui_elements()
bar = next((e for e in elements if e["id"] in ("url_bar", "search_box_text")), None)
if not bar:
    print("Chrome address bar not found:")
    print(adb.screen_summary(elements))
    sys.exit(1)
adb.tap(bar["x"], bar["y"])
time.sleep(1.0)

adb.input_text(TEXT)
time.sleep(1.0)

after = adb.ui_elements()
field = next((e for e in after if e["id"] == "url_bar"), None)
got = field["text"] if field else None
print("typed :", TEXT)
print("screen:", got)
print("RESULT:", "OK" if got == TEXT else "MISMATCH")

adb.named_key("back")
adb.named_key("back")
adb.close_typer()
