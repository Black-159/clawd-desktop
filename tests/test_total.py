"""Clawd Total regression on the CURRENT app (test_arcade/test_buddy execute old .part files instead).

python test_total.py [games|save|focus|stage|live] [Clawd.pyw]   - without a part, all of them run.
Isolated: temporary LOCALAPPDATA, no network, no real music/weather/window probing.
"""
from contextlib import contextmanager
from datetime import date, timedelta
import json
import os
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace as NS
import urllib.request
from unittest.mock import patch

WORK = Path(__file__).resolve().parent
PARTS = [a for a in sys.argv[1:] if not a.endswith(".pyw")]
APP = next((Path(a).resolve() for a in sys.argv[1:] if a.endswith(".pyw")), WORK.parent / "clawd" / "Clawd.pyw")


@contextmanager
def app(live=False, stored=None, home=None, **over):
    with TemporaryDirectory(dir=WORK, prefix="total_") as temp:
        folder = Path(home or temp)
        prefs = folder / "ClawdDesktop" / "clawd.json"
        if stored is not None:
            prefs.parent.mkdir(exist_ok=True)
            prefs.write_text(stored if isinstance(stored, str) else json.dumps(stored), encoding="utf8")
        with patch.dict(os.environ, LOCALAPPDATA=str(folder)), \
             patch.object(urllib.request, "urlopen", side_effect=OSError("network blocked")):
            m = runpy.run_path(str(APP))
            g = m["Clawd"].__init__.__globals__
            fakes = dict(work_area=lambda: (20000, 20000, 21280, 20800) if live else (0, 0, 1280, 800),
                         startup_on=lambda: False, music_worker=lambda _: None,
                         weather=lambda: (False, 22.0, 0), fullscreen=lambda _: False, bounds=lambda _: None,
                         idle_seconds=lambda: 0, battery_low=lambda: False, top_windows=lambda: [], HABER=folder / "haber")
            m["Clawd"].v8_watch_real, m["Clawd"].v8_watch_step = getattr(m["Clawd"], "v8_watch_step", None), lambda self, now: None  # test_fayda.py
            m["Clawd"].v7_fortune = lambda self, row: "ok"  # test_yakin.py covers the bad days
            with patch.dict(g, {**fakes, **over}), patch.object(m["Activity"], "poll", return_value=None):
                p = m["Clawd"](live=live)
                if not live:
                    p.root.withdraw()
                p.state, p.act, p.y, p.timer = "idle", None, p.ground, 99
                try:
                    yield m, g, p, prefs
                finally:
                    if not p.stop.is_set():
                        p.close_pet()


def key(game, name):
    game.key(NS(keysym=name))


def click(game, x, y):
    game.click(NS(x=x, y=y))


def step(game, n=1):
    for _ in range(n):
        if game.over or not game.win:
            return
        game.cancel_timer()
        game.tick()


def spin(p, seconds):
    """Wait on the real clock and on his own one, so a loaded PC only makes tests slower.

    Events go one at a time: root.update() never returns while a slow tick keeps the next one due.
    """
    start, t = time.perf_counter(), p.t
    while True:
        gone = time.perf_counter() - start
        if gone >= seconds and (p.t - t >= seconds * .9 or p.hidden or p.stop.is_set() or gone >= seconds * 6 + 1):
            break
        if not p.root.tk.dooneevent(2):
            time.sleep(.005)
    if not p.stop.is_set():
        p.root.update_idletasks()


# ------------------------------------------------------------------ games are gone; old saves that know them still open
def part_games():
    with app() as (m, g, p, _):
        assert "Arcade" not in g and "WorldGames" not in g
        assert not any(hasattr(p, n) for n in ("arcade", "world_games", "extras_game", "extras_start_game", "extras_rps"))
        def labels(menu):
            for i in range((menu.index("end") or 0) + 1):
                if menu.type(i) not in ("separator", "tearoff"):
                    yield menu.entrycget(i, "label")
                    if menu.type(i) == "cascade":
                        yield from labels(p.root.nametowidget(menu.entrycget(i, "menu")))
        assert not [l for l in labels(p.menu) if "oyunlar" in l.lower() or "Penaltı" in l or "Devre kurma" in l]
        assert not [l for l in labels(p.menu) if "laboratuvar" in l.lower() or "Direnç" in l]
        # every command and switch lives in exactly one place
        def leaves(menu, path=()):
            command = menu.cget("postcommand")
            if command:
                menu.tk.call(command)
            for i in range((-1 if menu.index("end") is None else menu.index("end")) + 1):
                kind = menu.type(i)
                if kind == "cascade":
                    yield from leaves(p.root.nametowidget(menu.entrycget(i, "menu")), path + (menu.entrycget(i, "label"),))
                elif kind in ("command", "checkbutton") and menu.entrycget(i, "state") != "disabled":
                    yield path, menu.entrycget(i, "label").strip("✓ ")
        names = [l for path, l in leaves(p.menu) if path[-1:] not in (("Ev boyutu",), ("Konuşma",))]
        assert len(names) == len(set(names)), sorted({l for l in names if names.count(l) > 1})
        tops = [i for i in range(p.menu.index("end") + 1) if p.menu.type(i) == "cascade"]
        assert len(tops) <= 9, "ana menü kalabalıklaşmasın"
        left = [n for n in dir(p) if any(w in n.lower() for w in ("arcade", "worldgame", "cl_lab", "resistor", "circuit"))]
        assert not left, left
        print("games: oyunlar, laboratuvar ve direnç testi kaldırıldı OK")


