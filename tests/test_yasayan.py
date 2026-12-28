"""v6_: windows, quarrels, guests, seasons, presence, nature. All clocks are fake."""
import sys, time, random, json
from datetime import datetime
from unittest.mock import patch
from test_total import app, spin, NS

real_local = time.localtime
wall = [datetime(2026, 12, 24, 15).timestamp()]
idle = [0.0]
win = {"r": NS(left=300, top=300, right=900, bottom=700)}

def day(*a): wall[0] = datetime(*a).timestamp()

with patch.object(time, "time", lambda: wall[0]), patch.object(time, "localtime", lambda s=None: real_local(wall[0] if s is None else s)), \
     app(bounds=lambda h: win["r"] if h else None, top_windows=lambda: [7], idle_seconds=lambda: idle[0]) as (m, g, p, _):
    o = p.options
    o.update(buddy_enabled=True, pet_cat="Boncuk", weather=False, hunger=10, energy=80)
    said = []; tell = p.tell; p.tell = lambda t, d=3: (said.append(t), tell(t, d))[1]
    def ready():
        if p.v3_scene: p.v3_end_scene()
        p.v5_bot_home(); p.v6_guest_end(); p.leave_perch(); p.state, p.act, p.y = "idle", None, p.ground
        p.vx = p.vy = p.manual_end = p.caption_end = 0; p.buddy_scene = ""; p.v3_pair_cd = {}; p.v5_gesture = ""; p.ag_end_scene(); p.update_bounds(); p.y = p.ground
    def play(code, manual=False):
        ready(); assert p.v3_play(code, manual=manual), code
        while p.v3_scene: p.v3_step(.05); p.t += .05

    # 1. window life
    p.v7_place = lambda: 7  # the cloud has its own test
    ready(); p.candidate = 7; p.v6_window_next = 0; p.last_walk = -1
    assert p.v6_pick() and p.state == "visit"
    while p.state == "visit": p.step(.05)
    kinds = set(); assert p.perch and not p.ag_can_start_auto()
    for _ in range(200):
        p.state = "idle"; p.v5_gesture = ""; p.v6_perch_until = p.t + 30; assert p.v6_pick()
        kinds.add(p.v5_gesture or p.state); p.draw()
    assert {"dangle", "doze", "lean", "walk"} <= kinds, kinds
    p.state = "idle"; p.v6_window_step(); win["r"].top = 340; p.update_bounds(); said.clear(); p.v6_window_step()
    assert p.squish >= .5 and len(said) == 1; win["r"].top = 300; p.update_bounds(); p.v6_window_step(); assert len(said) == 1, "not every jolt"
    win["old"], win["r"] = win["r"], None; said.clear(); p.caption_end = 0; p.update_bounds(); assert not p.perch and p.v6_fell
    p.state, p.y = "land", p.ground; p.v6_window_step(); assert len(said) == 1; win["r"] = win["old"]
    ready(); p.candidate = 7; p.last_walk = -1; p.v6_window_next = 0; p.v6_pick(); p.state = "idle"; p.v6_pick(); p.v6_perch_until = 0; p.v6_corner = False; p.state = "idle"; p.y = p.ground; assert p.v6_pick() and not p.perch

    # 2. a quarrel lasts, is felt the next day and ends with making up
    o["v5_project"] = {"k": "kale", "n": 3, "d": "", "c": 0}
    assert "v6_knock" in p.v6_pool() and "v6_makeup" not in p.v6_pool()
    play("v6_knock"); assert p.v6_who() == "cat" and o["v5_project"]["n"] == 3 and o["v6_rel"]["cat"] < 0 < o["v6_rel"]["bot"]
    assert set(p.v6_pool()) == {"v6_sulk"} and "huff" in p.v6_gestures() and any("kırgın" in l for l in p.v6_status())
    ready(); assert not p.ag_cat_start_nap() and p.ag_cat_state == "home"
    ready(); p.happy = 2; p.v3_play("v6_sulk"); p.draw(); assert p.happy == 0 and p.v6_cast == "cat"
    day(2026, 12, 25, 15); p.v6_later = []; p.v6_presence(wall[0], 0); assert any("kırgın" in t for _, t in p.v6_later)
    assert set(p.v6_pool()) == {"v6_makeup"}; play("v6_makeup"); assert not p.v6_who() and any("barıştık" in x["t"] for x in o["cl_memories"])
    assert not {"v6_knock", "v6_prank"} & set(p.v6_pool()); day(2026, 12, 28, 15); assert "v6_prank" in p.v6_pool()
    o["v6_rel"]["bot"] = 60; play("v6_prank"); assert not p.v6_who(), "good friends laugh"
    o["v6_rel"]["bot"] = 0; o["v6_trouble"] = ""; play("v6_prank"); assert p.v6_who() == "bot"
    o["buddy_enabled"] = False; assert p.v6_who() == ""; o["buddy_enabled"] = True; o["v6_grudge"] = {}
    before = dict(o["v6_rel"]); play("v6_knock", True); assert o["v6_rel"] == before and not p.v6_who(), "a preview hurts nobody"
    o.update(buddy_enabled=False, pet_cat=""); ready(); assert not p.v3_play("v6_sulk", manual=True); o.update(buddy_enabled=True, pet_cat="Boncuk")

    # 3 + 7. tree, seasons, special days
    o["v6_tree"] = {}; day(2026, 12, 14, 12); assert not p.v6_tree_due()
    for d in range(24, 32):
        day(2026, 12, d, 12)
        for _ in range(3):
            if p.v6_tree_due(): play("v6_tree")
    assert o["v6_tree"]["n"] == 7, o["v6_tree"]; day(2027, 1, 3, 12); assert not p.v6_tree_due() and p.v6_tree_time() and p.v6_tree_row()["n"] == 7
    day(2027, 1, 7, 12); assert not p.v6_tree_time(); day(2027, 12, 20, 12); assert p.v6_tree_row()["n"] == 0
    day(2027, 1, 1, 0, 0, 5); ready(); o["v6_ny"] = 0; p.v6_special(wall[0], 0); assert p.v3_scene == "v6_newyear" and o["v6_ny"] == 2027
    ready(); p.v6_special(wall[0], 0); assert not p.v3_scene
    with patch.object(p, "ag_weather_kind", lambda: "snow"):
        ready(); p.v6_special(wall[0], 0); assert p.v3_scene == "v4_snowman"; ready(); p.v6_special(wall[0], 0); assert not p.v3_scene
    for month, name in ((1, "kış"), (4, "ilkbahar"), (7, "yaz"), (10, "sonbahar"), (12, "kış")): assert p.v6_season(month) == name

    # 4. knows the usual hours; stores nothing else
    o["v6_hours"] = {"h": [0.0] * 24, "seen": [], "d": "", "n": 0}
    for d in range(1, 11):
        for h in (14, 15, 20): day(2027, 2, d, h); p.v6_presence(wall[0], 0)
    assert p.v6_usual(14) and p.v6_usual(20) and not p.v6_usual(9) and set(o["v6_hours"]) == {"h", "seen", "d", "n"}
    p.v6_later = []; day(2027, 2, 11, 9); p.v6_presence(wall[0], 0); assert any("erkencisin" in t for _, t in p.v6_later)
    p.v6_later = []; day(2027, 2, 12, 2); p.v6_presence(wall[0], 0); p.v6_presence(wall[0], 0)
    assert sum("Yanındayım" in t for _, t in p.v6_later) == 1 and "doze" in p.v6_gestures()
    ready(); p.house_position = (900, 600); o["house_enabled"] = True; day(2027, 2, 12, 14); p.v6_presence(wall[0], 60); assert p.v6_waiting is not None and p.state == "walk"
    p.v6_later = []; wall[0] += 1800; p.v6_presence(wall[0], 0); assert any("beklerken" in t for _, t in p.v6_later) and p.v6_waiting is None
    keep = json.dumps(o["v6_hours"]); o["v3_learn_enabled"] = False; wall[0] += 90000; p.t += 9; p.v6_step(.05); assert json.dumps(o["v6_hours"]) == keep; o["v3_learn_enabled"] = True

    # 5. nature: grows from what he does, does not flip, changes his choices
    o["cl_traits"].update({k: 0 for k in o["cl_traits"]}); o.update(joy=50., energy=80.); p.happy = 0; o["v6_grudge"] = {}; assert p.v6_nature() == "" and p.v6_pace() == 1
    def share(act): p.v5_recent = []; return sum(p.v5_choose_act() == act for _ in range(500))
    random.seed(4); plain = share("hammer"); o["cl_traits"].update({k: 0 for k in o["cl_traits"]}); o["cl_traits"]["Çalışkan"] = 40; assert p.v6_nature() == "Çalışkan" and share("hammer") > plain * 1.2
    o["v6_nature"] = "Çalışkan"; o["cl_traits"]["Oyuncu"] = 42; assert p.v6_nature() == "Çalışkan"; o["cl_traits"]["Oyuncu"] = 60; assert p.v6_nature() == "Oyuncu"
    for name in p.V6_NATURE: ready(); p.v5_do_gesture(name); p.v5_gesture_t = 1; p.draw()

    # 6. guests: come, talk, go; the second visit is remembered; the user and scenes come first
    o["v6_guests"] = {}; day(2027, 1, 20, 12); assert "penguen" in p.v6_guest_pool() and "ates" not in p.v6_guest_pool()
    canvas = m["tk"].Canvas(p.root, width=200, height=96)
    for code in p.V6_GUESTS:
        for visit in range(3):
            ready(); assert p.v6_guest_start(code=code); said.clear(); n = 0; line = p.V6_GUESTS[code][3][visit]; heard = set()
            assert not p.ag_can_start_auto()
            while p.v6_guest and n < 2000:
                p.state = "idle"; p.t += .05; n += 1; p.v6_guest_step(.05)
                if p.v6_guest: heard.add(p.v6_guest["say"]); n % 15 or p.v6_guest_draw(canvas, p.v6_guest)
            assert n < 2000 and line in heard and p.V6_HELLO[visit][0] in said, (code, visit, n)
        assert o["v6_guests"][code] == 3
    ready(); assert p.v6_guest_start(); p.extras_pomodoro(); p.v6_guest_step(.05); assert not p.v6_guest; p.extras_cancel_focus()
    ready(); p.v6_guest_start(manual=True, code="gezgin"); assert o["v6_guests"]["gezgin"] == 3

    # damaged saves
    for key in ("v6_guests", "v6_rel", "v6_grudge", "v6_hours", "v6_tree"):
        for bad in ({}, {"who": []}, {"who": "cat", "t": "x"}, {"h": [1]}, {"h": ["a"] * 24, "seen": [], "d": "", "n": 1}, {"y": "2026", "n": 99}, {"bot": float("nan"), "cat": None}, {"posta": -4, "yok": 2}):
            o[key] = dict(bad); p.v6_init(); p.v6_status(); p.v6_pool(); p.v6_tree_due(); p.v6_presence(wall[0], 0)
    o["v6_nature"] = "yok"; o["v6_trouble"] = "bozuk"; o["v6_snow"] = "??"; p.v6_init(); p.v6_pool(); p.v6_special(wall[0], 0)

with app(live=True) as (m, g, p, _):  # real windows, off screen
    spin(p, 1)
    base = len(p.root.winfo_children()) + 1
    for i in range(4):
        p.v5_bot_home(); p.state, p.act, p.y, p.buddy_scene = "idle", None, p.ground, ""; p.leave_perch(); p.ag_end_scene(); p.v3_scene and p.v3_end_scene(); p.world_scene and p.world_end_scene()
        assert p.v6_guest_start(manual=True); p.v6_guest_step(.05); p.root.update(); assert p.v6_windows["guest"][0].winfo_viewable()
        p.v6_guest_end(); p.root.update(); assert not p.v6_windows["guest"][0].winfo_viewable() and len(p.root.winfo_children()) <= base + 1
print("yaşayan: pencere, küslük, ağaç, mevsim, saatler, huy, misafir OK")
