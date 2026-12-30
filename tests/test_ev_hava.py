"""Targeted tests for the ag_ house, weather, cat and scene extensions."""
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


def make_time(year, month, day, hour, minute=0):
    return time.struct_time((year, month, day, hour, minute, 0, 0, 1, 0))


def load_pet(folder, live=False, area=(0, 0, 1280, 800), extra_globals=None):
    m = runpy.run_path(str(APP))
    from tam_boy import tam_boy; cls = tam_boy(m["Clawd"])
    g = cls.__init__.__globals__
    patches = dict(
        startup_on=lambda: False,
        work_area=lambda: area,
        idle_seconds=lambda: 0,
        battery_low=lambda: False,
        music_worker=lambda _: None,
        fullscreen=lambda _: False,
        bounds=lambda _: None,
        weather=lambda: (False, 22.0, 1),
    )
    if extra_globals:
        patches.update(extra_globals)
    return m, cls, g, patches


def test_legacy_save_compatibility():
    with TemporaryDirectory(dir=WORK, prefix="ag_legacy_") as temp:
        home = Path(temp) / "ClawdDesktop"
        home.mkdir(parents=True, exist_ok=True)
        # Old clawd.json with zero ag_ keys
        (home / "clawd.json").write_text(json.dumps({
            "size": 6, "friend_xp": 42, "house_plant": 1,
            "house_watered": time.strftime("%Y-%m-%d", time.localtime()),
            "furnishings": ["İkinci kat"], "pet_cat": "Tekir",
        }), encoding="utf8")
        with patch.dict(os.environ, LOCALAPPDATA=temp), \
             patch.object(urllib.request, "urlopen", side_effect=AssertionError("No network")):
            m, cls, g, patches = load_pet(temp, area=(20000, 20000, 21280, 20800))
            with patch.dict(g, **patches), patch.object(m["Activity"], "poll", return_value=None):
                p = cls(live=True)
                try:
                    p.root.withdraw()
                    assert p.options["friend_xp"] == 42
                    assert p.options["pet_cat"] == "Tekir"
                    assert p.options["ag_night_routine_day"] == ""
                    assert p.options["ag_night_woke_day"] == ""
                    assert p.options["ag_kitchen_day"] == ""
                    assert p.options["ag_weather_snow"] == 0
                    assert p.options["ag_cat_roam_enabled"] is True
                    assert p.options["ag_scenes_auto"] is True
                finally:
                    p.close_pet()


def test_night_routine_and_manual_wake():
    with TemporaryDirectory(dir=WORK, prefix="ag_night_") as temp:
        with patch.dict(os.environ, LOCALAPPDATA=temp):
            m, cls, g, patches = load_pet(temp)
            with patch.dict(g, **patches):
                p = cls(live=False)
                p.root.withdraw()
                try:
                    p.state, p.y = "idle", p.ground
                    p.house_position = (1104, 674)
                    # Trigger automatic night routine at 23:15
                    with patch("time.localtime", return_value=make_time(2026, 12, 18, 23, 15)):
                        p.ag_second_t = 0
                        p.ag_step(0.05)
                        assert p.ag_night_phase == "pajama"
                        assert p.ag_pajamas is True
                        assert p.options["ag_night_routine_day"] == "2026-12-18"
                        p.draw()
                        assert "#6a8ec4" in [p.c.itemcget(i, "fill") for i in p.c.find_all()]
                        # Advance into brush phase
                        p.ag_step(3.0)
                        assert p.ag_night_phase == "brush"
                        p.draw()
                        assert "#5bb8d4" in [p.c.itemcget(i, "fill") for i in p.c.find_all()]
                        # Advance into lights off phase
                        p.ag_step(3.6)
                        assert p.ag_night_phase == "lights"
                        assert p.ag_lights_off is True
                        # Advance into bed
                        p.ag_step(2.5)
                        assert p.ag_night_phase == ""
                        assert p.state == "sleep"
                        assert p.house_manual_bed is True
                        p.house_step(0.05)
                        assert p.house_bed is True
                        # Manual wake up must be respected all night (including past midnight!)
                        p.toggle_sleep()
                        assert p.state == "idle"
                        assert p.ag_pajamas is False
                        assert p.ag_lights_off is False
                        assert p.options["ag_night_woke_day"] == "2026-12-18"
                        assert p.ag_woke_tonight() is True
                        assert p.ag_blocks_follow("sleep") is True
                    # Check at 00:30 next calendar day (still same night!)
                    with patch("time.localtime", return_value=make_time(2026, 12, 19, 0, 30)):
                        assert p.ag_woke_tonight() is True
                        p.ag_second_t = 0
                        p.ag_step(0.05)
                        assert p.ag_night_phase == ""
                        assert p.state == "idle"
                    # Afternoon 15:00 should NOT block normal idle sleep
                    with patch("time.localtime", return_value=make_time(2026, 12, 19, 15, 0)):
                        assert p.ag_woke_tonight() is False
                        assert p.ag_blocks_follow("sleep") is False
                finally:
                    p.close_pet()


