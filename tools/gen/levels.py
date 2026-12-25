# 分层门槛: 读 assets/levels.json(tools/lab/threshold-lab.mjs export 生成), 按 颜色键 -> 级 与 颜色键 -> 实测底色键 的配对,
# 检查并修复低于修复下限 / 绝对下限的界面颜色; 调色步骤 level_floor(gen_vscode.py)与分层门禁(metrics.py)共用这一份口径.
# 相对指标 rd = OKLab 明度差 / 本主题正文(editor.foreground 于 editor.background)明度差 x 100; 绝对指标: apca = APCA Lc, de = OKLab ΔE x 100.
# 只处理主题自己定义了的键(没定义的由 VS Code 推导, 这里算不出推导值); 禁用状态不设下限; 与底色同色(ΔE < levels.json 的 sameColorDE, 即 OKLab 可辨差)的线条是原设计不画, 豁免.
# 配对的底色键按普查出现次数排序, 第一个最可靠; 其余可能是按颜色值反查来的同色键: 修复先求全部达标, 做不到只保证第一个, 门禁只判第一个.
# 前景键有同名底色键(xxx.activeForeground -> xxx.activeBackground)且主题定义了时, 它排第一: 普查按值反查可能认成同色的别的底色键(如 Ayu 的按钮底).
# 底色弱(层次底)这里整体跳过(不修不门禁), 报告在 tools/lab/threshold-lab.mjs: 原主题常故意做平再靠边框区分(如 One Light 白输入框), 它又是字与选区的底, 改它会连锁带动别的颜色.
# 终端颜色(terminal.*)不在这里处理, 由 themes.py 的终端步骤与门禁负责.
# 只有字可以调到底色的另一侧(深底浅字 <-> 浅底深字), 翻过去时优先取本主题的编辑区底 / 正文; 线条与底色只往底色有余地的一侧调(浅底往暗, 深底往亮), 不反转原设计.
import json, math, os, re

from colorlib import Rgb, blend, cr, de2000, fit, from_oklch, h, hx, lum, oklch, sat
from comfort import BADGE_PAIRS
from themefile import parse_alpha as parse

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'levels.json')
_DOC = None


def doc() -> dict:
    global _DOC
    if _DOC is None:
        _DOC = json.load(open(PATH, encoding='utf-8'))
    return _DOC


def apca(txt: Rgb, bg: Rgb) -> float:
    """APCA-W3 0.0.98G-4g 的 |Lc|."""
    y = lambda c: 0.2126729 * c[0] ** 2.4 + 0.7151522 * c[1] ** 2.4 + 0.0721750 * c[2] ** 2.4
    clamp = lambda v: v if v > 0.022 else v + (0.022 - v) ** 1.414
    t, b = clamp(y(txt)), clamp(y(bg))
    if abs(b - t) < 0.0005:
        return 0.0
    if b > t:
        s = (b ** 0.56 - t ** 0.57) * 1.14
        out = 0 if s < 0.1 else s - 0.027
    else:
        s = (b ** 0.65 - t ** 0.62) * 1.14
        out = 0 if s > -0.1 else s + 0.027
    return abs(out) * 100


def _lab(c: Rgb) -> tuple[float, float, float]:
    L, C, H = oklch(c)
    return L, C * math.cos(H), C * math.sin(H)


def dl(a: Rgb, b: Rgb) -> float:
    return abs(oklch(a)[0] - oklch(b)[0]) * 100


def de(a: Rgb, b: Rgb) -> float:
    return math.dist(_lab(a), _lab(b)) * 100


def body_dl(colors: dict, t: dict) -> float:
    fg, bg = parse(colors.get('editor.foreground')), parse(colors.get('editor.background'))
    return max(1.0, dl(fg[0] if fg else t['fg'], bg[0] if bg else t['bg']))


_DEFAULTS = None


