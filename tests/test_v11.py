"""v11_: subtle body language, micro-transitions, idle breath <= 6-8 fps, unfinished walk/read/coffee."""
import random
from types import SimpleNamespace as NS
from test_total import app, spin

HOME, SIDE = (0, 0, 1920, 1020), (1920, 71, 3286, 791)

def ready(p, area=HOME, x=None):
    p.v10_end(); p.v10_plan = None; p.leave_perch(); p.v9_set(area)
    p.v11_clear(); p.state, p.act, p.vx, p.vy, p.rot, p.chasing = "idle", None, 0, 0, 0, False
    p.x = (p.xmin + p.xmax) / 2 if x is None else x; p.y = p.ground; p.timer = 99
    p.v5_gesture = ""; p.v5_bot = None; p.v8_sign = None; p.manual_end = 0; p.v7_upset_until = 0
    p.v3_scene and p.v3_end_scene(); p.ag_scene and p.ag_end_scene(); p.world_scene and p.world_end_scene()
    p.buddy_scene = ""; p.v7_flight = None; p.v7_woozy_until = 0; p.v11_was_sit = False; p.v11_facing = 1; p.dir = 1
    p.particles = []; p.blink = p.happy = p.dizzy = p.wave = p.squish = 0; p.emote = None; p.caption_end = 0
    p.cl_welcome_until = p.cl_broom_until = p.cl_sign_until = p.extras_cat_until = p.extras_tools = p.extras_study_until = 0
    p.v11_prev_state = "idle"; p.v11_prev_speed = 0.0; p.v11_prev_dir = 1; p.ptr = (-900, -900)

def tick(p, seconds=None, until=None, limit=40, draw=3):
    t, n = 0.0, 0
    while (t < seconds) if until is None else not until():
        p.t += .033; t += .033; n += 1
        p.step(.033); p.v5_step(.033); p.v10_step(.033); p.v11_step(.033)
        if n % draw == 0:
            p.v5_pose(); p.draw()
        assert t < limit, (p.state, p.v11_turn, p.v11_skid, p.v11_left, p.v10_plan)