def test_kitchen_cooking_and_panic_recover():
    with TemporaryDirectory(dir=WORK, prefix="ag_kitchen_") as temp:
        with patch.dict(os.environ, LOCALAPPDATA=temp):
            m, cls, g, patches = load_pet(temp)
            with patch.dict(g, **patches):
                p = cls(live=False)
                p.root.withdraw()
                try:
                    p.state, p.y = "idle", p.ground
                    p.options["furnishings"].extend(("İkinci kat", "Üçüncü kat", "Mutfak"))
                    p.house_canvas = m["tk"].Canvas(p.root, width=168, height=248)
                    with patch("time.localtime", return_value=make_time(2026, 12, 18, 8, 30)), \
                         patch.object(g["random"], "random", return_value=0.1):
                        p.ag_second_t = 0
                        p.ag_step(0.05)
                        assert p.ag_scene == "kitchen"
                        assert p.ag_scene_meta["burnt"] is True
                        assert p.ag_scene_meta["phase"] == "cook"
                        assert p.options["ag_kitchen_day"] == "2026-12-18"
                        p.draw()
                        p.house_draw()
                        # Advance to panic
                        p.ag_step(3.1)
                        assert p.ag_scene_meta["phase"] == "panic"
                        assert "yandı" in p.caption.lower()
                        p.draw()
                        p.house_draw()
                        assert "#757280" in [p.c.itemcget(i, "fill") for i in p.c.find_all()]
                        # Advance to recover
                        p.ag_step(3.1)
                        assert p.ag_scene_meta["phase"] == "recover"
                        assert "toparladım" in p.caption.lower()
                        p.draw()
                        # Finish
                        p.ag_step(4.0)
                        assert p.ag_scene == ""
                    # Second morning check same day should NOT re-trigger
                    with patch("time.localtime", return_value=make_time(2026, 12, 18, 9, 0)):
                        p.ag_next_auto = p.t + 999
                        p.ag_second_t = 0
                        p.ag_step(0.05)
                        assert p.ag_scene == ""
                    # Clean cooking path (non-burnt)
                    assert p.ag_start_scene("kitchen", manual=True, burnt=False)
                    p.ag_step(3.6)
                    assert p.ag_scene_meta["phase"] == "serve"
                finally:
                    p.close_pet()


