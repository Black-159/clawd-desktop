"""v15_: taught habits, touch zones, belly and gifts by trust, day-by-day stories, missing you, quiet while you type, broken saves."""
import random, time
from collections import Counter
from datetime import datetime, date, timedelta
from types import SimpleNamespace as NS
from unittest.mock import patch
from test_total import app, spin

HOME = (0, 0, 1920, 1020)
real_local = time.localtime
wall = [datetime(2026, 12, 28, 14, 0).timestamp()]

def ready(p, x=700):
    p.v10_end(); p.v10_plan = None; p.leave_perch(); p.v9_set(HOME)
    for k in "12345": getattr(p, f"v1{k}_clear")()
    p.ag_on_manual_wake(); p.ag_cat_return_home(); p.v5_bot_home()
    p.state, p.act, p.vx, p.vy, p.rot, p.chasing = "idle", None, 0, 0, 0, False
    p.x, p.y, p.timer = x, p.ground, 99; p.dir = 1; p.house_bed = False
    p.v5_gesture = ""; p.v8_sign = None; p.manual_end = 0; p.v7_upset_until = 0; p.v7_pet_next = 0
    p.v3_scene and p.v3_end_scene(); p.ag_scene and p.ag_end_scene(); p.world_scene and p.world_end_scene()
    p.buddy_scene = ""; p.v7_flight = None; p.v7_woozy_until = 0; p.ptr = (-900, -900); p.near_t = 0
    p.caption = ""; p.caption_end = 0; p.emote = None; p.v15_last = ("", -99); p.v15_work = False; p.v15_type = 0

def tick(p, seconds=None, until=None, limit=60):
    t, n = 0.0, 0
    while (t < seconds) if until is None else not until():
        p.t += .033; t += .033; n += 1
        for name in ("step", "v5_step", "v7_step", "v10_step", "v11_step", "v12_step", "v13_step", "v14_step", "v15_step"): getattr(p, name)(.033)
        if n % 4 == 0: p.v5_pose(); p.draw()
        assert t < limit, (p.state, p.act, p.v15_seq, p.v10_plan, p.v10_show)

