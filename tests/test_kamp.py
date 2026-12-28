"""v10_: camp on the side screen, paper planes, films, window reactions, gaits and mishaps. Two pretend screens."""
import random, time
from types import SimpleNamespace as NS
from test_total import app, spin

# By day the robot may leave for the roof to charge, so the clock always starts at 20:30 here.
import time as _clock
_now, _local = _clock.localtime(), _clock.localtime
_shift = (20 - _now.tm_hour) * 3600 + (30 - _now.tm_min) * 60
_clock.localtime = lambda s=None: _local((_clock.time() if s is None else s) + _shift)
HOME, SIDE = (0, 0, 1920, 1020), (1920, 71, 3286, 791)
def world(home=HOME, side=SIDE):
    w = NS(plugged=[home, side], rects={}, film=[], alive=set())
    w.over = dict(work_area=lambda: w.plugged[0], screens=lambda: list(w.plugged), bounds=lambda h: w.rects.get(h), top_windows=lambda: list(w.rects), fullscreen=lambda h: bool(w.film))
    return w
def ready(p, area=None, x=None):
    p.v10_end(); p.v10_plan = None; p.leave_perch(); p.v9_set(area or p.step.__globals__["work_area"]()); p.state, p.act, p.vx, p.vy, p.rot, p.chasing = "idle", None, 0, 0, 0, False
    p.x = (p.xmin + p.xmax) / 2 if x is None else x; p.y = p.ground; p.timer = 99; p.v5_gesture = ""; p.v5_bot = None; p.v8_sign = None; p.manual_end = 0; p.v7_upset_until = 0; p.magic_star = None
    p.v3_scene and p.v3_end_scene(); p.ag_scene and p.ag_end_scene(); p.ag_on_manual_wake(); p.world_scene and p.world_end_scene(); p.buddy_scene = ""; p.v7_flight = None; p.v7_woozy_until = 0
def tick(p, seconds=None, until=None, limit=60, draw=4):
    t, n = 0, 0
    while (t < seconds) if until is None else not until():
        p.t += .033; t += .033; n += 1; p.step(.033); p.v5_bot_step(.033); p.v10_step(.033)
        if n % draw == 0: p.v5_pose(); p.draw()
        assert t < limit, (p.state, p.v10_show, p.v10_plan, p.v10_camp, p.v5_bot)

