"""Müzik çalıyor mu? Yalnızca oynatma durumu okunur.

Ortak adlar (P, HW, user32, clamp, tk ...) clawd_govde.py'nin paylaştırdığı alandan gelir; burada import gerekmez.
"""

# Windows Media playback status only, no track names and no audio recording.
# WinRT ABI slots from Windows.Media.Control in the Windows SDK.
def music_worker(owner):
    combase = ctypes.windll.combase
    ptr = ctypes.c_void_p
    ref = ctypes.byref
    def call(obj, slot, *args):
        table = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ptr))).contents
        proto = ctypes.WINFUNCTYPE(ctypes.c_long, ptr, *([ptr]*len(args)))
        result = proto(table[slot])(obj, *args)
        if result < 0:
            raise OSError(result)
    def release(obj):
        if obj:
            call(obj, 2)

    def get(obj, slot, kind=ptr):
        result = kind()
        call(obj, slot, ref(result))
        return result

    def manager():
        name = "Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager"
        cls, factory, op, info = ptr(),ptr(),ptr(),ptr()
        try:
            if combase.WindowsCreateString(ctypes.c_wchar_p(name),len(name),ref(cls)) < 0:
                return None
            iid = uuid.UUID("2050c4ee-11a0-57de-aed7-c97c70338245").bytes_le
            if combase.RoGetActivationFactory(cls, iid, ref(factory)) < 0:
                return None
            op = get(factory,6)
            asyncid = uuid.UUID("00000036-0000-0000-c000-000000000046").bytes_le
            call(op,0,asyncid,ref(info))
            for _ in range(60):
                status = get(info,7,ctypes.c_int).value
                if status == 1:
                    return get(op,8)
                if status != 0 or owner.stop.wait(.05):
                    break
        finally:
            release(info)
            release(op)
            release(factory)
            if cls:
                combase.WindowsDeleteString(cls)

    def playing(mgr):
        session, playback, kind = ptr(),ptr(),ptr()
        try:
            session = get(mgr,6)
            if not session:
                return False
            playback = get(session,9)
            if not playback or get(playback,7,ctypes.c_int).value != 4:
                return False
            kind = get(playback,8)
            # Music = 1, Video = 2. Some apps don't publish a type.
            return not kind or get(kind,6,ctypes.c_int).value != 2
        finally:
            release(kind)
            release(playback)
            release(session)

    if combase.RoInitialize(1) < 0:
        return
    mgr = None
    try:
        while not owner.stop.is_set():
            try:
                if (owner.options["music"] or owner.options.get("v3_osc")) and not owner.hidden:
                    if not mgr:
                        mgr = manager()
                    owner.music_ok = bool(mgr)
                    owner.playing = bool(mgr and playing(mgr))
                else:
                    owner.playing = False
            except (OSError, ValueError):
                release(mgr)
                mgr = None
                owner.music_ok = owner.playing = False
            if owner.stop.wait(3 if mgr else 25):
                break
    finally:
        release(mgr)
        combase.RoUninitialize()