# ------------------------------------------------------------------ old and damaged saves
def part_save():
    today = time.strftime("%Y-%m-%d")
    yesterday = (date.today() - timedelta(days=1)).isoformat()  # the detailed log keeps two days by design
    good = {"friend_xp": 48, "spent_xp": 30, "furnishings": ["İkinci kat", "Balkon"], "pet_cat": "Boncuk",
            "furniture_positions": {"Koltuk": [30, 40]}, "hunger": 50, "size": 4, "birthday": "05-17",
            "friend_days": ["2026-12-20", "2026-12-21"], "garden": {"Domates": [2, "2026-12-20"]},
            "friend_memory": {yesterday: ["Kurabiye molası"]}, "focus_log": {"2026-12-21": 3}, "exams": ["2099-01-15"],
            "eski_bilinmeyen_alan": 7}
    with app(live=True, stored=good) as (m, g, p, prefs):
        for name in ("spent_xp", "furnishings", "pet_cat", "furniture_positions", "size", "birthday",
                     "focus_log", "exams"):
            assert p.options[name] == good[name], name
        assert p.options["friend_xp"] >= 48  # today's visit may add its daily point
        assert p.options["friend_memory"][yesterday] == ["Kurabiye molası"]
        assert p.options["friend_days"][:2] == good["friend_days"]
        assert abs(p.options["hunger"] - 50) < 1 and tuple(p.options["garden"]["Domates"]) == (2, "2026-12-20")
        xp = p.options["spent_xp"]
        p.extras_buy("Balkon", 10); assert p.options["spent_xp"] == xp, "no second purchase"
        assert not prefs.with_name("clawd.bozuk.json").exists()

    for text in ("{bozuk", "[1]", "\udcff".encode("utf8", "surrogatepass").decode("latin1")):
        with app(live=True, stored=text) as (m, g, p, prefs):
            p.save()
            assert prefs.with_name("clawd.bozuk.json").read_text(encoding="utf8") == text
            assert isinstance(json.loads(prefs.read_text(encoding="utf8")), dict)
    with TemporaryDirectory(dir=WORK, prefix="total_locked_") as home:
        folder = Path(home) / "ClawdDesktop"; folder.mkdir()
        (folder / "clawd.json").mkdir()  # unreadable: never replaced by defaults
        with app(live=True, home=home) as (m, g, p, prefs):
            assert p.save_blocked; p.save(); assert prefs.is_dir()

    junk = [None, True, -9, 3.5, "x", [], [1, None, [2]], {"a": 1}, {today: "x", "k": [3, None]}, [{"x": 1}, 3]]
    with app() as (_, _, p, _):
        names = [k for k, v in p.options.items() if k != "size"]
    broken = [{k: junk[(i + shift) % len(junk)] for i, k in enumerate(names)} for shift in range(len(junk))]
    broken += ['{"hunger":NaN,"energy":Infinity,"magic_seen":-Infinity}']
    for row in broken:
        with app(live=True, stored=row) as (m, g, p, prefs):
            menu = m["tk"].Menu(p.root)
            for _ in range(3):
                p.tick_once()
            for call in (p.draw, p.house_draw, p.extras_record_focus, p.cl_diary_due, p.v3_pick_dialogue,
                         p.friend_refresh, p.album_open, lambda: p.extras_garden("Domates"),
                         lambda: p.extras_calendar(today), lambda: p.progress_refresh(menu),
                         lambda: p.life_refresh(menu), lambda: p.cl_refresh(menu), lambda: p.extras_shop(menu)):
                call()
            p.save(); json.loads(prefs.read_text(encoding="utf8"))
    print("save: eski kayıt, bozuk/okunamayan dosya, alan alan çöp veri OK")


