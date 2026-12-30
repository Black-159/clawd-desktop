"""Dayanıklılık: sanal saatle saatlerce, rastgele olaylarla yaşar; takılma, eğik kalma ve artık pencere arar.  python test_uzun.py [seed]"""
import random, sys, time, traceback
from collections import Counter
from types import SimpleNamespace as NS
from test_total import app

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1; sys.argv = sys.argv[:1]
A, B = (20000, 20000, 21600, 20900), (21600, 20060, 22900, 20800)
rects = {10: NS(left=20300, top=20350, right=21000, bottom=20800), 11: NS(left=21700, top=20300, right=22300, bottom=20700)}
random.seed(seed); rnd = random.Random(seed)
class Clock:
    now = 1000.0; wall = time.time()
    def __getattr__(self, k): return getattr(time, k)
    def perf_counter(self): return self.now
    monotonic = perf_counter
    def time(self): return self.wall + self.now
ck = Clock(); hours = Counter(); seen = Counter(); errs = Counter()
hour = [9]
over = dict(work_area=lambda: A, screens=lambda: [A, B], bounds=lambda h: rects.get(h), top_windows=lambda: list(rects))
with app(live=True, stored={"level": 5, "pet_cat": "Boncuk"}, **over) as (m, g, p, _):
    g["time"] = ck; p.last = ck.now; p.next_poll = p.next_beat = ck.now
    p.root.report_callback_exception = lambda *a: errs.update(["".join(traceback.format_exception(*a))[-600:]])
    real_draw, drawn = p.draw, [0]
    def draw():  # her 6 çizimden biri gerçek; davranış aynı, süre kısa
        drawn[0] += 1
        if drawn[0] % 6 == 0: real_draw()
    p.draw = draw
    p.options.update(buddy_enabled=True, ledges=True, energy=80., joy=60., house_enabled=False)
    p.v14_hour = lambda: hour[0]
    p.root.winfo_pointerxy = lambda: ptr[0]
    ptr = [(20500, 20500)]; stuck = [None, 0.0]; tilt = 0.0; held = 0; wins = lambda k: bool(p.v6_windows.get(k) and p.v6_windows[k][3]) if hasattr(p, "v6_windows") else False
    end = time.perf_counter() + 48; n = 0
    while time.perf_counter() < end:
        n += 1; ck.now += .04
        p.tick_once()
        if n % 5 == 0: p.root.update()
        if n % 4000 == 0: hour[0] = rnd.choice((2, 7, 8, 13, 17, 18, 19, 20, 22, 23))
        if n % 250 == 0:  # kısa bekleyişlerle bütün yenileri sık sık dene
            for k in ("v15_gift_next", "v15_belly_next", "v15_story_at", "v11_bail_next", "v11_leave_next", "v12_mouse_next", "v12_curio_next", "v12_find_next", "v12_inspect_next", "v13_skate_next", "v13_wipe_next", "v14_rub_next", "v14_petcat_next", "v14_buddy_next", "v14_chase_next", "v6_window_next"):
                setattr(p, k, min(getattr(p, k), p.t + rnd.uniform(0, 12)))
            p.options["energy"] = max(p.options["energy"], 30.); p.options["v12_trust"] = rnd.choice((10., 50., 90.)) if rnd.random() < .1 else p.options["v12_trust"]
            ev = rnd.random()
            if ev < .07: p.press(NS(x_root=int(p.x + 100), y_root=int(p.y + 100), x=100, y=100)); held = n + 30
            elif ev < .12: p.v8_post("onay", "a", "b", come=True)
            elif ev < .16: p.v8_done()
            elif ev < .19: p.extras_pomodoro()
            elif ev < .24: p.extras_focus and p.extras_cancel_focus()
            elif ev < .40: ptr[0] = (rnd.randint(20000, 22800), rnd.randint(20100, 20850))
            elif ev < .44 and p.perch: seen["lost"] += 1; p.v10_lost_seat(p.perch)
            elif ev < .50 and p.v7_free() and not p.perch and p.area == A: p.perch = 10; p.v7_places(); p.update_bounds(); p.x = p.xmin + 60; p.y = p.ground; p.v6_perch_until = p.t + 25
            elif ev < .53 and p.v7_free(): p.state, p.timer, p.act = "sleep", 20, None
            elif ev < .60 and p.v7_free() and not p.perch: p.start_act(rnd.choice(("read", "coffee")))
        if n % 1500 == 0 and p.ag_night_phase: p.ag_on_manual_wake()
        if n % 700 == 0 and p.state == "sleep" and not p.ag_night_phase: p.state, p.timer = "idle", 2; p.poke()
        if n % 900 == 0 and p.v7_free() and not p.perch:
            k = rnd.random()
            if k < .3: p.v14_chase_start()
            elif k < .5: p.v14_start_buddy_sit()
            elif k < .6: p.v14_start_petcat(1)
            elif k < .8: p.state, p.speed, p.timer, p.dir = "walk", 160, 1.5, rnd.choice((-1, 1))
            else: p.state, p.speed, p.timer, p.dir = "walk", 80, 9, rnd.choice((-1, 1))
        if held and n >= held:
            held = 0; p.release(NS(x_root=int(p.x + 100), y_root=int(p.y + 100), x=100, y=100))
        if p.extras_focus and n % 2500 == 0: p.extras_cancel_focus()
        if p.v8_sign and n % 2500 == 0: p.v8_done()
        s = p.state; hours[s] += 1
        for k, v in (("hediye", p.v15_gift), ("hikaye", p.v15_seq), ("karin", p.v5_gesture == "karin"), ("sakin", p.v15_work), ("skid", p.v11_skid), ("turn", p.v11_turn), ("left", p.v11_left), ("wait", p.v12_mouse_mode == "wait"), ("nap", p.v12_mouse_mode == "nap"), ("insp", p.v12_inspect), ("skate", p.v13_skate), ("wipe", p.v13_wipe), ("pose:" + p.v13_sleep_pose, p.v13_sleep_pose), ("desc:" + (p.v13_desc or {}).get("k", ""), p.v13_desc), ("chase", p.v10_show and p.v10_show["k"] == "catchase"), (("quiet:" + p.v14_quiet["k"]) if p.v14_quiet else "", p.v14_quiet), ("fener", p.v14_night_lantern()), ("golge", p.v14_evening_shadow_k())):
            if v: seen[k] += 1
        if s != stuck[0]: stuck = [s, p.t]
        limit = {"descend": 14, "hang": 5, "fly": 25, "cross": 30, "land": 5, "climb": 40, "approach": 40}.get(s, 1e9)
        assert p.t - stuck[1] < limit, ("takıldı", s, p.t - stuck[1], p.x, p.y, p.ground)
        tilt = tilt + .04 if s in ("idle", "sit") and p.on_ground() and abs(p.rot) > .02 and not p.total_on_stage() and not p.v7_woozy_until and not p.v11_skid else 0
        assert tilt < 6, ("eğik kaldı", p.rot, s)
        if n % 25 == 0:
            for k, on in (("esya", p.v11_left), ("hediye", p.v15_gift), ("kedi_kov", p.v10_show and p.v10_show["k"] == "catchase")):
                row = p.v6_windows.get(k) if hasattr(p, "v6_windows") else None
                if row and row[0].winfo_viewable() and not on:
                    seen["artik:" + k] += 1; assert seen["artik:" + k] < 4, ("pencere kaldı", k, s)
                elif not on: seen["artik:" + k] = 0
        assert -1 <= p.options["v12_trust"] <= 100 and len(p.options["v12_pocket"]) <= 12
    print(f"uzun {seed}: {n * .04 / 60:.0f} sanal dakika", dict(seen), dict(hours))
    assert not errs, errs.most_common(3)
