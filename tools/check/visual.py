# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow>=11", "numpy>=2"]
# ///
"""离线检查色觉差异, 或分析隔离截图并在采集目录生成 visual.json 与 index.html.

Usage:
  uv run tools/check/visual.py palette
  uv run tools/check/visual.py report <采集目录>
  uv run tools/check/visual.py -h

Examples:
  uv run tools/check/visual.py report .ai-ctx/cache/visual/run1

缺帧、色板不匹配或明显退化时退出非零. 风险阈值用于回归筛查, 不衡量眼疲劳.
"""
import html, itertools, json, math, sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import metrics, levels, claude_theme
from colorlib import cr, h, hx, de2000, lum, oklch
from themes import manifest
from comfort import STATUS_GROUPS
from vision import MATRICES, ANSI_PAIRS, DIFF_PAIR, distances, CVD_TARGET

ROOT = Path(__file__).resolve().parents[2]
SCENES = ('editor', 'diff', 'terminal')
LEVELS = np.arange(256, dtype=np.float32) / 255
LINEAR = np.where(LEVELS <= .04045, LEVELS / 12.92, ((LEVELS + .055) / 1.055) ** 2.4)
WEIGHTS = np.array([.2126, .7152, .0722], dtype=np.float32)


def palette(theme):
    c = theme['colors']
    rows = []
    groups = [*STATUS_GROUPS, DIFF_PAIR] + [['terminal.ansi' + k for k in pair] for pair in ANSI_PAIRS]
    for group in groups:
        for a, b in itertools.combinations(group, 2):
            x, y = (levels.under(c, k, theme) for k in (a, b))
            if a.startswith('terminal.'):
                x, y = h(c[a]), h(c[b])
            scores = {mode: round(score, 2) for mode, score in distances(x, y).items()}
            rows.append(dict(keys=[a, b], original=round(de2000(x, y), 2), simulated=scores,
                             minimum=min(scores.values())))
    return sorted(rows, key=lambda r: r['minimum'])


def pixels(path):
    with Image.open(path) as image:
        if image.format != 'PNG':
            raise ValueError(f'需要无损 PNG: {path}')
        return np.asarray(image.convert('RGB'))


def histogram(image):
    # 像素而非颜色键计权. 相同填色跨行出现也累计面积, 不把稀疏的抗锯齿边缘当作整块背景.
    codes, counts = np.unique(image.reshape(-1, 3).astype(np.int32) @ np.array([65536, 256, 1], dtype=np.int32),
                              return_counts=True)
    size = image.shape[0] * image.shape[1]
    return [(tuple((int(code) >> bit & 255) / 255 for bit in (16, 8, 0)),
             float(n / size)) for code, n in zip(codes, counts) if n >= size * .0002]


def measure(image, bg):
    y = LINEAR[image] @ WEIGHTS
    energy = np.abs(np.log2((y + .05) / (lum(bg) + .05)))
    p = np.percentile(y, [5, 50, 95, 99, 99.9])
    colors = histogram(image)
    areas = []
    for rgb, share in colors:
        if share < .005:
            continue
        ratio = cr(rgb, bg)
        load = share * math.log2(ratio) * (1 + 4 * oklch(rgb)[1])
        areas.append(dict(rgb=hx(rgb), share=round(share, 5), contrast=round(ratio, 3), load=round(load, 5)))
    areas.sort(key=lambda a: -a['load'])
    distribution = np.histogram(y, bins=20, range=(0, 1))[0] / y.size
    return dict(histogram=distribution.round(6).tolist(), percentiles=[round(float(x), 5) for x in p],
                span=round(math.log2((p[-1]+.05)/(p[0]+.05)), 4),
                extreme=round(float((energy > math.log2(9)).mean()), 6), mean=round(float(y.mean()), 5),
                load=round(sum(a['load'] for a in areas), 5), areas=areas), colors


def compare(old, new, before, after):
    if old.shape != new.shape:
        raise ValueError('截图尺寸不同, 不能逐像素比较')
    delta = np.max(np.abs(old.astype(np.int16) - new), axis=2)
    changed = delta > 8
    flags = []
    if after['load'] > before['load'] * 1.25 + .02:
        flags.append('大色块负荷上升')
    if after['span'] > before['span'] + .5:
        flags.append('亮度跨度扩大')
    if after['extreme'] > before['extreme'] + .005:
        flags.append('极端反差面积增加')
    if changed.mean() > .15:
        flags.append('大范围像素变化')
    blocks = [(float(part.mean()), x, y) for y, row in enumerate(np.array_split(changed, 6))
              for x, part in enumerate(np.array_split(row, 8, axis=1))]
    share, x, y = max(blocks)
    return dict(changed=round(float(changed.mean()), 5), peakRegion=[x, y, round(share, 4)], flags=flags)