# ------------------------------------------------------------------ Pomodoro
def part_focus():
    with TemporaryDirectory(dir=WORK, prefix="total_home_") as home:
        with app(live=True, home=home) as (m, g, p, prefs):
            p.extras_pomodoro()
            p.extras_focus = ("Çalışma", time.monotonic() + 700)
            p.save()  # the minute save, then a crash: the time is already on disk
            assert abs(json.loads(prefs.read_text(encoding="utf8"))["focus_checkpoint"]["remaining"] - 700) <= 1
            assert p.options["focus_checkpoint"] == {}, "running focus is not shown as paused"
        with app(live=True, home=home) as (m, g, p, prefs):
            assert p.extras_focus is None and abs(p.extras_saved_focus()[1] - 700) <= 2
            p.extras_pause_focus(); assert abs(p.extras_focus[1] - time.monotonic() - 700) <= 3
            p.last = time.perf_counter() - 3600; before = p.extras_focus[1]  # the PC slept for an hour
            p.tick_once(); assert p.extras_focus[0] == "Çalışma" and p.extras_focus[1] - before > 3590
            books, log = p.options["life_books"], dict(p.options["focus_log"])
            p.extras_focus = ("Çalışma", time.monotonic() - 1)
            for _ in range(4):
                p.extras_step_pomodoro()
            day = date.today().isoformat()
            assert p.extras_focus[0] == "Mola" and p.options["focus_log"][day] == log.get(day, 0) + 1
            assert p.options["life_books"] == books + 1 and p.options["focus_growth"] == 1
            with patch.object(p, "bond", wraps=p.bond) as bond:
                p.extras_focus = ("Mola", time.monotonic() - 1)
                p.extras_step_pomodoro(); p.extras_step_pomodoro()
                assert bond.call_count == 1 and p.extras_focus[0] == "Çalışma"
            # automatic scenes stay away while focusing
            p.buddy_scene, p.manual_end, p.caption_end, p.buddy_idle_next = "", 0, 0, 0
            p.buddy_step(.01); assert p.buddy_scene == ""
            assert not p.ag_can_start_auto() and not p.v3_play("v3_mimic")
            p.extras_cancel_focus(); assert p.extras_saved_focus() is None
    print("focus: kapat/aç, çökme, uyku, tek ödül, öncelik OK")


# ------------------------------------------------------------------ one character per place, left house, menus
def part_stage():
    cat = "#806476"
    with app() as (m, g, p, _):
        def drawn():
            seen, block = [], p.block
            p.block = lambda x, y, a, b, c="": (seen.append(c), block(x, y, a, b, c))
            try:
                p.draw()
            finally:
                del p.block
            return cat in seen
        p.options.update(pet_cat="Boncuk", furnishings=["Mama kabı"])
        p.home_feed_cat(); p.act = None
        assert not drawn(), "fed at home, so no second cat on the desktop"
        p.extras_cat_until = 0
        assert p.v3_play("v3_cookie_theft", manual=True)
        p.ag_cat_next_roam = 0; p.ag_cat_step(.01); assert p.ag_cat_state == "home"
        assert not p.ag_cat_start_roam(manual=True) and not p.ag_cat_start_nap(manual=True)
        p.v3_end_scene(); assert p.ag_cat_start_roam(manual=True); p.ag_cat_return_home()

        p.house_set_size("big")
        for side in ("left", "right", "left"):
            p.v3_set_house_side(side); p.house_step(.01)
            x, y, *_ , rise, pad, scale = p.ag_house_metrics()
            assert p.house_position == (x + pad, y + rise) and (x < 100) == (side == "left")
            for hx, hy in ((60, 100), (20, 40)):  # click position follows the picture
                assert p.ag_house_event_coords(NS(x=hx + pad, y=hy + rise))[2:] == (hx, hy)
        p.state = "idle"; p.x = 600; p.house_bed_request = True; p.house_step(.01)
        assert p.house_bed and p.x < 100, "sleeps in the left house"
        p.toggle_sleep(); p.v3_set_house_side("right")

        # favourites are shown in Turkish and change behaviour
        for _ in range(3):
            p.v3_learn_pref("pet", "act", "v3_paint_duo"); p.v3_learn_pref("pet", "act", "v3_hide_seek")
            p.v3_learn_pref("pet", "act", "v3_hide_seek")
        said = {p.v3_pick_dialogue() for _ in range(80)}
        assert not any("v3_" in line for line in said) and any("saklambaç" in line for line in said)
        with patch.object(g["random"], "random", return_value=.1):
            assert p.v3_pref_bonus("pet", "play") > 0 and p.v3_pref_bonus("pet", "eat") == 0

        # menus: every game from one place, every switch reachable and in step everywhere
        def rows(menu):
            end = menu.index("end")
            return [] if end is None else [(i, menu.type(i), menu.entrycget(i, "label"))
                                           for i in range(end + 1) if menu.type(i) not in ("separator", "tearoff")]
        def child(menu, label):
            return p.root.nametowidget(menu.entrycget(next(i for i, _, l in rows(menu) if l == label), "menu"))
        settings = child(p.menu, "Ayarlar"); found = {l for _, _, l in rows(settings)}
        assert {"Müzikle dans et", "Müzikte sinyal dalgası göster", "Pencerelerde dolaş", "Tam ekranda gizlen",
                "50 dakikada bir mola hatırlat", "Yağmuru takip et · Open-Meteo", "VS Code tepkileri",
                "Windows açılınca başlat"} <= found
        assert p.options["v3_osc"] is False, "signal wave is off by default"
        for title, switches in p.TOTAL_SWITCHES:
            panel = child(settings, title)
            for name, label in switches:
                old = p.total_value(name)
                for want in (not old, old):
                    panel.invoke(next(i for i, _, l in rows(panel) if l == label))
                    assert p.total_value(name) is want and p.total_vars[name].get() is want, name
        p.options["buddy_enabled"] = False; p.total_sync(); assert p.total_vars["buddy_enabled"].get() is False
        p.options["buddy_enabled"] = True

        # automatic photos never push out real memories
        p.options["album"] = [dict(label="Gerçek anı", date="01.01.2026", pose=[])] + [
            dict(label="Clawd fotoğraf pozu", date="01.01.2026", pose=[]) for _ in range(29)]
        p.album_add("Yeni anı"); p.draw()
        assert len(p.options["album"]) == 30 and p.options["album"][0]["label"] == "Gerçek anı"
        print("stage: tek kedi, sol ev, öncelik, favoriler, menü ve ayarlar OK")


