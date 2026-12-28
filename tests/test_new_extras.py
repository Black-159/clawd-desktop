"""Exercise the new Clawd interactions with temporary settings and no external I/O."""
import io
import json
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import urllib.request
from unittest.mock import patch

WORK = Path(__file__).resolve().parent
APP = WORK.parent / "clawd" / "Clawd.pyw"


def exercise():
    m = runpy.run_path(str(APP))
    from tam_boy import tam_boy; cls = tam_boy(m["Clawd"])
    g = cls.__init__.__globals__
    area = (0, 0, 1100, 850)
    with patch.dict(g, startup_on=lambda: False, work_area=lambda: area,
                    idle_seconds=lambda: 0, battery_low=lambda: False,
                    music_worker=lambda _: None):
        p = cls()
        p.root.withdraw()
        p.live = True
        p.options["weather"] = False
        p.options["house_enabled"] = False
        p.options["friend_xp"] = 36
        for entry in ("friend_days", "friend_memory", "mailbox", "garden", "rare_fish"):
            assert not p.options[entry]
        p.state, p.y = "idle", p.ground

        with patch.object(p, "extras_prompt", return_value="Boncuk"):
            p.extras_name_cat()
        assert p.options["pet_cat"] == "Boncuk"
        p.extras_cat_play()
        assert p.extras_cat_mood == "kavga"
        p.t += 3.1
        with patch.object(p, "extras_foreground", return_value="ltspice.exe"):
            p.extras_step(.05)
        assert p.extras_cat_mood == "barış"
        assert p.extras_tool == "solder"
        p.extras_cat_until = 0

        with patch.object(p, "extras_home_today", return_value="2026-12-18"):
            p.extras_garden("Domates")
            p.extras_garden("Domates")
            p.extras_garden("Çilek")
        assert p.options["garden"]["Domates"][0] == p.options["garden"]["Çilek"][0] == 1
        level = p.friend_level()
        xp = p.options["friend_xp"]
        p.extras_buy("Koltuk", 12)
        p.extras_buy("Koltuk", 12)
        assert p.friend_level() == level and p.options["friend_xp"] == xp
        assert p.options["spent_xp"] == 12 and p.options["furnishings"] == ["Koltuk"]

        p.x = 1070 - g["CX"]
        p.state, p.act, p.following, p.timer = "act", "laptop", "laptop", float("inf")
        p.state, p.act, p.following, p.timer = "idle", None, None, 1
        def click(x, y):
            return SimpleNamespace(x_root=p.x+x, y_root=p.y+y)
        p.extras_spawn_cookie()
        p.press(click(*p.extras_cookie))
        p.motion(click(g["CX"], g["BODY_Y"]))
        p.release(click(g["CX"], g["BODY_Y"]))
        assert p.extras_cookie is None
        p.extras_spawn_cookie()
        p.t += 5
        for _ in range(30):
            p.extras_step(.05)
        assert p.extras_cookie is None
        p.options["house_fish"] = 6
        with patch.object(g["random"], "random", return_value=.01):
            p.house_finish("fish")
        assert p.options["rare_fish"]

        p.extras_notes()
        assert p.extras_study_until > p.t
        p.state, p.act, p.following, p.timer = "act", "laptop", "laptop", float("inf")
        with patch.object(time, "monotonic", return_value=100) as clock:
            p.extras_pomodoro()
            assert p.extras_focus == ("Çalışma", 1600)
            assert p.state == "idle" and p.act is p.following is None and p.timer == 1
            p.draw()
            assert any(p.c.itemcget(i, "text") == "Çalışma  25:00" for i in p.c.find_all()
                       if p.c.type(i) == "text")
            p.pick_action()
            assert p.state == "idle"
            clock.return_value = 1599
            p.extras_pomodoro()
            p.extras_step_pomodoro()
            assert p.extras_focus == ("Çalışma", 1600)
            clock.return_value = 1600
            with patch.dict(g, fullscreen=lambda _: True), patch.object(p, "v9_must_hide", return_value=True), patch.object(p, "hidden", True), \
                    patch.object(p, "next_poll", 0), patch.object(p.root, "after") as after:
                p.tick()
                after.assert_called_once_with(420, p.tick)
            assert p.extras_focus == ("Mola", 1900)
            assert p.options["focus_growth"] == 1 and p.buddy_scene == "coffee"
            with patch.object(p.root, "bell") as bell, patch.object(p, "bond", wraps=p.bond) as reward:
                p.extras_set_chime(True)
                clock.return_value = 1750
                p.extras_pause_focus()
                assert p.extras_focus is None and p.extras_saved_focus() == ("Mola", 150)
                clock.return_value = 2400
                p.extras_step_pomodoro()
                p.extras_pause_focus()
                assert p.extras_focus == ("Mola", 2550)
                for now, phase, deadline in ((2550, "Çalışma", 4050), (4050, "Mola", 4350),
                                             (4350, "Çalışma", 5850), (5850, "Mola", 6150)):
                    clock.return_value = now
                    p.extras_step_pomodoro()
                    assert p.extras_focus == (phase, deadline)
                    if now == 4050:
                        assert p.buddy_scene == "break_cat"
                        p.draw()
                assert reward.call_count == 2 and bell.call_count == 2
            assert p.options["focus_growth"] == 0 and p.options["focus_flowers"] == 1
            assert sum(p.options["focus_log"].values()) == 3
            p.extras_place_focus_flower()
            assert p.options["focus_flowers"] == 1
            with patch("tkinter.messagebox.showinfo") as show_summary:
                p.extras_focus_week()
                assert "3 tamamlanan tur · 75 dk odak" in show_summary.call_args.args[1]
            p.extras_cancel_focus()
            clock.return_value = 6500
            p.extras_step_pomodoro()
            assert p.extras_focus is None
            p.extras_pomodoro()
            assert p.extras_focus == ("Çalışma", 8000)
            p.extras_cancel_focus()

        with patch.object(p, "extras_prompt", return_value="FFT raporunu bitir"):
            p.v8_write()
        p.v8_finish(p.options["v8_items"][0])

        p.options["friend_days"] = [f"2026-12-{n:02d}" for n in range(1, 11)]
        with patch.object(p, "extras_prompt", return_value="2026-12-18"):
            p.extras_exam()
        with patch.object(p, "extras_prompt", return_value="12-18"):
            p.extras_birthday()
        p.extras_calendar("2026-12-18")
        assert p.options["milestone_gifts"] == 1 and p.extras_tool == "cake"
        assert len(p.options["mailbox"]) == 3
        p.extras_calendar("2026-12-18")
        assert len(p.options["mailbox"]) == 3
        p.house_canvas = m["tk"].Canvas(p.root, width=168, height=120)
        p.house_draw()
        assert len(p.house_canvas.find_all()) > 40
        p.t += 16
        p.state, p.act, p.manual_end = "idle", None, 0
        g["SIGNAL"].write_text("commit", encoding="ascii")
        p.last_signal = 0
        p.beat(time.monotonic())
        assert p.act == "commit" and "Git commit" in p.caption

        sample = b'{"current":{"rain":0,"showers":0,"weather_code":1,"temperature_2m":32}}'
        with patch.object(urllib.request, "urlopen", return_value=io.BytesIO(sample)) as request:
            p.refresh_weather.__func__.__globals__["KONUM"] = (41.0, 29.0)
            p.refresh_weather()
            assert "temperature_2m" in request.call_args.args[0]
        assert p.temperature == 32 and p.rain is False
        p.options["weather"] = True
        p.draw()
        assert any(p.c.itemcget(i, "fill") == "#92cadd" for i in p.c.find_all())
        p.temperature = 3
        p.draw()
        assert any(p.c.itemcget(i, "fill") == "#d84e65" for i in p.c.find_all())

        p.options["house_enabled"] = True
        p.house_position = (995, 700)
        p.state, p.x = "idle", 0
        p.ptr = p.world_center()
        p.extras_cursor = (p.ptr[0] + 400, p.ptr[1])
        p.extras_step(.05)
        assert p.extras_shelter > p.t + 2
        p.pick_action()
        assert p.state == "idle"
        for _ in range(50):
            p.t += .05
            p.extras_step(.05)
        assert p.x == p.house_position[0] + 84 - g["CX"]

        p.options["furnishings"].extend(("İkinci kat", "Balkon", "Lamba"))
        p.extras_place_focus_flower()
        assert p.options["focus_balcony"] and p.options["focus_flowers"] == 0
        rise = p.home_rise()
        p.house_furniture_press(SimpleNamespace(x=140, y=rise + 72))
        destination = SimpleNamespace(x=100, y=rise - 4)
        p.house_furniture_motion(destination)
        assert "Lamba" not in p.options["furniture_positions"]
        p.house_furniture_release(destination)
        assert p.options["furniture_positions"]["Lamba"][1] <= 0
        p.house_draw()
        lamps = [i for i in p.house_canvas.find_all() if p.house_canvas.itemcget(i, "fill") == "#926065"]
        assert any(p.house_canvas.coords(i)[1] <= rise + 4 for i in lamps)
        screw = SimpleNamespace(x=118, y=rise + 23)
        p.house_furniture_press(screw)
        p.house_furniture_release(screw)
        assert p.house_repair_until > p.t
        with patch.object(time, "monotonic", return_value=9000):
            p.extras_pomodoro()
            p.close_pet()
        saved = json.loads(g["PREFS"].read_text(encoding="utf8"))
        assert saved["pet_cat"] == "Boncuk" and saved["spent_xp"] == 12
        assert saved["exams"] == ["2026-12-18"] and saved["birthday"] == "12-18"
        assert saved["v8_items"][0]["t"] == "FFT raporunu bitir" and saved["v8_items"][0]["x"]
        assert saved["focus_checkpoint"] == {"phase": "Çalışma", "remaining": 1500}
        assert sum(saved["focus_log"].values()) == 3 and saved["focus_balcony"]
        assert saved["furniture_positions"]["Lamba"][1] <= 0
    print("Clawd extras, continuous Pomodoro, greenhouse, break scenes, sticky note, moving furniture and repair OK")


if __name__ == "__main__":
    with TemporaryDirectory(dir=WORK, prefix="extras_test_") as folder:
        with patch.dict(os.environ, LOCALAPPDATA=folder), patch.object(
                urllib.request, "urlopen", side_effect=AssertionError("No network in tests")):
            exercise()