def probes(theme, scene, colors):
    c = theme['colors']
    area = 'terminal' if scene == 'terminal' else 'editor'
    targets = {area + '.background': (theme['term_bg'] if scene == 'terminal' else theme['bg'], .2)}
    if scene == 'diff':
        for key in DIFF_PAIR:
            targets[key] = (levels.under(c, key, theme), .001)
    elif scene == 'terminal':
        for idx, rgb in enumerate(theme['pal']):
            targets[f'ANSI {idx}'] = (rgb, .0002)
        term = {'11': theme['term_bg'], '10': theme['term_fg']}
        term.update({f'4;{i}': color for i, color in enumerate(theme['pal'])})
        _, custom = claude_theme.build(term)
        for key in ('diffAdded', 'diffRemoved', 'userMessageBackground'):
            targets['Claude ' + key] = (h(custom[key]), .002)
    results = {}
    for key, (expected, minimum) in targets.items():
        matches = [(de2000(expected, actual), hx(actual), share) for actual, share in colors if share >= minimum]
        if not matches:
            raise ValueError(f'{scene}: 无法定位 {key}')
        gap, observed, share = min(matches)
        results[key] = dict(expected=hx(expected), observed=observed, delta=round(gap, 3), share=round(share, 5))
    return results


def selection_probe(theme, region):
    # 采集程序选中 sample.ts 第 5、6 行. 从选区内的众数取实测值, 不能在整屏任选最接近的颜色.
    colors = histogram(region)
    if not colors:
        raise ValueError('选区取样区域为空')
    observed, share = max(colors, key=lambda pair: pair[1])
    keys = ['editor.selectionBackground', 'editor.inactiveSelectionBackground']
    options = [(levels.under(theme['colors'], key, theme), key) for key in keys]
    expected, key = min(options, key=lambda pair: de2000(observed, pair[0]))
    return key, dict(expected=hx(expected), observed=hx(observed), share=round(share, 4),
                     delta=round(de2000(expected, observed), 3))


def inspect(path, theme, scene):
    image = pixels(path)
    bg = theme['term_bg'] if scene == 'terminal' else theme['bg']
    result, _ = measure(image, bg)
    # 排除标题栏、左侧工作台和底部通知, 避免把相同颜色的控件错认作代码或终端.
    height, width = image.shape[:2]
    content = image[int(.09 * height):int(.79 * height), int(.25 * width):int(.97 * width)]
    result['probes'] = probes(theme, scene, histogram(content))
    if scene == 'editor':
        region = image[round(height*.206):round(height*.26), round(width*.30):round(width*.55)]
        key, probe = selection_probe(theme, region)
        result['probes'][key] = probe
    result['mismatch'] = [k for k, v in result['probes'].items() if v['delta'] > 3]
    return image, result


def html_report(data):
    esc = html.escape
    parts = ['''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>主题视觉回归</title>
<style>body{font:16px/1.6 system-ui;margin:3%;background:#232629;color:#ced4d8}img{width:100%}
section{display:flex;gap:1rem}figure{margin:0;flex:1}a{color:#93c9de}summary{cursor:pointer}
@media(max-width:800px){section{display:block}}.hist{display:flex;gap:3px;align-items:end;height:48px}
.hist i{background:#93c9de;flex:1;min-height:1px}select{background:#343943;color:inherit}
strong{color:#efb079}select{padding:.4rem}small{color:#a8b3ba}</style>
<h1>主题视觉回归</h1><p>同一窗口前后对照 · 点击图片查看原尺寸 · 色觉模拟仅供排查</p>
<p>亮度为相对亮度，跨度为 P99.9 到 P5 的对比度取 log₂。色块负荷按面积、反差和彩度计权，越高越需要复核。<br>
终端使用离线 CLI 输出与代码、对话、Diff 样例，不代表在线会话。亮度直方图从暗到亮分 20 档，柱高按面积平方根显示。</p>
<label>截图模拟 <select onchange="document.body.style.setProperty('--vision',this.value)">
<option value="none">原图</option>''']
    for mode, label in zip(MATRICES, ('红色觉缺失', '绿色觉缺失', '蓝色觉缺失')):
        parts.append(f'<option value="url(#{mode})">{label}</option>')
    parts.append('</select></label><svg width="0" height="0">')
    for mode, matrix in MATRICES.items():
        values = ' '.join(' '.join(map(str, row)) + ' 0 0' for row in matrix) + ' 0 0 0 1 0'
        parts.append(f'<filter id="{mode}" color-interpolation-filters="linearRGB"><feColorMatrix values="{values}"/></filter>')
    parts.append('</svg><style>img{filter:var(--vision,none)}</style>')
    items = list(data['themes'].values())
    old = sum(it['beforeRisk'] for it in items) if 'beforeRisk' in items[0] else '—'
    current = sum(it['risk'] for it in items)
    parts.append(f'<p>VS Code {esc(data["vscode"])} · 模拟色差低于 {CVD_TARGET:g} 的颜色对：{old} → {current}</p>')
    for name, item in data['themes'].items():
        for pair in item['cvd']:
            if pair['minimum'] < CVD_TARGET:
                parts.append(f'<strong>{name}: {esc(" / ".join(pair["keys"]))} · {pair["minimum"]}</strong><br>')
    parts.append('<p>')
    for name in data['themes']:
        parts.append(f'<a href="#{name}">{name}</a> · ')
    parts.append('</p>')
    for name, item in data['themes'].items():
        parts.append(f'<h2 id="{name}">{name}</h2><details><summary>色觉模拟最小色差 ΔE00: {item["cvd"][0]["minimum"]} · '
                     f'风险对数 {item.get("beforeRisk", "—")} → {item["risk"]}</summary>')
        for pair in item['cvd']:
            parts.append(f'<div>{esc(" / ".join(pair["keys"]))}: {esc(str(pair["simulated"]))}</div>')
        parts.append('</details>')
        for scene, row in item['scenes'].items():
            diff = row.get('comparison')
            note = f'变化像素 {diff["changed"]:.2%}' if diff else ''
            parts.append(f'<h3>{scene} · {note} <strong>{esc(" / ".join(row["flags"]))}</strong></h3><section>')
            for key, label in [('base', '基线'), ('current', '当前')]:
                if key not in row:
                    continue
                r = row[key]
                src = f'{key}-{name}-{scene}.png'
                bars = ''.join(f'<i title="{i*5}–{(i+1)*5}%: {p:.2%}" style="height:{100*math.sqrt(p):.2f}%"></i>'
                               for i,p in enumerate(r['histogram']))
                parts.append(f'<figure><a href="{src}"><img loading="lazy" src="{src}" alt="{name} {label}"></a>'
                             f'<figcaption>{label} · 负荷 {r["load"]} · 跨度 {r["span"]} · 极端反差 {r["extreme"]:.2%}</figcaption>'
                             f'<div class="hist">{bars}</div></figure>')
            parts.append('</section><details><summary>当前帧取样和高负荷色块</summary>')
            for k, v in row['current']['probes'].items():
                parts.append(f'<div>{esc(k)}: 预期 {v["expected"]}, 实测近色 {v["observed"]}, ΔE00 {v["delta"]}</div>')
            for v in row['current']['areas'][:4]:
                parts.append(f'<div>{v["rgb"]}: 占屏 {v["share"]:.1%}, 对比度 {v["contrast"]}, 负荷 {v["load"]}</div>')
            parts.append('</details>')
    return '\n'.join(parts) + '</html>\n'


