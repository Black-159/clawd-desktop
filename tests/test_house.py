import json
import os
from pathlib import Path
import sys
import tempfile

WORK = Path(__file__).resolve().parent


def load_source():
    if len(sys.argv) > 1:
        source = Path(sys.argv[1]).read_text(encoding="utf-8-sig")
    else:
        source = (WORK / "before_home.pyw").read_text(encoding="utf-8-sig")
        part = (WORK / "house.part").read_text(encoding="utf-8-sig")
        for marker, hook in [
            ('        if live:\n            try:\n                stored', '        self.house_defaults()\n'),
            ('        self.root.protocol("WM_DELETE_WINDOW"', '        self.house_init()\n'),
            ('        self.menu = m', '        self.house_menu(m)\n'),
            ('        self.step_particles(dt)', '        self.house_step(dt)\n'),
            ('            if hide:\n                self.root.after', '            if hide:\n                self.house_hide()\n                self.root.after'),
            ('        self.draw_particles()', '        self.house_back()\n'),
            ('        if self.caption_end>self.t:', '        self.house_front()\n'),
            ('                done = self.act\n', '                done = self.act\n                self.house_finish(done)\n'),
        ]:
            assert marker in source, marker
            replacement = (hook if "if hide:" in marker or "done = " in marker
                           else hook + marker)
            source = source.replace(marker, replacement, 1)
        source = source.replace('    def run(self):', part + '\n    def run(self):', 1)
    scope = {"__name__": "house_test"}
    if len(sys.argv) > 1: scope["__file__"] = str(Path(sys.argv[1]).resolve())
    exec(compile(source, "house-test-target.pyw", "exec"), scope)
    return scope


def main():
    with tempfile.TemporaryDirectory() as temporary:
        previous = os.environ.get("LOCALAPPDATA")
        os.environ["LOCALAPPDATA"] = temporary
        try:
            scope = load_source()
            pet = scope["Clawd"](live=False)
            pet.root.withdraw()
            messages = []
            pet.bond = lambda label, points=1: messages.append((label, points))
            pet.save = lambda: None
            assert pet.house_window is None
            pet.house_tend("2000-01-01", plant=True)
            pet.house_tend("2000-01-01")
            assert pet.options["house_plant"] == 1
            for day in range(2, 12):
                pet.house_tend(f"2000-01-{day:02}")
            assert pet.options["house_plant"] == 7
            pet.state = "idle"
            pet.perform("fish", .01)
            pet.step(.02)
            assert pet.options["house_fish"] == 1
            pet.perform("paint", .01)
            pet.step(.02)
            assert pet.options["house_art"] == 1
            assert len(messages) == 13
            pet.house_sleep()
            pet.house_step(.02)
            assert pet.state == "sleep" and pet.house_bed
            assert pet.house_window is None
            pet.t += 0.7
            pet.draw()
            assert "#c96376" in [pet.c.itemcget(item, "fill") for item in pet.c.find_all()]
            pet.house_toggle()
            assert not pet.house_bed and not pet.options["house_enabled"]
            assert pet.y == pet.ground
            pet.house_toggle()
            pet.house_canvas = scope["tk"].Canvas(pet.root, width=168, height=120)
            pet.house_draw()
            assert len(pet.house_canvas.find_all()) > 50
            if os.environ.get("CLAWD_HOUSE_PREVIEW"):
                house = [[pet.house_canvas.coords(item), pet.house_canvas.itemcget(item, "fill")]
                         for item in pet.house_canvas.find_all()]
                (WORK / "house_preview.json").write_text(json.dumps(house), encoding="utf-8")
            pet.root.destroy()
        finally:
            if previous is None:
                os.environ.pop("LOCALAPPDATA", None)
            else:
                os.environ["LOCALAPPDATA"] = previous
    print("house: growth, daily watering, fishing, painting, sleeping, visibility and canvas passed")


if __name__ == "__main__":
    main()

