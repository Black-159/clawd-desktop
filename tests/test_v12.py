"""v12_: trust (0..100, max 20 up and 20 down a day), mouse wait/nap without covering cursor, daily curiosity, weekly habit drift, pocket <= 12."""
import random, time
from datetime import datetime
from types import SimpleNamespace as NS
from unittest.mock import patch
from test_total import app

HOME, SIDE = (0, 0, 1920, 1020), (1920, 71, 3286, 791)
real_local = time.localtime
wall = [datetime(2026, 12, 24, 14, 0).timestamp()]

def ready(p, x=900):
    p.v10_end(); p.v10_plan = None; p.leave_perch(); p.v9_set(HOME)
    p.v11_clear(); p.v12_clear(); p.ag_on_manual_wake()
    p.state, p.act, p.vx, p.vy, p.rot, p.chasing = "idle", None, 0, 0, 0, False
    p.x, p.y, p.timer = x, p.ground, 99; p.dir = 1
    p.v5_gesture = ""; p.v5_bot = None; p.v8_sign = None; p.manual_end = 0; p.v7_upset_until = 0
    p.v3_scene and p.v3_end_scene(); p.ag_scene and p.ag_end_scene(); p.world_scene and p.world_end_scene()
    p.buddy_scene = ""; p.v7_flight = None; p.v7_woozy_until = 0; p.v7_startle_next = p.v7_pet_next = 0
    p.v7_ptr = None; p.v12_ptr_anchor = None; p.v12_ptr_still = 0.0; p.ptr = (-900, -900); p.near_t = 0
    p.v12_shy_next = 0; p.v12_mouse_next = 0; p.v12_curio_next = 1e9; p.v12_find_next = 1e9; p.v12_inspect_next = 1e9

def tick(p, seconds=None, until=None, limit=30, draw=4):
    t, n = 0.0, 0
    while (t < seconds) if until is None else not until():
        p.t += .033; t += .033; n += 1
        p.step(.033); p.v5_step(.033); p.v7_step(.033); p.v10_step(.033); p.v11_step(.033); p.v12_step(.033)
        if n % draw == 0:
            p.v5_pose(); p.draw()
        assert t < limit, (p.state, p.v12_mouse_mode, p.v12_inspect, p.v10_plan)