def test_house_expansion_every_height_and_small_screen():
    with TemporaryDirectory(dir=WORK, prefix="ag_house_") as temp:
        with patch.dict(os.environ, LOCALAPPDATA=temp):
            m, cls, g, patches = load_pet(temp)
            with patch.dict(g, **patches):
                p = cls(live=False)
                p.root.withdraw()
                try:
                    p.options["friend_xp"] = 200
                    p.options["pet_cat"] = "Pamuk"
                    p.options["house_plant"] = 5
                    p.options["focus_balcony"] = True
                    p.house_position = (1104, 674)
                    # Check prerequisites via existing extras_buy
                    p.extras_buy("Üçüncü kat", 18)
                    assert "Üçüncü kat" not in p.options["furnishings"]
                    p.extras_buy("Çatı katı", 20)
                    assert "Çatı katı" not in p.options["furnishings"]
                    # Unlock step by step and verify every height
                    p.extras_buy("Lamba", 8)
                    p.extras_buy("Koltuk", 12)
                    p.extras_buy("İkinci kat", 14)
                    p.extras_buy("Balkon", 9)
                    p.extras_buy("Oyuncak sandığı", 6)
                    p.extras_buy("Mama kabı", 4)
                    assert p.home_rise() == 64
                    p.extras_buy("Mutfak", 12)
                    p.extras_buy("Üçüncü kat", 18)
                    assert p.home_rise() == 128
                    p.extras_buy("Çatı katı", 20)
                    assert p.home_rise() == 180
                    p.extras_buy("Küçük havuz", 14)
                    assert p.ag_house_left_pad() == 48
                    assert p.options["spent_xp"] == 8 + 12 + 14 + 9 + 6 + 4 + 12 + 18 + 20 + 14

                    # Verify at every unlocked height (including pool)
                    for floors, expected_rise in (
                        (["İkinci kat", "Balkon", "Lamba", "Oyuncak sandığı", "Mama kabı"], 64),
                        (["İkinci kat", "Balkon", "Üçüncü kat", "Mutfak", "Lamba", "Oyuncak sandığı", "Mama kabı"], 128),
                        (["İkinci kat", "Balkon", "Üçüncü kat", "Mutfak", "Çatı katı", "Küçük havuz", "Lamba", "Oyuncak sandığı", "Mama kabı"], 180),
                    ):
                        p.options["furnishings"] = list(floors)
                        p.options["furniture_positions"] = {}
                        p.house_repair_until = 0
                        p.home_toy_until = 0
                        p.telescope_until = 0
                        p.ag_pool_splash_until = 0
                        win_x, win_y, win_w, win_h, rise, left_pad, scale = p.ag_house_metrics()
                        assert rise == expected_rise and scale == 1.0
                        p.house_canvas = m["tk"].Canvas(p.root, width=win_w, height=win_h)
                        p.house_draw()
                        assert len(p.house_canvas.find_all()) > 90
                        # Screw click at this height
                        screw = SimpleNamespace(x=round((118 + left_pad) * scale), y=round((22 + rise) * scale))
                        assert p.house_screw_hit(screw)
                        p.house_furniture_press(screw)
                        p.house_furniture_release(screw)
                        assert p.house_repair_until > p.t
                        # Toy chest click
                        toy_ev = SimpleNamespace(x=round((10 + left_pad) * scale), y=round((100 + rise) * scale))
                        p.house_furniture_press(toy_ev)
                        p.house_furniture_release(toy_ev)
                        assert p.home_toy_until > p.t
                        # Balcony telescope click (night)
                        with patch("time.localtime", return_value=make_time(2026, 12, 18, 22, 0)):
                            bal_ev = SimpleNamespace(x=round((140 + left_pad) * scale), y=round((10 + rise) * scale))
                            p.house_furniture_press(bal_ev)
                            p.house_furniture_release(bal_ev)
                            assert p.telescope_until > p.t
                        # Furniture drag to highest unlocked floor (Saksı is topmost at 70, 36 when house_plant > 0)
                        furn_start = SimpleNamespace(x=round((140 + left_pad) * scale), y=round((72 + rise) * scale))
                        target_hy = -56 if "Çatı katı" in floors else (-30 if "Üçüncü kat" in floors else -2)
                        furn_dest = SimpleNamespace(x=round((80 + left_pad) * scale), y=round((target_hy * 2 + rise) * scale))
                        p.house_furniture_press(furn_start)
                        p.house_furniture_motion(furn_dest)
                        p.house_furniture_release(furn_dest)
                        assert "Saksı" in p.options["furniture_positions"]
                        assert p.options["furniture_positions"]["Saksı"][1] <= target_hy + 12
                        # Pool splash click when pool owned
                        if "Küçük havuz" in floors:
                            pool_ev = SimpleNamespace(x=round((-20 + left_pad) * scale), y=round((104 + rise) * scale))
                            p.house_furniture_press(pool_ev)
                            p.house_furniture_release(pool_ev)
                            assert p.ag_pool_splash_until > p.t
                        # Sleep bed alignment
                        p.state = "sleep"
                        p.house_manual_bed = True
                        p.house_step(0.05)
                        assert p.house_bed is True
                        assert abs(p.x - (p.house_position[0] + 94 - g["CX"])) < 2
                        assert abs(p.y - (p.house_position[1] + 108 - g["BODY_Y"] - g["FEET"])) < 2
                        p.state = "idle"
                        p.house_manual_bed = False
                        p.house_bed = False

                    # Small screen verification (360x240) with ALL floors + pool!
                    with patch.dict(g, work_area=lambda: (0, 0, 360, 240)):
                        p.update_bounds()
                        win_x, win_y, win_w, win_h, rise, left_pad, scale = p.ag_house_metrics()
                        assert scale < 1.0
                        assert 0 <= win_x and win_x + win_w <= 360
                        assert 0 <= win_y and win_y + win_h <= 240
                        p.house_canvas = m["tk"].Canvas(p.root, width=win_w, height=win_h)
                        p.house_draw()
                        assert len(p.house_canvas.find_all()) > 90
                        # Scaled screw still clickable
                        p.house_repair_until = 0
                        screw_small = SimpleNamespace(x=round((118 + left_pad) * scale), y=round((22 + rise) * scale))
                        assert p.house_screw_hit(screw_small)
                        # Bed stays inside small screen bounds
                        p.ag_place_in_bed()
                        assert p.xmin <= p.x <= p.xmax
                        assert p.ymin <= p.y <= p.ground
                finally:
                    p.close_pet()


