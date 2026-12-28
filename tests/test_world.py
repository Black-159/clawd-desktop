"""Targeted tests for the world_ living house, 22 visual events and 7 mini-games."""
import html
import json
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import urllib.request
from unittest.mock import patch

WORK = Path(__file__).resolve().parent
APP = WORK.parent / "clawd" / "Clawd.pyw"


def make_time(year, month, day, hour, minute=0):
    return time.struct_time((year, month, day, hour, minute, 0, 0, 1, 0))


def load_app(area=(0, 0, 1280, 800)):
    m = runpy.run_path(str(APP))
    cls = m["Clawd"]
    g = cls.__init__.__globals__
    patches = dict(
        startup_on=lambda: False,
        work_area=lambda: area,
        idle_seconds=lambda: 0,
        battery_low=lambda: False,
        music_worker=lambda _: None,
        fullscreen=lambda _: False,
        bounds=lambda _: None,
        weather=lambda: (False, 22.0, 1),
    )
    return m, cls, g, patches


def export_canvas_svg(canvas, width, height, path, bg="#1f1e2e"):
    """Render a synthetic Tk Canvas to a clean standalone SVG (never captures user desktop)."""
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="{bg}"/>',
    ]
    for item in canvas.find_all():
        kind = canvas.type(item)
        coords = canvas.coords(item)
        if not coords:
            continue
        fill = canvas.itemcget(item, "fill") or "none"
        if kind == "rectangle" and len(coords) == 4:
            x0, y0, x1, y1 = coords
            outline = canvas.itemcget(item, "outline") or "none"
            w = canvas.itemcget(item, "width") or "0"
            lines.append(
                f'<rect x="{min(x0,x1):.1f}" y="{min(y0,y1):.1f}" '
                f'width="{abs(x1-x0):.1f}" height="{abs(y1-y0):.1f}" '
                f'fill="{fill}" stroke="{outline}" stroke-width="{w}"/>'
            )
        elif kind == "oval" and len(coords) == 4:
            x0, y0, x1, y1 = coords
            outline = canvas.itemcget(item, "outline") or "none"
            lines.append(
                f'<ellipse cx="{(x0+x1)/2:.1f}" cy="{(y0+y1)/2:.1f}" '
                f'rx="{abs(x1-x0)/2:.1f}" ry="{abs(y1-y0)/2:.1f}" '
                f'fill="{fill}" stroke="{outline}"/>'
            )
        elif kind == "polygon" and len(coords) >= 6:
            pts = " ".join(f"{coords[i]:.1f},{coords[i+1]:.1f}" for i in range(0, len(coords), 2))
            outline = canvas.itemcget(item, "outline") or "none"
            lines.append(f'<polygon points="{pts}" fill="{fill}" stroke="{outline}"/>')
        elif kind == "line" and len(coords) >= 4:
            pts = " ".join(f"{coords[i]:.1f},{coords[i+1]:.1f}" for i in range(0, len(coords), 2))
            w = canvas.itemcget(item, "width") or "1"
            lines.append(f'<polyline points="{pts}" fill="none" stroke="{fill}" stroke-width="{w}"/>')
        elif kind == "text" and len(coords) >= 2:
            txt = html.escape(canvas.itemcget(item, "text"))
            lines.append(
                f'<text x="{coords[0]:.1f}" y="{coords[1]:.1f}" fill="{fill}" '
                f'font-family="Segoe UI, Consolas, sans-serif" font-size="11" '
                f'text-anchor="middle" dominant-baseline="middle">{txt}</text>'
            )
    lines.append("</svg>")
    path.write_text("\n".join(lines), encoding="utf-8")


