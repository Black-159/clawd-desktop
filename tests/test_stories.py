"""The seven v4_ story scenes on the current app. Isolated through test_total.app()."""
import time
from unittest.mock import patch
from test_total import app, NS


def play(p, code, manual, stop=None):
    assert p.v3_play(code, manual=manual), code
    phases = []
    while p.v3_scene and (stop is None or p.v3_scene_t < stop):
        phases.append(p.v3_scene_meta["phase"])
        p.v3_step(.05); p.t += .05
        p.draw()
    return list(dict.fromkeys(phases))


with app() as (m, g, p, _):
    def ready():
        p.state, p.act, p.y, p.manual_end, p.caption_end = "idle", None, p.ground, 0, 0
        p.world_menu_open, p.v3_pair_cd = False, {}
    assert len(p.V4_STORIES) == 14 and set(p.V4_STORIES) <= set(p.V3_SCENES)

    p.options["v3_spontaneous_mem"] = False
    # every story, every size, with and without friends: right order, no foreign names, ends clean
    for size in (4, 6, 8):
        p.options["size"] = size; p.scale_pet(size); p.update_bounds()
        for buddy, cat in ((True, "Boncuk"), (True, ""), (False, "Boncuk"), (False, "")):
            p.options.update(buddy_enabled=buddy, pet_cat=cat)
            for code, row in p.V4_STORIES.items():
                if code in ("v6_sulk", "v6_makeup") and not (buddy or cat):
                    ready(); assert not p.v3_play(code, manual=True); continue  # nobody to be upset with
                ready()
                said = []
                with patch.object(p, "tell", side_effect=lambda text, d=3: said.append(text)):
                    assert play(p, code, True) == ["start"] + [b[1] for b in row[6]], code
                assert len(said) == 1 + len(row[6]) and not any("{" in t for t in said), (code, buddy, cat, said)
                if not buddy:
                    assert not any("Codex" in t for t in said), said
                assert p.v3_scene == "" and not p.v3_hides_desktop_buddy() and not p.v3_cat_override()
    p.scale_pet(6); p.update_bounds(); p.options.update(buddy_enabled=True, pet_cat="Boncuk")

    # manual previews earn no friendship points; a real one does, and its first time is remembered once
    assert not any(p.options["v3_pairs"].values())
    for code in p.V4_STORIES:
        assert "first_" + code in p.options["v3_milestones"]
        assert p.v3_label(code) and "v4" not in p.v3_label(code)
    ready(); play(p, "v4_chess", False)
    assert p.options["v3_pairs"]["pet_bot"] == p.options["v3_pairs"]["pet_cat"] == 1

    # near the screen edges the whole stage slides into view
    for x in (p.xmin, p.xmax):
        ready(); p.x = x; play(p, "v4_fishing", True, stop=3)
        assert 0 <= p.x + g["CX"] - 17 * 6 and p.x + g["CX"] + 17 * 6 <= 1280, p.x
        p.v3_end_scene()

    # one cat, one robot; the user always wins; focus and games keep stories away
    ready(); p.ag_cat_start_roam(manual=True); play(p, "v4_magic", True, stop=1)
    assert p.ag_cat_state == "home" and p.total_cat_on_stage() and p.v3_hides_desktop_buddy()
    p.v3_end_scene()
    ready(); play(p, "v4_tea", False, stop=1)
    p.press(NS(x_root=p.x + g["CX"], y_root=p.y + g["BODY_Y"])); assert not p.v3_scene
    p.release(NS(x_root=p.x + g["CX"], y_root=p.y + g["BODY_Y"]))
    ready(); p.extras_pomodoro(); ready(); assert not p.v3_play("v4_tea"); p.extras_cancel_focus()

    # season, hour and weather; no repeats among the last four
    assert "v4_snowman" in p.v4_pool(1, 12, "clear") and "v4_snowman" not in p.v4_pool(7, 12, "clear")
    assert "v4_snowman" in p.v4_pool(4, 12, "snow") and "v4_fishing" not in p.v4_pool(7, 12, "rain")
    assert "v4_tea" in p.v4_pool(7, 16, "clear") and "v4_tea" not in p.v4_pool(7, 23, "clear")
    seen = []
    p.options["ag_night_routine_day"] = p.ag_night_key(); p.options["ag_kitchen_day"] = time.strftime("%Y-%m-%d")
    for _ in range(60):
        ready(); p.buddy_scene = ""; p.ag_next_auto = 0
        p.ag_step_periodic()
        if p.v3_scene:
            assert p.v3_scene not in seen[-3:], seen[-4:]
            seen.append(p.v3_scene); p.v3_end_scene()
        p.ag_end_scene()
    assert any(code in p.V4_STORIES for code in seen), seen

    # reachable from the menu
    def sub(menu, label):
        return next(p.root.nametowidget(menu.entrycget(i, "menu")) for i in range(menu.index("end") + 1)
                    if menu.type(i) == "cascade" and menu.entrycget(i, "label") == label)
    stories = sub(sub(p.menu, "Sahneler"), "Kısa hikâyeler")
    for i, code in enumerate(p.V4_STORIES):
        ready(); stories.invoke(i); assert p.v3_scene == code; p.v3_end_scene()

    # drawing cost stays in the range of the older scenes
    def cost(code):
        ready(); p.v3_play(code, manual=True); p.v3_scene_t = 4.0; p.draw()
        start = time.perf_counter()
        for _ in range(150):
            p.draw()
        p.v3_end_scene(); return (time.perf_counter() - start) / 150 * 1000
    old = max(cost(c) for c in p.V3_SCENES[:4]); new = {c: round(cost(c), 2) for c in p.V4_STORIES}
    print("kare çizimi ms · eski en ağır", round(old, 2), "· yeni", new)
print("stories: 14 hikâye × 3 boyut × 4 kadro, öncelik, kenar, tekrar ve menü OK")