def _defaults() -> dict:
    global _DEFAULTS
    if _DEFAULTS is None:
        docs = os.path.join(os.path.dirname(PATH), 'vscode', 'color-docs.json')
        with open(docs, encoding='utf-8') as f:
            _DEFAULTS = {k: v.get('defaults') or {} for k, v in json.load(f)['colors'].items()}
    return _DEFAULTS


def _hsl_l(c: Rgb, f: float) -> Rgb:
    """VS Code Color.lighten / darken: HSL 明度乘 (1 + f), f 为负即变暗."""
    import colorsys
    hh, l, ss = colorsys.rgb_to_hls(*c)
    return colorsys.hls_to_rgb(hh, min(1.0, max(0.0, l * (1 + f))), ss)


def _q(c: Rgb) -> Rgb:
    return tuple(round(min(1.0, max(0.0, v)) * 255) / 255 for v in c)


def resolve(colors: dict, key: str, dark: bool, _depth: int = 0) -> tuple[Rgb, float] | None:
    """键的实际取值: 主题定义了用主题值, 否则按 VS Code 默认值表达式(assets/vscode/color-docs.json)推导; 推导不出返回 None.
    withOpacity 替换 alpha, transparent 则乘原 alpha. withoutOverrides 读取主题本身的值."""
    p = parse(colors.get(key))
    if p is not None or _depth > 20:
        return p
    expr = _defaults().get(key, {}).get('dark' if dark else 'light')
    if not isinstance(expr, str):
        return None
    toks = re.findall(r'#[0-9A-Fa-f]+|[A-Za-z][\w.-]*|-?\d*\.?\d+|[(),]', expr)
    pos = 0

    def node():
        nonlocal pos
        tok = toks[pos]
        pos += 1
        if pos < len(toks) and toks[pos] == '(':
            pos += 1
            args = []
            while toks[pos] != ')':
                args.append(node())
                if toks[pos] == ',':
                    pos += 1
            pos += 1
            return (tok, args)
        return tok

    def ev(n):
        if isinstance(n, tuple):
            fn, args = n
            if fn == 'oneOf':
                for x in args:
                    v = ev(x)
                    if v is not None:
                        return v
                return None
            if fn == 'ifDefinedThenElse':
                return ev(args[1] if parse(colors.get(args[0])) is not None else args[2])
            c = ev(args[0])
            if c is None:
                return None
            rgb, a = c
            num = lambda i: float(args[i])
            if fn == 'transparent':
                return rgb, a * num(1)
            if fn == 'withOpacity':
                return rgb, num(1)
            if fn == 'withoutOverrides':
                # 此处只有主题色板, 不含用户或临时覆盖.
                return c
            if fn == 'lessProminent':
                # 往底色方向推 factor 比例的亮度差(Color.getLighterColor / getDarkerColor), 再乘透明度; 取不到底色时只乘 factor x transparency
                b = ev(args[1])
                if b is None:
                    return rgb, a * num(2) * num(3)
                l1, l2 = lum(rgb), lum(b[0])
                if (l1 + 0.05) / (l2 + 0.05) < 1:
                    return _q(_hsl_l(rgb, num(2) * (l2 - l1) / max(l2, 1e-9))), a * num(3)
                # 两色都是纯黑时 l1 = l2 = 0, 分母兜底(分子同为 0, 结果不变色)
                return _q(_hsl_l(rgb, -num(2) * (l1 - l2) / max(l1, 1e-9))), a * num(3)
            if fn in ('lighten', 'darken'):
                return _q(_hsl_l(rgb, num(1) if fn == 'lighten' else -num(1))), a
            if fn == 'opaque':
                b = ev(args[1])
                return (_q(blend(rgb, b[0], a)), 1.0) if b and a < 1 else (rgb, a)
            if fn == 'mix':
                b = ev(args[1])
                f = num(2)
                return (_q(tuple(x + (y - x) * f for x, y in zip(rgb, b[0]))), a + (b[1] - a) * f) if b else None
            return None
        if n.startswith('#'):
            return parse(n)
        return resolve(colors, n, dark, _depth + 1)

    try:
        return ev(node())
    except (IndexError, ValueError):
        return None