random.seed(12)
with patch.object(time, "time", lambda: wall[0]), patch.object(time, "localtime", lambda s=None: real_local(wall[0] if s is None else s)), \
     app(work_area=lambda: HOME, screens=lambda: [HOME, SIDE]) as (m, g, p, _):
    o = p.options
    o.update(buddy_enabled=False, pet_cat="", house_enabled=False, energy=80., joy=50., level=1)
    p.update_bounds(); p.v10_clumsy_next = 1e9; p.v5_gesture_next = 1e9
    CX, HW, BODY_Y = g["CX"], g["HW"], g["BODY_Y"]

    # 1. Trust: starts 50, each pet is a visible point, at most 20 up and 20 down a day, counted apart
    assert o["v12_trust"] == 50.0
    ready(p); p.v7_pet(); assert o["v12_trust"] == 51.0
    for _ in range(30):
        p.v7_pet_next = 0; p.v7_pet()
    assert o["v12_trust"] == 70.0 and o["v12_trust_day"]["up"] == 20.0, (o["v12_trust"], o["v12_trust_day"])
    # A full petting day does not freeze the other way: he can still be upset. A startle or a hard throw costs nothing
    p.v7_startle(1); assert o["v12_trust"] == 70.0; after_s = 70.0
    p.state, p.y, p.v7_flight = "idle", p.ground, {"bumps": 3, "speed": 3000}; p.v7_throw_step(.03); assert p.v7_woozy_until and o["v12_trust"] == 70.0; p.v7_woozy_until = 0
    p.v7_upset(); assert o["v12_trust"] < after_s
    for _ in range(30):
        p.v7_upset()
    assert o["v12_trust"] == 50.0 and o["v12_trust_day"]["down"] == 20.0
    # Next day both start again
    wall[0] += 86400; ready(p); p.v7_pet(); assert o["v12_trust"] == 51.0 and o["v12_trust_day"]["down"] == 0.0
    # The older one-counter record, already full for today, starts afresh and keeps the trust itself
    o["v12_trust"] = 75.0; o["v12_trust_day"] = {"d": p.cl_today(), "used": 5.0}; p.v12_sanitize()
    ready(p); p.v7_pet(); assert o["v12_trust"] == 76.0
    # Slowly regainable from low trust
    wall[0] += 86400; o["v12_trust"] = 20.0; o["v12_trust_day"] = {"d": "", "up": 0.0, "down": 0.0}
    ready(p); p.v7_pet(); assert o["v12_trust"] > 20.0

    # Calm time heals slowly up to 60, not while upset and not while forgotten
    wall[0] += 86400; o["v12_trust"] = 50.0
    ready(p); o["v15_alone"] = 5 * 3600.; p.v12_calm_sec = 1199; p.v12_second = 0; p.v12_step(.033); assert o["v12_trust"] == 50.0 and p.v12_calm_sec == 0; o["v15_alone"] = 0.0
    ready(p); p.v12_calm_sec = 1199; p.v12_second = 0; p.v12_step(.033); assert o["v12_trust"] > 50.0
    ready(p); p.v12_calm_sec = 1199; p.v12_second = 0; p.v7_upset_until = p.t + 9; p.v12_step(.033); assert p.v12_calm_sec == 0
    ready(p); o["v12_trust"] = 60.0; p.v12_calm_sec = 1199; p.v12_second = 0; p.v12_step(.033); assert o["v12_trust"] == 60.0

    # 2. Low trust keeps distance from approaching cursor
    o["v12_trust"] = 20.0; ready(p, 900)
    p.ptr = (p.x + CX + 70, p.y + BODY_Y); p.v12_mouse_step(.033)
    assert p.state == "walk" and p.dir == -1, (p.state, p.dir)

    # 3. Still cursor -> sits beside it without covering cursor; high trust leans & sleeps
    for trust, max_gap in ((85.0, HW + 45), (50.0, HW + 75)):
        o["v12_trust"] = trust; ready(p, 500)
        cursor_x, cursor_y = 1000, p.y + BODY_Y
        p.ptr = (cursor_x, cursor_y); p.v12_ptr_anchor = p.ptr; p.v12_ptr_still = 19.0
        p.v12_mouse_step(.033)
        assert p.v10_plan, "should walk toward still cursor"
        tick(p, until=lambda: p.v12_mouse_mode == "wait", limit=15)
        dist = abs((p.x + CX) - cursor_x)
        assert dist >= HW + 20, f"covered cursor! dist={dist}"
        assert dist <= max_gap, f"too far for trust {trust}: dist={dist}"
        if trust >= 70:
            p.v12_mouse_t = 7.1
            real_rnd = random.random; random.random = lambda: 0.0
            p.v12_mouse_step(.033)
            random.random = real_rnd
            assert p.v12_mouse_mode == "nap" and p.state == "sleep"
            pose = p.v5_pose()
            assert pose.get("rot", 0.0) * p.v12_mouse_side > 0.05, pose
            p.draw()

    # 4. Daily curiosity: peeks during day, finds something in the evening
    wall[0] = datetime(2026, 12, 26, 14, 0).timestamp()
    ready(p, 900); o["v12_curio"] = {"d": "", "spot": -1, "found": False, "looks": 0}; o["v12_pocket"] = []
    cu = p.v12_curio_today(); assert 0 <= cu["spot"] < 10 and not cu["found"]
    p.v12_curio_next = 0; p.v12_step(.033)
    assert p.v5_gesture == "peek" and cu["looks"] == 1
    # Evening: goes to spot and finds a trinket
    wall[0] = datetime(2026, 12, 26, 19, 0).timestamp()
    ready(p, 900); assert p.v12_pick() and p.v10_plan
    tick(p, until=lambda: cu["found"], limit=20)
    assert cu["found"] and len(o["v12_pocket"]) == 1 and p.v12_inspect is not None

    # 5. Weekly habit drift extending v7_habits (spot decay/shift + tea/coffee drift)
    ready(p)
    o["v7_habits"] = {"spot": [800.0] + [0.0] * 9, "coffee": [0.0] * 24, "hour": 9, "last": "", "naps": 0, "toy": "",
                      "drink": "coffee", "tea_pref": 0.55, "drift_d": "2026-11-01", "drift_w": 0}
    wall[0] = datetime(2026, 12, 26, 14, 0).timestamp()
    random.seed(4)
    assert p.v12_habit_drift()
    h = o["v7_habits"]
    assert h["spot"][0] < 800.0 and sum(h["spot"][1:]) > 0 and h["drift_w"] >= 7
    h["drink"] = "tea"; assert p.v12_is_tea() and "çayı" in p.v7_habit_line()
    p.start_act("coffee"); p.draw()  # renders tea mug + tag cleanly

    # 6. Pocket trinkets: max 12 records, drawn & inspected cleanly, all 8 items render
    ready(p); o["v12_pocket"] = []
    codes = list(p.V12_FINDS)
    for i in range(18):
        p.v12_pocket_add(codes[i % len(codes)])
    assert len(o["v12_pocket"]) == 12
    for code in codes:
        ready(p); assert p.v12_inspect_start(code, fresh=True); p.draw()
    # Cleanly clears on drag/sign/focus/hide
    for trig in ("held", "sign", "focus", "hidden"):
        ready(p); p.v12_inspect_start("kabuk", fresh=True)
        if trig == "held": p.press(NS(x_root=p.x + 100, y_root=p.y + 100))
        elif trig == "sign": p.v8_post("onay", "a", "b", come=True); p.v8_sign_step(); p.v12_step(.033)
        elif trig == "focus": p.extras_pomodoro(); p.v12_step(.033)
        elif trig == "hidden": p.hidden = True; p.v12_step(.033)
        assert p.v12_inspect is None and p.v12_mouse_mode == "", trig
        p.hidden = False; p.v8_done(); p.extras_cancel_focus()

    # Visible in the existing status menu
    o["v12_trust"] = 52.4; o["v12_pocket"] = [{"k": k, "d": ""} for k in ("dugme", "vida", "dugme")]
    assert {"Seninle arası: alışıyor (52/100)", "Cebinde: 2 düğme, vida"} <= set(p.v6_status())
    o["v12_pocket"] = []; o["v12_trust"] = 10.0
    assert {"Seninle arası: çekiniyor (10/100)", "Cebinde: şimdilik bir şey yok"} <= set(p.v6_status())

    # 7. Corrupt / old save sanitization
    o["v12_trust"] = float("nan"); o["v12_trust_day"] = {"d": 123, "used": 99}
    o["v12_curio"] = {"d": "x", "spot": 99, "found": "no", "looks": -5}
    o["v12_pocket"] = [{"k": ["liste"], "d": "x"}, {"k": {}, "d": "x"}, {"k": "bad", "d": "x"}, {"k": "vida", "d": "2026-12-26"}] * 20
    o["v7_habits"] = {"spot": [0.0] * 10, "coffee": [0.0] * 24, "hour": -1, "last": "", "naps": 0, "toy": ""}
    p.v12_sanitize()
    assert o["v12_trust"] == 50.0 and o["v12_trust_day"] == {"d": "", "up": 0.0, "down": 0.0}
    assert o["v12_curio"]["spot"] == -1 and len(o["v12_pocket"]) == 12
    assert o["v7_habits"]["drink"] == "coffee"

print("v12: güven, fare ilişkisi, merak, alışkanlık değişimi, cepler OK")
