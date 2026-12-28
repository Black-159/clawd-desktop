"""v14_: morning eye-rub, evening long shadow, night lantern walk, quiet cat-pet & Mini Codex sit (no speech bubbles), cat chase (only with cat)."""
import random, time
from datetime import datetime
from types import SimpleNamespace as NS
from unittest.mock import patch
from test_total import app, spin

HOME = (0, 0, 1920, 1020)
real_local = time.localtime
wall = [datetime(2026, 12, 26, 8, 0).timestamp()]

def ready(p, x=700):
    p.v10_end(); p.v10_plan = None; p.leave_perch(); p.v9_set(HOME)
    p.v11_clear(); p.v12_clear(); p.v13_clear(); p.v14_clear(); p.ag_on_manual_wake()
    p.ag_cat_return_home(); p.v5_bot_home()
    p.state, p.act, p.vx, p.vy, p.rot, p.chasing = "idle", None, 0, 0, 0, False
    p.x, p.y, p.timer = x, p.ground, 99; p.dir = 1; p.house_bed = False
    p.v5_gesture = ""; p.v8_sign = None; p.manual_end = 0; p.v7_upset_until = 0
    p.v3_scene and p.v3_end_scene(); p.ag_scene and p.ag_end_scene(); p.world_scene and p.world_end_scene()
    p.buddy_scene = ""; p.v7_flight = None; p.v7_woozy_until = 0; p.ptr = (-900, -900); p.near_t = 0
    p.caption = ""; p.caption_end = 0; p.emote = None

def tick(p, seconds=None, until=None, limit=25, draw=3):
    t, n = 0.0, 0
    while (t < seconds) if until is None else not until():
        p.t += .033; t += .033; n += 1
        p.step(.033); p.v5_step(.033); p.v10_step(.033); p.v11_step(.033); p.v12_step(.033); p.v13_step(.033); p.v14_step(.033)
        if n % draw == 0:
            p.v5_pose(); p.draw()
        assert t < limit, (p.state, p.v10_show, p.v14_quiet)

