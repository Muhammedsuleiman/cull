#!/usr/bin/env python3
"""WCAG contrast for the Cull tokens (design/DESIGN.md, section 2).

Run after changing any colour:  python3 design/contrast.py
Text pairs must reach 4.5:1. Pairs marked "mark" are drawn strokes (3:1 is enough)
unless the mark colour is also used as text on that ground.
"""

LIGHT = dict(bg="#F3EFE6", card="#FBF9F4", ink="#17140F", ink2="#5B554A", rule="#D6CFBF", film="#1A1815",
             frame="#FBF9F4", edge="#E3A33F", hole="#F3EFE6", mark="#C8321E", btn="#17140F", btn_ink="#FBF9F4")
DARK = dict(bg="#11100E", card="#221F1A", ink="#EEE8DC", ink2="#A69E90", rule="#38332C", film="#030303",
            frame="#34302A", edge="#E8A845", hole="#4A443B", mark="#FF6B50", btn="#EEE8DC", btn_ink="#11100E")

# (foreground, background, minimum)
PAIRS = [
    ("ink", "bg", 4.5), ("ink", "card", 4.5), ("ink", "frame", 4.5),
    ("ink2", "bg", 4.5), ("ink2", "card", 4.5), ("ink2", "frame", 4.5),
    ("mark", "bg", 4.5), ("mark", "card", 4.5), ("mark", "frame", 3.0),
    ("edge", "film", 4.5), ("mark", "film", 3.0), ("btn_ink", "btn", 4.5),
]


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


if __name__ == "__main__":
    bad = 0
    print("{:<18} {:>8} {:>8}  min".format("pair", "light", "dark"))
    for f, b, need in PAIRS:
        rl, rd = ratio(LIGHT[f], LIGHT[b]), ratio(DARK[f], DARK[b])
        ok = rl >= need and rd >= need
        bad += not ok
        print("{:<18} {:>7.2f} {:>7.2f}  {}{}".format(f + " on " + b, rl, rd, need, "" if ok else "  FAIL"))
    raise SystemExit(1 if bad else 0)
