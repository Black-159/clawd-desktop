"""kisisel.json: name and location are optional, broken files are harmless, no location means no request."""
import json, os, runpy, tempfile, urllib.request
from pathlib import Path
from unittest.mock import patch

APP = Path(__file__).resolve().parent.parent / "clawd" / "clawd_govde.py"

def load(text):
    with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, LOCALAPPDATA=folder, USERNAME="deniz"):
        home = Path(folder) / "ClawdDesktop"
        home.mkdir()
        if text is not None:
            (home / "kisisel.json").write_text(text, encoding="utf-8")
        return runpy.run_path(str(APP), run_name="clawd_test")

for bad in (None, "{", "[]", "{}", '{"enlem": "x", "boylam": 1}', '{"enlem": 41}'):
    m = load(bad)
    assert (m["AD"], m["KONUM"]) == ("Deniz", None), bad
    with patch.object(urllib.request, "urlopen", side_effect=AssertionError("no location, no request")):
        try:
            m["weather"]()
        except ValueError:
            pass
        else:
            raise AssertionError("weather ran without a location")
m = load(json.dumps({"ad": "ada", "enlem": 41, "boylam": 29.5}))
assert (m["AD"], m["KONUM"]) == ("Ada", (41.0, 29.5))
print("kişisel ayar: ad, konum, bozuk dosya, konumsuz istek yok OK")