random.seed(11)
over = dict(work_area=lambda: HOME, screens=lambda: [HOME, SIDE])
with app(**over) as (m, g, p, _):
    o = p.options
    o.update(buddy_enabled=False, pet_cat="", house_enabled=False, energy=80., joy=50., level=1)
    p.update_bounds(); p.v10_clumsy_next = 1e9; p.v5_gesture_next = 1e9; p.v11_bail_next = 1e9; p.v11_leave_next = 1e9

    # 1a. Eyes-first turn, then body
    ready(p)
    p.state, p.speed, p.dir, p.timer = "walk", 60, -1, 5.0
    p.v11_step(.033)
    assert p.v11_turn and p.v11_turn["to"] == -1
    pose1 = p.v5_pose()
    assert pose1["look"][0] < -0.5 and p.v11_walk_scale() < 0.5, pose1
    p.v11_step(.14)
    pose2 = p.v5_pose()
    assert pose2["look"][0] < -0.5 and pose2["rot"] < 0 and p.v11_walk_scale() == 1.0, pose2
    tick(p, until=lambda: p.v11_turn is None, limit=2)
    assert p.v11_facing == -1
    # Also merges with v10_gait (happy mood) without losing look
    o["joy"] = 90.0; p.dir = 1; p.v11_step(.033)
    merged = p.v5_pose()
    assert merged["look"][0] > 0.5 and "air" in merged, merged
    o["joy"] = 50.0

    # 1b. Sit/stand short transition
    ready(p)
    p.state = "sit"; p.v11_step(.033)
    assert p.v11_sit_t > 0
    k_mid = p.v11_sit_k(True)
    assert 0.0 < k_mid < 1.0, k_mid
    p.draw()
    tick(p, until=lambda: p.v11_sit_t == 0.0, limit=2)
    assert p.v11_sit_k(True) == 1.0
    p.state = "idle"; p.v11_step(.033)
    assert p.v11_sit_t > 0 and 0.0 < p.v11_sit_k(False) < 1.0
    tick(p, until=lambda: p.v11_sit_t == 0.0, limit=2)
    assert p.v11_sit_k(False) == 0.0

    # 1c. Skid-stop from running
    ready(p)
    p.state, p.speed, p.dir, p.timer = "walk", 150, 1, .1
    p.v11_step(.033); x0 = p.x
    p.timer = .01; tick(p, .05, draw=1)
    assert p.v11_skid and p.state == "idle"
    skid_pose = p.v5_pose()
    assert skid_pose["rot"] < 0 and skid_pose["sq"] > 0, skid_pose
    tick(p, until=lambda: p.v11_skid is None, limit=2)
    assert p.x > x0 and p.rot == 0.0 and p.xmin <= p.x <= p.xmax

    # 2. Idle breathing & weight shift: present, subtle, and <= 8 redraws/sec
    ready(p)
    p.v3_draw_sig = None; draws = 0; poses = []
    for _ in range(300):  # 10 seconds at 30 Hz
        p.t += 1 / 30.0
        p.v11_step(1 / 30.0)
        if p.v3_should_redraw():
            draws += 1
            poses.append(p.v5_pose())
            p.draw()
    fps = draws / 10.0
    assert 1.0 <= fps <= 8.0, f"unexpected idle fps: {fps}"
    assert any(abs(q.get("sq", 0)) > 0.01 for q in poses) and any(abs(q.get("rot", 0)) > 0.01 for q in poses)
    p.state = "held"; p.v11_step(.033); assert p.v5_pose() == {}

    # 3a. Walk abandonment
    ready(p)
    p.state, p.speed, p.dir, p.timer = "walk", 55, 1, 5.0
    p.v11_bail_next = 0; p.v11_walk_t = 1.0
    real_rnd = random.random; random.random = lambda: 0.0
    p.v11_step(.033)
    random.random = real_rnd
    assert p.state == "idle" and p.v5_gesture in ("shrug", "look")

    # 3b. Put down book/coffee and resume where left off
    for kind in ("read", "coffee"):
        ready(p)
        p.start_act(kind); p.act_t = 2.6; p.timer = 5.0; p.v11_leave_next = 0
        random.random = lambda: 0.0
        p.v11_step(.033)
        random.random = real_rnd
        assert p.v11_left and p.v11_left["kind"] == kind and p.state == "idle" and p.act is None
        saved_t = p.v11_left["act_t"]
        p.x = clamp_x = max(p.xmin, p.x - 160)
        p.v11_left["ready"] = p.t - 1
        assert p.v11_pick() and p.v10_plan
        tick(p, until=lambda: p.state == "act" and p.act == kind, limit=15)
        assert p.v11_left is None and p.act_t >= saved_t

    # 4. Clean cancellation on drag, sign, study focus, hidden
    for trigger in ("held", "sign", "focus", "hidden"):
        ready(p)
        p.start_act("read"); p.act_t = 2.5; p.timer = 5.0; p.v11_put_down()
        p.v11_skid = {"dir": 1, "vx": 120.0, "t": 0.1, "dur": 0.36, "puff": 0}; p.rot = -0.15
        if trigger == "held":
            p.press(NS(x_root=p.x + 100, y_root=p.y + 100))
        elif trigger == "sign":
            p.v8_post("onay", "a", "b", come=True); p.v8_sign_step(); p.v11_step(.033)
        elif trigger == "focus":
            p.extras_pomodoro(); p.v11_step(.033)
        elif trigger == "hidden":
            p.hidden = True; p.v11_step(.033)
        assert p.v11_left is None and p.v11_skid is None and p.v11_turn is None and p.rot == 0.0, trigger
        p.hidden = False; p.v8_done(); p.extras_cancel_focus()

# 5. Live window test for left-behind prop (off-screen)
off = (20000, 20000, 21280, 20800)
with app(live=True, work_area=lambda: off, screens=lambda: [off]) as (m, g, p, _):
    p.options.update(buddy_enabled=False, house_enabled=False); p.update_bounds(); p.v10_clumsy_next = 1e9
    spin(p, .3); base = len(p.root.winfo_children())
    p.state, p.y = "idle", p.ground; p.start_act("coffee"); p.act_t = 2.5; p.timer = 5.0
    assert p.v11_put_down()
    spin(p, .2)
    win = p.v6_windows["esya"][0]
    assert win.winfo_viewable() and win.winfo_y() + win.winfo_height() == off[3]
    p.hidden = True; p.v6_hide(); assert not win.winfo_viewable()
    p.hidden = False; p.v11_clear(); p.root.update(); assert not win.winfo_viewable()
    assert len(p.root.winfo_children()) <= base + 2

print("v11: ara hareketler, nefes/ağırlık, yarım kalan işler OK")
