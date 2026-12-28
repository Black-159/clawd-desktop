"""Two screens with different floors: crossing, throwing, dragging, unplugging, home for the house."""
import random, time
from types import SimpleNamespace as NS
from test_total import app, spin
HOME, SIDE = (0, 0, 1920, 1020), (1920, 71, 3286, 791)
plugged = [[HOME, SIDE]]
rects, front, film = {}, [0], [False]
R = lambda l, t, r, b: NS(left=l, top=t, right=r, bottom=b)
over = dict(work_area=lambda: plugged[0][0], screens=lambda: list(plugged[0]), bounds=lambda h: rects.get(h), top_windows=lambda: list(rects), fullscreen=lambda h: film[0])
def ready(p, area=HOME, x=None):
    p.leave_perch(); p.v9_set(area); p.state, p.act, p.vx, p.vy, p.rot = "idle", None, 0, 0, 0
    p.x = p.xmax - 200 if x is None else x; p.y = p.ground; p.timer = 99; p.v9_leap = None
def run(p, until, limit=30, smooth=True):
    t, last = 0, (p.x, p.y)
    while not until():
        p.t += .016; p.step(.016); t += .016; assert t < limit, (p.state, p.x, p.y, p.vx)
        assert not smooth or abs(p.x - last[0]) < 75 and abs(p.y - last[1]) < 75, ("jump", last, p.x, p.y, p.state); last = (p.x, p.y)
def inside(p, a):
    g = p.step.__globals__; assert p.area == a and abs(p.ground - (a[3] - g["BODY_Y"] - g["FEET"])) < .01 and p.xmin - 1 <= p.x <= p.xmax + 1 and p.y <= p.ground, (p.area, p.x, p.y)