# ------------------------------------------------------------------ real windows, off screen
def part_live():
    with TemporaryDirectory(dir=WORK, prefix="total_live_") as home:
        full = [False]
        with app(live=True, home=home, fullscreen=lambda _: full[0]) as (m, g, p, prefs):
            spin(p, .6)
            assert p.house_window.winfo_viewable()
            p.options["furnishings"].append("Akvaryum")
            p.house_canvas.event_generate("<ButtonPress-1>", x=20, y=60)
            p.house_canvas.event_generate("<ButtonRelease-1>", x=20, y=60)
            full[0] = True; p.next_poll = 0; spin(p, .5)
            assert p.hidden and not p.house_window.winfo_viewable()
            full[0] = False; p.next_poll = 0; spin(p, .7)
            assert not p.hidden and p.house_window.winfo_viewable()
            # one bad frame must not freeze the pet
            with patch.object(p, "step", side_effect=RuntimeError("deneme")), \
                 patch.object(p.root, "report_callback_exception"):
                spin(p, .3)
            t = p.t; spin(p, 1.0); assert p.t > t
            assert p.ag_start_scene("movie", manual=True); spin(p, .3); p.ag_end_scene()
            # repeated opening leaves nothing behind
            menu = m["tk"].Menu(p.root, tearoff=0)
            def total():
                def walk(w):
                    return 1 + sum(walk(c) for c in w.winfo_children())
                return walk(p.root), len(p.root.tk.splitlist(p.root.tk.call("after", "info")))
            counts = []
            for _ in range(8):
                assert p.v5_bot_start() or True; p.v5_bot_home()
                p.life_refresh(menu); p.cl_refresh(menu); p.progress_refresh(menu); p.total_sync()
                p.root.update(); counts.append(total())
            assert counts[-1][0] == counts[1][0] and counts[-1][1] <= counts[1][1] + 1, counts
            p.options["friend_xp"] = 77; p.options["house_fish"] = 4
            p.root.tk.call(p.root.protocol("WM_DELETE_WINDOW")); assert p.stop.is_set()
        with app(live=True, home=home) as (m, g, p, prefs):
            assert p.options["friend_xp"] >= 77 and "Akvaryum" in p.options["furnishings"]
            assert not list(prefs.parent.glob("*.tmp"))
    print("live: pencereler, tam ekran, hata sonrası devam, kaydet/kapat/aç OK")


if __name__ == "__main__":
    for name in PARTS or ("games", "save", "focus", "stage", "live"):
        globals()["part_" + name]()
