"""Kişilik ve hafıza (cl_) için hedefli testler.

Uygulama runpy ile yüklenir, Clawd(live=False) kullanılır, LOCALAPPDATA geçici bir klasöre
yönlendirilir. Saat, boşta kalma süresi, RAM ölçümü ve rastgelelik taklit edilir. Ağ yasaktır.
"""
import json
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import time
import urllib.request
from unittest.mock import patch

WORK = Path(__file__).resolve().parent
APP = WORK.parent / "clawd" / "Clawd.pyw"


class Clock:
    def __init__(self, *moment):
        self.now = time.mktime(moment + (0, 0, -1))

    def set(self, *moment):
        self.now = time.mktime(moment + (0, 0, -1))

    def __call__(self):
        return self.now


def texts(p):
    return [p.c.itemcget(i, "text") for i in p.c.find_all() if p.c.type(i) == "text"]


def quiet(p):
    p.state, p.act, p.y = "idle", None, p.ground
    p.manual_end = p.caption_end = 0
    p.last_contact = time.monotonic() - 100
    p.extras_focus = p.extras_game = None
    p.buddy_scene = ""
    p.cl_next = 0


def exercise():
    m = runpy.run_path(str(APP))
    from tam_boy import tam_boy; cls = tam_boy(m["Clawd"])
    g = cls.__init__.__globals__
    clock = Clock(2026, 12, 18, 14, 0, 0)
    idle = {"value": 0.0}
    area = (0, 0, 1100, 850)
    with patch.dict(g, startup_on=lambda: False, work_area=lambda: area,
                    idle_seconds=lambda: idle["value"], battery_low=lambda: False,
                    music_worker=lambda _: None), patch.object(time, "time", clock):
        p = cls(live=False)
        p.root.withdraw()
        quiet(p)

        # --- Eski clawd.json kayıtları yeni varsayılanlarla çalışır ---
        g["HOME"].mkdir(parents=True, exist_ok=True)
        g["PREFS"].write_text(json.dumps({
            "friend_xp": 30, "spent_xp": 4, "furnishings": ["Koltuk"], "exams": [],
            "cl_traits": "bozuk", "cl_stats": {"2026-12-01": {"code": "x"}}, "cl_trip": {"id": 5},
            "cl_owned": ["Papyon", "Sahte eşya", "Papyon"], "cl_wear": "Sahte eşya"}), encoding="utf8")
        old = cls(live=False)
        old.root.withdraw()
        old.setup(True)
        old.live = False
        old.cl_init()
        o = old.options
        assert o["friend_xp"] == 30 and o["spent_xp"] == 4 and o["furnishings"] == ["Koltuk"]
        assert set(o["cl_traits"]) == set(cls.CL_TRAITS) and o["cl_trip"] == {}
        assert o["cl_stats"]["2026-12-01"]["code"] == 0
        assert o["cl_owned"] == ["Papyon"] and o["cl_wear"] == ""
        old.root.destroy()

        # --- 1. Kişilik: yavaş gelişir, günlük sınır, menüde görünür ---
        for label in ("Kitap oku", "Düşün", "Teleskopla yıldız izledi", "Birlikte not aldı",
                      "Elektronik laboratuvarında deney yaptı", "Kitap oku"):
            p.bond(label)
        assert p.options["cl_traits"]["Meraklı"] == cls.CL_TRAIT_DAILY == 3.0
        assert p.cl_trait_top() == "Meraklı"
        clock.set(2026, 12, 19, 14, 0, 0)
        p.bond("Kitap oku")
        assert p.options["cl_traits"]["Meraklı"] == 3.6
        menu = m["tk"].Menu(p.root, tearoff=0)
        p.cl_refresh(menu)
        labels = [menu.entrycget(i, "label") for i in range(menu.index("end") + 1)
                  if menu.type(i) != "separator"]
        assert "Kişiliği" in labels and "Günlüğü oku…" in labels and "Elektronik laboratuvarı…" not in labels
        traits_menu = p.root.nametowidget(menu.entrycget(labels.index("Kişiliği"), "menu"))
        assert "Meraklı" in traits_menu.entrycget(0, "label")

        # --- 2. Kalıcı hafıza: arkadaşlık kaydıyla ilişkili, tekrar etmez ---
        memories = p.options["cl_memories"]
        assert any("Kitap oku" in mem["t"] for mem in memories)
        assert all(type(mem["lv"]) is int and type(mem["days"]) is int for mem in memories)
        p.options["friend_xp"] = 7
        p.cl_level = p.friend_level()
        p.bond("Kalp taklası")
        assert any("seviyemiz 2" in mem["t"] for mem in memories)
        for mem in memories:
            mem["d"], mem["m"] = "2026-12-10", ""
        clock.set(2026, 12, 20, 14, 0, 0)
        lines = set()
        with patch.object(g["random"], "choice", side_effect=lambda seq: seq[0]):
            for _ in range(4):
                line = p.cl_recall()
                assert line and "10 gün önce" in line
                lines.add(line)
        assert len(lines) == 4, "aynı cümle tekrar edilmemeli"
        said = p.options["cl_said"]
        assert len(set(said[-3:])) == 3

        # --- 3. Çalışma istatistikleri: tahmini, boşta süre çıkar, Pomodoro ayrı ---
        clock.set(2026, 12, 20, 15, 0, 0)
        p.activity.listening = True
        idle["value"] = 5
        now = 1000.0
        p.cl_activity("laptop", now)
        for _ in range(1300):
            now += 1
            p.cl_activity("laptop", now)
        p.cl_activity("laptop", now + .3)  # aynı saniyede ikinci kez sayılmaz
        row = p.options["cl_stats"]["2026-12-20"]
        assert row["code"] == 1300 and row["best"] == 1300
        now += 400  # uyku veya donma: en fazla 2 saniye eklenir
        p.cl_activity("laptop", now)
        assert row["code"] == 1302
        idle["value"] = 120
        for _ in range(95):
            now += 1
            p.cl_activity("laptop", now)
        assert row["code"] == 1302 and p.cl_run == 0
        assert any("odak rekoru" in mem["t"] for mem in memories)
        idle["value"] = 5
        p.activity.listening = False
        now += 1
        p.cl_activity(None, now)
        assert row["code"] == 1302
        p.options["focus_log"]["2026-12-20"] = 2
        stats = p.cl_stats_lines()
        assert stats[0] == "Bugün aktif kodlama: 21 dk (tahmini)"
        assert stats[1].startswith("Bugün Pomodoro: 2 tur · 50 dk")
        assert any("tahmini" in s for s in stats) and any("Pomodoro süresi kodlamaya eklenmez" in s for s in stats)
        week = p.cl_week()
        assert len(week) == 7 and week[-1][1:] == (21, 2)
        p.cl_stats_open().destroy()
        p.options["cl_stats"].update({f"2026-11-{d:02}": {"code": 60, "best": 0, "err": 0, "ok": 0, "commit": 0}
                                      for d in range(1, 20)})
        p.cl_stats_day("2026-12-21")
        assert len(p.options["cl_stats"]) == cls.CL_STATS_DAYS

        # --- 9. VS Code hata sinyali: atışma, sonra barış ---
        quiet(p)
        p.options["buddy_enabled"] = True
        p.last_signal += 1
        p.pending = ("error", 0)
        p.cl_step(.016)
        assert p.options["cl_stats"]["2026-12-20"]["err"] == 1 and p.cl_banter_step == 0
        p.state, p.act = "act", "error"
        p.t += 4
        p.cl_step_banter()
        assert p.buddy_scene == "", "mevcut hata tepkisi bitmeden atışma başlamaz"
        p.state, p.act, p.pending = "idle", None, None
        p.cl_step_banter()
        assert p.buddy_scene == "argue" and p.caption.startswith("Clawd:")
        p.t += 1.6
        p.cl_step_banter()
        assert p.caption.startswith("Mini Codex:")
        p.t += 1.5
        p.buddy_step(.016)
        assert p.buddy_scene == "peace" and "barıştık" in p.caption
        p.options["buddy_enabled"] = False
        p.cl_banter_cd = 0
        assert not p.cl_schedule_banter()
        p.options["buddy_enabled"] = True
        assert p.cl_schedule_banter()
        p.extras_focus = ("Çalışma", time.monotonic() + 900)
        p.t += 4
        p.cl_step_banter()
        assert p.cl_banter_step is None and p.buddy_scene == "peace", "Pomodoro sırasında atışma yok"
        p.extras_focus = None

        # --- 4. Sınav modu ---
        quiet(p)
        p.options["exams"] = ["2026-12-23"]
        p.cl_exam_next = 0
        assert p.cl_exam_left() == 3
        assert p.cl_step_exam() and p.act == "read" and "3 gün" in p.caption
        p.draw()
        assert "3 gün" in texts(p)
        quiet(p)
        p.cl_exam_next = 0
        p.extras_focus = ("Çalışma", time.monotonic() + 900)
        assert not p.cl_step_exam(), "Pomodoro kesilmez"
        p.extras_focus = None
        p.cl_set_exam_mode(False)
        assert p.cl_exam_left() is None
        p.draw()
        assert "3 gün" not in texts(p)
        p.cl_set_exam_mode(True)
        p.options["exams"] = []
        assert p.cl_exam_left() is None and not p.cl_step_exam()
        p.options["exams"] = ["2026-12-01", "bozuk"]
        assert p.cl_exam_left() is None

        p.options["friend_memory"].clear()  # mevcut bond() gerçek takvim gününü kullanır

        # --- 6. Ekonomi: günlük kazanç, sabit mağaza, negatif bakiye yok ---
        p.options["friend_xp"], p.options["spent_xp"] = 20, 0
        assert p.cl_claim_daily() == 1 and p.cl_claim_daily() == 0
        clock.set(2026, 12, 21, 10, 0, 0)
        assert p.cl_claim_daily() == 1
        clock.set(2026, 12, 22, 10, 0, 0)
        assert p.cl_claim_daily() == 1
        clock.set(2026, 12, 23, 10, 0, 0)
        assert p.cl_claim_daily() == 2 and p.options["cl_daily"]["streak"] == 4
        clock.set(2026, 12, 25, 10, 0, 0)
        assert p.cl_claim_daily() == 1 and p.options["cl_daily"]["streak"] == 1
        store = p.cl_store_today()
        clock.set(2026, 12, 25, 23, 59, 0)
        assert p.cl_store_today() == store and len(store) == 3
        cheap = min(store, key=lambda item: item[1])
        p.options["spent_xp"] = p.options["friend_xp"] - (cheap[1] - 1)
        assert not p.cl_buy(cheap[0]) and p.cl_budget() == cheap[1] - 1
        p.options["spent_xp"] = 0
        before = p.options["spent_xp"]
        assert p.cl_buy(cheap[0]) and p.options["spent_xp"] == before + cheap[1]
        assert not p.cl_buy(cheap[0]) and p.options["spent_xp"] == before + cheap[1]
        assert not p.cl_buy("Olmayan eşya")
        assert p.options["cl_wear"] == cheap[0]
        p.draw()
        level = p.friend_level()
        p.options["friend_xp"] = p.options["spent_xp"] + 12
        p.extras_buy("TV", 16)
        assert "TV" not in p.options["furnishings"], "mevcut fiyatlar korunur"
        p.extras_buy("Koltuk", 12)
        assert "Koltuk" in p.options["furnishings"] and p.cl_budget() == 0
        p.options["friend_xp"] = 30
        assert level >= 1

        # --- 7. Keşif: bitiş kaydedilir, tam bir kez ödül ---
        quiet(p)
        clock.set(2026, 12, 25, 12, 0, 0)
        assert p.cl_trip_start(15) and not p.cl_trip_start(30)
        trip = dict(p.options["cl_trip"])
        assert trip["end"] == clock.now + 900
        clock.now += 600
        assert p.cl_trip_check() is None
        p.cl_refresh(menu)
        keep = json.loads(json.dumps(p.options))
        clock.now += 301
        gift = p.cl_trip_check()
        assert gift in cls.CL_GIFTS and p.options["cl_trip"] == {}
        assert p.cl_trip_check() is None and len(p.options["cl_gifts"]) == 1
        p.cl_refresh(menu)
        reopened = cls(live=False)
        reopened.root.withdraw()
        reopened.options.update(keep)
        reopened.cl_init()
        reopened.cl_on_open()
        assert reopened.options["cl_gifts"][-1]["g"] == gift and len(reopened.options["cl_gifts"]) == 1
        after = json.loads(json.dumps(reopened.options))
        reopened.options.update(after)
        reopened.cl_on_open()
        assert len(reopened.options["cl_gifts"]) == 1, "yeniden açılışta ikinci ödül yok"
        reopened.options["cl_trip"] = dict(trip, end=clock.now - 5)
        reopened.options["cl_trip_done"] = trip["id"]
        assert reopened.cl_trip_check() is None and len(reopened.options["cl_gifts"]) == 1
        reopened.root.destroy()

        # --- 8. Günlük: gerçek etkinliklerden, kapalı gecenin ertesi açılışta tamamlanması ---
        clock.set(2026, 12, 26, 9, 0, 0)
        p.options["friend_memory"]["2026-12-25"] = ["Kurabiye molası", "Kediyle oynadı", "Pomodoro tamamladı"]
        p.options["cl_stats"]["2026-12-25"] = {"code": 2400, "best": 900, "err": 2, "ok": 1, "commit": 1}
        p.options["focus_log"]["2026-12-25"] = 3
        p.options["cl_diary"].pop("2026-12-25", None)
        written = p.cl_diary_due()
        entry = p.options["cl_diary"]["2026-12-25"]
        assert written == ["2026-12-25"]
        for part in ("Birlikte 3 farklı şey yaptık", "“Kediyle oynadı”", "40 dakika kod yazdı (tahmini)",
                     "15 dakika", "3 Pomodoro turu", "2 kez kırmızıya", "1 commit", "buldum"):
            assert part in entry, part
        assert p.cl_diary_due() == [] and p.options["cl_diary"]["2026-12-25"] == entry
        clock.set(2026, 12, 26, 23, 40, 0)
        p.options["friend_memory"]["2026-12-26"] = ["Kitap oku"]
        assert "2026-12-26" in p.cl_diary_due()
        assert "25 Aralık 2026" in p.cl_diary_text()
        p.cl_diary_open().destroy()
        p.options["cl_diary"].update({f"2026-10-{d:02}": "eski" for d in range(1, 25)})
        clock.set(2026, 12, 28, 9, 0, 0)
        p.options["friend_memory"]["2026-12-27"] = ["Uyku vakti"]
        p.cl_diary_due()
        assert len(p.options["cl_diary"]) == cls.CL_DIARY_DAYS

        # --- 10. Uzun aradan sonra kapıda karşılama ---
        clock.set(2026, 12, 28, 14, 0, 0)
        p.options["cl_last_seen"] = clock.now - 5 * 3600
        p.cl_on_open()
        assert p.cl_welcome_pending and p.options["cl_last_seen"] == clock.now
        quiet(p)
        p.extras_focus = ("Çalışma", time.monotonic() + 900)
        p.cl_step(.016)
        assert p.cl_welcome_pending, "Pomodoro sırasında bekler"
        p.extras_focus = None
        clock.set(2026, 12, 28, 9, 0, 0)
        p.options["greeted"] = ""
        p.cl_next = 0
        p.cl_step(.016)
        assert p.cl_welcome_pending, "sabah selamı önce gelir"
        clock.set(2026, 12, 28, 14, 0, 0)
        p.options["house_enabled"] = True
        p.house_position = (700, 600)
        p.x = 100
        p.cl_next = 0
        p.cl_step(.016)
        assert not p.cl_welcome_pending and "Hoş geldin" in p.caption and "Mini Codex" in p.caption
        for _ in range(60):
            p.cl_step(.05)
        assert p.x == 700 + 84 - g["CX"]
        p.draw()
        assert p.c.find_withtag("cl_welcome")
        p.cl_welcome_until = 0
        p.options["house_enabled"] = False
        p.house_position = None
        idle["value"] = 4 * 3600
        quiet(p)
        p.live = True
        with patch.object(p, "cl_memory_load", return_value=40):
            p.cl_step(.016)
            assert p.cl_long_idle
            idle["value"] = 2
            p.cl_next = 0
            p.cl_step(.016)
        assert p.t < p.cl_welcome_until and not p.cl_long_idle and "bekliyorduk" in p.caption
        p.cl_welcome_until = 0

        # --- 11. Yüksek RAM: Mini Codex süpürgeyle şaka yapar, hiçbir şeye dokunmaz ---
        quiet(p)
        load = p.cl_memory_load()
        assert load is None or 0 <= load <= 100
        with patch.object(p, "cl_memory_load", return_value=93):
            p.cl_ram_next = 0
            p.cl_step(.016)
        assert p.t < p.cl_broom_until and "RAM'i süpürüyor" in p.caption
        p.draw()
        assert p.c.find_withtag("cl_broom")
        quiet(p)
        p.cl_broom_until = 0
        p.cl_ram_cd = 0
        p.options["buddy_enabled"] = False
        with patch.object(p, "cl_memory_load", return_value=95):
            p.cl_ram_next = 0
            p.cl_step(.016)
        assert p.cl_broom_until == 0, "Mini Codex kapalıyken şaka yok"
        p.options["buddy_enabled"] = True

        # --- 12. Gece 03.00 tabelası ---
        with patch.object(p, "cl_memory_load", return_value=40):
            clock.set(2026, 12, 29, 3, 5, 0)
            quiet(p)
            idle["value"] = 4 * 3600
            p.cl_long_idle = False
            p.cl_step(.016)
            assert p.cl_sign_until == 0, "saatlerce boşta kalana gösterilmez"
            p.cl_long_idle = False
            p.cl_welcome_pending = False
            idle["value"] = 30
            quiet(p)
            p.cl_step(.016)
            assert p.cl_sign_until > p.t and p.options["cl_bedtime"] == "2026-12-29"
            p.draw()
            assert f"{m['AD']} yat artık" in texts(p)
            p.cl_sign_until = 0
            quiet(p)
            p.cl_step(.016)
            assert p.cl_sign_until == 0, "gecede bir kez"
            clock.set(2026, 12, 30, 1, 0, 0)
            quiet(p)
            p.cl_step(.016)
            assert p.cl_sign_until == 0
        p.live = False

        # --- Kayıtlar sınırlı ve JSON'a yazılabilir ---
        p.live = True
        p.save()
        saved = json.loads(g["PREFS"].read_text(encoding="utf8"))
        assert all(k in saved for k in ("cl_traits", "cl_memories", "cl_stats", "cl_diary", "cl_trip_done"))
        assert len(saved["cl_memories"]) <= cls.CL_MEMORY_LIMIT and len(saved["cl_said"]) <= 12
        raw = json.dumps(saved)
        assert "C:\\\\" not in raw and "Users" not in raw, "dosya yolu kaydedilmez"
        p.live = False
        p.root.destroy()
    print("Kişilik, hafıza, istatistik, sınav, laboratuvar, ekonomi, keşif, günlük, "
          "atışma, karşılama, RAM şakası ve gece tabelası OK")


if __name__ == "__main__":
    with TemporaryDirectory(dir=WORK, prefix="kisilik_test_") as folder:
        with patch.dict(os.environ, LOCALAPPDATA=folder), patch.object(
                urllib.request, "urlopen", side_effect=AssertionError("Testte ağ yok")):
            exercise()
