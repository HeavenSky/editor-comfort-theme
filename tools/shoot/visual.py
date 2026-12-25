# /// script
# requires-python = ">=3.11"
# ///
"""启动独立 VS Code 实例, 在新目录保存主题、渲染截图及离线 CLI 样例. 可能占用前台.

Usage:
  uv run tools/shoot/visual.py <新目录> [基线主题目录] [--samples <脱敏样例目录>]
  uv run tools/shoot/visual.py -h

需要 macOS、VS Code、cua-driver 屏幕权限、Codex 与 Claude Code. 运行前须获屏幕操作授权.
基线目录应包含同名主题 JSON, 只读颜色数据. 不读用户会话, 不向模型发请求.
--samples  仅回放指定目录里已脱敏的 codex.ansi 和 claude.ansi, 各 1–6 行.
           只接受文本与 SGR 颜色样式. 原文会进入截图, 切勿提供凭据或私有信息.

Examples:
  uv run tools/shoot/visual.py .ai-ctx/cache/visual/run1
"""
import argparse, json, os, plistlib, re, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/gen'))
import gen_cli, claude_theme
from colorlib import h
from themes import manifest, ANSI

APP = Path('/Applications/Visual Studio Code.app')
SCENES = ('editor', 'diff', 'terminal')


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf8')


def cua(tool, **args):
    result = subprocess.run(['cua-driver', 'call', tool], input=json.dumps(args), capture_output=True,
                            timeout=16, text=True, check=True)
    return json.loads(result.stdout)


def safe_lines(text):
    # 只允许样式转义. OSC 剪贴板、链接和光标控制序列都不应由回放触发.
    plain = re.sub(r'\x1b\[[0-9;:]*m', '', text)
    if (not plain.strip() or len(text) > 8192 or len(plain.splitlines()) > 6
            or re.search(r'[\x00-\x09\x0b-\x1f\x7f-\x9f]', plain)):
        raise ValueError('CLI 样例必须是 1–6 行非空文本, 只能包含 SGR 样式')
    if any(len(line) > 90 for line in plain.splitlines()):
        raise ValueError('CLI 样例每行不能超过 90 字符')
    return text.splitlines()


def local_cli(home, samples):
    env = dict(HOME=str(home), CODEX_HOME=str(home / '.codex'), CLAUDE_CONFIG_DIR=str(home / '.claude'),
               PATH=os.environ['PATH'], LANG='en_US.UTF-8', TERM='xterm-256color', FORCE_COLOR='1')
    def read(name, arg):
        executable = shutil.which(name)
        if not executable:
            raise RuntimeError(f'找不到 {name}, 未采集')
        return subprocess.run(['/usr/bin/sandbox-exec', '-p', '(version 1)(allow default)(deny network*)',
                               executable, arg], cwd=home, env=env, capture_output=True,
                              check=True, timeout=12, text=True).stdout.strip()
    result = {}
    for name in ('codex', 'claude'):
        text = ((samples / (name + '.ansi')).read_text() if samples else
                '\n'.join(read(name, '--help').splitlines()[:6]))
        result[name] = dict(version=safe_lines(read(name, '--version'))[0], lines=safe_lines(text),
                            source='ANSI' if samples else '--help')
    return result


def replay(theme, cli):
    c = theme['colors']
    term = {'11': h(c['terminal.background']), '10': h(c['terminal.foreground'])}
    for i, slot in enumerate(ANSI * 2):
        term[f'4;{i}'] = h(c['terminal.ansi' + ('Bright' if i >= 8 else '') + slot])
    _, colors = claude_theme.build(term)
    tm = plistlib.loads(gen_cli.codex('preview', theme))['settings']
    code = {x['scope']: x['settings']['foreground'] for x in tm[1:]}

    def paint(text, ink, bg=None):
        def rgb(v):
            return ';'.join(str(x) for x in bytes.fromhex(v.lstrip('#')))
        prefix = '38;2;' + rgb(ink) + (';48;2;' + rgb(bg) if bg else '')
        return f'\033[{prefix}m{text}\033[0m'

    lines = []
    for name, data in cli.items():
        lines += [f'  {name}  |  {data["version"]}  |  {data["source"]}']
        lines.extend('  ' + s for s in data['lines'] if s)
        lines[-1] += '\033[0m'
    lines += ['', '  Codex  /  sample patch',
              paint('  - const limit = 10;', code['markup.deleted']),
              paint('  + const limit = 20;', code['markup.inserted']),
              paint('    export ', code['keyword']) + paint('function ', code['storage.type']) +
              paint('render()', code['entity.name.function']) + paint('  // preview only', code['comment']),
              '', '  Claude Code  /  sample response',
              paint('  > Review the changes and run tests'.ljust(76), colors['text'], colors['userMessageBackground']),
              paint('    Read src/render.ts  (32 lines)', colors['inactive'])]
    for kind, line in [('Removed', '- return items.slice(0, 10);'), ('Added', '+ return items.slice(0, 20);')]:
        for i in range(3):
            lines.append(paint(('  ' + line if i == 1 else '    // context').ljust(76),
                               colors['text'], colors['diff' + kind]))
    lines.extend(['  \033[32mPASS\033[0m    \033[33mWARN\033[0m    \033[31mERROR\033[0m    \033[90msecondary text\033[0m',
                  '  ' + ''.join(f'\033[{i}m     \033[0m' for i in [*range(40, 48), *range(100, 108)])])
    return '\r\n'.join(lines)


