"""Bütün parçaları birlikte denetler: iki parçada aynı ad, tanımsız self.*, tanımsız ad, listeye eklenmemiş dosya."""
import ast, builtins, symtable, sys
from collections import Counter
from pathlib import Path
kok = Path(__file__).resolve().parent.parent / "clawd"; hata = []
govde = ast.parse((kok / "clawd_govde.py").read_text(encoding="utf8"))
sira = ast.literal_eval(next(n for n in govde.body if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == "PARCALAR").value)
klasor = {p.stem for p in (kok / "clawd_parcalar").glob("*.py")}
if set(sira) != klasor or len(set(sira)) != len(sira): hata.append(f"PARCALAR ile klasör uyuşmuyor: {set(sira) ^ klasor}")
kaynak = {"clawd_govde": (kok / "clawd_govde.py").read_text(encoding="utf8")} | {a: (kok / "clawd_parcalar" / f"{a}.py").read_text(encoding="utf8") for a in sira}
agac = {a: ast.parse(s) for a, s in kaynak.items()}
ata = [b.id for n in govde.body if isinstance(n, ast.ClassDef) for b in n.bases]
uye, sinif = Counter(), []
def adlar(n):
    if isinstance(n, (ast.FunctionDef, ast.ClassDef)): return [n.name]
    return [y.id for y in ast.walk(n) if isinstance(y, ast.Name) and isinstance(y.ctx, ast.Store)] if isinstance(n, (ast.Assign, ast.AnnAssign)) else []
for a in sira:
    for n in agac[a].body:
        if isinstance(n, ast.ClassDef) and a not in ("sistem", "muzik", "gorunum"):
            sinif.append(n.name); uye.update(set(x for b in n.body for x in adlar(b)))
            tek = Counter(b.name for b in n.body if isinstance(b, ast.FunctionDef)); hata += [f"{a}: {k} iki kez yazılmış" for k, v in tek.items() if v > 1]
if sinif != ata: hata.append(f"Clawd'ın sınıf listesi parçalarla uyuşmuyor: {set(sinif) ^ set(ata)}")
hata += [f"aynı ad iki parçada: {k}" for k, v in uye.items() if v > 1]
hepsi = [x for t in agac.values() for x in ast.walk(t)]
d = {"__dict__", "total_vars"} | set(uye) | {x.attr for x in hepsi if isinstance(x, ast.Attribute) and isinstance(x.ctx, ast.Store)} | {n.name for n in hepsi if isinstance(n, ast.FunctionDef)}
hata += [f"{a}:{x.lineno} tanımsız self.{x.attr}" for a, t in agac.items() for x in ast.walk(t) if isinstance(x, ast.Attribute) and isinstance(x.ctx, ast.Load) and isinstance(x.value, ast.Name) and x.value.id == "self" and x.attr not in d]
kure = set(dir(builtins)) | {"__file__", "__name__"}
for a, s in kaynak.items():
    kure |= {x.get_name() for x in symtable.symtable(s, a, "exec").get_symbols() if x.is_assigned() or x.is_imported() or x.is_namespace()}
def gez(a, t):
    for x in t.get_symbols():
        if x.is_referenced() and x.is_global() and x.get_name() not in kure: hata.append(f"{a}: {t.get_name()} içinde tanımsız ad {x.get_name()}")
    for c in t.get_children(): gez(a, c)
for a, s in kaynak.items(): gez(a, symtable.symtable(s, a, "exec"))
u = {x.attr for x in hepsi if isinstance(x, ast.Attribute)} | {x.id for x in hepsi if isinstance(x, ast.Name)}
print("kullanılmayan metot:", sorted(n.name for n in hepsi if isinstance(n, ast.FunctionDef) and n.name not in u and not n.name.startswith("__")))
print("\n".join(hata) or f"temiz: {len(sira)} parça, {len(uye)} üye"); sys.exit(bool(hata))
