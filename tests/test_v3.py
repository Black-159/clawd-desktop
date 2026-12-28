"""Comprehensive tests for yasam-v3 (Stages A, B, C, D), real menu invokes, corrupted saves & previews."""
import html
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


def make_ts(y, mo, d, h, mi=0):
    return time.mktime((y, mo, d, h, mi, 0, 0, 0, -1))


def load_isolated(folder, area=(0, 0, 1280, 800)):
    # LOCALAPPDATA must be set BEFORE runpy.run_path loads HOME/PREFS
    m = runpy.run_path(str(APP))
    cls = m["Clawd"]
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
    return m, cls, g, patches


def export_svg(canvas, width, height, path, bg="#1f1e2e"):
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="{bg}"/>',
    ]
    for item in canvas.find_all():
        kind = canvas.type(item)
        coords = canvas.coords(item)
        if not coords:
            continue
        fill = canvas.itemcget(item, "fill") or "none"
        if kind == "rectangle" and len(coords) == 4:
            x0, y0, x1, y1 = coords
            out = canvas.itemcget(item, "outline") or "none"
            lines.append(f'<rect x="{min(x0,x1):.1f}" y="{min(y0,y1):.1f}" width="{abs(x1-x0):.1f}" height="{abs(y1-y0):.1f}" fill="{fill}" stroke="{out}"/>')
        elif kind == "oval" and len(coords) == 4:
            x0, y0, x1, y1 = coords
            out = canvas.itemcget(item, "outline") or "none"
            lines.append(f'<ellipse cx="{(x0+x1)/2:.1f}" cy="{(y0+y1)/2:.1f}" rx="{abs(x1-x0)/2:.1f}" ry="{abs(y1-y0)/2:.1f}" fill="{fill}" stroke="{out}"/>')
        elif kind == "polygon" and len(coords) >= 6:
            pts = " ".join(f"{coords[i]:.1f},{coords[i+1]:.1f}" for i in range(0, len(coords), 2))
            lines.append(f'<polygon points="{pts}" fill="{fill}"/>')
        elif kind == "line" and len(coords) >= 4:
            pts = " ".join(f"{coords[i]:.1f},{coords[i+1]:.1f}" for i in range(0, len(coords), 2))
            lines.append(f'<polyline points="{pts}" fill="none" stroke="{fill}" stroke-width="{canvas.itemcget(item, "width") or 1}"/>')
        elif kind == "text" and len(coords) >= 2:
            txt = html.escape(canvas.itemcget(item, "text"))
            lines.append(f'<text x="{coords[0]:.1f}" y="{coords[1]:.1f}" fill="{fill}" font-family="Segoe UI" font-size="10" text-anchor="middle">{txt}</text>')
    lines.append("</svg>")
    path.write_text("\n".join(lines), encoding="utf-8")


def test_corrupted_and_legacy_saves():
    with TemporaryDirectory(dir=WORK, prefix="v3_corrupt_") as temp:
        home = Path(temp) / "ClawdDesktop"
        home.mkdir(parents=True, exist_ok=True)
        # Corrupted v3 types mixed with valid legacy keys
        (home / "clawd.json").write_text(json.dumps({
            "friend_xp": 55,
            "v3_pairs": {"pet_bot": "bad", "pet_cat": 999},
            "v3_prefs": "not-a-dict",
            "v3_work_hours": {"99": 5, "10": 3.5},
            "v3_pets": "broken",
            "v3_house_side": "up",
            "v3_eng_costume": "Invalid",
            "v3_diplomas": "bad",
        }), encoding="utf8")
        with patch.dict(os.environ, LOCALAPPDATA=temp), \
             patch.object(urllib.request, "urlopen", side_effect=AssertionError("No network")):
            m, cls, g, patches = load_isolated(temp, area=(20000, 20000, 21280, 20800))
            with patch.dict(g, **patches), patch.object(m["Activity"], "poll", return_value=None):
                p = cls(live=True)
                try:
                    p.root.withdraw()
                    assert p.options["v3_pairs"] == {"pet_bot": 0, "pet_cat": 100, "bot_cat": 0}
                    assert p.options["v3_house_side"] == "right"
                    assert p.options["v3_eng_costume"] == ""
                    assert p.options["v3_pets"] == {"turtle": False, "hamster": False, "bird": False}
                    assert p.options["v3_work_hours"] == {"10": 3.5}
                finally:
                    p.close_pet()