random.seed(15)
over = dict(work_area=lambda: HOME, screens=lambda: [HOME])
with patch.object(time, "time", lambda: wall[0]), patch.object(time, "localtime", lambda s=None: real_local(wall[0] if s is None else s)), app(**over) as (m, g, p, _):
    o = p.options; P, HW = g["P"], g["HW"]
    o.update(buddy_enabled=False, pet_cat="", house_enabled=False, energy=80., joy=50., level=1, weather=False)
    p.update_bounds(); p.v10_clumsy_next = 1e9; p.v5_gesture_next = 1e9; p.v12_find_next = p.v12_curio_next = 1e9
    day = lambda n=1: wall.__setitem__(0, wall[0] + 86400 * n)

    # 1. Loved while reading -> reads more; he does not stop reading; upset -> less; nothing recent -> nothing learnt
    ready(p); p.start_act("read"); p.timer = 60; tick(p, .3); cx, cy = p.world_center(); before = o["v12_trust"]
    for i in range(12): p.ptr = (cx + (30 if i % 2 else -30), cy); tick(p, .1)
    assert o["v15_taught"] == {"read": .5} and p.act == "read" and o["v12_trust"] == before + 1, (o["v15_taught"], p.act)
    for _ in range(3): p.v15_last = ("read", p.t); p.v15_teach(1)
    assert "kitap okuma" in p.v6_status()[4] and "Kitap okuma" in p.caption, p.v6_status()
    p.v5_recent = []; picks = Counter()
    for _ in range(900): p.v5_recent = []; picks[p.v5_choose_act()] += 1
    base = o["v15_taught"]; o["v15_taught"] = {"read": -5.0}; less = Counter()
    for _ in range(900): p.v5_recent = []; less[p.v5_choose_act()] += 1
    assert picks["read"] > 2 * less["read"] + 60, (picks["read"], less["read"])
    o["v15_taught"] = {}; p.v15_last = ("dance", p.t); p.v7_upset(); assert o["v15_taught"] == {"dance": -1.0} and any("daha az dans" in l for l in p.v6_status())
    p.v7_upset_until = 0; p.t += 20; assert not p.v15_teach(1) and len(o["v15_taught"]) == 1
    p.v15_last = ("dance", p.t)
    for _ in range(30): p.v15_teach(1)
    assert o["v15_taught"]["dance"] == 5.0
    # The same holds up on a window, where he spends most of his busy time
    share = lambda: sum(p.v7_high_act() == "read" for _ in range(900)); o["v15_taught"] = {"read": 4.0}; much = share(); o["v15_taught"] = {"read": -4.0}; assert much > 2 * share() + 60
    # A liked habit's clock runs faster, a disliked one slower
    for level, sign in ((4.0, -1), (-4.0, 1)):
        o["v15_taught"] = {"kaykay": level}; p.v13_skate_next = 5000; p.v15_second = 0; p.v15_step(.03); assert (p.v13_skate_next - 5000) * sign > 0
    # Fades slowly
    o["v15_taught"] = {"read": 2.0, "dance": .1}; day(); p.v15_second = 0; p.v15_step(.03); assert o["v15_taught"] == {"read": 1.92}
    o["v15_taught"] = {}

    # 2. Head, belly, foot: strokes and clicks
    o["v12_trust"] = 50.0
    for dy, want in ((-2 * P, "purr"), (P, "gidik"), (4 * P, "ayak")):
        ready(p); p.v15_ey = None; cx, cy = p.world_center(); n = 0
        while not p.v5_gesture and n < 60: n += 1; p.ptr = (cx + (30 if n % 2 else -30), cy + dy); tick(p, .1)
        assert p.v5_gesture == want, (dy, p.v5_gesture)
        ready(p); p.t += 5; e = NS(x_root=int(p.x + g["CX"]), y_root=int(p.world_center()[1] + dy), x=0, y=0); was = o["v12_trust"]
        p.press(e); p.release(e); assert o["v12_trust"] > was
        assert (p.state == "fly") if want == "purr" else (p.v5_gesture == want and p.state == "idle"), (want, p.state, p.v5_gesture)
    # Clicking fast does not farm trust; a sulking Clawd is not won with a click
    was = o["v12_trust"]; ready(p); p.press(e); p.release(e); assert o["v12_trust"] == was
    ready(p); p.t += 5; p.v7_upset_until = p.t + 100; p.v7_sorry = 0; was = o["v12_trust"]; p.press(e); p.release(e); assert o["v12_trust"] == was

    # 3a. From 80 he shows his belly, and stays there while loved
    for trust, want in ((79.0, "purr"), (80.0, "karin")):
        ready(p); o["v12_trust"] = trust; p.v15_ey = -20; p.v15_belly_next = 0; p.v15_touch(); assert p.v5_gesture == want
    p.draw(); p.v5_gesture_t = 5; p.v15_touch(); assert p.v5_gesture == "karin" and p.v5_gesture_t == 1.2
    tick(p, 7); assert p.v5_gesture != "karin" and p.rot == 0
    # 3b. From 90 he brings something out of his pocket; a click takes it; ignored gifts stay his
    o["v12_pocket"] = [{"k": "vida", "d": ""}, {"k": "tas", "d": ""}, {"k": "vida", "d": ""}]
    def offer():
        ready(p); p.ptr = (1300, 500); p.v12_ptr_still = 20; p.v15_gift_next = 0; return p.v15_give()
    o["v12_trust"] = 89.0; assert not offer()
    o["v12_trust"] = 95.0; assert offer(); p.v12_mouse_next = 1e9
    tick(p, until=lambda: p.v15_gift, limit=20); gift = p.v15_gift
    assert gift["k"] == "vida" and 0 < gift["x"] < 1920 and len(o["v12_pocket"]) == 3
    p.v15_take(); assert not p.v15_gift and [r["k"] for r in o["v12_pocket"]] == ["tas", "vida"] and o["v15_gifts"] == {"vida": 1}
    assert "Sana verdikleri: vida" in p.v6_status(); p.v15_take(); assert o["v15_gifts"] == {"vida": 1}
    assert offer(); tick(p, until=lambda: p.v15_gift, limit=20); p.t += 121; p.v15_gift_show(); assert not p.v15_gift and len(o["v12_pocket"]) == 2
    o["v12_pocket"] = []; assert not offer(); o["v12_trust"] = 60.0

    # 4. Every story takes three separate days, then rests; interruptions do not count as done
    for kind in p.V15_STORIES:
        o["v12_pocket"] = [{"k": "dugme", "d": ""}]; o["v15_story"] = {"k": kind, "n": 0, "d": "", "next": "", "i": "dugme" if kind == "kayip" else "", "last": ""}; said = []
        for n in range(3):
            day(); ready(p); p.v15_second = 0; p.v15_step(.03); assert p.v15_story_start(), (kind, n)
            if n == 1:
                tick(p, .5); p.press(NS(x_root=int(p.x + 100), y_root=int(p.y + 100), x=0, y=0)); assert not p.v15_seq and o["v15_story"]["n"] == 1
                ready(p); assert p.v15_story_start()
            tick(p, until=lambda: not p.v15_seq); said.append(p.caption); assert not p.v15_story_start(), "one step a day"
            if kind == "kayip": assert len(o["v12_pocket"]) == (1 if n == 2 else 0), (n, o["v12_pocket"])
        s = o["v15_story"]; assert s["k"] == "" and s["last"] == kind and s["next"] > p.cl_today() and len(set(said)) == 3, (s, said)
        day(); ready(p); assert not p.v15_story_start(), "a rest between stories"
        day(5); ready(p); assert p.v15_story_start() and o["v15_story"]["k"] not in ("", kind); p.v15_clear()
    o["v15_story"] = {"k": "", "n": 0, "d": "", "next": "2099-01-01", "i": "", "last": ""}; ready(p); assert p.v15_story_start(), "a wrong clock does not stop stories for ever"
    p.v15_clear(); p.v15_story_at = 1e9

    # 5. After hours away he stays near; a short break is only a glance
    ready(p); p.v15_back(1800); assert not p.v15_missing()
    p.v15_back(6 * 3600); assert p.v15_missing() and p.v15_still() == 3.0 and p.v15_mouse_gap() < 30; p.t += 1900; assert not p.v15_missing() and p.v15_still() == 18.0
    ready(p); p.v15_watch(900); p.v15_watch(0); assert p.v5_gesture == "nod" and not p.v15_missing()
    ready(p); p.v15_watch(5 * 3600); p.v15_watch(0); assert p.v15_missing() and not p.v5_gesture; p.v15_miss_until = 0

    # 5b. Forgotten: four hours of PC use without a touch cost a point, then one an hour, never below 40; any touch starts over
    day(); o["v12_trust"] = 100.0; o["v15_alone"] = 0.0; ready(p)
    for _ in range(4 * 3600 - 1): p.v15_forgotten(0)
    assert o["v12_trust"] == 100.0; p.v15_forgotten(0); assert o["v12_trust"] == 99.0 and "unuttun" in p.caption
    for _ in range(7200): p.v15_forgotten(0)
    assert o["v12_trust"] == 97.0
    for _ in range(7200): p.v15_forgotten(900)  # nobody at the PC
    assert o["v12_trust"] == 97.0
    ready(p); p.v7_pet(); assert o["v15_alone"] == 0 and o["v12_trust"] == 98.0
    o["v12_trust"] = 40.4; o["v15_alone"] = 5 * 3600 - 1.; p.v15_forgotten(0); assert o["v12_trust"] == 40.0; o["v15_alone"] = 6 * 3600 - 1.; p.v15_forgotten(0); assert o["v12_trust"] == 40.0
    for bad in ("x", None, -5, float("nan")): o["v15_alone"] = bad; p.v15_init(); assert o["v15_alone"] == 0

    # 6. Typing (input goes on, pointer still) calms him; moving the mouse does not; finishing frees him
    ready(p)
    for i in range(120): p.ptr = (i, 5); p.v15_watch(0)
    assert not p.v15_work
    for _ in range(60): p.v15_watch(0)
    assert p.v15_work and not p.ag_can_start_auto()
    seen = Counter()
    for _ in range(60):
        p.v10_plan = None; p.state, p.act, p.timer = "idle", None, 0; p.pick_action(); seen[p.act or p.state] += 1; assert not p.v10_show
    assert seen["sit"] + seen["read"] + seen["coffee"] + seen["think"] + seen["walk"] >= 45, seen
    p.t += 600; ready(p); p.v15_work = True; p.v15_work_t = p.t - 600
    for i in range(90): p.ptr = (i, 5); p.v15_watch(0)
    assert not p.v15_work and p.v5_gesture == "stretch"
    p.v15_work = True; p.v15_watch(100); assert not p.v15_work

    # 7. Broken records are replaced, good ones kept
    for bad in (None, 5, "x", [], {"read": "x", "yok": 3, "dance": float("nan")}, {"k": ["a"], "n": 1}, {"k": "kayip", "n": 9}):
        for key in ("v15_taught", "v15_gifts", "v15_story", "v15_day"): o[key] = bad
        p.v15_init(); assert o["v15_taught"] == {} and o["v15_gifts"] == {} and o["v15_story"]["k"] == "" and o["v15_day"] in ("", "x"); p.v6_status()
    o["v15_story"] = {"k": "", "n": 0, "d": "", "next": "bozuk", "i": "", "last": ""}; p.v15_init(); ready(p); p.v15_story_start(); p.v15_clear()
    o["v15_taught"] = {"read": 99, "silme": 2}; p.v15_init(); assert o["v15_taught"] == {"read": 5.0, "silme": 2.0}

# the gift's own window, off screen
off = (20000, 20000, 21280, 20800)
with app(live=True, work_area=lambda: off, screens=lambda: [off]) as (m, g, p, _):
    o = p.options; o.update(buddy_enabled=False, house_enabled=False); p.ag_on_manual_wake(); p.state, p.y = "idle", p.ground
    o["v12_pocket"] = [{"k": "pul", "d": ""}]
    for click in (True, False):
        p.v15_gift = {"k": "pul", "x": 20500, "area": off, "until": p.t + 60, "drawn": False}; late = time.perf_counter() + 6
        while not ("hediye" in p.v6_windows and p.v6_windows["hediye"][0].winfo_viewable()): spin(p, .05); assert time.perf_counter() < late
        spin(p, .1); win, c = p.v6_windows["hediye"][:2]; assert win.winfo_y() + win.winfo_height() == off[3]
        if click: c.event_generate("<Button-1>", x=10, y=10); assert o["v15_gifts"] == {"pul": 1} and not o["v12_pocket"]
        else: p.v6_hide()
        p.root.update_idletasks(); assert not win.winfo_viewable()
print("v15: öğretme, dokunma yeri, karın, hediye, hikâye, özleme, sakinlik, bozuk kayıt OK")