def test_interface_and_living_house():
    with TemporaryDirectory(dir=WORK, prefix="world_house_") as temp:
        with patch.dict(os.environ, LOCALAPPDATA=temp), \
             patch("time.localtime", return_value=make_time(2026, 12, 18, 14, 0)):
            m, cls, g, patches = load_app()
            assert callable(cls.life_snapshot) and callable(cls.life_feed)
            with patch.dict(g, **patches):
                p = cls(live=False)
                p.root.withdraw()
                try:
                    p.state, p.y = "idle", p.ground
                    p.options["pet_cat"] = "Pati"
                    p.options["buddy_enabled"] = True
                    p.options["furnishings"].extend((
                        "İkinci kat", "Balkon", "Mutfak", "Üçüncü kat", "Çatı katı", "Küçük havuz", "Lamba",
                    ))
                    p.options["house_plant"] = 5
                    p.options["world_family_photo"] = {"shown": True, "bot": True, "cat": True}
                    p.house_position = (1104, 674)

                    p.life_think(time.time())
                    assert p.world_poll_snapshot(force=True) is p.life_snapshot()
                    with patch.object(p, "life_snapshot", None):
                        assert p.world_poll_snapshot(force=True) is None
                        assert not p.world_pet_in_house()

                    # Mock life_snapshot with 3 distinct rooms, 6 books, solar=True
                    snap = {
                        "enabled": True,
                        "actors": {
                            "pet": {"action": "read", "place": "balcony"},
                            "bot": {"action": "cook", "place": "kitchen"},
                            "cat": {"action": "watch_fish", "place": "aquarium"},
                        },
                        "event": "dinner_call",
                        "event_id": 12,
                        "library_books": 6,
                        "solar": True,
                    }
                    p.life_snapshot = lambda: snap
                    p.world_poll_snapshot(force=True)
                    # world_ must NOT self-trigger event from life_snapshot
                    assert p.world_scene == ""
                    assert p.world_pet_in_house() is True
                    assert p.world_bot_in_house() is True
                    assert p.world_cat_in_house() is True
                    assert p.world_hides_desktop_buddy() is True
                    assert p.ag_cat_is_away() is True

                    # Desktop root must NOT duplicate Clawd body, only compact badge
                    p.draw()
                    tags = [p.c.gettags(i) for i in p.c.find_all()]
                    assert any("world_badge" in t for t in tags)
                    assert len(p.c.find_all()) <= 10

                    # Render multi-floor living house & export synthetic preview SVG
                    win_x, win_y, win_w, win_h, rise, left_pad, scale = p.ag_house_metrics()
                    p.house_canvas = m["tk"].Canvas(p.root, width=win_w, height=win_h, bg="#1f1e2e")
                    p.house_draw()
                    house_items = len(p.house_canvas.find_all())
                    assert house_items > 100
                    # Solar panel & books & family photo drawn
                    fills = [p.house_canvas.itemcget(i, "fill") for i in p.house_canvas.find_all()]
                    assert "#4980ba" in fills and "#d9a44a" in fills
                    export_canvas_svg(p.house_canvas, win_w, win_h, WORK / "preview_house.svg")

                    # Bookshelf item count stays strictly bounded even with 200 books
                    snap["library_books"] = 200
                    p.world_poll_snapshot(force=True)
                    p.house_draw()
                    assert len(p.house_canvas.find_all()) - house_items < 25

                    # Screw click still works even while bot is in kitchen!
                    p.house_repair_until = 0
                    screw = SimpleNamespace(x=round((118 + left_pad) * scale), y=round((22 + rise) * scale))
                    assert p.house_screw_hit(screw)

                    # Sleeping in bed (house_bed) suppresses duplicate in-house pet actor
                    p.state = "sleep"
                    p.house_manual_bed = True
                    p.house_step(0.05)
                    assert p.house_bed is True
                    assert p.world_pet_in_house() is False
                    p.state, p.house_manual_bed, p.house_bed = "idle", False, False

                    # Clickable refrigerator calls life_feed ONCE per choice
                    fed = []
                    p.life_feed = lambda food: (fed.append(food) or True)
                    fx0, fy0, fx1, fy1 = p.world_fridge_box()
                    fridge_ev = SimpleNamespace(
                        x=round(((fx0 + fx1) + left_pad) * scale),
                        y=round(((fy0 + fy1) + rise) * scale),
                    )
                    p.house_furniture_press(fridge_ev)
                    p.house_furniture_release(fridge_ev)
                    assert fed == ["apple"] and p.world_scene == "fridge"
                    p.world_fridge_choose("soup")
                    p.world_fridge_choose("milk")
                    assert fed == ["apple", "soup", "milk"]
                    p.world_end_scene()

                    # Test single-floor house fallbacks + fridge + 3 actors without overlap
                    p.options["furnishings"] = []
                    p.house_canvas = m["tk"].Canvas(p.root, width=168, height=120)
                    p.house_draw()
                    assert len(p.house_canvas.find_all()) > 60
                    fx0, fy0, fx1, fy1 = p.world_fridge_box()
                    assert fy1 <= 45  # strictly above toy chest (y=46)
                    # Calling user action brings Clawd back to desktop immediately
                    p.world_on_user_action()
                    assert p.world_pet_in_house() is False

                    # Disabling independent life turns off actors cleanly
                    snap["enabled"] = False
                    p.world_poll_snapshot(force=True)
                    assert p.world_snap_actors() == {}

                    # Menus exist and preserve main menu access from house menu
                    menu_labels = [p.menu.entrycget(i, "label") for i in range(p.menu.index("end") + 1)
                                   if p.menu.type(i) in ("cascade", "command")]
                    assert "Sahneler" in menu_labels and "Ana menüyü aç (Clawd)" not in menu_labels
                    assert not any("oyunları" in label for label in menu_labels)
                    house_labels = [p.house_popup_menu.entrycget(i, "label")
                                    for i in range(p.house_popup_menu.index("end") + 1)
                                    if p.house_popup_menu.type(i) in ("cascade", "command")]
                    assert "Buzdolabını aç" in house_labels
                    assert "Ana menüyü aç (Clawd)" in house_labels
                finally:
                    p.close_pet()