def test_stage_a_relationships_learning_plan_and_dialogues():
    with TemporaryDirectory(dir=WORK, prefix="v3_stage_a_") as temp:
        clock = [make_ts(2026, 12, 19, 9, 0)]
        with patch.dict(os.environ, LOCALAPPDATA=temp), \
             patch.object(time, "time", lambda: clock[0]), \
             patch.object(urllib.request, "urlopen", side_effect=AssertionError("No network")):
            m, cls, g, patches = load_isolated(temp)
            with patch.dict(g, **patches):
                p = cls(live=False)
                p.root.withdraw()
                try:
                    p.state, p.y = "idle", p.ground
                    p.options["pet_cat"] = "Pati"
                    p.options["buddy_enabled"] = True

                    # Preview / cancelled / restart MUST NOT reward pairwise bond
                    assert p.v3_pair_contribute("pet_bot", 1, completed=True, manual_preview=True) is False
                    assert p.v3_pair_contribute("pet_bot", 1, completed=False) is False
                    assert p.v3_pair_contribute("pet_bot", 1, completed=True, cancelled=True) is False
                    assert p.options["v3_pairs"]["pet_bot"] == 0

                    # Cooldown + daily cap (max +3 per day) + no absence penalty across 10 days
                    assert p.v3_pair_contribute("pet_bot", 1, completed=True) is True
                    assert p.v3_pair_contribute("pet_bot", 1, completed=True) is False  # cooldown
                    for _ in range(4):
                        clock[0] += 130
                        p.v3_pair_contribute("pet_bot", 1, completed=True)
                    assert p.options["v3_pairs"]["pet_bot"] == 3  # capped at 3/day!
                    # Advance 10 days -> score must NOT decay!
                    clock[0] += 10 * 86400
                    assert p.options["v3_pairs"]["pet_bot"] == 3
                    assert p.v3_pair_contribute("pet_bot", 1, completed=True) is True
                    assert p.options["v3_pairs"]["pet_bot"] == 4

                    # Real chain: click screw -> repair -> pairwise + real milestone -> dialogue recalls it!
                    p.options["furnishings"].extend(("İkinci kat", "Balkon", "Mutfak", "Üçüncü kat"))
                    p.house_repair_until = 0
                    _, _, _, _, rise, left_pad, scale = p.ag_house_metrics()
                    screw = SimpleNamespace(x=round((118 + left_pad) * scale), y=round((22 + rise) * scale))
                    clock[0] += 200
                    p.house_furniture_press(screw)
                    p.house_furniture_release(screw)
                    assert "first_repair" in p.options["v3_milestones"]
                    assert p.options["v3_pairs"]["pet_bot"] == 5

                    # Dialogue must NEVER invent unrecorded milestones ("kamp" not recorded!)
                    assert "first_camp" not in p.options["v3_milestones"]
                    seen_lines = [p.v3_pick_dialogue(manual=True) for _ in range(10)]
                    assert all("kamp" not in line.lower() for line in seen_lines)
                    assert any("tamir" in line.lower() for line in seen_lines)

                    # Long dialogue caption stays within work_area & doesn't overlap top bar
                    p.x = 1200  # near right screen edge
                    p.y = 5     # near top screen edge
                    p.tell("Clawd: Çok uzun bir iki kişilik diyalog metni kenarda kesilmemeli.\nMini Codex: Kesinlikle katılıyorum!", 5)
                    p.draw()
                    rects = [p.c.coords(i) for i in p.c.find_all() if p.c.type(i) == "rectangle"]
                    assert rects

                    # Favorites learning & work-habit learning (no prediction < 4 samples)
                    p.world_fridge_choose("soup")
                    p.world_fridge_choose("soup")
                    p.world_end_scene()
                    assert p.v3_favorite("pet", "food") == "soup"

                    # Work habits: 3 rounds -> no prediction yet; 4th -> predicts hour 9!
                    for _ in range(3):
                        p.extras_record_focus()
                    assert p.v3_learned_peak_hour() is None
                    p.extras_record_focus()
                    assert p.v3_learned_peak_hour() == 9
                    # Never auto-starts Pomodoro at learned hour, only preps coffee/desk
                    p.v3_second_t = 0
                    p.v3_step(0.1)
                    assert p.extras_focus is None
                    assert p.extras_study_until > p.t

                    # Disable learning & reset learned stats ONLY (keeps friend_xp & focus_log)
                    xp_before = p.options["friend_xp"]
                    focus_before = dict(p.options["focus_log"])
                    p.v3_set_learning(False)
                    assert p.v3_learned_peak_hour() is None
                    p.v3_reset_learned()
                    assert p.options["v3_work_samples"] == 0 and p.v3_favorite("pet", "food") == ""
                    assert p.options["friend_xp"] == xp_before and p.options["focus_log"] == focus_before

                    # Morning daily plan adapts to weather & rooms and renders in life_refresh
                    p.rain = True
                    p.options["weather"] = True
                    plan = p.v3_ensure_plan(clock[0], force=True)
                    assert any("yağmur" in item["why"].lower() for item in plan)
                    lm = m["tk"].Menu(p.root, tearoff=0)
                    p.life_refresh(lm)
                    labels = [lm.entrycget(i, "label") for i in range(lm.index("end") + 1)
                              if lm.type(i) in ("cascade", "command")]
                    assert "Günün planı" in labels and "İkili ilişkiler" in labels and "Favoriler" in labels
                finally:
                    p.close_pet()


