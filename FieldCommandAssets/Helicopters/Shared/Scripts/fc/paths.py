"""Where every file lives. Set FC_CACHE to keep one worker's scratch files apart from another's."""
import fcntl
import os
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SHARED = ROOT / "Shared"
CACHE = Path(os.environ.get("FC_CACHE", ROOT / ".cache"))
FOLDER = {"mh6": "MH6_LittleBird", "ah6": "AH6_KillerEgg", "ch47": "CH47_Chinook", "cargo": "AirCargo", "lb": "Shared"}
NAME = {"mh6": "MH6", "ah6": "AH6", "ch47": "CH47", "cargo": "Cargo", "lb": "LittleBird"}


def work_blend(key):
    return CACHE / f"{key}.blend"


def textures(key):
    return ROOT / FOLDER[key] / "Textures"


@contextmanager
def slot(kind, n):
    """Machine-wide limit: at most n jobs of this kind run at once, whoever starts them."""
    d = Path("/tmp/fc_slots")
    d.mkdir(exist_ok=True)
    fs = [open(d / f"{kind}{i}", "w") for i in range(n)]
    held = None
    while held is None:
        for f in fs:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                held = f
                break
            except OSError:
                pass
        else:
            time.sleep(.5)
    try:
        yield
    finally:
        for f in fs:
            f.close()
