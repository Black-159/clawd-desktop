"""v13_: sleep poses (front/back/curl/perch, bed unchanged), voluntary perch descent (rope/umbrella/slide, v10_lost_seat unchanged), skateboard + wobble, window-edge wipe."""
import random
from types import SimpleNamespace as NS
from test_total import app

HOME = (0, 0, 1920, 1020)
rects = {}
R = lambda l, t, r, b: NS(left=l, top=t, right=r, bottom=b)

def ready(p, x=700):
    p.v10_end(); p.v10_plan = None; p.leave_perch(); p.v9_set(HOME)
    p.v11_clear(); p.v12_clear(); p.v13_clear(); p.ag_on_manual_wake()
    p.state, p.act, p.vx, p.vy, p.rot, p.chasing = "idle", None, 0, 0, 0, False
    p.x, p.y, p.timer = x, p.ground, 99; p.dir = 1; p.house_bed = False
    p.v5_gesture = ""; p.v5_bot = None; p.v8_sign = None; p.manual_end = 0; p.v7_upset_until = 0
    p.v3_scene and p.v3_end_scene(); p.ag_scene and p.ag_end_scene(); p.world_scene and p.world_end_scene()
    p.buddy_scene = ""; p.v7_flight = None; p.v7_woozy_until = 0; p.ptr = (-900, -900); p.near_t = 0
    p.v13_sleep_pose = ""

def tick(p, seconds=None, until=None, limit=25, draw=3):
    t, n = 0.0, 0
    while (t < seconds) if until is None else not until():
        p.t += .033; t += .033; n += 1
        p.step(.033); p.v5_step(.033); p.v10_step(.033); p.v11_step(.033); p.v12_step(.033); p.v13_step(.033)
        if n % draw == 0:
            p.v5_pose(); p.draw()
        assert t < limit, (p.state, p.y, p.ground, p.v13_desc, p.v13_wipe, p.v13_skate)

random.seed(13)
over = dict(work_area=lambda: HOME, screens=lambda: [HOME], bounds=lambda h: rects.get(h), top_windows=lambda: list(rects))
with app(**over) as (m, g, p, _):
    o = p.options
    o.update(buddy_enabled=False, pet_cat="", house_enabled=False, energy=80., joy=50., level=1, ledges=True)
    p.update_bounds(); p.v10_clumsy_next = 1e9; p.v5_gesture_next = 1e9

    # 1. Sleep poses: front, back, curl on desktop; perch on window; house bed stays untouched
    seen = set()
    for _ in range(30):
        ready(p); p.state = "sleep"; p.v13_step(.033); seen.add(p.v13_sleep_pose); p.draw()
    assert seen == {"front", "back", "curl"}, seen
    # House bed sleep keeps normal sleep (v13_sleep_pose == "")
    ready(p); p.house_bed = True; p.state = "sleep"; p.v13_step(.033); assert p.v13_sleep_pose == ""; p.draw(); p.house_bed = False
    # Window perch sleep -> one leg dangles ("perch")
    rects[10] = R(300, 320, 1000, 760)
    ready(p); p.perch = 10; p.v7_places(); p.update_bounds(); p.y = p.ground; p.state = "sleep"; p.v13_step(.033)
    assert p.v13_sleep_pose == "perch"; p.draw()

    # 2. Voluntary descent from window: rope, umbrella, slide; v10_lost_seat unchanged
    for kind in ("rope", "umbrella", "slide"):
        ready(p); p.perch = 10; p.v7_places(); p.update_bounds(); p.x = 500; p.y = p.ground
        assert p.v13_descend(force_kind=kind)
        assert p.state == "descend" and p.v13_desc["k"] == kind and p.perch is None
        tick(p, until=lambda: p.state != "descend", limit=15, draw=2)
        assert p.on_ground() and p.v13_desc is None and p.rot == 0.0 and p.xmin <= p.x <= p.xmax
    # Window closed still uses v10_lost_seat -> state == "hang"
    ready(p); p.perch = 10; p.v7_places(); p.update_bounds(); p.x = 500; p.y = p.ground
    del rects[10]; p.update_bounds()
    assert p.state == "hang" and p.v13_desc is None
    rects[10] = R(300, 320, 1000, 760)

    # 3. Skateboard on long walk + rare balance wobble
    ready(p, 500)
    p.state, p.speed, p.dir, p.timer = "walk", 60, 1, 5.0
    p.v13_skate_next = 0; p.v11_walk_t = 0.1
    real_rnd = random.random; random.random = lambda: 0.0
    p.v13_step(.033)
    assert p.v13_skate is not None and p.speed >= 95
    p.v13_skate["t"] = 1.2
    p.v13_step(.033)  # triggers wobble
    random.random = real_rnd
    assert p.v13_skate["wobbled"] and p.v13_skate["wobble"] > 0
    pose_wob = p.v5_pose(); assert abs(pose_wob.get("rot", 0)) >= 0 and "arms" in pose_wob
    p.draw()
    tick(p, until=lambda: p.v13_skate is None, limit=10, draw=2)
    assert p.rot == 0.0

    # 4. Window-edge wiping -> proud when finished
    ready(p); p.perch = 10; p.v7_places(); p.update_bounds(); p.x = 500; p.y = p.ground
    assert p.v13_wipe_start() and p.v13_wipe is not None and p.state == "sit"
    tick(p, until=lambda: p.v13_wipe and p.v13_wipe["proud"], limit=8, draw=2)
    assert p.v13_wipe["proud"] and p.happy > 0
    p.draw()
    tick(p, until=lambda: p.v13_wipe is None, limit=5, draw=2)
    assert p.state == "idle" and p.perch == 10

    # 5. Clean cancellation on drag, sign, focus, hide
    for trig in ("held", "sign", "focus", "hidden"):
        ready(p); p.perch = 10; p.v7_places(); p.update_bounds(); p.x = 500; p.y = p.ground
        p.v13_descend(force_kind="umbrella"); p.rot = 0.12
        if trig == "held": p.press(NS(x_root=p.x + 100, y_root=p.y + 100))
        elif trig == "sign": p.v8_post("onay", "a", "b", come=True); p.v8_sign_step(); p.v13_step(.033)
        elif trig == "focus": p.extras_pomodoro(); p.v13_step(.033)
        elif trig == "hidden": p.hidden = True; p.v13_step(.033)
        assert p.v13_desc is None and p.v13_skate is None and p.v13_wipe is None and p.rot == 0.0, trig
        p.hidden = False; p.v8_done(); p.extras_cancel_focus()

print("v13: uyku pozları, pencereden iniş, kaykay, pencere silme OK")
