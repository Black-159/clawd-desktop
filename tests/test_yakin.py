"""v7_: mouse, throws, windows and the cloud, unfinished work, habits, dreams, notes, talking less. All clocks are fake."""
import random, time
from datetime import datetime
from unittest.mock import patch
from test_total import app, spin, NS

real_local = time.localtime
wall = [datetime(2026, 12, 24, 15).timestamp()]
rects, order = {}, []
R = lambda l, t, r, b: NS(left=l, top=t, right=r, bottom=b)

with patch.object(time, "time", lambda: wall[0]), patch.object(time, "localtime", lambda s=None: real_local(wall[0] if s is None else s)), \
     app(bounds=lambda h: rects.get(h), top_windows=lambda: list(order)) as (m, g, p, _):
    o = p.options; o.update(buddy_enabled=True, pet_cat="Boncuk", weather=False, hunger=10, energy=80, joy=60)
    fortune = [k for k in ()]; said = []; tell = p.tell
    def spy(t, d=3):
        before = p.caption, p.caption_end; tell(t, d)
        if (p.caption, p.caption_end) != before: said.append(t)
    p.tell = spy
    def ready(x=500):
        if p.v3_scene: p.v3_end_scene()
        p.v5_bot_home(); p.v6_guest_end(); p.leave_perch(); p.update_bounds(); p.state, p.act, p.y, p.x, p.timer = "idle", None, p.ground, x, 99
        p.vx = p.vy = p.manual_end = p.caption_end = p.rot = p.dizzy = 0; p.v5_gesture = ""; p.ag_end_scene(); p.emote = None; p.chasing = False
        p.v7_flight = None; p.v7_woozy_until = p.v7_upset_until = p.v7_startle_next = p.v7_sniff_next = p.v7_pet_next = 0; p.v7_ptr = None; p.last_contact = -99
        p.v7_dream = None; p.v7_was_asleep = False; p.near_t = 0; said.clear()
    def mouse(points, dt=.03):
        for x, y in points:
            p.ptr = (p.x + g["CX"] + x, p.y + g["BODY_Y"] + y); p.t += dt; p.v7_mouse_step(dt)

    # 1. the mouse: a slow visitor is sniffed at, a wild one startles, stroking is loved
    ready(); mouse([(400, 0)] + [(400 - i * 5, 0) for i in range(60)] + [(100, 0)] * 40); assert p.v5_gesture == "sniff" and p.v5_side == 1; p.draw()
    ready(); mouse([(400 - i * 130, 0) for i in range(4)]); assert p.state == "fly" and p.vy < 0 and p.vx < 0, p.state
    ready(); xp = o["joy"]; mouse([(20 * (1 if i // 4 % 2 else -1) * (i % 4 - 1.5) / 1.5, 0) for i in range(60)]); assert p.v5_gesture == "purr" and o["joy"] > xp; p.draw()
    ready(); p.v7_chase_next = 0
    with patch.object(random, "random", lambda: .1): mouse([(300 + 40 * (i % 2), 0) for i in range(120)])
    assert p.chasing; ready()
    o["v7_mouse"] = False; mouse([(400 - i * 130, 0) for i in range(4)]); assert p.state == "idle"; o["v7_mouse"] = True
    ready(); p.extras_pomodoro(); ready(); mouse([(400 - i * 130, 0) for i in range(4)]); assert p.state == "idle", "never while studying"; p.extras_cancel_focus()

    # 2. thrown at a wall: bump, stars, a wobbly walk; three clicks to be forgiven; a soft landing earns thanks
    ready(p.xmax - 40); p.v7_released(2500); p.state, p.vx, p.vy, p.y = "fly", 2500, -200, p.ground - 200
    seen = set(); p.ptr = (-900, -900)
    for _ in range(1200):
        p.t += .02; p.step(.02); p.v7_throw_step(.02); seen.add(("woozy" if p.v7_woozy_until else p.state)); _ % 25 or p.draw()
        if p.v7_flight is None and not p.v7_woozy_until and "woozy" in seen: break
    assert "woozy" in seen and p.v7_woozy_until == 0 and p.v5_gesture == "shake" and "Dünya hâlâ dönüyor…" in said, seen
    ready(); p.v7_upset()
    def click():
        p.y = p.ground; p.press(NS(x_root=600, y_root=700)); p.release(NS(x_root=600, y_root=700))
    click(); assert p.v5_gesture == "huff" and p.v7_upset_until; click(); click(); assert not p.v7_upset_until and any("affettim" in t for t in said)
    ready(); p.press(NS(x_root=600, y_root=700)); p.t += 1; p.motion(NS(x_root=640, y_root=700)); p.hist = [(0, 640, 700)]; p.release(NS(x_root=640, y_root=700)); assert p.v7_thanks
    p.state, p.y = "idle", p.ground; p.v7_throw_step(.02); assert not p.v7_thanks and p.happy > 1
    ready(); p.throws = []; p.v7_upset(); assert "dusus" in o["v7_day"]["e"]

    # 3. high places: any visible window, only its uncovered piece, a cloud when there is none
    ready(); rects.update({1: R(100, 300, 500, 700), 2: R(300, 200, 1200, 600), 3: R(0, 0, 1280, 800), 4: R(200, 400, 900, 780)}); order[:] = [1, 2, 3, 4]
    segs = p.v7_places(); assert set(segs) == {1, 2}, segs  # 3 is maximised, 4 is behind it
    rects[5] = R(150, 100, 700, 650); order[:] = [5, 2, 3]; segs = p.v7_places(); assert segs[2][0] + g["CX"] > 700 and p.ledge(2)[0] == segs[2][0]
    order[:] = [1, 2]; p.candidate = 1; goals = {p.v7_place() for _ in range(300)}; assert goals == {1, 2, p.V7_CLOUD}
    order[:] = [3]; p.candidate = 3; assert {p.v7_place() for _ in range(40)} == {p.V7_CLOUD}
    ready(); p.last_walk = p.v6_window_next = -1; p.v5_project_next = p.t + 999; assert p.v6_pick() and p.state == "visit" and p.perch == p.V7_CLOUD
    while p.state == "visit": p.t += .05; p.step(.05); p.draw()
    assert p.y < 500 and p.on_ground(); y = p.y
    for _ in range(80):
        p.t += .4; p.update_bounds(); p.v7_step(.05); p.state = "idle"; p.v6_perch_until = p.t + 30; p.v6_pick(); p.step(.05); p.draw()
    assert p.perch and abs(p.y - y) < 2; p.near_t = 6; p.v7_seat_step(); assert not p.perch and p.state == "fly", "gives the corner back"
    ready(); order[:] = [2]; p.v7_places(); p.perch = 2; p.update_bounds(); assert p.v7_seat_ok(); rects[9] = R(200, 100, 1280, 700); order[:] = [9, 2]; assert not p.v7_seat_ok()
    ready(); order[:] = []; p.candidate = None; assert p.visit(True) and p.perch == p.V7_CLOUD; ready()

    # 4. bad days at work: too tired, or it falls apart; the next session picks it up
    def project(turn, buddy=True):
        ready(); o["buddy_enabled"] = buddy; m["Clawd"].v7_fortune = lambda self, row: turn
        assert p.v3_play("v5_project"); n = 0
        while p.v3_scene: p.v3_step(.05); p.t += .05; n += 1; n % 10 or p.draw()
    o["v5_project"] = {"k": "kale", "n": 2, "d": "", "c": 0}
    project("tired"); row = o["v5_project"]; assert row["n"] == 2 and row["w"] == 1 and p.state == "sleep" and "yarım" in p.v5_project_status()
    ready(); p.v5_opening(); assert p.v5_session[2] is False, "that was it for today"
    wall[0] += 86400; project("ok"); assert row["n"] == 3 and not row["w"] and said[0].startswith("Yarım")
    project("fail"); assert row["n"] == 4 and any("Mini Codex tuttu" in t for t in said)
    wall[0] += 86400; project("fail", False); assert row["n"] == 4 and row["w"] == 1; o["buddy_enabled"] = True
    row.update(n=5, w=0); wall[0] += 86400; project("fail"); assert row["n"] == 5, "the last part is his own"

    # 5. habits: a corner, a coffee hour, a toy; nothing of it is asked for
    ready(1000); o["v7_habits"] = {}; p.v7_init(); h = o["v7_habits"]; assert p.v7_spot() == -1 and "oluşuyor" in p.v7_habit_line()
    p.state = "sit"
    for _ in range(700): p.t += 1.01; p.v7_step(.05)
    spot = p.v7_spot(); assert spot >= 6 and "sağ" in p.v7_habit_line()
    ready(100); h["hour"] = -1
    with patch.object(random, "random", lambda: .01): assert p.v7_pick() and p.state == "walk" and p.dir == 1
    p.state = "idle"; assert p.v7_pick() and p.state == "sit"
    for _ in range(6): p.v7_learn("coffee")
    assert h["hour"] == real_local(wall[0]).tm_hour; ready(); assert p.v7_pick() and p.act == "coffee"; ready()
    with patch.object(random, "random", lambda: .9): assert not p.v7_pick(), "once a day"
    h["toy"], h["naps"] = "", 0
    for _ in range(4): ready(); p.state = "sleep"; p.v7_sleep_step(.05)
    assert h["toy"]

    # 6. dreams come from the day; a nightmare wakes him once
    for kind in ("kavga", "dusus", "misafir", "proje", "agac", "kurabiye", "uzay", "balik"):
        for x in (100, p.xmax):
            ready(x); p.state = "sleep"; p.v7_sleep_step(.05); p.v7_dream = {"k": kind, "t": 0.0}
            for t in (.2, 1, 3, 5): p.v7_dream["t"] = t; p.t += .3; p.draw()
    for toy in ("yildiz", "anahtar", "top", "yastik", "ejder", "ayi"): h["toy"] = toy; p.draw()
    o["v7_day"] = {"d": "", "e": []}; p.v7_happened("misafir"); assert "misafir" in p.v7_dream_pool(); wall[0] += 5 * 86400; assert "misafir" not in p.v7_dream_pool()
    ready(); p.state, p.following = "sleep", None; p.v7_sleep_step(.05); p.v7_dream = {"k": "kavga", "t": 5.99}; p.v7_sleep_step(.05); assert p.state == "idle"
    p.state = "sleep"; p.v7_sleep_step(.05); p.v7_dream = {"k": "kavga", "t": 5.99}; p.v7_sleep_step(.05); assert p.state == "sleep"

    # 7. fewer words: a budget, no repeats, but never silent towards the user
    def auto(text):
        said.clear(); p.v7_auto = True
        try: p.tell(text)
        finally: p.v7_auto = False
        return bool(said)
    ready(); p.t += 5000; assert auto("Bir!") and not auto("İki!") and p.emote; p.t += 41; assert auto("Üç") and not auto("Üç"); p.t += 60; assert not auto("Üç"); p.t += 1300; assert auto("Üç")
    p.last_contact = time.monotonic(); assert auto("Dört") and auto("Beş"); p.last_contact = -99
    p.v7_set_talk(0); p.t += 99; assert not auto("Altı"); p.v7_auto = True; p.v7_tell("Önemli"); p.v7_auto = False; assert said == ["Önemli"]
    p.v7_set_talk(2); assert auto("Yedi") and auto("Sekiz"); p.v7_set_talk(1); p.t += 99
    ready(); assert p.v3_play("v4_rocket"); p.v7_said.clear(); p.v7_spoke = p.t; said.clear()
    while p.v3_scene:
        p.v7_auto = True; p.v3_step(.05); p.v7_auto = False; p.t += .05
    assert said == ["Yumuşak iniş, görev başarılı!"], said
    menu = m["tk"].Menu(p.root, tearoff=0); p.v7_talk_refresh(menu); assert menu.index("end") == 2

    # damaged records fall back
    o.update(v7_talk=9, v7_habits={"spot": "x"}, v7_day={"d": 1}, v7_note={"k": 3}); p.v7_init()
    assert o["v7_talk"] == 1 and len(o["v7_habits"]["spot"]) == 10 and o["v7_day"] == {"d": "", "e": []} and o["v7_note"] == {}

# 8. notes: drawn, left on the floor, gone with a click, not there tomorrow
with app(live=True) as (m, g, p, _):
    o = p.options; o.update(pet_cat="Boncuk", v5_done=["kale"], house_enabled=False)
    p.state, p.y = "idle", p.ground; assert p.v7_leave_note(manual=True) and p.act == "paint"
    p.act, p.state, p.manual_end = None, "idle", 0; p.v7_note_step(); win = p.v6_windows["not"]; p.root.update()
    assert win[3] and win[0].winfo_viewable() and win[0].winfo_x() >= 20000 and win[0].winfo_y() + win[0].winfo_height() <= 20800
    for kind in ("calis", "gec", "proje", "misafir", "kedi", "biz", "cicek"): p.v7_note_draw(win[1], kind)
    p.v6_hide(); assert not win[3]; p.v7_note_step(); assert win[3]
    p.v7_note_taken(); p.root.update(); assert not win[0].winfo_viewable() and o["v7_note"]["k"] == ""; p.v7_note_step(); assert not win[3]
    o["v7_note"] = {"k": "biz", "d": "2020-01-01", "x": 20100}; p.v7_note_step(); assert not win[3]
    spin(p, 1.5)
print("yakın: fare, fırlatma, yüksekler, yarım iş, alışkanlık, rüya, not, az söz OK")