def test_weather_rain_snow_storm_no_extra_loop():
    with TemporaryDirectory(dir=WORK, prefix="ag_weather_") as temp:
        with patch.dict(os.environ, LOCALAPPDATA=temp):
            m, cls, g, patches = load_pet(temp)
            with patch.dict(g, **patches):
                p = cls(live=False)
                p.root.withdraw()
                try:
                    p.state, p.y = "idle", p.ground
                    p.options["weather"] = True
                    p.options["furnishings"].extend(("İkinci kat", "Üçüncü kat", "Çatı katı"))
                    p.house_position = (1104, 674)
                    p.house_canvas = m["tk"].Canvas(p.root, width=168, height=300)
                    # Patch Open-Meteo response via existing weather() -> refresh_weather()
                    with patch.dict(g, weather=m["weather"]), \
                         patch("time.localtime", return_value=make_time(2026, 12, 18, 14, 0)):
                        # Rain code 61
                        rain_json = b'{"current":{"rain":1.2,"showers":0,"weather_code":61,"temperature_2m":16}}'
                        with patch.object(urllib.request, "urlopen", return_value=io.BytesIO(rain_json)):
                            p.refresh_weather.__func__.__globals__["KONUM"] = (41.0, 29.0)
                            p.refresh_weather()
                        assert p.rain is True and p.ag_weather_code == 61 and p.ag_weather_kind() == "rain"
                        p.house_draw()
                        assert "#cdeeff" in [p.house_canvas.itemcget(i, "fill") for i in p.house_canvas.find_all()]
                        # Snow code 73 -> accumulates snow
                        snow_json = b'{"current":{"rain":0,"showers":0,"weather_code":73,"temperature_2m":-1}}'
                        with patch.object(urllib.request, "urlopen", return_value=io.BytesIO(snow_json)):
                            p.refresh_weather()
                        assert p.ag_weather_kind() == "snow" and p.options["ag_weather_snow"] >= 1
                        for _ in range(13):
                            p.t += 1.0
                            p.ag_step_periodic()
                        assert p.options["ag_weather_snow"] >= 2
                        p.house_draw()
                        assert "#ebf6fa" in [p.house_canvas.itemcget(i, "fill") for i in p.house_canvas.find_all()]
                        # Storm code 95 -> gentle hiding without strong flash
                        storm_json = b'{"current":{"rain":3.0,"showers":0,"weather_code":95,"temperature_2m":14}}'
                        with patch.object(urllib.request, "urlopen", return_value=io.BytesIO(storm_json)):
                            p.refresh_weather()
                        assert p.ag_weather_kind() == "storm"
                        p.ag_step_periodic()
                        assert p.ag_storm_hiding is True
                        p.draw()
                        fills = [p.c.itemcget(i, "fill") for i in p.c.find_all()]
                        assert "#4a5368" in fills
                        assert "#ffffff" not in fills  # no strong white flash
                        # Disabling weather option turns off weather kind & storm hiding
                        p.options["weather"] = False
                        assert p.ag_weather_kind() == "clear"
                        p.ag_step_periodic()
                        assert p.ag_storm_hiding is False
                finally:
                    p.close_pet()


