"""Yaşam sistemi (life_) için hedefli testler.

Uygulama runpy ile yüklenir, Clawd(live=False) ve geçici LOCALAPPDATA kullanılır. Duvar saati,
monotonik saat, boşta kalma, rastgelelik ve tüm Windows sinyalleri taklit edilir; ağ yasaktır.
world_play / world_busy / world_game_open yalnız bu testte sahte nesneyle canlandırılır.
"""
import json
import os
from pathlib import Path
import random
import runpy
from tempfile import TemporaryDirectory
import time
import urllib.request
from unittest.mock import patch

WORK = Path(__file__).resolve().parent
APP = WORK.parent / "clawd" / "Clawd.pyw"
ACTIONS = {"idle", "read", "cook", "eat", "sleep", "play", "watch_fish", "charge", "rest", "invite", "walk"}
PLACES = {"desktop", "kitchen", "balcony", "aquarium", "bed", "garden", "roof", "table", "living"}


class Clock:
    def __init__(self, *moment):
        self.set(*moment)

    def set(self, *moment):
        self.now = time.mktime(tuple(moment) + (0,) * (6 - len(moment)) + (0, 0, -1))

    def __call__(self):
        return self.now


class Mono:
    def __init__(self):
        self.now = 10000.0

    def __call__(self):
        return self.now


class World:
    """Test double for the world_ side of the shared interface."""

    def __init__(self):
        self.calls, self.accept, self.busy_flag, self.game_flag, self.seen = [], True, False, False, set()
        self.times = []

    def play(self, event, event_id, *, manual=False):
        self.calls.append((event, event_id, manual))
        self.times.append(time.time())
        if not self.accept or event_id in self.seen:
            return False
        self.seen.add(event_id)
        return True

    def busy(self):
        return self.busy_flag

    def game(self):
        return self.game_flag

    def events(self):
        return [c[0] for c in self.calls]


def attach(p, world):
    p.world_play, p.world_busy, p.world_game_open = world.play, world.busy, world.game


def quiet(p, mono):
    p.state, p.act, p.y = "idle", None, p.ground
    p.manual_end = p.caption_end = 0
    p.last_contact = mono.now - 100
    p.life_contact = p.last_contact
    p.extras_focus = p.extras_game = None
    p.buddy_scene = p.ag_scene = p.ag_night_phase = ""
    p.cl_welcome_until = p.cl_broom_until = p.cl_sign_until = 0
    p.life_events_from = p.life_event_last = 0
    p.life_queue.clear()


def flush(p, clock, seconds=1):
    """Run the once-a-second event delivery for a few simulated seconds."""
    for _ in range(seconds):
        clock.now += 1
        p.life_tick_events(clock.now)