def under(colors: dict, key: str, t: dict) -> Rgb:
    """底色键的实际颜色: 半透明的叠在编辑区底上; 主题没定义时按 VS Code 默认值推导, 推导不出按编辑区底近似."""
    p = resolve(colors, key, t['dark'] if 'dark' in t else lum(t['bg']) < 0.2)
    if p is None:
        return t['bg']
    rgb, a = p
    return blend(rgb, t['bg'], a) if a < 1 else rgb


def exempt(key: str, level: str) -> bool:
    """不设下限的键: 禁用状态, 以及底色弱(层次底, 报告见 tools/lab/threshold-lab.mjs)."""
    return bool(re.search('disabled', key, re.I)) or level == '底色弱'


# 门禁(check)与线条 / 底色修复(short)的余量: 差不到它的不算越线
SLACK = 0.05


def below(rd: float, ab: float, lv: dict, slack: float) -> bool:
    """相对指标低于修复下限或绝对指标低于绝对下限(各留 slack 余量); lv 为 levels.json 的一级."""
    return rd < lv['lo'] - slack or ab < lv['abs'] - slack


def measure(c: Rgb, bg: Rgb, level: str, base: float) -> tuple[float, float]:
    lv = doc()['levels'][level]
    return dl(c, bg) / base * 100, (apca(c, bg) if lv['abs_metric'] == 'apca' else de(c, bg))


def short(c: Rgb, a: float, bgs: list[Rgb], level: str, base: float) -> bool:
    """字(内容 / 暗化)按下限本身判, 不留 check 的 0.05 余量: 实际渲染还有取整与半透明叠色, 卡在余量里的字在排查报告里会差零点几.
    线条与底色仍留余量: 它们只往底色有余地的一侧调, 差零点几就修会把原本比底色暗的线翻成比底色亮."""
    lv = doc()['levels'][level]
    slack = 0 if level[:2] in ('内容', '暗化') else SLACK
    for bg in bgs:
        fg = blend(c, bg, a) if a < 1 else c
        if below(*measure(fg, bg, level, base), lv, slack):
            return True
    return False


def targets(colors: dict, t: dict) -> list[tuple[str, str, list[str]]]:
    """要检查的 (键, 级, 底色键们): 主题定义了该键, 且有实测配对; 按 底色 -> 线条 -> 字 的顺序, 字按调整后的底色判断."""
    d = doc()
    order = {'底色': 0, '线条': 1, '内容': 2, '暗化': 2}
    out = []
    for k, unders in d['pairs'].items():
        lv = d['keyLevels'].get(k, '')
        if lv[:2] not in order or parse(colors.get(k)) is None or k.startswith('terminal.'):
            continue
        own = re.sub(r'(?i)foreground$', lambda m: 'Background' if m.group(0)[0] == 'F' else 'background', k)
        if own != k and parse(colors.get(own)) is not None:
            unders = [own] + [u for u in unders if u != own]
        elif own != k and unders and unders[0] in ACCENT_FILLS and resolve(colors, own, lum(t['bg']) < 0.2):
            # 同色反查可能把按钮底误作输入选项底, 优先使用可解析的控件自身默认底色.
            unders = [own]
        out.append((k, lv, unders))
    return sorted(out, key=lambda x: (order[x[1][:2]], x[0]))


def same_color(c: Rgb, a: float, bgs: list[Rgb], key: str, level: str) -> bool:
    """原设计不画: 全透明(alpha 0)的一律算; 线条与第一个配对底色(它所在的那块底, 如 tab.activeBorder 于活动标签底)同色(ΔE < sameColorDE)也算,
    焦点框 / 选区 / 当前匹配(exemptSameColor)除外. 底色弱在调用方已由 exempt 跳过, 这里不再判."""
    if a <= 0.5 / 255:
        return True
    if not level.startswith('线条') or re.search(doc()['exemptSameColor'], key, re.I):
        return False
    return de(blend(c, bgs[0], a) if a < 1 else c, bgs[0]) < doc().get('sameColorDE', 1)