random.seed(5)
with app(**over) as (m, g, p, _):
    p.update_bounds(); assert p.v9_many and p.area == HOME
    CX, BY = g["CX"], g["BODY_Y"]
    # both ways, from anywhere, onto a floor at another height
    for start, goal in ((HOME, SIDE), (SIDE, HOME)) * 3:
        ready(p, start, None); p.x = random.uniform(p.xmin, p.xmax); assert p.v9_cross(); p.draw(); assert not p.on_ground()
        run(p, lambda: p.on_ground()); inside(p, goal); assert p.y == p.ground; p.draw()
    # he goes where the mouse is, not back and forth all the time
    ready(p); p.ptr = (2500, 400); p.v9_next = p.t + 5; assert not p.v9_pick(); p.v9_next = 0; assert p.v9_pick() and p.v9_leap["to"] == SIDE
    run(p, p.on_ground); inside(p, SIDE); assert not p.v9_pick(), "settles first"
    p.v9_next = p.t - 1; assert not p.v9_pick(), "the mouse is here: no hurry"; p.v9_next = p.t - 500; assert p.v9_pick(); run(p, p.on_ground); inside(p, HOME)
    ready(p); p.chase(); assert p.state == "cross"; run(p, lambda: p.state == "walk" and p.chasing); inside(p, SIDE)
    ready(p); p.v8_come = True; p.v8_walk_to_user(); assert p.state == "cross" and p.v8_come; run(p, p.on_ground); p.v8_walk_to_user(); inside(p, SIDE); assert not p.v8_come
    # thrown over the seam; below the other floor there is only a wall; slow = wall
    for area, vx, y, want in ((HOME, 1500, 400, SIDE), (SIDE, -1500, 400, HOME), (HOME, 1500, 1000, HOME), (HOME, -1500, 400, HOME), (SIDE, 1500, 300, SIDE), (HOME, 20, 400, HOME)):
        ready(p, area); p.x = p.xmax - 20 if vx > 0 else p.xmin + 20; p.y, p.state, p.vx, p.vy, p.glide_pending = y - BY, "fly", vx, 0, False
        run(p, p.on_ground); p.update_bounds(); assert p.area == want, (area, vx, y, p.area)
    # carried by hand
    ready(p); p.state, p.moved, p.off, p.hist, p.press_pos = "held", True, (CX, BY), [], (1800, 500)
    p.motion(NS(x_root=2600, y_root=500)); assert p.area == SIDE and p.x == 2600 - CX and p.y == 500 - BY
    p.motion(NS(x_root=2600, y_root=1000)); assert p.area == SIDE and p.y == p.ground
    p.motion(NS(x_root=900, y_root=1000)); assert p.area == HOME and p.y > 791 - BY - 60
    # windows and clouds of the screen he is on; the window takes him along
    rects.update({1: R(200, 500, 1200, 900), 2: R(2100, 400, 3000, 700)})
    ready(p); assert set(p.v7_places()) == {1}; ready(p, SIDE); assert set(p.v7_places()) == {2}
    for _ in range(9): p.v7_make_cloud(); assert SIDE[0] < p.v7_cloud[0] + CX < SIDE[2] and p.v7_cloud[2] < p.ground
    random.seed(1); p.options["ledges"] = True; p.candidate = 2; assert p.visit(); run(p, lambda: p.state == "walk"); assert p.perch == 2 or p.perch == p.V7_CLOUD
    p.perch = 2; p.v7_places(); p.update_bounds(); rects[2] = R(300, 450, 1100, 800); p.update_bounds(); assert p.perch == 2 and p.area == HOME and p.xmin <= p.x <= p.xmax and p.v7_seat_ok()
    rects.clear()
    # screen unplugged or resized while he is there
    ready(p, SIDE); plugged[0] = [HOME]; p.update_bounds(); inside(p, HOME); assert not p.v9_many and not p.v9_cross() and not p.v9_pick()
    plugged[0] = [HOME, SIDE]; ready(p, SIDE); plugged[0] = [HOME, (1920, 0, 3200, 680)]; p.update_bounds(); inside(p, (1920, 0, 3200, 680))
    ready(p, HOME); assert p.v9_cross(); plugged[0] = [HOME]; run(p, p.on_ground, smooth=False); p.update_bounds(); inside(p, HOME)
    # left, above, taskbar gap, three screens
    for other in ((-1280, 0, 0, 700), (200, -900, 1500, 0), (1980, 0, 3000, 900)):
        plugged[0] = [HOME, other]; ready(p, HOME); assert p.v9_cross(); run(p, p.on_ground); inside(p, other); assert p.v9_cross(); run(p, p.on_ground); inside(p, HOME)
    plugged[0] = [HOME, SIDE]
    # a film: he moves to the free screen, and hides only when there is none
    rects[7] = R(1920, 71, 3286, 839); film[0] = True
    ready(p, SIDE); assert not p.v9_must_hide(7) and p.area == HOME and p.state == "fly"; ready(p); assert not p.v9_must_hide(7)
    rects[7] = R(0, 0, 1920, 1080); assert not p.v9_must_hide(7) and p.area == SIDE and p.state == "fly"; run(p, p.on_ground); inside(p, SIDE)
    assert not p.v9_must_hide(7) and p.area == SIDE; p.v9_next = 0; p.ptr = (900, 500); p.v9_pick(); assert p.area == SIDE and p.state != "cross", "not in front of the film"
    ready(p); plugged[0] = [HOME]; assert p.v9_must_hide(7), "one screen: hides as before"; plugged[0] = [HOME, SIDE]
    film[0] = False; rects.clear()
    # the house is on the main screen: bed and night take him home
    p.options["house_enabled"] = True; ready(p, SIDE); p.house_check = 0; p.house_step(.01); p.house_bed_request = True; p.house_step(.01); assert p.state == "cross" and p.house_bed_request
    run(p, p.on_ground); p.house_step(.01); assert p.house_bed and p.area == HOME; p.house_get_up(); p.house_manual_bed = False
    ready(p, SIDE); assert p.ag_start_night_routine(manual=True) and p.state == "cross"; run(p, p.on_ground); assert p.ag_night_phase == "pajama" and p.area == HOME; p.ag_night_phase = ""
    ready(p, SIDE); p.state = "sleep"; p.ag_place_in_bed(); assert p.area == HOME
    ready(p, SIDE); assert SIDE[0] <= p.v7_note_place() <= SIDE[2]
    # every scene still plays over there
    for scene in list(p.V3_SCENES)[::4]:
        ready(p, SIDE); p.v3_play(scene, manual=True); [p.v3_step(.1) or p.draw() for _ in range(6)]; p.v3_scene and p.v3_end_scene(); assert p.area == SIDE and p.xmin - 200 < p.x < p.xmax + 200, scene
with app(live=True, stored={"v6_yard": True, "v5_done": ["kale"]}) as (m, g, p, _):  # an old save, one screen
    spin(p, 1.2); assert "yard" not in p.v6_windows
    assert "v6_yard" not in p.options and p.options["v5_done"] == ["kale"] and not p.v9_many and g["screens"]() == [g["work_area"]()] and g["monitors"]()
print("ikinci ekran: geçiş, fırlatma, taşıma, pencere, çıkarma, film, ev OK")
