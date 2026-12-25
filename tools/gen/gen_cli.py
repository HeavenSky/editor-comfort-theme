# /// script
# requires-python = ">=3.11"
# ///
# 从已生成的 VS Code 主题安装 Claude Code 和 Codex 配色, 遇到不同内容的同名文件停止.
# 用法: uv run tools/gen/gen_cli.py
import json, os, plistlib, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / d) for d in ('lib', 'gen', 'check')]
import claude_theme, pool
from colorlib import h, hx
from gen_vscode import readable
from themes import manifest


def codex(name: str, theme: dict) -> bytes:
    c = theme['colors']
    bg, fg = c['terminal.background'], c['terminal.foreground']
    settings = [dict(settings=dict(background=bg, foreground=fg, selection=c['terminal.selectionBackground']))]
    # Codex 的代码块画在终端底色上, 不能直接沿用编辑区对比度或 VS Code 专有的选择器.
    for role, (scopes, _) in pool.ROLES.items():
        if role in ('text', 'prop_name'):
            continue
        color = pool.role_value(theme['tokenColors'], role, fg)
        if role == 'comment':
            color = c['terminal.ansiBrightBlack']
        elif role in ('inserted', 'deleted'):
            color = c['terminal.ansiGreen' if role == 'inserted' else 'terminal.ansiRed']
        value = hx(readable(h(color), h(bg), 4.65, 8.4))
        settings.append(dict(scope=scopes[0], settings=dict(foreground=value)))
    return plistlib.dumps(dict(name=name, settings=settings), sort_keys=False)


def files() -> dict[Path, bytes]:
    claude = Path(os.getenv('CLAUDE_CONFIG_DIR') or Path.home() / '.claude') / 'themes'
    codex_dir = Path(os.getenv('CODEX_HOME') or Path.home() / '.codex') / 'themes'
    out = {}
    for entry in manifest():
        short, term = claude_theme.from_theme(entry['name'])
        name = 'comfort-' + short
        mode, colors = claude_theme.build(term)
        errors = claude_theme.check(term['11'], h(colors['text']), colors)
        if errors:
            raise ValueError(f"{name}: {'; '.join(errors)}")
        data = dict(name=name, base=mode, overrides=colors)
        out[claude / (name + '.json')] = (json.dumps(data, indent=2) + '\n').encode()
        theme = json.loads((Path(claude_theme.PROJECT_THEMES) / entry['source']).read_text(encoding='utf-8'))
        out[codex_dir / (name + '.tmTheme')] = codex(name, theme)
    return out


def install(outputs: dict[Path, bytes]) -> None:
    pending = {}
    for path, data in outputs.items():
        if path.is_symlink() or (path.exists() and path.read_bytes() != data):
            raise FileExistsError(f'已有不同内容或符号链接, 未覆盖: {path}')
        if not path.exists():
            pending[path] = data
    for path, data in pending.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(data)
    print(f'共 {len(outputs)} 个主题文件, 新建 {len(pending)} 个.')


if __name__ == '__main__':
    try:
        install(files())
    except (OSError, ValueError) as error:
        sys.exit(str(error))