def exercise():
    m = runpy.run_path(str(APP))
    cls = m["Clawd"]
    g = cls.__init__.__globals__
    clock = Clock(2026, 12, 18, 14, 0)
    mono = Mono()
    idle = {"value": 0.0}
    area = (0, 0, 1100, 850)
    with patch.dict(g, startup_on=lambda: False, work_area=lambda: area, idle_seconds=lambda: idle["value"],
                    battery_low=lambda: False, music_worker=lambda _: None, fullscreen=lambda _: False,
                    bounds=lambda _: None), \
         patch.object(time, "time", clock), patch.object(time, "monotonic", mono):
        made = []

        def new(**options):
            p = cls(live=False)
            p.root.withdraw()
            p.options.update(options)
            p.life_sanitize()
            quiet(p, mono)
            made.append(p)
            return p

        # ---- Ortak arayüz ve şema ----
        p = new(pet_cat="Boncuk", furnishings=["İkinci kat", "Balkon", "Mutfak", "Üçüncü kat"])
        assert callable(p.life_snapshot) and callable(p.life_feed)
        assert callable(cls.world_play) and callable(cls.world_busy)
        p.life_think(clock.now)
        snap = p.life_snapshot()
        assert set(snap) >= {"enabled", "actors", "event", "event_id", "library_books", "solar"}
        assert snap["enabled"] is True and set(snap["actors"]) == {"pet", "bot", "cat"}
        for row in snap["actors"].values():
            assert row["action"] in ACTIONS and row["place"] in PLACES
        assert snap["event"] == "" and type(snap["event_id"]) is int and snap["library_books"] >= 0
        assert p.life_snapshot() is snap, "değişiklik yokken her karede yeniden üretilmez"
        json.dumps(snap)
        for actor in snap["actors"]:
            assert p.options["life_state"][actor]["why"], "her kararın okunabilir nedeni olmalı"

        # ---- Menü: üç karakterin faaliyeti ve nedeni, anahtarlar yalnız Ayarlar'da ----
        menu = m["tk"].Menu(p.root, tearoff=0)
        p.life_refresh(menu)
        labels = [menu.entrycget(i, "label") for i in range(menu.index("end") + 1) if menu.type(i) != "separator"]
        assert any(l.startswith("Clawd · ") for l in labels) and any(l.startswith("Mini Codex · ") for l in labels)
        assert any(l.startswith("Boncuk · ") for l in labels) and sum("Neden:" in l for l in labels) == 3
        assert "Bağımsız yaşam" not in labels and "Buzdolabından ver" not in labels

        # ---- Olay tek kez iletilir, kimlik monoton artar, yineleme yok ----
        world = World()
        attach(p, world)
        quiet(p, mono)
        assert p.life_emit("screenshot_pose") and not p.life_emit("screenshot_pose"), "kuyrukta tekrar yok"
        flush(p, clock)
        assert world.events() == ["screenshot_pose"] and p.life_event == "screenshot_pose"
        first_id = world.calls[0][1]
        assert p.life_snapshot()["event_id"] == first_id and p.life_snapshot()["event"] == "screenshot_pose"
        flush(p, clock, 5)
        assert len(world.calls) == 1, "kabul edilen olay yeniden çağrılmaz"
        assert not p.life_emit("screenshot_pose"), "tekrar bekleme süresi"
        clock.now += 16
        p.life_tick_events(clock.now)
        assert p.life_event == "" and p.life_snapshot()["event"] == ""

        # ---- Meşgul ve oyun açıkken çağrı yok; reddedilen olay ödül vermez ----
        quiet(p, mono)
        world.busy_flag = True
        p.options["friend_days"] = [f"2026-12-{d:02}" for d in range(1, 8)]
        p.life_natural(clock.now, p.life_context(clock.now))
        assert any(i["e"] == "art_gift" for i in p.life_queue)
        flush(p, clock, 50)
        assert len(world.calls) == 1, "world_busy iken çağrılmaz"
        world.busy_flag, world.accept = False, False
        flush(p, clock)
        assert world.events()[-1] == "art_gift" and p.life_event == ""
        assert p.options["life_art"] == 0 and "art_gift" not in p.options["life_last"]
        flush(p, clock, 30)
        assert len(world.calls) == 2, "reddedilen olay hemen tekrar denenmez"
        flush(p, clock, 40)
        assert len(world.calls) == 3 and world.events()[-1] == "art_gift"
        flush(p, clock, 200)
        assert len(world.calls) == 3 and not p.life_queue, "en fazla bir kez yeniden denenir"
        assert not p.life_emit("art_gift"), "sık tekrar denenmez"
        ids = [c[1] for c in world.calls]
        assert ids == sorted(ids) and len(set(ids)) == len(ids)
        world.accept = True
        p.life_retry.clear()
        p.life_natural(clock.now, p.life_context(clock.now))
        flush(p, clock, 50)
        assert p.options["life_art"] == 1 and p.options["life_art_mark"] == 1
        p.life_natural(clock.now + 7200, p.life_context(clock.now))
        assert not any(i["e"] == "art_gift" for i in p.life_queue), "aynı hediye tekrar verilmez"

        # ---- Ortak akşam yemeği: hazırlık → çağrı → sofra ----
        clock.set(2026, 12, 18, 18, 30)
        d = new(pet_cat="Boncuk", furnishings=["İkinci kat", "Balkon", "Mutfak"])
        dw = World()
        attach(d, dw)
        d.options["hunger"] = 60.0
        d.options["life_needs"]["cat"]["hunger"] = 50.0
        d.life_think(clock.now)
        routine = d.life_routine
        assert routine and routine["phase"] == "prep" and routine["cook"] == "bot"
        snap = d.life_snapshot()
        assert snap["actors"]["bot"] == {"action": "cook", "place": "kitchen"}
        assert snap["actors"]["pet"]["action"] != "cook" and snap["actors"]["cat"]["action"] != "cook"
        assert snap["actors"]["pet"] != snap["actors"]["bot"], "iki karakter aynı anda farklı şeyler yapar"
        assert d.options["life_dinner_day"] == "2026-12-18"
        clock.now += 91
        d.life_think(clock.now)
        assert d.life_routine["phase"] == "call"
        assert d.life_snapshot()["actors"]["bot"]["action"] == "invite"
        assert {d.life_snapshot()["actors"][a]["action"] for a in ("pet", "cat")} == {"walk"}
        flush(d, clock, 50)
        assert dw.events().count("dinner_call") == 1
        clock.now += 11
        d.life_think(clock.now)
        snap = d.life_snapshot()
        assert d.life_routine["phase"] == "table"
        assert all(snap["actors"][a] == {"action": "eat", "place": "table"} for a in ("pet", "bot", "cat"))
        hunger_before = d.options["hunger"]
        for _ in range(11):
            clock.now += 15
            d.life_think(clock.now)
        assert d.life_routine is None and d.options["hunger"] < hunger_before - 15
        assert d.life_need("cat", "hunger") < 50
        clock.now += 600
        d.life_think(clock.now)
        assert d.life_routine is None, "akşam yemeği günde bir kez"
        flush(d, clock, 100)
        assert dw.events().count("dinner_call") == 1

        # Alternatifler: robot kapalı, mutfak yok, ev yok
        solo = new(buddy_enabled=False, pet_cat="Tekir", furnishings=[])
        solo.life_think(clock.now)
        assert solo.life_routine["cook"] == "pet"
        assert solo.life_snapshot()["actors"]["pet"] == {"action": "cook", "place": "table"}
        assert "bot" not in solo.life_snapshot()["actors"]
        clock.now += 91
        solo.life_think(clock.now)
        assert any(i["e"] == "dinner_call" for i in solo.life_queue), "Clawd kediyi çağırır"
        alone = new(buddy_enabled=False, pet_cat="", house_enabled=False)
        alone.life_think(clock.now)
        assert alone.life_snapshot()["actors"] == {"pet": {"action": "cook", "place": "desktop"}}
        clock.now += 91
        alone.life_think(clock.now)
        assert not any(i["e"] == "dinner_call" for i in alone.life_queue), "çağıracak kimse yok"
        clock.now += 12
        alone.life_think(clock.now)
        assert alone.life_snapshot()["actors"]["pet"] == {"action": "eat", "place": "desktop"}

        # ---- Mekân alternatifleri ----
        bare = new(furnishings=[])
        places = bare.life_places()
        assert "balcony" not in places and "kitchen" not in places
        assert bare.life_where("balcony", places) == "garden" and bare.life_where("balcony", places, rainy=True) == "living"
        assert bare.life_where("kitchen", places) == "table"
        bare.options["house_enabled"] = False
        assert bare.life_places() == {"desktop": 0} and bare.life_where("aquarium", bare.life_places()) == "desktop"
        bare.life_think(clock.now)
        assert all(r["place"] == "desktop" for r in bare.life_snapshot()["actors"].values())

        # ---- İhtiyaç sınırları, kapalıyken üst sınır, saat geri alınması ----
        clock.set(2026, 12, 20, 10, 0)
        n = new(pet_cat="Boncuk")
        n.options["life_needs"]["bot"]["charge"] = 80.0
        n.options["life_needs"]["cat"]["hunger"] = 25.0
        n.options["life_saved_at"] = clock.now - 3 * 86400
        n.life_offline(clock.now)
        assert n.options["life_needs"]["bot"]["charge"] == 50.0, "kapalıyken en fazla 30 puan"
        assert n.options["life_needs"]["cat"]["hunger"] == 55.0
        assert n.options["life_saved_at"] == clock.now
        n.options["life_saved_at"] = clock.now + 7200
        n.life_sanitize()
        assert n.options["life_saved_at"] == 0.0
        before = dict(n.options["life_needs"]["bot"])
        n.life_offline(clock.now)
        assert n.options["life_needs"]["bot"] == before, "geri alınan saat ihtiyaçları değiştirmez"
        for actor in ("bot", "cat"):
            for key in n.options["life_needs"][actor]:
                n.life_add(actor, key, 500)
                assert n.options["life_needs"][actor][key] == 100.0
                n.life_add(actor, key, -500)
                assert n.options["life_needs"][actor][key] == 0.0
        energy = n.options["energy"]
        n.life_add("pet", "energy", -50)
        assert n.options["energy"] == energy, "Clawd'un enerjisi yalnız beat() içinde değişir"
        n.options["hunger"] = 50.0
        n.options["life_state"]["pet"] = {"action": "play", "place": "living", "until": clock.now + 999, "why": "x"}
        n.life_clock = clock.now - 60
        n.life_advance(clock.now)
        assert n.options["hunger"] == 50.0, "açlık iki kere değişmez"
        n.life_clock = clock.now - 86400
        n.life_advance(clock.now)
        assert all(0 <= v <= 100 for a in ("bot", "cat") for v in n.options["life_needs"][a].values())

        # ---- Zamanı hızlandırma: 4 saatlik gün, çeşitlilik ve olay sıklığı ----
        clock.set(2026, 12, 21, 9, 0)
        random.seed(7)
        s = new(pet_cat="Boncuk", furnishings=["İkinci kat", "Balkon", "Mutfak", "Çatı katı", "Üçüncü kat"],
                house_fish=2, friend_xp=30)
        sw = World()
        attach(s, sw)
        seen = {"pet": set(), "bot": set(), "cat": set()}
        different = 0
        for _ in range(4 * 3600 // 5):
            clock.now += 5
            mono.now += 5
            s.t += 5
            s.life_step(5)
            snap = s.life_snapshot()
            for actor, row in snap["actors"].items():
                seen[actor].add(row["action"])
            if snap["actors"]["pet"]["action"] != snap["actors"]["bot"]["action"]:
                different += 1
        assert all(len(actions) >= 3 for actions in seen.values()), seen
        assert different > 500
        events = sw.events()
        assert len(events) <= 4 * 3600 // 45, events
        for name in set(events):
            times = [t for e, t in zip(events, sw.times) if e == name]
            assert all(b - a >= cls.LIFE_COOLDOWN[name] for a, b in zip(times, times[1:])), name
        assert all(b - a >= 45 for a, b in zip(sw.times, sw.times[1:])), "olaylar arası en az 45 sn"
        assert "family_photo" in events and "aquarium_clean" in events and "solar_charge" in events, events
        assert s.options["life_photo"] == ["bot", "cat", "pet"]
        for actor in ("bot", "cat"):
            assert all(0 <= v <= 100 for v in s.options["life_needs"][actor].values())
        habits = s.options["life_habits"]
        assert habits and all(len(t) <= 24 for t in habits.values())

        # ---- Kaydet / aç, aile fotoğrafı ve ödüller tekrar verilmez ----
        g["HOME"].mkdir(parents=True, exist_ok=True)
        s.live = True
        s.save()
        s.live = False
        books, photo, last = s.options["life_books"], s.options["life_photo"], dict(s.options["life_last"])
        r = new()
        r.setup(True)
        r.live = False
        r.cl_init()
        r.life_init()
        assert r.options["life_photo"] == photo and r.options["life_books"] == books
        assert r.options["life_last"] == last and r.options["life_needs"]["bot"]
        r.life_natural(clock.now, r.life_context(clock.now))
        assert not any(i["e"] in ("family_photo", "aquarium_clean") for i in r.life_queue)
        stored = json.loads(g["PREFS"].read_text(encoding="utf8"))
        assert all(key.startswith("life_") for key in stored if key.startswith("life"))
        raw = json.dumps(stored)
        assert "Users" not in raw and "spotify" not in raw.lower(), "yol ve şarkı/pencere adı kaydedilmez"
        # Bozuk ve eski kayıt
        g["PREFS"].write_text(json.dumps({
            "friend_xp": 12, "furnishings": ["Koltuk"], "focus_log": {"2026-12-01": 3, "2026-12-02": 2, "x": "y"},
            "life_needs": {"bot": {"charge": "dolu", "social": 900}, "cat": 5}, "life_state": {"pet": {"action": "uç"}},
            "life_books": True, "life_photo": ["pet", "uzaylı", "pet"], "life_last": {"hug": "dün", "bilinmeyen": 5},
            "life_habits": {"pet": {"akşam:read": 7, "a" * 40: 1}}}), encoding="utf8")
        b = new()
        b.setup(True)
        b.live = False
        b.cl_init()
        b.life_init()
        o = b.options
        assert o["friend_xp"] == 12 and o["furnishings"] == ["Koltuk"]
        assert o["life_needs"]["bot"]["charge"] == 80.0 and o["life_needs"]["bot"]["social"] == 100.0
        assert o["life_needs"]["cat"] == cls.LIFE_NEEDS["cat"] and o["life_state"] == {}
        assert o["life_photo"] == ["pet"] and o["life_last"] == {} and o["life_habits"] == {"pet": {"akşam:read": 1.0}}
        assert o["life_books"] == 5 and o["life_books_seeded"], "eski odak geçmişi bir kez değerlendirilir"
        b.life_init()
        assert o["life_books"] == 5, "ikinci açılışta tekrar sayılmaz"

        # ---- Pomodoro: her tamamlanan çalışma turu tam bir kitap ----
        w = new()
        w.options["focus_log"], w.options["life_books"] = {}, 0
        w.extras_pomodoro()
        mono.now += 25 * 60 + 1
        w.extras_step_pomodoro()
        assert w.options["life_books"] == 1 and any(i["e"] == "book_added" for i in w.life_queue)
        mono.now += 5 * 60 + 1
        w.extras_step_pomodoro()
        assert w.options["life_books"] == 1, "mola bitişi sayılmaz"
        mono.now += 600
        w.extras_pause_focus()
        w.extras_pause_focus()
        assert w.options["life_books"] == 1, "duraklatma/yeniden başlatma sayılmaz"
        mono.now += 15 * 60 + 1
        w.extras_step_pomodoro()
        assert w.options["life_books"] == 2
        w.extras_cancel_focus()
        w.extras_step_pomodoro()
        assert w.options["life_books"] == 2, "iptal sayılmaz"
        w.options["focus_checkpoint"] = {"phase": "Çalışma", "remaining": 10}
        w.extras_pomodoro()
        mono.now += 11
        w.extras_step_pomodoro()
        w.extras_step_pomodoro()
        assert w.options["life_books"] == 3, "kayıttan devam eden tur bir kez sayılır"
        # Odak sırasında: masaüstü olayı bekler, sessiz ev olayı geçer
        wq = World()
        attach(w, wq)
        w.life_events_from = w.life_event_last = 0
        w.life_queue[:] = [i for i in w.life_queue if i["e"] == "book_added"]
        assert w.extras_focus and w.life_emit("screenshot_pose")
        flush(w, clock, 3)
        assert wq.events() == ["book_added"], wq.events()
        assert any(i["e"] == "screenshot_pose" for i in w.life_queue)
        assert w.life_snapshot()["library_books"] == 3

        # ---- Bilgisayar sinyalleri (hepsi taklit) ----
        clock.set(2026, 12, 22, 15, 0)
        c = new()

        def feed(name, values):
            items = iter(values)
            setattr(c, name, lambda *a: next(items))

        def sense(times):
            for _ in range(times):
                clock.now += 6
                c.life_sense(clock.now)

        def queued():
            return [i["e"] for i in c.life_queue]

        feed("life_read_power", [0, 0, 1, 1])
        feed("life_read_net", [3, 1, 1, 1])
        feed("life_read_clip", [(10, False), (11, True), (12, False), (12, False)])
        feed("life_read_app", ["sumatrapdf.exe", "sumatrapdf.exe", "sumatrapdf.exe", "code.exe"])
        feed("life_read_track", [111, 111, 222, 222])
        c.playing = True
        samples = iter([(False, False, False, False, False), (False, True, False, False, False),
                        (False, True, False, False, False), (False, False, False, False, False)])
        for _ in range(4):
            c.buddy_sample = next(samples)
            sense(1)
        assert sorted(queued()) == sorted(["plug_in", "router", "screenshot_pose", "pdf_read", "dj", "delivery"]), queued()
        assert queued().count("router") == 1 and queued().count("pdf_read") == 1
        # Test the real event handoff before isolating the fallback path.
        quiet(c, mono)
        assert c.life_emit("router")
        flush(c, clock)
        assert c.life_event == c.world_scene == "router"
        assert c.world_last_event_id == c.life_snapshot()["event_id"]
        assert not c.world_play("router", c.world_last_event_id)
        c.world_end_scene()
        # world_ yokken: kısa Türkçe mesaj veya mevcut tepki
        c.world_play = None
        c.buddy_scene = "parcel"
        lines = {}
        for event in ("plug_in", "router", "screenshot_pose", "pdf_read", "dj", "delivery"):
            quiet(c, mono)
            if event == "delivery":
                c.buddy_scene = "parcel"
            c.life_queue[:] = [{"e": event, "ttl": clock.now + 99, "try": 0, "next": 0, "meta": {}}]
            flush(c, clock)
            assert c.life_event == event, event
            lines[event] = c.caption if c.caption_end > c.t else ""
            if event == "plug_in":
                bot = c.options["life_state"]["bot"]
                assert bot["action"] == "charge" and bot.get("fast"), "robot da şarja geçer"
        assert "Gözlüklerimi taktım" in lines["pdf_read"] and c.act in (None, "read")
        assert "Mini Codex de hemen şarja" in lines["plug_in"] and "Ağa dokunmadık" in lines["router"]
        assert lines["delivery"] == "", "mevcut Mini Codex kurye sahnesi yeterli; ikinci mesaj yok"
        # Bilgisayar tepkileri kapalı: sinyal olayı üretilmez, bağımsız yaşam sürer
        c.life_set_reactions(False)
        c.options["life_last"].clear()
        assert not c.life_emit("dj") and not c.life_emit("screenshot_pose")
        assert c.life_emit("blackout"), "bağımsız yaşam olayları sürer"
        c.life_set_reactions(True)
        # Robot kapalı: robot olayı yok
        c.options["buddy_enabled"] = False
        c.options["life_last"].clear()
        c.life_queue.clear()
        assert not c.life_emit("plug_in") and not c.life_emit("soup") and not c.life_emit("aquarium_clean")
        c.life_think(clock.now)
        assert "bot" not in c.life_snapshot()["actors"]
        # Gerçek okuyucular güvenli çalışır (yalnız okuma)
        real = new()
        assert real.life_read_power() in (0, 1, None)
        level = real.life_read_net()
        assert level is None or 0 <= level <= 5
        seq, image = real.life_read_clip()
        assert seq is None or isinstance(seq, int)
        assert isinstance(real.life_read_app(), str)
        real.playing = False
        real.life_spotify = (None, clock.now)
        assert real.life_read_track(clock.now) is None, "Spotify araması dakikada en fazla bir kez"

        # ---- Bağımsız yaşamı kapatma ----
        clock.set(2026, 12, 23, 18, 45)
        off = new(pet_cat="Boncuk")
        off.life_set_enabled(False)
        off.life_think(clock.now)
        snap = off.life_snapshot()
        assert snap["enabled"] is False and off.life_routine is None
        assert all(r["action"] in ("idle", "sleep") for r in snap["actors"].values())
        assert not off.life_emit("hug") and not off.life_emit("dinner_call")
        assert off.life_emit("screenshot_pose"), "bilgisayar tepkileri ayrı açılıp kapanır"
        off.life_set_enabled(True)
        off.life_think(clock.now)
        assert off.life_routine is not None

        # ---- Uyku: rüya ve kâbus uyandırmadan; manuel uyanmaya saygı ----
        night = None
        for day in range(1, 29):
            key = f"2026-11-{day:02}"
            if random.Random(key).random() < .35:
                night = day
                break
        clock.set(2026, 11, night, 23, 0)
        z = new(pet_cat="Boncuk")
        zw = World()
        attach(z, zw)
        z.state = "sleep"
        z.life_watch(clock.now)
        assert z.life_emit("screenshot_pose")
        clock.now += 91
        z.life_watch(clock.now)
        flush(z, clock, 3)
        assert zw.events() == ["dream"] and z.state == "sleep"
        clock.now += 200
        z.life_watch(clock.now)
        flush(z, clock, 1)
        assert zw.events() == ["dream", "nightmare"] and z.state == "sleep", zw.events()
        assert z.options["life_state"]["cat"]["action"] == "sleep", "kedi yanına kıvrıldı"
        z.life_think(clock.now)
        assert z.life_snapshot()["actors"]["pet"]["action"] == "sleep"
        clock.now += 300
        z.life_watch(clock.now)
        flush(z, clock, 50)
        assert zw.events().count("nightmare") == 1, "gecede bir kez"
        assert "screenshot_pose" not in zw.events(), "uykuda masaüstü sahnesi oynamaz"
        z.state = "idle"
        z.life_think(clock.now)
        assert z.life_snapshot()["actors"]["pet"]["action"] != "sleep", "manuel uyanma: tekrar uyutulmaz"

        # ---- Karşılama, hapşırık, kıskançlık ve buzdolabı (world_ yokken) ----
        clock.set(2026, 12, 24, 15, 0)
        h = new(pet_cat="Boncuk")
        h.world_play = None
        h.cl_start_welcome()
        h.life_watch(clock.now)
        flush(h, clock)
        assert h.life_event == "hug" and "Hoş geldin" in h.caption, "mevcut karşılama korunur"
        quiet(h, mono)
        h.state, h.act = "act", "sneeze"
        h.manual_end = h.t + 5
        h.life_watch(clock.now)
        assert any(i["e"] == "soup" for i in h.life_queue)
        flush(h, clock, 3)
        assert h.life_event != "soup", "hapşırık sahnesi bölünmez"
        h.state, h.act, h.manual_end = "idle", None, 0
        h.life_event_last = 0
        flush(h, clock)
        assert h.life_event == "soup" and "çorba ve termometre" in h.caption
        quiet(h, mono)
        for _ in range(5):
            mono.now += 3
            h.contact()
            h.life_watch(clock.now)
        assert any(i["e"] == "jealous" for i in h.life_queue)
        flush(h, clock, 3)
        assert h.life_event != "jealous", "sen ilgilenirken araya girmez"
        mono.now += 30
        h.life_event_last = 0
        flush(h, clock)
        assert h.life_event == "jealous" and "barıştılar" in h.caption
        hunger = h.options["hunger"] = 80.0
        assert h.life_feed("apple") and h.options["hunger"] == hunger - 15
        assert not h.life_feed("soup"), "art arda seçim yok"
        clock.now += 9
        assert h.life_feed("milk") and h.life_need("cat", "hunger") <= 5
        assert not h.life_feed("pizza") and not h.life_feed(None)
        assert h.options["hunger"] >= 0

        for pet in made:
            try:
                pet.root.destroy()
            except Exception:
                pass
    print("Yaşam: arayüz, menü, olay iletimi/ret, akşam yemeği, alternatifler, ihtiyaç sınırları, hızlandırılmış gün, "
          "kaydet/aç, Pomodoro kitapları, 6 bilgisayar sinyali, kapatma, uyku olayları ve etkileşimler OK")


if __name__ == "__main__":
    with TemporaryDirectory(dir=WORK, prefix="life_test_") as folder:
        with patch.dict(os.environ, LOCALAPPDATA=folder), patch.object(
                urllib.request, "urlopen", side_effect=AssertionError("Testte ağ yok")):
            exercise()
