"""v8_: reminders, the list, news from Claude/Codex, battery/disk/downloads, bedtime, the big project. All clocks are fake."""
import os, random, time
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from test_total import app, spin, NS

real_local, real_strf = time.localtime, time.strftime
wall = [datetime(2026, 12, 24, 15, 0).timestamp()]  # a Thursday
at = lambda *a: datetime(2026, 12, *a).timestamp()
fake = (patch.object(time, "time", lambda: wall[0]), patch.object(time, "localtime", lambda s=None: real_local(wall[0] if s is None else s)),
        patch.object(time, "strftime", lambda f, t=None: real_strf(f, t or time.localtime())))

def go(p, seconds, dt=.05):
    for _ in range(round(seconds / dt)):
        p.t += dt; wall[0] += dt; p.v8_step(dt)

with TemporaryDirectory() as temp, fake[0], fake[1], fake[2], app() as (m, g, p, _):
    o = p.options; o.update(buddy_enabled=True, pet_cat="Boncuk", energy=80, hunger=10)
    o.update(sticky_note="FFT raporu", v8_items=[{"t": 5}, "x", {"t": "eski", "w": 1e99, "d": "", "x": ""}], v8_big={"k": ["yok"]}); p.v8_init()
    assert [i["t"] for i in o["v8_items"]] == ["FFT raporu"] and not o["sticky_note"] and o["v8_big"]["k"] == "tekne"
    now = wall[0]
    # 1. what he understands
    for raw, text, when in (
        ("20 dk çayı kapat", "çayı kapat", now + 1200), ("çay 20 dakika sonra", "çay", now + 1200), ("yarım saat sonra ara", "ara", now + 1800),
        ("2 saat 15 dk fırın", "fırın", now + 8100), ("1,5 saat sonra çamaşır", "çamaşır", now + 5400), ("90 sn yumurta", "yumurta", now + 90),
        ("bir saat sonra mola", "mola", now + 3600), ("18.30 ders", "ders", at(24, 18, 30)), ("18:30'da ders", "ders", at(24, 18, 30)),
        ("saat 8'de maç", "maç", at(24, 20, 0)), ("akşam 9 dizi", "dizi", at(24, 21, 0)), ("akşam 9.15'te dizi", "dizi", at(24, 21, 15)), ("sabah 7 koşu", "koşu", at(25, 7, 0)),
        ("09:00 toplantı", "toplantı", at(25, 9, 0)), ("yarın 9.00 kargo", "kargo", at(25, 9, 0)), ("yarın kargo", "kargo", at(25, 9, 0)),
        ("cuma 14:00 lab", "lab", at(25, 14, 0)), ("perşembe 10.00 lab", "lab", at(31, 10, 0)), ("Pazartesi günü ödev", "ödev", at(28, 9, 0)),
        ("raporu bitir", "raporu bitir", 0), ("3.5 kg elma al", "3.5 kg elma al", 0), ("12.50 tl öde", "12.50 tl öde", 0), ("5 volt regülatör al", "5 volt regülatör al", 0),
        ("2N2222 siparişi", "2N2222 siparişi", 0), ("Işık direncini ölç", "Işık direncini ölç", 0), ("bugün rapor", "rapor", 0), ("saat pili al", "saat pili al", 0),
        ("3 saatlik video izle", "3 saatlik video izle", 0), ("İlaç 21.00", "İlaç", at(24, 21, 0))):
        got = p.v8_parse(raw); assert got[0] == text and abs(got[1] - when) < 1, (raw, got, got[1] and time.ctime(got[1]))
    # 2. a reminder waits until it is seen, can be put off, and survives a closed PC
    o["v8_items"] = []; assert p.v8_add("20 dk çayı kapat") and "15.20" in p.caption
    go(p, 1190); assert not p.v8_sign
    p.state, p.x, p.ptr = "sleep", 100, (1100, 500); go(p, 12); s = p.v8_sign; assert s["kind"] == "hatirlat" and s["text"] == "çayı kapat" and p.state == "walk" and p.dir == 1, (p.state, s)
    p.state = "idle"; go(p, 900); assert p.v8_sign is s, "never leaves by itself"
    s["buttons"][1][1](); assert not p.v8_sign; go(p, 590); assert not p.v8_sign; go(p, 15); p.v8_sign["buttons"][0][1](); assert o["v8_items"][0]["x"] and not p.v8_sign
    p.state = "idle"; p.v8_add("18.30 ders"); wall[0] = at(24, 20, 0); go(p, 2); assert "18.30 için" in p.v8_sign["title"]; p.v8_sign["buttons"][0][1]()
    # 3. the list: tick, celebrate, tomorrow's leftovers once, a full list
    o["v8_items"] = []; p.v8_add("a"); p.v8_add("b"); p.v8_finish(o["v8_items"][0]); assert p.happy > 2 and o["v8_items"][0]["x"]
    p.v8_new_day("2026-12-25"); assert [i["t"] for i in o["v8_items"]] == ["b"]; go(p, 1); assert p.v8_sign["title"] == "Dünden kalanlar"; go(p, 31); assert not p.v8_sign
    p.v8_board(); go(p, .1); assert len(p.v8_sign["buttons"]) == 2; p.v8_tick(o["v8_items"][0]); go(p, .1); assert p.v8_sign["buttons"][2][0] == "Sil"; p.v8_sign["buttons"][2][1](); go(p, .1); assert not o["v8_items"] and p.v8_sign["text"].startswith("Boş")
    p.extras_prompt = lambda *a: "yeni iş"; p.v8_sign["buttons"][1][1](); go(p, .1); assert o["v8_items"][0]["t"] == "yeni iş" and p.v8_sign["kind"] == "liste"; p.v8_done(); o["v8_items"] = []
    for i in range(12): assert p.v8_add(f"iş {i}")
    assert not p.v8_add("fazla"); o["v8_items"] = []
    # 4. Claude and Codex: old marks ignored, short jobs ignored, approval first, gone once looked at
    box = Path(temp); app_name = [""]; p.life_read_app = lambda: app_name[0]
    def mark(name): (box / name).touch(); os.utime(box / name, (wall[0], wall[0]))
    with patch.dict(g, HABER=box):
        def news(seconds):
            for _ in range(seconds): p.t += 1; wall[0] += 1; p.v8_news_step(wall[0]); p.v8_sign_step()
        mark("claude-bitti"); p.v8_seen = {}; news(3); assert not p.v8_sign
        mark("claude-basla"); news(30); mark("claude-bitti"); news(3); assert not p.v8_sign, "30 seconds is not worth a word"
        mark("claude-basla"); news(300); mark("claude-onay"); news(2); assert not p.v8_sign; news(5); assert p.v8_sign["kind"] == "onay" and "Claude" in p.v8_sign["title"]
        app_name[0] = "claude.exe"; news(2); assert not p.v8_sign; app_name[0] = "chrome.exe"
        news(120); mark("claude-bitti"); news(3); assert p.v8_sign["kind"] == "bitti" and "7 dakika" in p.v8_sign["text"], p.v8_sign; p.v8_done()
        app_name[0] = "codex.exe"; mark("codex-basla"); news(200); mark("codex-bitti"); news(3); assert not p.v8_sign, "already looking"
        mark("codex-onay"); news(1); mark("codex-basla"); news(8); assert not p.v8_sign, "answered at once"
    # 5. battery, disk, downloads
    level, free = [None], [500]; p.v8_battery = lambda: level[0]; watch = lambda n=1: [(setattr(p, "t", p.t + 1), wall.__setitem__(0, wall[0] + 1), p.v8_watch_real(wall[0]), p.v8_sign_step()) for _ in range(n)]
    with patch.object(g["shutil"], "disk_usage", lambda d: NS(free=free[0] * 2 ** 30)):
        p.v8_disk_next = 0; watch(3); assert not p.v8_sign
        level[0] = 60; watch(2); level[0] = 20; watch(2); assert p.v8_sign["title"] == "Pil %20"; p.v8_done(); watch(5); assert not p.v8_sign
        level[0] = 9; watch(2); assert "hemen" in p.v8_sign["text"]; level[0] = None; watch(2); assert not p.v8_sign, "plugged in"
        free[0] = 6; p.v8_disk_next = 0; watch(2); assert p.v8_sign["kind"] == "disk"; p.v8_done(); p.v8_disk_next = 0; watch(2); assert not p.v8_sign, "once a day"
        with TemporaryDirectory() as downloads:
            d = Path(downloads); p.buddy_download_folder = lambda: d; part = d / "x.crdownload"; part.touch(); os.utime(part, (wall[0], wall[0]))
            p.buddy_sample = (False, True, False, False, False); watch(2); p.buddy_sample = (False, False, False, False, False); os.utime(part, (wall[0] + 40, wall[0] + 40)); watch(20); assert not p.v8_sign
            part.rename(d / "x.zip"); os.utime(d / "x.zip", (wall[0], wall[0])); watch(7); assert p.v8_sign["title"] == "İndirme bitti"; p.v8_done(); watch(20); assert not p.v8_sign
            part.touch(); os.utime(part, (wall[0], wall[0])); p.buddy_sample = (False, True, False, False, False); (d / "x.zip").unlink(); watch(2); p.buddy_sample = None; part.unlink(); watch(20); assert not p.v8_sign, "cancelled"
    # 6. bedtime only past the usual hours
    p.state = "idle"; o["v6_hours"] = {"h": [0.0] * 9 + [9.0] * 14 + [0.0], "seen": [], "d": "", "n": 30}; wall[0] = at(26, 1, 30); p.last_contact = -99
    p.manual_end = p.caption_end = 0; p.v8_bedtime(wall[0]); p.t += 1600; p.state, p.act = "idle", None; p.v7_free = lambda: True; p.v8_bedtime(wall[0]); p.v8_sign_step(); assert p.act == "yawn" and p.v8_sign["title"] == "Geç oldu"
    p.v8_sign["buttons"][1][1](); assert not p.v8_sign; p.t += 5000; p.v8_bedtime(wall[0]); assert not p.v8_queue; del p.v7_free
    # 7. the big project: 12 days of work, 5 stops, then the next one
    o["house_enabled"] = False; days = 0; first = o["v8_big"]["k"]
    while o["v8_big"]["k"] == first:
        days += 1; wall[0] += 86400; p.v8_queue.clear(); p.v8_sign = None; p.state, p.act, p.x, p.y, p.perch = "idle", None, 500, p.ground, None; p.v5_bot_home(); p.buddy_scene = ""; p.ag_end_scene()
        before = dict(o["v8_big"]); assert p.v8_big_play(), p.total_on_stage(); n = 0
        while p.v8_show:
            p.t += .05; p.v8_big_step(.05); n += 1; n % 20 or p.draw(); assert n < 700 and p.xmin <= p.x <= p.xmax
        assert o["v8_big"] != before and o["v8_big"]["d"] == p.cl_today() and days < 20
        p.state, p.act = "idle", None; same = dict(o["v8_big"]); assert p.v8_big_play(manual=True) and p.v8_show["m"] == "look"; p.v8_show = None; assert o["v8_big"] == same
    assert days == 17 and o["v8_big"]["k"] == "karavan" and "karavanı · 0/12" in p.v8_big_status()
    wall[0] += 86400; p.state, p.act = "idle", None; assert p.v8_big_play(); p.state = "held"; p.v8_big_step(.05); assert not p.v8_show and o["v8_big"]["n"] == 0, "interrupted work is not lost"
