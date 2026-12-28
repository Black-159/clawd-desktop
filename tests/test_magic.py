"""Exercise Clawd's surprises with a live=False Tk instance."""
from pathlib import Path
import sys
from types import SimpleNamespace

WORK = Path(__file__).resolve().parent


def load():
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
        source = path.read_text(encoding="utf-8-sig")
    else:
        path = WORK / "before_home.pyw"
        source = path.read_text(encoding="utf-8-sig")
        source = source.replace("    def setup(self, live):", (WORK / "magic.part").read_text(
            encoding="utf-8-sig") + "\n    def setup(self, live):")
        source = source.replace("        if live:\n            try:", "        self.magic_defaults()\n        if live:\n            try:", 1)
        source = source.replace("        self.make_menu()", "        self.magic_init()\n        ACTIONS.update(self.magic_actions())\n        self.make_menu()", 1)
        for method, hook in (
            ("draw_face", "magic_face"), ("draw_extra", "magic_pose"),
            ("pick_action", "magic_pick")
        ):
            entry = f"    def {method}(self):\n"
            source = source.replace(entry, entry + f"        if self.{hook}():\n            return\n", 1)
        source = source.replace("        self.draw_particles()", "        if self.magic_back():\n            return\n        self.draw_particles()", 1)
        source = source.replace("        if self.caption_end>self.t:", "        self.magic_front()\n        if self.caption_end>self.t:", 1)
    scope = {"__name__": "test_clawd", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), scope)
    return scope


def check():
    scope = load()
    pet = scope["Clawd"](live=False)
    log = []
    pet.bond = lambda label, points=1: log.append(label)
    for key in pet.root.tk.call("after", "info"):
        pet.root.after_cancel(key)

    def ground():
        pet.state, pet.act, pet.perch = "idle", None, None
        pet.update_bounds()
        pet.x = (pet.xmin + pet.xmax) / 2
        pet.y = pet.ground
        cx, cy = pet.world_center()
        pet.ptr = cx + 200, cy
        pet.rain = False
        pet.caption_end = 0

    def event(x, y):
        return SimpleNamespace(x_root=x, y_root=y)

    def act(name, age=.04):
        pet.perform(name, 5.5)
        pet.act_t = age
        pet.magic_step(.04)
        pet.draw()

    try:
        assert not pet.live
        p = scope["P"]
        ground()
        pet.magic_sleep()
        cx, cy = pet.world_center()
        assert not pet.magic_press(event(cx + 5 * p, cy))
        assert pet.magic_press(event(cx + p, cy + 3 * p))
        assert pet.magic_face()
        pet.t += 1.4
        assert not pet.magic_face() and pet.state == "sleep"

        ground()
        cx, cy = pet.world_center()
        pet.ptr = cx + 6.5 * p, cy + .5 * p
        pet.magic_step(.04)
        assert pet.act == "highfive"
        pet.draw()

        ground()
        pet.rain = True
        pet.perform("umbrella")
        pet.ptr = pet.world_center()
        pet.options["weather"] = False
        pet.magic_step(.04)
        assert pet.act == "umbrella"
        pet.options["weather"] = True
        pet.magic_step(.04)
        assert pet.act == "rainshare"
        pet.draw()

        ground()
        cx, cy = pet.world_center()
        pet.ptr = cx + 45, cy - 40
        pet.magic_return = True
        x = pet.x
        pet.magic_step(.04)
        assert pet.act == "welcome" and pet.x > x
        pet.act_t = 3.6
        pet.magic_step(.04)
        assert pet.y < pet.ground
        pet.perform("gift")
        pet.magic_step(.04)
        assert pet.y == pet.ground

        ground()
        act("fallstar")
        assert pet.magic_star
        sx, sy, _ = pet.magic_star
        pet.t += 1.5
        assert pet.magic_press(event(sx, sy))
        assert pet.magic_motion(event(*pet.world_center()))
        assert pet.magic_release(event(*pet.world_center()))
        assert pet.magic_crown_until > pet.t and pet.magic_star is None

        for name in ("gift", "kitten"):
            ground()
            act(name, .82)
            assert pet.magic_pose()

        ground()
        act("coffee")
        pet.t += 4
        act("coffee", .03)
        assert pet.magic_boost_until > pet.t
        pet.act_t = 1.4
        pet.magic_step(.04)
        assert pet.state == "walk" and pet.speed >= 300
        direction = pet.dir
        pet.magic_step(.04)
        assert pet.dir == direction
        pet.t = pet.magic_boost_until + .01
        pet.magic_step(.04)
        assert pet.speed == 70

        ground()
        act("sneeze", 1.3)
        assert pet.state == "fly" and pet.vy < 0 and pet.vx < 0

        ground()
        pet.perch = 1
        act("peek")
        assert pet.magic_back()
        assert pet.magic_press(event(*pet.world_center()))
        assert pet.perch is None and pet.state == "fly"
        assert len(log) == 10, log
    finally:
        pet.root.destroy()
    print("10 sürpriz etkileşimi geçti (live=False).")


if __name__ == "__main__":
    check()