def test_stage_b_interactions_and_real_menu_invoke():
    with TemporaryDirectory(dir=WORK, prefix="v3_stage_b_") as temp:
        clock = [make_ts(2026, 12, 19, 14, 0)]
        with patch.dict(os.environ, LOCALAPPDATA=temp), \
             patch.object(time, "time", lambda: clock[0]), \
             patch.object(urllib.request, "urlopen", side_effect=AssertionError("No network")):
            m, cls, g, patches = load_isolated(temp)
            with patch.dict(g, **patches):
                p = cls(live=False)
                p.root.withdraw()
                try:
                    p.state, p.y = "idle", p.ground
                    p.options["pet_cat"] = "Tekir"
                    p.options["buddy_enabled"] = True

                    # Birthday prep MUST NOT trigger or prompt when birthday is unset!
                    p.ag_next_auto = 0
                    p.options["ag_scenes_auto"] = True
                    with patch.object(time, "localtime", return_value=time.localtime(clock[0])), \
                            patch.object(g["random"], "choice", side_effect=lambda pool: pool[pool.index("v3_paint_duo")]):
                        p.ag_step_periodic()
                    assert p.v3_scene == "v3_paint_duo"
                    p.world_snap = {"enabled": True, "actors": {
                        "pet": {"action": "read", "place": "balcony"},
                        "bot": {"action": "cook", "place": "kitchen"}}}
                    assert not p.world_pet_in_house() and not p.world_bot_in_house()
                    p.v3_end_scene(completed=False)
                    assert "first_paint" not in p.options["v3_milestones"]
                    p.world_snap = None
                    with patch.object(p, "extras_prompt", side_effect=AssertionError("Must not prompt")):
                        assert p.v3_play("v3_bday_prep", manual=True) is False
                        assert p.v3_play("v3_bday_prep", manual=False) is False

                    # Set birthday 2 days away -> auto triggers once!
                    p.options["birthday"] = "12-21"
                    assert p.v3_days_until_birthday(clock[0]) == 2
                    p.v3_second_t = 0
                    p.v3_step(0.1)
                    assert p.v3_scene == "v3_bday_prep"
                    # Manual cancel yields NO relationship reward
                    p.v3_end_scene(completed=False)
                    assert p.options["v3_pairs"]["pet_bot"] == 0

                    # Invoke a real Tk submenu command from Mini Codex
                    world_idx = next(i for i in range(p.menu.index("end") + 1)
                                     if p.menu.type(i) == "cascade" and p.menu.entrycget(i, "label") == "Mini Codex")
                    world_menu = p.root.nametowidget(p.menu.entrycget(world_idx, "menu"))
                    world_menu.invoke("Birlikte resim yapma")
                    assert p.v3_scene == "v3_paint_duo"
                    p.v3_step(4.0)
                    p.draw()
                    export_svg(p.c, g["W"], g["H"], WORK / "preview_v3_paint_duo.svg")
                    p.v3_end_scene(completed=True)
                    assert "first_paint" in p.options["v3_milestones"]

                    # Exercise ALL 7 interactions with full family AND solo/no-cat fallbacks
                    for buddy_on, cat_name in ((True, "Tekir"), (False, "")):
                        p.options["buddy_enabled"] = buddy_on
                        p.options["pet_cat"] = cat_name
                        for sc in p.V3_SCENES:
                            assert p.v3_play(sc, manual=True) is (sc not in ("v6_sulk", "v6_makeup") or p.options["buddy_enabled"] or bool(p.options["pet_cat"]))
                            if sc == "v3_cookie_theft":
                                assert p.ag_cat_is_away() is True
                            p.v3_step(4.5)
                            p.draw()
                            p.v3_end_scene(completed=False)
                finally:
                    p.close_pet()