def test_all_22_events_dedup_guards_and_fallbacks():
    with TemporaryDirectory(dir=WORK, prefix="world_events_") as temp:
        with patch.dict(os.environ, LOCALAPPDATA=temp), \
             patch("time.localtime", return_value=make_time(2026, 12, 18, 14, 0)):
            m, cls, g, patches = load_app()
            with patch.dict(g, **patches):
                p = cls(live=False)
                p.root.withdraw()
                try:
                    p.state, p.y = "idle", p.ground
                    p.options["pet_cat"] = "Mırnav"
                    p.options["buddy_enabled"] = True
                    p.options["furnishings"].extend(("İkinci kat", "Balkon", "Mutfak", "Üçüncü kat"))
                    p.house_canvas = m["tk"].Canvas(p.root, width=168, height=248, bg="#1f1e2e")

                    # Duplicate and stale event_id rejection
                    assert p.world_play("dj", 10) is True
                    p.world_end_scene()
                    assert p.world_play("dj", 10) is False
                    assert p.world_play("dj", 9) is False
                    # Manual preview does NOT consume event_id 11
                    assert p.world_play("dj", 11, manual=True) is True
                    p.world_end_scene()
                    assert p.world_play("dj", 11) is True
                    p.world_end_scene()

                    # Sleep-only events (nightmare, dream) must NOT wake Clawd
                    assert p.world_play("nightmare", 12) is False  # rejected when awake
                    p.state = "sleep"
                    assert p.world_play("nightmare", 12) is True
                    assert p.state == "sleep" and p.ag_cat_is_away() is True
                    p.world_step(3.5)
                    p.draw()
                    assert p.state == "sleep"
                    p.world_end_scene()
                    assert p.world_play("dream", 13) is True
                    p.world_step(1.0)
                    p.draw()
                    assert p.state == "sleep"
                    p.world_end_scene()
                    p.state = "idle"

                    # Guards: Pomodoro, open menu, drag, game block auto desktop events
                    p.extras_pomodoro()
                    assert p.world_play("dj", 14) is False
                    # Quiet book_added allowed during Pomodoro
                    assert p.world_play("book_added", 14) is True
                    p.world_end_scene()
                    p.extras_cancel_focus()

                    p.world_menu_open = True
                    assert p.world_play("router", 15) is False
                    p.world_menu_open = False

                    p.state = "held"
                    assert p.world_play("router", 15) is False
                    p.state = "idle"

                    # Exercise ALL 22 events (full family, no bot/no cat, and no house!)
                    assert len(p.WORLD_EVENTS) == 22
                    for ev in p.WORLD_EVENTS:
                        p.state = "sleep" if ev in p.WORLD_SLEEP_EVENTS else "idle"
                        assert p.world_play(ev, 0, manual=True) is True, ev
                        p.world_step(3.5 if ev == "dinner_call" else 1.2)
                        p.draw()
                        p.house_draw()
                        # Export two synthetic scene previews
                        if ev == "dinner_call":
                            export_canvas_svg(p.house_canvas, 168, 248, WORK / "preview_dinner_call.svg")
                        elif ev == "dj":
                            export_canvas_svg(p.c, g["W"], g["H"], WORK / "preview_dj.svg")
                        p.world_end_scene()

                    # Absence of bot, cat and house must never crash
                    p.options["buddy_enabled"] = False
                    p.options["pet_cat"] = ""
                    p.options["house_enabled"] = False
                    for ev in p.WORLD_EVENTS:
                        p.state = "sleep" if ev in p.WORLD_SLEEP_EVENTS else "idle"
                        assert p.world_play(ev, 0, manual=True) is True, ev
                        p.world_step(0.8)
                        p.draw()
                        p.world_end_scene()
                    assert p.options["world_family_photo"] == {"shown": True, "bot": False, "cat": False}
                finally:
                    p.close_pet()


def main():
    test_interface_and_living_house()
    test_all_22_events_dedup_guards_and_fallbacks()
    print("World living house, 22 events, interface contract, previews OK")


if __name__ == "__main__":
    main()