def test_independent_cat_multimonitor_no_duplicate_and_fullscreen():
    with TemporaryDirectory(dir=WORK, prefix="ag_cat_") as temp:
        with patch.dict(os.environ, LOCALAPPDATA=temp), \
             patch.object(urllib.request, "urlopen", side_effect=AssertionError("No network")):
            # Off-screen dual-monitor geometry for live=True verification
            mon_left = (18000, 20000, 19920, 21040)
            mon_right = (19920, 20000, 21840, 21040)
            m, cls, g, patches = load_pet(temp, live=True, area=mon_right)
            with patch.dict(g, **patches), patch.object(m["Activity"], "poll", return_value=None):
                p = cls(live=True)
                try:
                    p.root.update_idletasks()
                    # Without adopted cat, cannot roam
                    assert p.ag_cat_start_roam(manual=True) is False
                    p.options["pet_cat"] = "Mırnav"
                    p.house_canvas.delete("all")
                    p.house_draw()
                    # At home: house cat is drawn (#69505f) and cat window is absent
                    assert "#69505f" in [p.house_canvas.itemcget(i, "fill") for i in p.house_canvas.find_all()]
                    assert p.ag_cat_window is None

                    # Start roaming on left monitor
                    p.x = 18500
                    with patch.object(p, "ag_monitor_areas", return_value=[mon_left, mon_right]):
                        assert p.ag_cat_start_roam(manual=True, want_nap=False) is True
                        assert p.ag_cat_is_away() is True
                        p.ag_step(0.05)
                        p.root.update_idletasks()
                        assert p.ag_cat_window is not None and p.ag_cat_window.winfo_viewable()
                        assert mon_left[0] <= p.ag_cat_x <= mon_left[2] - 72
                        # House must NOT draw a second cat while cat is roaming!
                        p.house_draw()
                        assert "#69505f" not in [p.house_canvas.itemcget(i, "fill") for i in p.house_canvas.find_all()]

                        # Fullscreen must hide both house AND roaming cat window!
                        with patch.dict(g, fullscreen=lambda _: True):
                            p.next_poll = 0
                            p.tick()
                            p.root.update_idletasks()
                            assert p.hidden and not p.ag_cat_window.winfo_viewable()
                        # Restore from fullscreen
                        p.next_poll = 0
                        p.tick()
                        p.root.update_idletasks()
                        assert not p.hidden and p.ag_cat_window.winfo_viewable()

                        # Transition to napping on Clawd's head
                        p.state, p.y = "idle", p.ground
                        assert p.ag_cat_start_nap(manual=True) is True
                        p.root.update_idletasks()
                        assert p.ag_cat_state == "nap_on_pet"
                        assert not p.ag_cat_window.winfo_viewable()
                        assert p.ag_cat_is_away() is True
                        p.draw()
                        assert "#69505f" in [p.c.itemcget(i, "fill") for i in p.c.find_all()]
                        p.house_draw()
                        assert "#69505f" not in [p.house_canvas.itemcget(i, "fill") for i in p.house_canvas.find_all()]

                        # Return home restores house cat
                        p.ag_cat_return_home()
                        assert p.ag_cat_state == "home" and not p.ag_cat_is_away()
                        p.house_draw()
                        assert "#69505f" in [p.house_canvas.itemcget(i, "fill") for i in p.house_canvas.find_all()]
                finally:
                    p.close_pet()


