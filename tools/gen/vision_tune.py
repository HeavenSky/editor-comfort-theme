# 在原有清晰度约束内改善色觉模拟下的近色. 不满足约束时保留原值, 交给报告标记.
import math
from colorlib import blend, cr, de2000, from_oklch, h, hue_deg, hue_in, hx, oklch
from comfort import STATUS_GROUPS, TERM_HUES
from themefile import parse_alpha
from vision import ANSI_PAIRS, CVD_TARGET, DIFF_PAIR, separation


def variants(rgb):
    L, C, H = oklch(rgb)
    for dl in (0, -.02, .02, -.04, .04, -.06, .06):
        for degree in (0, -4, 4, -8, 8, -12, 12):
            yield h(hx(from_oklch(L + dl, C, H + math.radians(degree))))


def improve(group, allowed):
    def gap(k, c):
        return min(separation(c, v) for j, v in group.items() if j != k)

    for _ in group:
        old = {k: gap(k, c) for k, c in group.items()}
        if min(old.values()) >= CVD_TARGET:
            break
        options = []
        for k, c in group.items():
            if old[k] > min(old.values()):
                continue
            for candidate in variants(c):
                if not allowed(k, candidate):
                    continue
                score = min(CVD_TARGET, gap(k, candidate))
                if score > old[k] + .05:
                    options.append((-score, de2000(c, candidate), k, candidate))
        if not options:
            break
        _, _, key, new = min(options)
        group[key] = new
    return group


def terminal(ansi, bg, distance):
    def allowed(key, c):
        bright = key.startswith('Bright')
        slot = key.removeprefix('Bright')
        lo, hi = (5.2, 7.95) if bright else (4.9, 7.5)
        prefix = 'Bright' if bright else ''
        return (lo <= cr(c, bg) <= hi and hue_in(hue_deg(c), TERM_HUES[slot])
                and all(de2000(c, ansi[prefix + other]) >= distance for other in TERM_HUES if other != slot))

    for keys in ANSI_PAIRS:
        ansi.update(improve({k: ansi[k] for k in keys}, allowed))


def workbench(colors, bg, text):
    for keys in STATUS_GROUPS:
        sources = {k: parse_alpha(colors[k]) for k in keys if k in colors}
        group = {k: blend(c, bg, a) for k, (c, a) in sources.items()}
        if len(group) < 2:
            continue

        def allowed(key, c):
            return (min(4.5, cr(group[key], bg)) <= cr(c, bg) <= max(8, cr(group[key], bg))
                    and all(de2000(c, other) >= 10 for k, other in group.items() if k != key))

        before = group.copy()
        for k, c in improve(group, allowed).items():
            a = sources[k][1]
            if c != before[k] and a:
                raw = [(v - (1-a) * b) / a for v, b in zip(c, bg)]
                if all(0 <= v <= 1 for v in raw):
                    colors[k] = hx(raw) + colors[k][7:]

    if not all(k in colors for k in DIFF_PAIR):
        return
    # 行级背景优先调透明度, 不够再小幅调色相. 增删颜色必须在实际底色上比较, 避免透明前景本身看起来分得开.
    pair = [parse_alpha(colors[k]) for k in DIFF_PAIR]
    original = [blend(c, bg, a) for c, a in pair]
    best = min(CVD_TARGET, separation(*original))
    if best >= CVD_TARGET:
        return
    options = []
    for i, (c, alpha) in enumerate(pair):
        L, C, H = oklch(c)
        word = colors.get(DIFF_PAIR[i].replace('Line', 'Text'))
        for degree in (0, -6, 6, -12, 12):
            tint = h(hx(from_oklch(L, C, H + math.radians(degree))))
            for step in range(-24, 25):
                a = round(255 * alpha) + step
                if not 0 < a < 255:
                    continue
                fill = blend(tint, bg, a / 255)
                if not 1.08 <= cr(fill, bg) <= 1.6 or cr(fill, text) < 4.5:
                    continue
                if word:
                    rgb, opacity = parse_alpha(word)
                    floor = min(3.5, cr(text, blend(rgb, original[i], opacity)))
                    if cr(text, blend(rgb, fill, opacity)) < floor:
                        continue
                score = min(CVD_TARGET, separation(fill, original[1 - i]))
                if score > best:
                    options.append((-score, abs(step) + 3 * abs(degree), i, hx(tint) + f'{a:02X}'))
    if options:
        _, _, i, value = min(options)
        colors[DIFF_PAIR[i]] = value