def button_groups() -> dict[str, tuple[str, str]]:
    """从注册表找出有常态底色、前景和悬停底色的按钮, 包括容器内嵌的按钮."""
    keys = _defaults()
    groups = {}
    for key in keys:
        if 'button' not in key.lower() or not key.lower().endswith('foreground'):
            continue
        prefix = key[:-len('foreground')]
        base, hover = ('background', 'hoverBackground') if prefix.endswith('.') else ('Background', 'HoverBackground')
        if prefix + base in keys and prefix + hover in keys:
            groups[prefix + base] = (key, prefix + hover)
    return groups


def primary_button(key: str) -> bool:
    return key in ('button.background', 'extensionButton.prominentBackground') or key.endswith('.buttonBackground')


SMALL_TEXT_MIN = 4.5
HOVER_DE_MIN, HOVER_DE_MAX = 2.0, 10.0
BUTTON_SURFACE_MIN, BUTTON_SURFACE_MAX = 1.7, 3.0
BADGE_CHROMA_MAX = 0.055
ACCENT_FILLS = ('button.background', 'badge.background', 'activityBarBadge.background', 'profileBadge.background')
LIGHT_INK_THRESHOLD = 4.0


def hover_color(bg: Rgb, over: Rgb, fg: tuple[Rgb, float], side: Rgb | None) -> Rgb | None:
    """优先保持色相、彩度和悬停方向. 明度空间不够时尝试调彩度, 以输出的 8 位通道复核."""
    L, C, H = oklch(bg)
    for scale in (1, 0.75, 1.25, 0.5):
        choices = []
        for i in range(-32, 33):
            if not 0 < L + i / 200 < 1:
                continue
            candidate = _q(from_oklch(L + i / 200, C * scale, H))
            if side and not BUTTON_SURFACE_MIN < cr(candidate, side) < BUTTON_SURFACE_MAX:
                continue
            if cr(blend(fg[0], candidate, fg[1]), candidate) < SMALL_TEXT_MIN:
                continue
            gap = de2000(bg, candidate)
            if HOVER_DE_MIN <= gap <= HOVER_DE_MAX:
                reverse = (lum(candidate) - lum(bg)) * (lum(over) - lum(bg)) < 0
                choices.append((reverse, abs(gap - 5) + 0.2 * de2000(over, candidate), candidate))
        if choices:
            return min(choices)[2]
    return None


