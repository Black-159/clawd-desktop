"""House sizes: place, clicks, bed, door, saved value."""
from test_total import app, spin, NS
FULL = ["İkinci kat", "Balkon", "Üçüncü kat", "Çatı katı", "Mutfak", "Küçük havuz", "Koltuk", "TV"]
with app(stored={"house_size": "dev"}) as (m, g, p, _):
    assert p.options["house_size"] == "small"
with app() as (m, g, p, _):
    o = p.options; o.update(buddy_enabled=True, pet_cat="Boncuk", weather=False); assert o["house_size"] == "small"
    for items in ([], FULL[:1], FULL):
        o["furnishings"] = list(items); area = {}
        for size, (_, k) in p.HOUSE_SIZES.items():
            for side in ("left", "right"):
                p.v3_set_house_side(side); p.house_set_size(size); p.house_step(.01)
                x, y, w, h, rise, pad, scale = p.ag_house_metrics(); area[size] = w * h
                assert scale == k and x >= 0 and x + w <= 1280 and y >= 0 and y + h <= 800 and h <= (120 + rise) * k + 1
                assert p.house_position == (round(x + pad * k), round(y + rise * k)) and p.house_spot(84) == p.house_position[0] + round(84 * k)
                for hx, hy in ((60, 100), (20, 40)):
                    got = p.ag_house_event_coords(NS(x=(hx + pad) * k, y=(hy + rise) * k))[2:]; assert abs(got[0] - hx) < .01 and abs(got[1] - hy) < .01
        assert area["small"] * 3.9 < area["big"], area
    # bed: little figure in a small house, the old way in a big one
    for size in p.HOUSE_SIZES:
        p.house_set_size(size); p.state, p.act, p.y, p.x, p.v3_scene = "idle", None, p.ground, 500, ""
        p.house_bed_request = True; p.house_step(.01); assert p.house_bed; p.house_visible = True
        small = size != "big"; assert p.house_mini_bed() is small and p.world_pet_in_house() is small and (p.x == 500) is small
        _, _, w, h, *_ = p.ag_house_metrics(); p.house_canvas = m["tk"].Canvas(p.root, width=w, height=h); p.house_draw(); p.draw(); p.house_canvas = None
        p.press(NS(x_root=p.x + 150, y_root=p.y + 270)); p.release(NS(x_root=p.x + 150, y_root=p.y + 270)); assert p.state != "sleep", "a click still wakes him"
        p.house_visible = False; p.house_step(.01); assert not p.house_bed
    menu = m["tk"].Menu(p.root, tearoff=0); p.house_size_refresh(menu); assert menu.index("end") == 2
    menu.invoke(0); assert o["house_size"] == "small"
with app(live=True) as (m, g, p, _):
    p.options["furnishings"] = list(FULL)
    for size, want in (("small", (108, 150)), ("big", (216, 300)), ("medium", (162, 225))):
        p.house_set_size(size); spin(p, 1.3); win = p.house_window
        assert (win.winfo_width(), win.winfo_height()) == want and win.winfo_viewable()
    assert "yard" not in p.v6_windows and "v6_yard" not in p.options
    p.house_toggle(); p.root.update(); assert not win.winfo_viewable(); p.house_toggle(); spin(p, .3); assert win.winfo_viewable()
print("ev: üç boy, tıklama, yatak, kapı, aç/kapat OK")
