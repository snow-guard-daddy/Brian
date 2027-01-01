"""Hand each texture set to the sub-module that models it."""
from ch47 import subs


WEATHER = dict(wear=.7)


def paint(c):
    for s in subs():
        s.paint(c)


def late(c):
    for s in subs():
        if hasattr(s, "late"):
            s.late(c)
