# /// script
# requires-python = ">=3.11"
# dependencies = ["pyobjc-framework-Cocoa; sys_platform == 'darwin'"]
# ///
# 从已生成的 VS Code 终端色板生成 macOS Terminal.app 主题, 手改 .terminal 会在下次生成时被覆盖.
# 用法: uv run tools/gen/gen_terminal.py [--font MapleMono-NF-CN] [--size 12]
import argparse, os, plistlib, sys

sys.dont_write_bytecode = True  # 不在 tools/ 下留 __pycache__
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d) for d in ('lib', 'gen', 'check')]
from AppKit import NSColor, NSFont, NSKeyedArchiver
from themes import ANSI, manifest
from themefile import load, parse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'terminal')

# 除配色与字体外只覆盖以下几项, 按键, 铃声, 滚动与 shell 退出行为沿用 Terminal.app 默认值
BASE = {
    'type': 'Window Settings', 'ProfileCurrentVersion': 2.09,
    'columnCount': 120, 'rowCount': 30,
    'CursorType': 2, 'CursorBlink': True,  # 2 = 竖线
    # 标题栏不显示描述文件名与窗口尺寸
    'ShowWindowSettingsNameInTitle': False, 'ShowDimensionsInTitle': False,
    # 关闭窗口或退出时从不询问(0 = 从不)
    'warnOnShellCloseAction': 0,
    # 粗体不借用亮色; 开启时 bold 文字会变色, Solarized 一类亮色为灰阶的配色尤其明显
    'UseBrightBold': False,
}


def archive(obj) -> bytes:
    d, err = NSKeyedArchiver.archivedDataWithRootObject_requiringSecureCoding_error_(obj, False, None)
    if d is None:
        raise SystemExit(f'归档失败: {err}')
    return bytes(d)


def color(rgb, alpha: float = 1.0) -> bytes:
    return archive(NSColor.colorWithSRGBRed_green_blue_alpha_(*rgb, alpha))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--font', default='MapleMono-NF-CN')
    ap.add_argument('--size', type=float, default=12)
    args = ap.parse_args()
    font = NSFont.fontWithName_size_(args.font, args.size)
    if font is None:
        print(f'字体 {args.font} 未安装, 改用 Menlo', file=sys.stderr)
        font = NSFont.fontWithName_size_('Menlo-Regular', args.size)
    os.makedirs(OUT, exist_ok=True)
    for t in manifest():
        colors = load(os.path.join(ROOT, 'themes', t['source']))['colors']
        def terminal(key):
            return color(parse(colors['terminal.' + key])[0])
        p = dict(BASE, name=t['label'], Font=archive(font))
        cursor = colors.get('terminalCursor.foreground') or colors['editorCursor.foreground']
        p.update(BackgroundColor=terminal('background'), TextColor=terminal('foreground'), TextBoldColor=terminal('foreground'),
                 CursorColor=color(parse(cursor)[0]), SelectionColor=terminal('selectionBackground'))
        for n in ANSI:
            p[f'ANSI{n}Color'] = terminal('ansi' + n)
            p[f'ANSIBright{n}Color'] = terminal('ansiBright' + n)
        path = os.path.join(OUT, t['name'] + '.terminal')
        with open(path, 'wb') as f:
            plistlib.dump(p, f, fmt=plistlib.FMT_XML)
        print('wrote', os.path.relpath(path, ROOT))
    return 0


if __name__ == '__main__':
    sys.exit(main())
