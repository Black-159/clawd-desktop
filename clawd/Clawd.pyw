# Clawd - masaüstünde kendi kendine takılan piksel arkadaş.
# Aşağı fırlat: jetpack | Yüksekten düşür: paraşüt | Çok yukarı fırlat: yamaç paraşütüyle süzülür
# Kendi başına: yürür, koşar, laptopta yazar, çekiç sallar, hokkabazlık yapar, kitap okur,
# kahve içer, düşünür, dans eder, uyur ve emote baloncukları atar.
# Editörde yazarken sana eşlik eder. Bilgisayar boşta kalınca uyur.
# Tek tık: sev  |  Sağ tık: menü
# Asıl kod clawd_govde.py içinde; Python onun derlenmiş hâlini saklar, açılış hafif olur.
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("clawd_govde", Path(__file__).resolve().with_name("clawd_govde.py"))
_body = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_body)
globals().update({k: v for k, v in vars(_body).items() if not k.startswith("__")})

if __name__ == "__main__":
    kernel32.CreateMutexW.restype = wt.HANDLE
    guard = kernel32.CreateMutexW(None,False,ctypes.c_wchar_p(r"Local\ClawdDesktopPet_20261217"))
    if not guard or kernel32.GetLastError() != 183:
        Clawd(live=True).run()