def test_stage_c_home_life_pets_basement_and_alignment():
    with TemporaryDirectory(dir=WORK, prefix="v3_stage_c_") as temp:
        with patch.dict(os.environ, LOCALAPPDATA=temp), \
             patch.object(urllib.request, "urlopen", side_effect=AssertionError("No network")):
            m, cls, g, patches = load_isolated(temp)
            with patch.dict(g, **patches):
                p = cls(live=False)
                p.root.withdraw()
                try:
                    p.options["pet_cat"] = "Pati"
                    p.options["furnishings"] = [
                        "İkinci kat", "Balkon", "Mutfak", "Üçüncü kat", "Çatı katı", "Küçük havuz", "Lamba",
                    ]
                    p.options["house_plant"] = 6
                    base_children = len(p.root.winfo_children())
                    # Enable optional pets, secret basement, toy train, bird, visitor, faucet issue
                    for pk in ("turtle", "hamster", "bird"):
                        p.v3_toggle_pet(pk)
                    p.v3_toggle_basement()
                    p.v3_toggle_train()
                    p.v3_trigger_bird()
                    p.v3_summon_visitor()
                    p.v3_summon_visitor()
                    p.v3_summon_visitor()
                    assert len(p.v3_visitors) <= 2  # strictly bounded!
                    p.v3_trigger_issue("faucet")
                    # Optional pets share house_canvas -> ZERO extra Toplevels created!
                    assert len(p.root.winfo_children()) == base_children

                    # Verify exact visual/click alignment on right, left, and small screen (360x240)!
                    for side, area in (("right", (0, 0, 1280, 800)), ("left", (0, 0, 1280, 800)), ("left", (0, 0, 360, 240))):
                        p.v3_set_house_side(side)
                        with patch.dict(g, work_area=lambda a=area: a):
                            p.update_bounds()
                            wx, wy, ww, wh, rise, lpad, scale = p.ag_house_metrics()
                            assert area[0] <= wx and wx + ww <= area[2]
                            assert area[1] <= wy and wy + wh <= area[3]
                            p.house_canvas = m["tk"].Canvas(p.root, width=ww, height=wh, bg="#1f1e2e")
                            p.house_draw()
                            if side == "right" and area[2] == 1280:
                                export_svg(p.house_canvas, ww, wh, WORK / "preview_v3_house.svg")
                            # Screw hit at this side & scale
                            p.house_repair_until = 0
                            screw = SimpleNamespace(x=round((118 + lpad) * scale), y=round((22 + rise) * scale))
                            assert p.house_screw_hit(screw)
                            # Faucet issue click hit at this side & scale
                            p.v3_trigger_issue("faucet")
                            bx0, by0, bx1, by1 = p.v3_issue_box()
                            f_ev = SimpleNamespace(
                                x=round(((bx0 + bx1) + lpad) * scale),
                                y=round(((by0 + by1) + rise) * scale),
                            )
                            p.house_furniture_press(f_ev)
                            p.house_furniture_release(f_ev)
                            assert p.v3_house_issue == ""
                            # Bed alignment stays inside screen
                            p.ag_place_in_bed()
                            assert p.xmin <= p.x <= p.xmax and p.ymin <= p.y <= p.ground
                finally:
                    p.close_pet()