def small_text(colors: dict, t: dict, *, repair: bool, white_cap: tuple[float, float] | None = None) -> list[str]:
    # 仅按正文相对明度调色会在蓝底上留下红字. 按实际叠色检查, 包括继承活动栏颜色的徽标.
    issues = []
    dark = lum(t['bg']) < 0.2
    buttons = button_groups()
    for bk, fk in BADGE_PAIRS + [(k, v[0]) for k, v in buttons.items()]:
        fg, fill = resolve(colors, fk, dark), resolve(colors, bk, dark)
        if not fg or not fill:
            if bk in buttons:
                issues.append(f'{bk} 或 {fk} 未解析')
            continue
        # 透明按钮在侧栏里绘制时, 常态和悬停态须使用相同的实际衬底.
        backing = under(colors, 'sideBar.background', t) if bk in buttons else t['bg']
        bg = blend(fill[0], backing, fill[1])
        ink = blend(fg[0], bg, fg[1])
        if cr(ink, bg) < SMALL_TEXT_MIN or (bk not in buttons and oklch(ink)[1] > BADGE_CHROMA_MAX):
            if repair:
                candidates = (t['bg'], t['fg'], h('#F5F5F5'), h('#191919'), h('#0D0D0D'), h('#FFFFFF'), h('#000000'))
                ink = next(c for c in candidates if oklch(c)[1] <= BADGE_CHROMA_MAX and cr(c, bg) >= SMALL_TEXT_MIN)
                # 灰白字过亮时压低色块, 否则补足对比度的步骤会再次把文字推回纯白.
                if white_cap and oklch(ink)[0] > white_cap[0]:
                    for i in range(101):
                        candidate = h(hx(blend(t['bg'], bg, i / 100)))
                        if cr(t['fg'], candidate) >= SMALL_TEXT_MIN + 0.1:
                            ink = t['fg']
                            bg = candidate
                            colors[bk] = hx(bg)
                            break
                colors[fk] = hx(ink)
                fg = ink, 1.0
            else:
                issues.append(f'{fk} 于 {bk}: 对比度 {cr(ink, bg):.2f}, 彩度 {oklch(ink)[1]:.3f}')
        # 对比度刚好跨过黑白字分界时, 保持强调控件的浅字方向, 调低底色明度.
        flip = (bk in ACCENT_FILLS or primary_button(bk)) and cr(h('#FFFFFF'), bg) >= LIGHT_INK_THRESHOLD and lum(ink) <= lum(bg)
        if flip:
            if not repair:
                issues.append(f'{fk} 在中深色底上应使用浅字')
                continue
            ink = t['fg'] if dark else t['bg']
            fg = ink, 1.0
            bg = h(hx(fit(bg, ink, lo=SMALL_TEXT_MIN + 0.15, s=min(sat(bg), 0.8))))
            colors[bk], colors[fk] = hx(bg), hx(ink)
        if bk not in buttons:
            continue
        hover = buttons[bk][1]
        hover_fill = resolve(colors, hover, dark)
        if not hover_fill:
            issues.append(f'{hover} 未解析')
            continue
        over = blend(hover_fill[0], backing, hover_fill[1])
        ratio = cr(blend(fg[0], over, fg[1]), over)
        delta = de2000(bg, over)
        if ratio >= SMALL_TEXT_MIN and HOVER_DE_MIN <= delta <= HOVER_DE_MAX:
            continue
        if not repair:
            issues.append(f'{fk} 于 {hover}: 对比度 {ratio:.2f}, 与常态色差 {delta:.2f}')
            continue
        side = under(colors, 'sideBar.background', t) if dark and primary_button(bk) else None
        candidate = hover_color(bg, over, fg, side)
        if candidate is None:
            raise ValueError(f'{hover}: 文字可读性和悬停色差无法同时满足')
        colors[hover] = hx(candidate)
    return issues


def check(colors: dict, t: dict) -> list[str]:
    """越线项: '键(级) 于 底色键 rd x < 下限' 或 绝对指标不足(留 SLACK 余量); 豁免的不报. 只判第一个(最可靠的)底色键."""
    base, out = body_dl(colors, t), small_text(colors, t, repair=False)
    for k, lv, unders in targets(colors, t):
        c, a = parse(colors[k])
        bgs = [under(colors, u, t) for u in unders]
        if exempt(k, lv) or same_color(c, a, bgs, k, lv):
            continue
        L = doc()['levels'][lv]
        for u, bg in zip(unders[:1], bgs[:1]):
            fg = blend(c, bg, a) if a < 1 else c
            rd, ab = measure(fg, bg, lv, base)
            if below(rd, ab, L, SLACK):
                out.append(f"{k}({lv}) 于 {u}: rd {rd:.1f} / {L['abs_metric']} {ab:.1f}, 下限 {L['lo']} / {L['abs']}")
    return out