random.seed(3); w = world()
with app(**w.over) as (m, g, p, _):
    p.options.update(buddy_enabled=True, pet_cat="", house_enabled=False, energy=80., joy=50., level=1); p.update_bounds(); p.v10_clumsy_next = 1e9; p.v5_bot_next = 1e9; p.v5_gesture_next = 1e9; w.film.clear()
    CX = g["CX"]
    # 1. suitcase, tent, stay, pack, home
    ready(p); p.v10_camp_next = 0; p.ptr = (900, 500); real = random.random; random.random = lambda: .1; assert p.v10_leave(None) and p.v10_bag and p.state == "cross"; random.random = real
    tick(p, until=lambda: p.v10_show); assert p.area == SIDE and p.v10_show["k"] == "camp" and p.total_on_stage() and not p.v10_bag
    tick(p, until=lambda: not p.v10_show); camp = p.v10_camp; assert camp["phase"] == "stay" and camp["n"] == 4 and SIDE[0] <= camp["x"] <= SIDE[2] - 212
    assert camp["x"] >= p.x + CX or camp["x"] + 212 <= p.x + CX, "the tent stands beside him, not on him"
    p.v9_next = 0; assert not p.v9_pick(), "no moving while the tent stands"
    for _ in range(40): ready(p, SIDE); p.pick_action(); assert p.v10_camp is camp and p.state != "cross"
    ready(p, SIDE); camp["until"] = p.t - 1; assert p.v10_pick(); tick(p, until=lambda: p.v10_show and p.v10_show["k"] == "pack"); tick(p, until=lambda: p.state == "cross"); assert not p.v10_camp and p.v10_bag; tick(p, until=p.on_ground); assert p.area == HOME
    p.v10_camp_here(); tick(p, 2); p.state = "held"; tick(p, .1); assert not p.v10_show and p.v10_camp["n"] == 4; p.v10_camp["area"] = SIDE; ready(p); tick(p, 18); assert not p.v10_camp, "an empty camp is folded away"
    ready(p, SIDE); p.v10_camp_here(); w.plugged.pop(); p.update_bounds(); p.v10_end(); tick(p, 1.2); assert not p.v10_camp and p.area == HOME; w.plugged.append(SIDE); p.update_bounds()
    # 2. paper planes: over, four flights, back; also when he is picked up or walks away
    p.options["ag_scenes_auto"] = p.options["v5_bot_roam"] = p.options["life_enabled"] = True; p.extras_cat_until = 0
    for area, other in ((HOME, SIDE), (SIDE, HOME)):
        ready(p, area); before = p.options["v6_rel"]["bot"]; assert p.v10_plane_start(), (p.v5_bot_free(), p.ag_can_start_auto(), p.v10_calm())
        tick(p, until=lambda: p.v5_bot["far"]["step"] == "wait"); assert other[0] < p.v5_bot["x"] < other[2] and p.v5_bot["y"] == other[3]
        tick(p, until=lambda: p.v10_show); seen = set()
        def flying(): p.v10_show and seen.add(p.v10_show["beat"]); return not p.v10_show
        tick(p, until=flying); assert seen == {0, 1, 2, 3, 4} and p.options["v6_rel"]["bot"] > before
        tick(p, until=lambda: not p.v5_bot.get("far")); assert p.v5_bot["area"] == (area[0], area[2]); tick(p, until=lambda: not p.v5_bot)
    ready(p); assert p.v10_plane_start(); tick(p, until=lambda: p.v10_show); p.state, p.vy = "fly", 0; tick(p, .2); assert not p.v10_show and p.v5_bot["far"]["step"] == "back"; tick(p, until=lambda: not p.v5_bot)
    ready(p); assert p.v10_plane_start(); tick(p, until=lambda: p.v5_bot["far"]["step"] == "wait"); ready_bot = p.v5_bot; p.v9_set(SIDE); p.x = p.xmax - 300; p.y = p.ground; p.state = "sit"; tick(p, until=lambda: not p.v5_bot)
    ready(p); assert p.v10_plane_start(); tick(p, 1); p.v5_bot = None; tick(p, 1); p.v6_hurt("bot", "x", 5); assert not p.v10_plane_start(); p.options["v6_grudge"] = {}
    # 3. a film on the other screen
    ready(p, SIDE); w.film.append(1); w.rects[7] = NS(left=0, top=0, right=1920, bottom=1080); g["user32"].GetForegroundWindow; fg = p.v9_covered; p.v9_covered = lambda a: bool(w.film) and a == HOME
    for _ in range(12): p.v10_film_watch()
    assert p.v10_plan; tick(p, until=lambda: p.v10_show); assert p.v10_show["k"] == "film" and p.dir == -1 and p.v10_show["side"] == -1; p.follow_activity("sleep"); assert p.state == "sit", "no nap during the film"
    for mood in ("laugh", "scare", "wow", "nod"): p.v10_show.update(mood=mood, mt=0.0); tick(p, 1, draw=1)
    assert not p.v10_fast(); w.film.clear(); [p.v10_film_watch() for _ in range(5)]; tick(p, .1); assert not p.v10_show
    w.film.append(1); p.v10_film_begin(1); p.v10_show["long"] = 20; p.v10_show["next"] = 3; tick(p, until=lambda: not p.v10_show); w.film.clear(); p.v9_covered = fg; w.rects.clear()
    p.v10_film_begin(1); p.v8_post("onay", "a", "b", come=True); p.v8_sign_step(); tick(p, .1); assert not p.v10_show, "news comes first"; p.v8_done(); p.v8_come = False
    # 5. windows
    W = lambda l, t, r, b: NS(left=l, top=t, right=r, bottom=b)
    ready(p); w.rects.update({1: W(100, 100, 900, 700)}); p.v10_known = set(); p.v10_windows(1); assert p.v10_known == {1}; p.v10_new_next, p.v10_gone_next, p.v10_front = 0, 1e9, None
    w.rects[2] = W(700, 200, 1300, 800); p.v10_windows(2); assert p.v10_plan; tick(p, until=lambda: p.v5_gesture == "snoop"); assert min(abs(p.x + CX - 700), abs(p.x + CX - 1300)) < 90; p.v5_gesture_t = 1; p.draw()
    ready(p); p.v10_new_next = 0; w.rects[3] = W(0, 0, 1920, 1020); p.v10_front = None; p.v10_windows(3); assert not p.v10_plan, "nothing to look around"; w.rects[4] = W(2100, 200, 2800, 700); p.v10_front = None; p.v10_windows(4); assert not p.v10_plan, "other screen"
    ready(p); p.v10_known.add(999999999); p.v10_front = 999999999; p.v10_gone_next = 0; p.v10_windows(1); assert p.v5_gesture == "look" and 999999999 not in p.v10_known
    p.v10_known = set(range(5, 500)); p.v10_windows(1); assert len(p.v10_known) < 20
    p.options["ledges"] = True; ready(p); p.perch = 1; p.v7_segs = {}; p.update_bounds(); assert p.perch == 1; p.y = p.ground; top = p.y; del w.rects[1]; p.update_bounds(); assert p.state == "hang" and not p.perch and not p.on_ground()
    tick(p, .5, draw=1); assert p.y == top and p.state == "hang"; tick(p, until=p.on_ground); assert p.y == p.ground
    w.rects.clear()
    # 4. gaits
    o = p.options; paces = {}
    for energy, joy, upset, mood in ((10, 90, 0, "yorgun"), (90, 90, 0, "neşeli"), (90, 90, 1, "küs"), (90, 50, 0, "")):
        ready(p); p.happy = 0; o["energy"], o["joy"] = float(energy), float(joy); p.v7_upset_until = p.t + 99 if upset else 0; assert p.v10_mood() == mood; paces[mood] = p.v10_pace()
        p.state, p.speed, p.timer = "walk", 55, 9; assert bool(p.v10_gait()) == bool(mood); tick(p, 1, draw=1); p.speed = 200; assert not p.v10_gait()
    assert paces["yorgun"] < paces[""] < paces["neşeli"]
    ready(p); p.v7_upset_until = p.t + 99; p.state = "sit"; p.t += 7 - p.t % 7 + 2; assert p.v10_turned(); p.draw(); p.v5_do_gesture("huff"); assert not p.v10_turned(); p.v7_upset_until = 0; assert not p.v10_turned()
    # 6. mishaps, each played to the end; and dropped cleanly when he is grabbed
    o["energy"], o["joy"] = 80., 50.
    for start, kind in (("walk", "trip"), ("coffee", "spill"), ("hammer", "ouch")):
        for grab in (False, True):
            ready(p)
            if start == "walk": p.state, p.speed, p.timer, p.dir = "walk", 55, 99, random.choice((-1, 1))
            else: p.start_act(start); p.act_t, p.timer = 3, 99
            random.random = lambda: 0.0; p.v10_mishap(.03); random.random = real
            assert p.v10_show["k"] == kind and p.act is None and p.v10_clumsy_next > p.t + 400
            if grab: tick(p, .3); p.state = "held"; tick(p, .1); assert not p.v10_show and p.rot == 0
            else: tick(p, until=lambda: not p.v10_show, draw=1); assert p.rot == 0 and p.state == "idle" and p.xmin <= p.x <= p.xmax
    ready(p); p.perch = p.V7_CLOUD; p.start_act("coffee"); p.act_t = 3; random.random = lambda: 0.0; p.v10_mishap(.03); random.random = real; assert not p.v10_show, "not up there"
    # a manual scene or the study timer takes over
    ready(p); p.v10_start("spill", side=1); p.v3_play("v5_project", manual=True); tick(p, .1); assert not p.v10_show; ready(p); p.v10_start("spill", side=1); assert not p.ag_can_start_auto() and not p.v3_play("v5_project")
    random.seed(9); ready(p); p.options.update(level=2, energy=90., joy=60.); p.v10_clumsy_next = p.v10_camp_next = 0; p.v9_next = 0
    for i in range(700):  # a long free run: nothing sticks, nothing leaves the screen
        p.ptr = (900 if i // 100 % 2 else 2600, 500); p.t += random.random() * .05; tick(p, .4, draw=6)
        assert p.area[0] - 200 < p.x + CX < p.area[2] + 200 or p.state == "cross", (p.state, p.x, p.area)
w = world((20000, 20000, 21280, 20800), (21280, 20050, 22600, 20600))
with app(live=True, **w.over) as (m, g, p, _):  # real windows, off screen
    p.options.update(buddy_enabled=True, house_enabled=False); p.update_bounds(); p.v10_clumsy_next = 1e9; spin(p, .5); base = len(p.root.winfo_children())
    p.v10_camp_here(); p.v10_show["t"] = 6.5; spin(p, 1.2); win = p.v6_windows["kamp"][0]; assert win.winfo_viewable() and win.winfo_y() + win.winfo_height() == 20800 and (win.winfo_x() >= p.x + g["CX"] or win.winfo_x() + 212 <= p.x + g["CX"])
    p.hidden = True; p.v6_hide(); assert not win.winfo_viewable(); p.hidden = False; spin(p, .2); assert win.winfo_viewable()
    p.v10_camp["area"] = (1, 1, 2, 2); p.v10_second = 0; spin(p, .3); assert not win.winfo_viewable()
    ready(p, None, p.xmax - 250); p.v5_bot = {"x": 21490., "y": 20600, "area": (21280, 22600), "phase": "job", "plan": [], "t": 0.0, "job": "wave", "dir": 1, "say": "Buradayım, bak!", "frame": 0.0, "far": {"to": w.plugged[1], "home": w.plugged[0], "side": 1, "step": "wait", "t": 0.0}}
    p.v10_throw_begin(); p.v10_show["t"] = 1.9; xs = []
    for _ in range(12): spin(p, .12); xs.append(p.v6_windows["ucak"][0].winfo_x() if "ucak" in p.v6_windows else 0)
    assert p.v6_windows["ucak"][0].winfo_viewable() and xs[-1] > xs[3] > 20000, xs
    p.v10_end(); p.root.update(); assert not p.v6_windows["ucak"][0].winfo_viewable() and p.v5_bot["far"]["step"] == "back"; p.v5_bot_home(); assert len(p.root.winfo_children()) <= base + 3
print("kamp: taşınma, uçak, film, pencere, yürüyüş, sakarlık OK")