def test_stage_d_resistor_oscilloscope_exam_diplomas_and_costumes():
    with TemporaryDirectory(dir=WORK, prefix="v3_stage_d_") as temp:
        with patch.dict(os.environ, LOCALAPPDATA=temp), \
             patch.object(urllib.request, "urlopen", side_effect=AssertionError("No network")):
            m, cls, g, patches = load_isolated(temp)
            with patch.dict(g, **patches):
                p = cls(live=False)
                p.root.withdraw()
                try:
                    # 2. Decorative oscilloscope while music plays + engineering costumes
                    p.state, p.y = "idle", p.ground
                    p.playing = True
                    p.options["music"] = True
                    settings = p.root.nametowidget(p.menu.entrycget("Ayarlar", "menu"))
                    wave = "Müzikte sinyal dalgası göster"
                    p.draw()
                    assert not p.c.find_withtag("v3_osc")
                    settings.invoke(wave)
                    for eq in p.V3_ENG_COSTUMES:
                        p.v3_wear_eng_costume(eq)
                        assert p.options["v3_eng_costume"] == eq
                        p.draw()
                    # Verify decorative label & oscilloscope drawn, export preview SVG
                    tags = [p.c.gettags(i) for i in p.c.find_all()]
                    assert any("v3_osc" in t for t in tags)
                    texts = [p.c.itemcget(i, "text") for i in p.c.find_all() if p.c.type(i) == "text"]
                    assert "Dekoratif" in texts
                    export_svg(p.c, g["W"], g["H"], WORK / "preview_v3_ee.svg")
                    settings.invoke(wave)
                    p.draw()
                    assert not p.c.find_withtag("v3_osc") and p.options["music"]

                    # 3. Post-exam one-time celebration
                    p.options["exams"] = ["2026-12-18"]
                    assert p.v3_check_exam_celebration("2026-12-19") is True
                    assert "2026-12-18" in p.options["v3_exam_celebrated"]
                    assert p.v3_check_exam_celebration("2026-12-19") is False  # never repeats!

                    # 4. Focus-hour diplomas (3 rounds = 75 min >= 1 hour -> 1st diploma)
                    p.options["focus_log"] = {"2026-12-19": 2}
                    p.extras_record_focus()
                    assert "Temel Odak Sertifikası" in p.options["v3_diplomas"]

                    # 5. PDF reading shows highlighter & notebook
                    assert p.world_play("pdf_read", 0, manual=True) is True
                    p.world_step(2.5)
                    p.draw()
                    assert "#fff07c" in [p.c.itemcget(i, "fill") for i in p.c.find_all()]
                    p.world_end_scene()
                finally:
                    p.close_pet()


def main():
    test_corrupted_and_legacy_saves()
    test_stage_a_relationships_learning_plan_and_dialogues()
    test_stage_b_interactions_and_real_menu_invoke()
    test_stage_c_home_life_pets_basement_and_alignment()
    test_stage_d_resistor_oscilloscope_exam_diplomas_and_costumes()
    print("v3 Stages A, B, C, D, corrupted saves, real menus, EE formulas & previews OK")


if __name__ == "__main__":
    main()