random.seed(14)
with patch.object(time, "time", lambda: wall[0]), patch.object(time, "localtime", lambda s=None: real_local(wall[0] if s is None else s)), \
     app(work_area=lambda: HOME, screens=lambda: [HOME]) as (m, g, p, _):
    o = p.options
    o.update(buddy_enabled=True, pet_cat="Boncuk", house_enabled=False, energy=80., joy=50., level=1)
    p.update_bounds(); p.v10_clumsy_next = 1e9; p.v5_gesture_next = 1e9; p.v5_bot_next = 1e9
    said = []; orig_tell = p.tell
    def spy(txt, d=3):
        said.append(txt); orig_tell(txt, d)
    p.tell = spy

    # 1a. Morning eye-rub (8:00)
    wall[0] = datetime(2026, 12, 26, 8, 0).timestamp()
    ready(p); p.v14_rub_next = 0; p.v14_step(.033)
    assert p.v5_gesture == "rub"
    pose_rub = p.v5_pose(); assert pose_rub.get("shut") and "arms" in pose_rub, pose_rub
    p.draw()
    # Not triggered at noon
    wall[0] = datetime(2026, 12, 26, 13, 0).timestamp()
    ready(p); p.v14_rub_next = 0; p.v14_step(.033)
    assert p.v5_gesture == ""

    # 1b. Evening long ground shadow (19:00)
    wall[0] = datetime(2026, 12, 26, 19, 0).timestamp()
    ready(p); assert p.v14_evening_shadow_k() == 1.0
    p.draw()
    ovals = [i for i in p.c.find_all() if p.c.type(i) == "oval"]
    assert len(ovals) >= 2, "expected evening shadow ovals"
    wall[0] = datetime(2026, 12, 26, 13, 0).timestamp()
    assert p.v14_evening_shadow_k() == 0.0

    # 1c. Night walk with small lantern (23:00)
    wall[0] = datetime(2026, 12, 26, 23, 0).timestamp()
    ready(p); p.state, p.speed, p.dir, p.timer = "walk", 60, 1, 5.0
    assert p.v14_night_lantern()
    pose_l = p.v5_pose(); assert pose_l["arms"][1] < 0, pose_l
    p.draw()
    wall[0] = datetime(2026, 12, 26, 13, 0).timestamp()
    assert not p.v14_night_lantern()

    # 2a. Quiet moment: pet passing cat (NO speech bubble!)
    ready(p, 700); said.clear()
    p.ag_cat_state = "roam"; p.ag_cat_x = p.x + g["CX"] + 30 - 36; p.ag_cat_y = HOME[3] - 58
    p.v14_petcat_next = 0; p.v14_step(.033)
    assert p.v14_quiet and p.v14_quiet["k"] == "petcat" and not said, (p.v14_quiet, said)
    assert p.ag_cat_pause_until > p.t; p.draw()
    tick(p, until=lambda: p.v14_quiet is None, limit=5)
    assert not said

    # 2b. Quiet moment: sit side-by-side with Mini Codex (NO speech bubble!)
    ready(p, 700); said.clear()
    assert p.v14_start_buddy_sit()
    assert p.v14_quiet and p.v14_quiet["k"] == "buddy" and p.state == "sit" and not said
    p.draw()
    p.v14_quiet["t"] = p.v14_quiet["dur"] + 1; p.v14_step(.033)
    assert p.v14_quiet is None and not said

    # 3. Cat chase: impossible without a cat; runs snatch -> run -> peace with cat; single-cat guard active
    ready(p); o["pet_cat"] = ""
    assert not p.v14_chase_start(), "never happens without a cat"
    o["pet_cat"] = "Boncuk"; ready(p, 500)
    before_rel = o["v6_rel"]["cat"]
    assert p.v14_chase_start()
    assert p.v10_show and p.v10_show["k"] == "catchase" and p.total_on_stage() and p.total_cat_on_stage() and not p.ag_can_start_auto()
    phases = set()
    def done_chase():
        if p.v10_show:
            phases.add(p.v10_show["phase"])
        return not p.v10_show
    tick(p, until=done_chase, limit=15, draw=2)
    assert phases == {"snatch", "run", "peace"} and o["v6_rel"]["cat"] > before_rel and p.rot == 0.0

    # 4. Clean cancellation on drag, sign, focus, hide
    for trig in ("held", "sign", "focus", "hidden"):
        ready(p, 500); assert p.v14_chase_start()
        tick(p, 1.5, draw=2)
        if trig == "held": p.press(NS(x_root=p.x + 100, y_root=p.y + 100)); p.v10_step(.033)
        elif trig == "sign": p.v8_post("onay", "a", "b", come=True); p.v8_sign_step(); p.v10_step(.033); p.v14_step(.033)
        elif trig == "focus": p.extras_pomodoro(); p.v10_step(.033); p.v14_step(.033)
        elif trig == "hidden": p.hidden = True; p.v10_step(.033); p.v14_step(.033)
        assert p.v10_show is None and p.v14_quiet is None and p.rot == 0.0, trig
        p.hidden = False; p.v8_done(); p.extras_cancel_focus()

# 5. Live window test for cat chase helper window (off-screen)
off = (20000, 20000, 21280, 20800)
with patch.object(time, "time", lambda: datetime(2026, 12, 26, 14, 0).timestamp()), \
     patch.object(time, "localtime", lambda s=None: real_local(datetime(2026, 12, 26, 14, 0).timestamp() if s is None else s)), \
     app(live=True, work_area=lambda: off, screens=lambda: [off]) as (m, g, p, _):
    p.options.update(buddy_enabled=False, pet_cat="Boncuk", house_enabled=False); p.update_bounds()
    p.v10_clumsy_next = 1e9; p.ag_on_manual_wake(); spin(p, .2); base = len(p.root.winfo_children())
    p.state, p.y = "idle", p.ground
    assert p.v14_chase_start()
    late = time.perf_counter() + 5
    while not ("kedi_kov" in p.v6_windows and p.v6_windows["kedi_kov"][0].winfo_viewable()): spin(p, .05); assert time.perf_counter() < late and p.v10_show
    spin(p, .1); win = p.v6_windows["kedi_kov"][0]
    assert win.winfo_viewable() and win.winfo_y() + win.winfo_height() == off[3]
    p.v10_end(); p.root.update(); assert not win.winfo_viewable()
    assert len(p.root.winfo_children()) <= base + 2

print("v14: ışık/saat, sessiz anlar, kedi kovalamacası OK")