def fix(colors: dict, t: dict, white_cap: tuple[float, float] | None = None) -> list[str]:
    """把低于修复下限 / 绝对下限的键提到刚好达标: 半透明的先加不透明度; 不够再只调 OKLCH 明度(远离底色), 色相与彩度不变(出色域时降彩度).
    字(内容 / 暗化)那一侧到头仍不够时可以翻到底色的另一侧; 翻侧时改取本主题在那一侧的编辑区底 / 正文(比按原色相刚好达标的颜色更清楚才用, 此时色相与彩度会变).
    white_cap = (明度上限, 彩度上限): 无彩色(彩度不超过上限)的颜色往亮调时最高到该明度, 不够换另一侧; 与调色步骤 white_cap 配合, 不把压下去的近纯白再推回去
    (gen_vscode 传近纯白门槛下方一点: 字仍可提到比 white_cap 的 0.88 更亮以保对比度, 但不回到近纯白)."""
    base, log = body_dl(colors, t), []
    for k, lv, unders in targets(colors, t):
        c, a = parse(colors[k])
        bgs = [under(colors, u, t) for u in unders]
        if exempt(k, lv) or same_color(c, a, bgs, k, lv) or not short(c, a, bgs, lv, base):
            continue
        before = colors[k]
        while a < 1 and short(c, a, bgs, lv, base):
            a = min(1.0, a + 0.02)
        if not short(c, a, bgs, lv, base) and not short(c, round(a * 255) / 255, bgs, lv, base):
            colors[k] = hx(c) + ('%02X' % round(a * 255) if a < 1 else '')
            log.append(f'{k}({lv}) {before} -> {colors[k]} 加不透明度')
            continue
        L0, C0, H0 = oklch(c)
        # 往远离主要底色的方向调明度; 那一侧到头仍不够时换另一侧; 全部底色都做不到时只保证第一个
        main = oklch(bgs[0])[0]
        done = False
        for group in ([bgs, bgs[:1]] if len(bgs) > 1 else [bgs]):
            # 字: 先往远离底色的一侧, 到头不够再换另一侧; 线条与底色: 只往底色有余地的一侧(浅底往暗, 深底往亮), 与原值稍亮稍暗无关
            top = white_cap[0] if white_cap and C0 <= white_cap[1] else 1.0
            ends = ([top, 0.0] if L0 >= main else [0.0, top]) if lv[:2] in ('内容', '暗化') else [0.0 if main >= 0.5 else top]
            for i, end in enumerate(ends):
                if short(from_oklch(end, C0, H0), 1.0, group, lv, base):
                    continue
                lo_, hi_ = L0, end
                for _ in range(30):
                    mid = (lo_ + hi_) / 2
                    lo_, hi_ = (mid, hi_) if short(from_oklch(mid, C0, H0), 1.0, group, lv, base) else (lo_, mid)
                # 写成 #RRGGBB 的取整可能又落回线下, 再往同一方向推一小步
                step = 0.002 if end > L0 else -0.002
                for _ in range(50):
                    if not short(h(hx(from_oklch(hi_, C0, H0))), 1.0, group, lv, base):
                        break
                    hi_ = min(1.0, max(0.0, hi_ + step))
                colors[k] = hx(from_oklch(hi_, C0, H0))
                # 字翻到另一侧时原色已留不住, 刚好达标的颜色既不是主题的颜色也偏淡: 改取本主题在那一侧的编辑区底 / 正文(更靠那一侧的),
                # 比它更清楚才用(如 Dracula Dark 粉色徽标上的字取 #282A36)
                own = [p[0] for p in (parse(colors.get('editor.background')), parse(colors.get('editor.foreground'))) if p]
                own = [x for x in own if (oklch(x)[0] - main) * (end - main) > 0]
                if i and own:
                    pick = max(own, key=lambda x: abs(oklch(x)[0] - main))
                    if not short(pick, 1.0, group, lv, base) and cr(pick, bgs[0]) > cr(h(colors[k]), bgs[0]):
                        colors[k] = hx(pick)
                log.append(f'{k}({lv}) {before} -> {colors[k]}' + ('' if group is bgs else ' (只保证主要底色)'))
                done = True
                break
            if done:
                break
        if not done:
            log.append(f'{k}({lv}) {before} 无法达标(明度到头仍不足), 未改')
    small_text(colors, t, repair=True, white_cap=white_cap)
    return log