def prepare(root, out, baseline, samples):
    ext, ws, profile = root / 'extension', root / 'sample', root / 'p'
    for folder in (ext, ws, profile / 'User', root / 'home'):
        folder.mkdir(parents=True)
    cli = local_cli(root / 'home', samples)
    save(out / 'cli.json', {k: dict(version=v['version'], source=v['source']) for k, v in cli.items()})
    src = (ROOT / 'tools/samples/sample.ts').read_text()
    (ws / 'sample.ts').write_text(src.replace('  let text', '  // old branch\n  const oldLimit = 10;\n  let text'))
    (ws / 'changed.ts').write_text(src.replace('10;', '20;').replace('  const re', '  // validate input\n  const re')
                                   .replace('  let text', '  const text').replace('count > LIMIT', 'count >= LIMIT'))
    shutil.copyfile(Path(__file__).with_suffix('.cjs'), ext / 'main.cjs')
    groups = {'current': ROOT / 'themes'}
    if baseline:
        groups['base'] = baseline
    jobs, themes = [], []
    for part in groups:
        (out / part).mkdir()
    for item in manifest():
        name = item['name']
        if not re.fullmatch(r'[a-z0-9_-]+', name):
            raise ValueError(name)
        for part, folder in groups.items():
            theme = json.loads((folder / item['source']).read_text())
            ident = part + '-' + name
            save(out / part / item['source'], theme)
            save(ext / (ident + '.json'), {k: theme[k] for k in ('colors', 'tokenColors', 'semanticTokenColors', 'semanticHighlighting') if k in theme})
            themes.append(dict(id=ident, label=ident, uiTheme='vs-dark' if item['dark'] else 'vs', path='./' + ident + '.json'))
            jobs.append(dict(id=ident, replay=replay(theme, cli)))
    save(ext / 'jobs.json', jobs)
    engines = json.loads((ROOT / 'package.json').read_text())['engines']
    save(ext / 'package.json', dict(name='comfort-probe', publisher='local', version='1.0.0', engines=engines,
                                    main='./main.cjs', activationEvents=['*'], contributes={'themes': themes}))
    save(profile / 'User/settings.json', {
        'window.title': root.name, 'workbench.startupEditor': 'none', 'workbench.tips.enabled': False,
        'telemetry.telemetryLevel': 'off', 'update.mode': 'none', 'extensions.autoCheckUpdates': False,
        'extensions.autoUpdate': False, 'git.enabled': False, 'chat.disableAIFeatures': True,
        'workbench.secondarySideBar.defaultVisibility': 'hidden', 'editor.fontSize': 16,
        'terminal.integrated.fontSize': 14, 'terminal.integrated.gpuAcceleration': 'off',
        'workbench.reduceMotion': 'on', 'editor.cursorBlinking': 'solid', 'editor.minimap.enabled': False,
        'editor.accessibilitySupport': 'off', 'notifications.doNotDisturbMode': True,
        'security.workspace.trust.enabled': False, 'workbench.enableExperiments': False,
        'typescript.disableAutomaticTypeAcquisition': True, 'window.restoreWindows': 'none'})
    return [j['id'] + '-' + scene for scene in SCENES for j in jobs]


def owned(pid, profile):
    cmd = subprocess.run(['ps', '-p', str(pid), '-o', 'command='], capture_output=True, timeout=3, text=True)
    return str(profile) in cmd.stdout and '--user-data-dir' in cmd.stdout


def capture(root, out, baseline, samples):
    frames = prepare(root, out, baseline, samples)
    profile, ext = root / 'p', root / 'extension'
    app = cua('launch_app', name=str(APP), creates_new_application_instance=True,
              additional_arguments=['--user-data-dir', str(profile), '--extensions-dir', str(root / 'extensions'),
                                    '--extensionDevelopmentPath=' + str(ext), '--skip-welcome', '--skip-release-notes',
                                    '--force-color-profile=srgb', '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
                                    '--disable-backgrounding-occluded-windows', '--new-window', str(root / 'sample')])
    pid = app['pid']
    if not owned(pid, profile):
        raise RuntimeError('无法核实独立实例, 已停止')
    try:
        window = None
        for frame in frames + ['done']:
            for _ in range(350):
                if (ext / 'error').exists():
                    raise RuntimeError((ext / 'error').read_text())
                if (ext / 'ready').exists() and (ext / 'ready').read_text() == frame:
                    break
                time.sleep(.1)
            else:
                raise TimeoutError(frame)
            if frame == 'done':
                break
            if not window:
                windows = cua('list_windows', pid=pid)['windows']
                window = next(w for w in windows if root.name in w.get('title', ''))
                print('隔离实例', pid, window['window_id'], flush=True)
                time.sleep(1)
            target = out / (frame + '.png')
            cua('get_window_state', pid=pid, window_id=window['window_id'], include_accessibility_tree=False,
                screenshot_out_file=str(target), screenshot_format='png')
            if not target.is_file():
                raise RuntimeError('没有取得截图: ' + frame)
            (ext / (frame + '.ok')).touch()
            print(frame, flush=True)
    finally:
        if owned(pid, profile):
            os.kill(pid, signal.SIGTERM)
            for _ in range(60):
                if not owned(pid, profile):
                    break
                time.sleep(.1)
    save(out / 'capture.json', dict(frames=frames, vscode=json.loads((APP / 'Contents/Resources/app/package.json').read_text())['version']))


if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args in (['--help'], ['-h']):
        print(__doc__)
        sys.exit(0 if args else 2)
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument('output', type=Path)
    parser.add_argument('baseline', type=Path, nargs='?')
    parser.add_argument('--samples', type=Path)
    options = parser.parse_args(args)
    output = options.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    cache = Path(os.environ.get('AI_CTX_DIR') or ROOT / '.ai-ctx') / 'cache/visual'
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as folder:
        capture(Path(folder), output, options.baseline, options.samples)