print("reminders, list, news, watch, bedtime, big project OK")

with app(live=True) as (m, g, p, _):  # the real sign, off screen
    spin(p, .3); p.v8_items = None; p.options["v8_items"] = []; p.v8_add("0,1 saat x"); p.v8_add("Raporu bitir"); p.v8_board(); spin(p, .3)
    win, c = p.v6_windows["tabela"][:2]; assert win.winfo_viewable() and win.winfo_y() + win.winfo_height() <= p.y + g["BODY_Y"], (win.winfo_y(), win.winfo_height(), p.y)
    c.event_generate("<Motion>", x=20, y=62); row = c.bbox("satir1"); c.event_generate("<Button-1>", x=row[0] + 5, y=row[1] + 5); p.root.update(); assert p.options["v8_items"][1]["x"], "ticked on the sign"
    spin(p, .1); b = c.bbox("dugme0"); c.event_generate("<Motion>", x=b[0] + 5, y=b[1] + 5); c.event_generate("<Button-1>", x=b[0] + 5, y=b[1] + 5); p.root.update(); assert not p.v8_sign and not win.winfo_viewable()
    count = len(p.root.winfo_children())
    rung = []; p.root.bell = lambda *a, **k: rung.append(1)
    for kind in p.V8_LOOK:
        p.v8_post(kind, "Başlık", "metin", come=True); late = time.perf_counter() + 6
        while not (p.v8_sign and p.v8_alpha == 1 and p.v6_windows["tabela"][0].winfo_viewable()): spin(p, .05); assert time.perf_counter() < late, (kind, p.v8_sign, p.v8_alpha, p.state)
        assert p.v8_sign["kind"] == kind; p.v8_done()
    assert not rung, "never a sound"
    for i in range(5): p.v8_post("disk", "C: diski doluyor", "x" * 60, seconds=5); spin(p, .1); p.v8_done()
    assert len(p.root.winfo_children()) == count
print("the sign window OK")
