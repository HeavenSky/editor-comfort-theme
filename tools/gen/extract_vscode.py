# /// script
# requires-python = ">=3.11"
# ///
# 从本机 VS Code 安装包一次提取两份数据(只读取, 不执行安装包内任何代码), 写入 assets/vscode/:
#   color-docs.json      全部颜色键的说明与四种主题类型的默认值表达式(extract_key_docs.build)
#   color-registry.json  颜色注册表: 硬编码默认色, 须半透明, 已废弃, 语义 token 选择器(extract_registry.build)
# VS Code 升级后重跑, 再运行 npm run gen:themes.
# 用法: uv run tools/gen/extract_vscode.py [VS Code.app 路径] [输出目录]
#   解析失败或两份快照的键不一致时不写入, 退出码 1
import json, os, subprocess, sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_key_docs, extract_registry

APP = '/Applications/Visual Studio Code.app'
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'vscode'))


def main() -> int:
    app = sys.argv[1] if len(sys.argv) > 1 else APP
    out = sys.argv[2] if len(sys.argv) > 2 else OUT
    res = os.path.join(app, 'Contents', 'Resources', 'app')
    src = open(os.path.join(res, 'out', 'vs', 'workbench', 'workbench.desktop.main.js'), encoding='utf-8', errors='replace').read()
    version = json.load(open(os.path.join(res, 'package.json')))['version']
    reg = extract_registry.build(res, src, version)
    if isinstance(reg, str):
        print(f'{reg}, 未写入颜色注册表或说明', file=sys.stderr)
        return 1
    docs, failed = extract_key_docs.build(res, src, version)
    mismatch = docs['colors'].keys() ^ reg['colors'].keys()
    if failed or mismatch:
        print(f'快照不完整, 未写入. 解析失败 {len(failed)} 项, 键差异 {sorted(mismatch)[:10]}', file=sys.stderr)
        for k, v in list(failed.items())[:40]:
            print('  失败', k, v, file=sys.stderr)
        return 1
    # 自定义输出目录只供比对, 不得顺带改仓库的分层表.
    levels = None
    if os.path.abspath(out) == OUT:
        level_path = os.path.join(os.path.dirname(OUT), 'levels.json')
        helper = os.path.join(os.path.dirname(__file__), 'sync-levels.mjs')
        levels = subprocess.run(['node', helper], input=json.dumps(reg['colors']), text=True,
                                stdout=subprocess.PIPE, check=True, timeout=20).stdout
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, 'color-docs.json')
    json.dump(docs, open(path, 'w', encoding='utf-8'), indent='\t', ensure_ascii=False)
    print(f"VS Code {version}: {docs['count']} 键, 说明与默认值完整 {docs['ok']}, 失败 {len(failed)} -> {os.path.relpath(path)}")

    path = os.path.join(out, 'color-registry.json')
    json.dump(reg, open(path, 'w', encoding='utf-8'), indent='\t')
    if levels is not None:
        with open(level_path, 'w', encoding='utf-8') as f:
            f.write(levels)
    colors = reg['colors'].values()
    print(f"VS Code {version}: {len(colors)} 个颜色键, dark 下硬编码默认值 {sum(1 for v in colors if v['dark'])} 个, "
          f"须半透明 {sum(1 for v in colors if v['transparent'])} 个, 已废弃 {sum(1 for v in colors if v['deprecated'])} 个 -> {os.path.relpath(path)}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
