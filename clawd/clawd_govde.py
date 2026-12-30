# Clawd - masaüstünde kendi kendine takılan piksel arkadaş.
# Aşağı fırlat: jetpack | Yüksekten düşür: paraşüt | Çok yukarı fırlat: yamaç paraşütüyle süzülür
# Kendi başına: yürür, koşar, laptopta yazar, çekiç sallar, hokkabazlık yapar, kitap okur,
# kahve içer, düşünür, dans eder, uyur ve emote baloncukları atar.
# Editörde yazarken sana eşlik eder. Bilgisayar boşta kalınca uyur.
# Tek tık: sev  |  Sağ tık: menü
# Bu dosya yalnızca birleştirir. Davranışlar clawd_parcalar/ içinde, konusuna göre ayrı dosyalardadır.
import ctypes
import json
import math
import os
import random
import re
import shutil
import sys
import threading
import time
import tkinter as tk
import uuid
import winreg
from ctypes import wintypes as wt
from datetime import date, datetime, timedelta
from importlib.machinery import SourceFileLoader
from pathlib import Path

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

# Parçalar tek programdır ve aynı ad alanını paylaşır: P ve HW gibi değerler çalışırken değişir, herkes aynısını görmeli.
# Sıra önemlidir: önce araçlar, sonra davranışlar.
PARCALAR = (
    "sistem", "muzik", "gorunum",
    "gorevler",
    "codex",
    "temel",
    "hareket",
    "dongu",
    "cizim",
    "dostluk",
    "ev",
    "sihir",
    "odak",
    "sahneler",
    "sahne_akisi",
    "kisilik",
    "dunya",
    "yasam",
    "hikayeler",
    "hikaye_cizimi",
    "projeler",
    "huylar",
    "dokunma",
    "isler",
    "ekranlar",
    "kamp",
    "beden_dili",
    "guven",
    "uyku_ve_kaykay",
    "kedi_ve_isik",
    "ogretme",
    "ortak_ayarlar",
)
for _ad in PARCALAR:
    _yol = Path(__file__).resolve().with_name("clawd_parcalar") / f"{_ad}.py"
    exec(SourceFileLoader(_ad, str(_yol)).get_code(_ad), globals())  # derlenmiş hâli saklanır


class Clawd(
    Gorevler,
    Codex,
    Temel,
    Hareket,
    Dongu,
    Cizim,
    Dostluk,
    Ev,
    Sihir,
    Odak,
    Sahneler,
    SahneAkisi,
    Kisilik,
    Dunya,
    Yasam,
    Hikayeler,
    HikayeCizimi,
    Projeler,
    Huylar,
    Dokunma,
    Isler,
    Ekranlar,
    Kamp,
    BedenDili,
    Guven,
    UykuVeKaykay,
    KediVeIsik,
    Ogretme,
    OrtakAyarlar,
):
    """Bütün davranışlar tek Clawd'da buluşur. Aynı ad iki parçada olamaz; lint.py bunu denetler."""
