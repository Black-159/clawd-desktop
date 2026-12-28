"""Clawd's own life: gestures, moods, needs, multi-day projects, Mini Codex trips."""
import random, time
from collections import Counter
from unittest.mock import patch
import sys
from test_total import app, spin, NS
PART = sys.argv[1] if len(sys.argv) > 1 else "hepsi"

with app() as (m, g, p, _):
    o = p.options
    o.update(buddy_enabled=True, pet_cat="Boncuk", weather=False, energy=80, joy=50, hunger=20)
    def ready():
        p.v3_end_scene() if p.v3_scene else None
        p.v5_bot_home(); p.state, p.act, p.perch, p.y = "idle", None, None, p.ground
        p.manual_end = p.caption_end = 0; p.buddy_scene = ""; p.v3_pair_cd = {}; p.ag_end_scene()
        p.world_menu_open = False
    if PART != "proje":
        # gestures: each draws, moves the picture, and never outlives its state
        for name in p.V5_GESTURES:
            ready(); p.v5_do_gesture(name); p.v5_gesture_t = p.V5_GESTURES[name] * .4
            assert p.v5_pose() and p.v3_should_redraw(); p.draw()
            for bad in range(40): p.v5_step(p.V5_GESTURES[name] / 30)
            assert not p.v5_gesture, name
        p.v5_do_gesture("hum"); p.state = "held"; p.v5_step(.01); assert not p.v5_gesture and p.v5_pose() == {}
        ready(); p.extras_pomodoro(); ready(); seen = set()
        for _ in range(60):
            p.v5_gesture_next = 0; p.v5_gesture = ""; p.v5_step(.01); seen.add(p.v5_gesture)
        assert seen <= {"look", "stretch", "scratch"}, seen
        p.extras_cancel_focus()

        # moods: tired → calm things, happy → lively things, never the same thing twice in four
        def mix(**kw):
            o.update(kw); p.v5_recent = []; out = [p.v5_choose_act() for _ in range(600)]
            assert all(a not in out[max(0, i - 3):i] for i, a in enumerate(out)); return Counter(out)
        tired, happy = mix(energy=10, joy=50), mix(energy=90, joy=95)
        assert tired["read"] + tired["coffee"] > 1.3 * (happy["read"] + happy["coffee"])
        assert happy["dance"] + happy["juggle"] > 2 * (tired["dance"] + tired["juggle"])

        # needs: he feeds himself and naps; nothing is demanded from the user
        ready(); o.update(hunger=90, energy=80); p.v5_snack_next = 0
        assert p.v5_pick() and p.act == "eat" and o["hunger"] == 60
        ready(); o.update(hunger=10, energy=10); p.v5_nap_next = 0
        assert p.v5_pick() and p.state == "sleep"
        ready(); o["energy"] = 80

        # Mini Codex: leaves, does two jobs, returns; never two of him; yields to the user, focus and scenes
        ready(); assert p.v5_bot_start(manual=True); jobs = set(); n = 0
        assert not p.ag_can_start_auto() and p.life_mirror("bot")[0] == "walk" and not p.world_bot_in_house()
        while p.v5_bot and n < 4000:
            p.state = "idle"; p.t += .05; n += 1; p.v5_bot_step(.05)
            if p.v5_bot: jobs.add(p.v5_bot["job"])
        assert p.v5_bot is None and len(jobs - {""}) == 2, (n, jobs)
        for stop in (lambda: p.extras_pomodoro(), lambda: p.buddy_play("hot"), lambda: p.ag_start_scene("car", manual=True)):
            ready(); assert p.v5_bot_start(); stop(); p.v5_bot_step(.05); assert p.v5_bot is None; p.extras_cancel_focus()
        ready(); o["buddy_enabled"] = False; assert not p.v5_bot_start(); o["buddy_enabled"] = True
        ready(); o["v5_bot_roam"] = False; p.v5_bot_next = 0; p.v5_bot_step(.05); assert p.v5_bot is None; o["v5_bot_roam"] = True
    if PART != "davranis":
        # a project: six parts over at least two days, then remembered; survives a restart mid-way
        o["v5_project"] = {}; o["v5_done"] = []; day = ["2026-12-24"]
        with patch.object(p, "v3_today", side_effect=lambda: day[0]):
            def session(manual=True):
                ready(); assert p.v3_play("v5_project", manual=manual)
                n = [0]
                while p.v3_scene: p.v3_step(.05); p.t += .05; n[0] += 1; n[0] % 20 or p.draw()
            for _ in range(5): session()
            assert o["v5_project"]["n"] == 3 and "3/6" in p.v5_project_status(), o["v5_project"]
            first = o["v5_project"]["k"]; day[0] = "2026-12-25"
            for _ in range(3): session()
            assert o["v5_project"] == {} and o["v5_done"] == [first]
            assert any("projesini bitirdi" in x["t"] for x in o["cl_memories"])
            for i in range(40):
                day[0] = f"d{i}"; session()
            done = o["v5_done"]; assert len(done) >= 6 and all(a != b for a, b in zip(done, done[1:]))
            # interrupted before the part is added: nothing is lost or gained
            before = dict(o["v5_project"]); day[0] = "x"; ready(); p.v3_play("v5_project", manual=True)
            p.v3_step(.05); p.press(NS(x_root=p.x + 150, y_root=p.y + 270)); p.release(NS(x_root=p.x + 150, y_root=p.y + 270))
            assert o["v5_project"] == before or not before
        assert p.v3_label("v5_project") and "v5" not in p.v3_label("v5_project")
        for bad in ({"k": "yok"}, {"k": "kale", "n": 9, "d": "", "c": 0}, {"k": "kale", "n": True, "d": 3}, {"k": []and 0}):
            o["v5_project"] = bad; o["v5_done"] = [1, "kale", None]; p.v5_init(); assert o["v5_project"] == {} and o["v5_done"] == ["kale"]


if PART != "proje":
    with app(live=True) as (m, g, p, _):
        spin(p, .3); p.state, p.act, p.y, p.buddy_scene = "idle", None, p.ground, ""
        p.ag_end_scene(); p.v5_bot_next = 1e9
        base = None
        for _ in range(6):
            p.state, p.act, p.y, p.buddy_scene = "idle", None, p.ground, ""
            assert p.v5_bot_start(); p.v5_bot_show(p.v5_bot); p.root.update(); assert p.v5_bot_window.winfo_viewable()
            p.v5_bot_home(); p.root.update(); assert not p.v5_bot_window.winfo_viewable()
            count = len(p.root.winfo_children()); base = base or count; assert count == base
print(PART, "canlı: jest, ruh hâli, ihtiyaç, proje, robot gezisi OK")