def test_all_scenes_solo_fallbacks_and_guards():
    with TemporaryDirectory(dir=WORK, prefix="ag_scenes_") as temp:
        with patch.dict(os.environ, LOCALAPPDATA=temp), \
             patch("time.localtime", return_value=make_time(2026, 12, 18, 14, 0)):
            m, cls, g, patches = load_pet(temp)
            with patch.dict(g, **patches):
                p = cls(live=False)
                p.root.withdraw()
                try:
                    p.state, p.y = "idle", p.ground
                    p.options["pet_cat"] = "Pati"
                    p.options["buddy_enabled"] = True

                    # #3 Movie night (duo + cat -> suppresses house cat)
                    assert p.ag_start_scene("movie", manual=True)
                    assert p.ag_cat_is_away() is True and p.ag_handles_buddy() is True
                    p.draw()
                    fills = [p.c.itemcget(i, "fill") for i in p.c.find_all()]
                    assert "#e05353" in fills and "#3d3347" in fills and "#69505f" in fills
                    p.ag_end_scene()

                    # #7 Mini car cruise (moves x, solo sunglasses fallback)
                    assert p.ag_start_scene("car", manual=True)
                    x0 = p.x
                    p.ag_step(0.4)
                    assert p.x != x0
                    p.draw()
                    assert "#e05d5d" in [p.c.itemcget(i, "fill") for i in p.c.find_all()]
                    p.options["buddy_enabled"] = False
                    p.draw()
                    assert "#232533" in [p.c.itemcget(i, "fill") for i in p.c.find_all()]
                    p.options["buddy_enabled"] = True
                    p.ag_end_scene()

                    # #8 Night camp (tent, campfire, marshmallow toasting)
                    assert p.ag_start_scene("camp", manual=True)
                    p.draw()
                    fills1 = [p.c.itemcget(i, "fill") for i in p.c.find_all()]
                    assert "#447e6c" in fills1 and "#ff7b3a" in fills1 and "#fff9ee" in fills1
                    p.ag_step(5.5)
                    p.draw()
                    assert "#e8b878" in [p.c.itemcget(i, "fill") for i in p.c.find_all()]
                    p.ag_end_scene()

                    # #9 Mini Codex blanket tuck while sleeping (auto + clears on wake)
                    p.state = "sleep"
                    p.ag_tuck_sleep_t = 4.9
                    p.ag_tuck_done_for_sleep = False
                    p.manual_end = 0
                    with patch.object(g["random"], "random", return_value=0.1):
                        p.ag_step(0.2)
                    assert p.ag_scene == "blanket"
                    p.ag_step(2.4)
                    assert p.ag_tucked is True
                    p.draw()
                    assert "#7496c2" in [p.c.itemcget(i, "fill") for i in p.c.find_all()]
                    p.toggle_sleep()
                    assert p.ag_tucked is False

                    # #10 Low battery charger rescue (drained -> cable -> charged, plus solo)
                    p.state = "idle"
                    assert p.ag_start_scene("charge", manual=True)
                    assert p.ag_scene_meta["phase"] == "drained"
                    p.draw()
                    p.ag_step(3.0)
                    assert p.ag_scene_meta["phase"] == "cable"
                    p.draw()
                    p.ag_step(3.0)
                    assert p.ag_scene_meta["phase"] == "charged"
                    p.draw()
                    p.ag_end_scene()
                    p.options["buddy_enabled"] = False
                    assert p.ag_start_scene("charge", manual=True)
                    assert p.ag_scene_meta["phase"] == "solo"
                    p.draw()
                    p.options["buddy_enabled"] = True
                    p.ag_end_scene()

                    # #11 Fake pixel cursor heist (visual only, no SetCursorPos in source)
                    src = "".join(f.read_text(encoding="utf-8-sig") for f in (APP.with_name("clawd_govde.py"), *APP.with_name("clawd_parcalar").glob("*.py"))); assert "def ag_start_scene" in src
                    assert "SetCursorPos" not in src and "SendInput" not in src
                    assert p.ag_start_scene("cursor_heist", manual=True)
                    x0 = p.x
                    p.ag_step(0.3)
                    assert p.x != x0
                    p.draw()
                    assert any(p.c.type(i) == "polygon" and p.c.itemcget(i, "fill") == "#ffffff"
                               for i in p.c.find_all())
                    p.ag_end_scene()

                    # #12 Cat on keyboard visual joke (duo+cat, and no-cat fallback)
                    assert p.ag_start_scene("cat_keyboard", manual=True)
                    assert p.ag_cat_is_away() is True
                    p.draw()
                    texts = [p.c.itemcget(i, "text") for i in p.c.find_all() if p.c.type(i) == "text"]
                    assert any("asdfghjkl" in t or "miyav" in t for t in texts)
                    p.ag_end_scene()
                    p.options["pet_cat"] = ""
                    assert p.ag_start_scene("cat_keyboard", manual=True)
                    assert p.ag_scene_meta["has_cat"] is False
                    p.draw()
                    p.ag_end_scene()

                    # #13 Whisper and scatter when cursor approaches
                    p.x = 500
                    cx, cy = p.world_center()
                    p.ptr = (cx + 400, cy)
                    assert p.ag_start_scene("whisper", manual=True)
                    p.ag_step(0.6)
                    assert p.ag_scene_meta["phase"] == "whisper"
                    p.draw()
                    # Move cursor close -> caught & scatter!
                    p.ptr = (cx + 30, cy)
                    p.ag_step(0.2)
                    assert p.ag_scene_meta["phase"] == "scatter"
                    assert "hava durumunu" in p.caption.lower()
                    p.draw()
                    p.ag_end_scene()

                    # Guards: auto scenes must NEVER interrupt Pomodoro, games, drag or manual actions
                    p.state, p.y = "idle", p.ground
                    p.manual_end = 0
                    p.extras_pomodoro()
                    assert p.ag_can_start_auto() is False
                    assert p.ag_start_scene("car", manual=False) is False
                    p.extras_focus = ("Mola", time.monotonic() + 300)
                    assert p.ag_can_start_auto() is False
                    p.extras_cancel_focus()

                    p.state = "held"
                    assert p.ag_can_start_auto() is False
                    p.state = "idle"

                    p.manual_end = p.t + 10
                    assert p.ag_can_start_auto() is False
                    p.manual_end = 0

                    # Starting Pomodoro aborts an active auto scene
                    assert p.ag_start_scene("car", manual=False) is True
                    p.extras_pomodoro()
                    assert p.ag_scene == ""
                    p.extras_cancel_focus()
                finally:
                    p.close_pet()


def main():
    test_legacy_save_compatibility()
    test_night_routine_and_manual_wake()
    test_kitchen_cooking_and_panic_recover()
    test_house_expansion_every_height_and_small_screen()
    test_weather_rain_snow_storm_no_extra_loop()
    test_independent_cat_multimonitor_no_duplicate_and_fullscreen()
    test_all_scenes_solo_fallbacks_and_guards()
    print("13 features, compatibility, multi-monitor cat, house heights & guards OK")


if __name__ == "__main__":
    main()
