"""Exercise live-mode window lifecycles off screen with fake integrations."""
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import time
import urllib.request
from unittest.mock import patch

WORK = Path(__file__).resolve().parent
with TemporaryDirectory(dir=WORK, prefix="house_live_") as temp:
    with patch.dict(os.environ, LOCALAPPDATA=temp):
        m = runpy.run_path(str(WORK.parent / "clawd" / "Clawd.pyw"))
        from tam_boy import tam_boy; g = tam_boy(m["Clawd"]).__init__.__globals__
        with patch.dict(g, work_area=lambda: (20000, 20000, 22000, 21200),
                        startup_on=lambda: False, music_worker=lambda _: None,
                        weather=lambda: False, fullscreen=lambda _: False,
                        bounds=lambda _: None, idle_seconds=lambda: 0,
                        battery_low=lambda: False), \
             patch.object(m["Activity"], "poll", return_value=None), \
             patch.object(urllib.request, "urlopen", side_effect=AssertionError("Network blocked")):
            p = m["Clawd"](live=True)
            p.root.update_idletasks()
            assert p.house_window.winfo_viewable()
            assert p.house_window.winfo_geometry() == "168x120+21824+21074"
            assert (p.root.winfo_x() > 20000 and p.root.winfo_y() > 19000)
            actual_house = p.house_window
            with patch.dict(g, fullscreen=lambda _: True):
                p.next_poll = 0
                p.tick()
                p.root.update_idletasks()
                assert p.hidden and not actual_house.winfo_viewable()
            p.next_poll = 0
            p.tick()
            p.root.update_idletasks()
            assert not p.hidden and actual_house.winfo_viewable()
            p.options["furnishings"] = ["İkinci kat", "Üçüncü kat", "Çatı katı", "Küçük havuz", "Mutfak"]
            p.options["pet_cat"] = "Boncuk"
            p.state, p.y = "idle", p.ground
            p.options["ag_kitchen_day"] = time.strftime("%Y-%m-%d")  # before 11:00 breakfast would start by itself
            p.options["ag_night_routine_day"] = p.ag_night_key()  # and after 22:00 the bedtime routine
            p.house_step(.05)
            p.root.update_idletasks()
            assert actual_house.winfo_height() == 300 and actual_house.winfo_width() == 216
            assert p.ag_start_scene("movie", manual=True)
            assert p.cl_busy()
            p.cl_schedule_banter()
            p.t += 4
            p.cl_step_banter()
            assert p.ag_scene == "movie" and p.buddy_scene != "argue"
            p.ag_end_scene()
            assert not any(item.get("scene") for item in p.options["cl_memories"])

            def submenu(parent, label):
                return parent.nametowidget(parent.entrycget(label, "menu"))

            scenes = submenu(p.menu, "Sahneler")
            for label in ("Film gecesi", "Minik arabayla gezinti", "Gece kampı ve marshmallow",
                          "Gece kampı ve marshmallow"):
                submenu(scenes, "Evde" if label == "Film gecesi" else "Dışarıda").invoke(label)
                assert p.ag_scene
                p.t += p.ag_scene_dur
                p.ag_step(p.ag_scene_dur)
                assert not p.ag_scene
            assert [item["scene"] for item in p.options["cl_memories"] if "scene" in item] == [
                "movie", "car", "camp"]
            p.state, p.y = "idle", p.ground
            p.cl_start_welcome()
            assert not p.ag_can_start_auto()
            p.extras_pomodoro()
            p.cl_step(.05)
            assert p.cl_welcome_until == 0
            assert p.cl_trip_start(15) and p.state == "idle"
            trip_id = p.options["cl_trip"]["id"]
            p.extras_pause_focus()
            command = p.root.protocol("WM_DELETE_WINDOW")
            assert command
            p.root.tk.eval(command)
            assert p.stop.is_set()
            assert g["PREFS"].is_file()
            restored = m["Clawd"](live=True)
            try:
                assert restored.options["cl_trip"]["id"] == trip_id
                assert restored.extras_saved_focus()[0] == "Çalışma"
                assert restored.home_rise() == 180
                assert restored.options["pet_cat"] == "Boncuk"
                panel = submenu(submenu(restored.menu, "Arkadaşlık ve ödüller"), "Kişilik, günlük ve keşif")
                restored.root.tk.eval(panel.cget("postcommand"))
                memories = submenu(panel, "Anılarımız")
                memories.invoke("*Birlikte kamp yaptık")
                restored.draw()
                assert "Mini Codex" in restored.caption and "Marshmallow" in restored.caption
                assert any(restored.c.itemcget(i, "text") == restored.caption
                           for i in restored.c.find_all() if restored.c.type(i) == "text")
                restored.options["buddy_enabled"] = False
                memories.invoke("*Birlikte kamp yaptık")
                assert "Birlikte kamp yaptık" in restored.caption and "Mini Codex" not in restored.caption
            finally:
                restored.close_pet()
    print("Live off-screen Toplevel, geometry, fullscreen hide/restore and WM_DELETE_WINDOW OK")