def report(folder):
    run = json.loads((folder / 'capture.json').read_text())
    base = (folder / 'base').is_dir()
    groups = ['current', 'base'] if base else ['current']
    names = [t['name'] for t in manifest()]
    expected = {f'{key}-{name}-{scene}' for key in groups for name in names for scene in SCENES}
    if set(run['frames']) != expected:
        raise ValueError('采集清单与主题或场景不一致, 需要重新采集')
    data = dict(vscode=run['vscode'], cli=json.loads((folder / 'cli.json').read_text()), themes={})
    failed = 0
    for name in names:
        themes = {key: metrics.from_vscode(str(folder / key / (name + '.json'))) for key in groups}
        result = dict(cvd=palette(themes['current']), scenes={})
        def risk(pairs):
            return {tuple(r['keys']) for r in pairs if r['minimum'] < CVD_TARGET}
        risks = risk(result['cvd'])
        result['risk'] = len(risks)
        if base:
            result['baseCvd'] = palette(themes['base'])
            old = risk(result['baseCvd'])
            result['beforeRisk'] = len(old)
            result['newRisks'] = sorted(risks - old)
            if result['newRisks']:
                failed += 1
                print(name, '新增色觉风险', result['newRisks'])
        data['themes'][name] = result
        for scene in SCENES:
            shots = {key: inspect(folder / f'{key}-{name}-{scene}.png', t, scene) for key, t in themes.items()}
            row = {key: r for key, (_, r) in shots.items()}
            flags = [f'{key} 像素不符: {k}' for key in groups for k in row[key]['mismatch']]
            if base:
                row['comparison'] = compare(shots['base'][0], shots['current'][0], row['base'], row['current'])
                flags += row['comparison']['flags']
                if row['current']['probes'].keys() != row['base']['probes'].keys():
                    flags.append('两帧控件焦点状态不同')
            row['flags'] = flags
            result['scenes'][scene] = row
            if flags:
                print(name, scene, *flags)
                failed += 1
    (folder / 'visual.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    (folder / 'index.html').write_text(html_report(data))
    print(f'{len(expected)} 帧, {failed} 组异常, 另有 {sum(i["risk"] for i in data["themes"].values())} 对色觉风险. 报告: {folder / "index.html"}')
    return int(failed > 0)


def main(args):
    if not args or args in (['-h'], ['--help']):
        print(__doc__)
        return 0 if args else 2
    if args == ['palette']:
        for t in manifest():
            pairs = palette(metrics.from_vscode(str(ROOT / 'themes' / t['source'])))
            print(t['name'], f'模拟色差低于 {CVD_TARGET:g}:', sum(p['minimum'] < CVD_TARGET for p in pairs),
                  '最接近:', pairs[0]['keys'], pairs[0]['minimum'])
        return 0
    if len(args) == 2 and args[0] == 'report':
        return report(Path(args[1]))
    sys.exit('未知参数, 用 -h 查看用法')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
