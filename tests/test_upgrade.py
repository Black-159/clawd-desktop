"""Exercise furniture, progression and the in-game photo capture in demo mode."""
from datetime import date
from pathlib import Path
import runpy
from unittest.mock import patch

m = runpy.run_path(str(Path(__file__).resolve().parents[1] / "clawd" / "Clawd.pyw"))
with patch.dict(m["Clawd"].__init__.__globals__, startup_on=lambda: False):
    pet = m["Clawd"](live=False)
pet.root.withdraw()
try:
    options = pet.options
    for level, goal in enumerate(pet.FRIEND_GOALS, 2):
        options["friend_xp"] = goal - 1
        assert pet.friend_level() == level - 1
        options["friend_xp"] += 1
        assert pet.friend_level() == level
    options["friend_xp"] = 47
    pet.wear_costume("Yıldız tacı")
    assert not options["costume"]
    pet.extras_buy("Balkon", 9)
    assert not options["furnishings"]
    for name, price in pet.HOME_UPGRADES:
        pet.extras_buy(name, price)
    assert options["spent_xp"] == 38
    assert len(options["furnishings"]) == 5
    assert pet.home_rise() == 64
    pet.extras_buy("TV", 16)
    assert "TV" not in options["furnishings"]
    options["pet_cat"] = "Kedi"
    pet.home_feed_cat()
    assert pet.extras_cat_mood == "mama"
    pet.home_play_toy("Top")
    assert pet.home_toy == "Top"
    with patch("time.localtime", return_value=m["time"].struct_time((2026, 12, 18, 22, 0, 0, 4, 352, 0))):
        pet.home_stargaze()
    assert pet.telescope_until > pet.t
    today, count, target = pet.daily_task()
    options["friend_memory"][date.today().isoformat()] = [str(i) for i in range(target)]
    xp = options["friend_xp"]
    pet.claim_task()
    pet.claim_task()
    assert options["friend_xp"] == xp + 3
    options["friend_xp"] = 60
    pet.wear_costume("Yıldız tacı")
    assert options["costume"] == "Yıldız tacı"
    pet.buddy_play("photo")
    pet.draw()
    assert len(options["album"]) == 1
    assert len(options["album"][0]["pose"]) > 5
    assert any(shape[2] == "#ffe07a" for shape in options["album"][0]["pose"])
    pet.album_open()
    pet.root.update_idletasks()
    pet.wear_costume("")
    assert not options["costume"]
finally:
    pet.close_pet()
print("10 levels, wallet, five upgrades, telescope, feeding, costumes, one daily reward and album OK")

