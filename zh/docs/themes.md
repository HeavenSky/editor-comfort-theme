# 挑选主题

[English](../../docs/themes.md) · **简体中文**

本页帮你从 16 套主题里挑一套，并写进 `settings.json`。前提是插件已经装好（见[快速上手](../README.md#快速上手)）。

## 找到你的原主题

各对主题从下列原色板出发，使用相同的调色规则。

- Moka：One Monokai 0.5.2 和基于经典 Monokai 设计的浅色版。
- One：One Dark Pro 3.20.2 和 Atom One Light 2.3.0。
- Ayu：ayu Mirage 和 ayu Light。
- Sunlit：Solarized Dark 和 Light。
- GitHub：GitHub Dark Dimmed 和 Light Default 6.3.5。
- Dracula：Dracula Soft 2.25.1 和 Alucard 色板。
- Owl：Night Owl 和 Night Owl Light 2.1.1。
- Pale：Palenight 2.0.5 和按其色相设计的浅色版。

各套主题共用的对比度目标见[配色怎么调整](how-themes-are-tuned.md)。

## 在 settings.json 里指定主题

`settings.json` 里的主题 ID 与主题选择器里的名称相同。名称带 `C` 前缀，不与原主题重名，两者可以同时安装。

```jsonc
"workbench.colorTheme": "C One Dark"
```

## 搭配命令行工具

需要下载本仓库源码并安装 uv，才能为**两款工具**生成配套文件。单独安装 VS Code 插件不会生成这些文件。

1. 在仓库根目录运行：

```sh
uv run tools/gen/gen_cli.py
```

2. 重启你使用的命令行工具，输入 `/theme`。例如，上面选了 `C One Dark`，这里就选 `comfort-one-dark`。Codex 会调整代码块和差异视图的语法色，Claude Code 还会调整消息和输入提示的样式。

脚本将全部 16 对文件写入 `~/.codex/themes` 和 `~/.claude/themes`，也支持 `CODEX_HOME` 和 `CLAUDE_CONFIG_DIR`。内容相同的文件会跳过，遇到同名但内容不同的文件会在写入前停止。请先备份并移走冲突文件，再重新运行。脚本不会更改当前选中的主题。

## 看截图对比主题

以下截图拍摄于阅读调色之前。当前颜色请在 VS Code 主题选择器里预览。

| 深色                                                                                                                                                                                                                 | 浅色                                                                                                                                                                                                                      |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| C One Dark<br>![C One Dark](../../media/screenshots/one-dark-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/one-dark-a.jpg) · [搜索与输出面板](../../media/screenshots/one-dark-c.jpg)                     | C One Light<br>![C One Light](../../media/screenshots/one-light-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/one-light-a.jpg) · [搜索与输出面板](../../media/screenshots/one-light-c.jpg)                     |
| C Ayu Dark<br>![C Ayu Dark](../../media/screenshots/ayu-dark-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/ayu-dark-a.jpg) · [搜索与输出面板](../../media/screenshots/ayu-dark-c.jpg)                     | C Ayu Light<br>![C Ayu Light](../../media/screenshots/ayu-light-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/ayu-light-a.jpg) · [搜索与输出面板](../../media/screenshots/ayu-light-c.jpg)                     |
| C Sunlit Dark<br>![C Sunlit Dark](../../media/screenshots/sunlit-dark-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/sunlit-dark-a.jpg) · [搜索与输出面板](../../media/screenshots/sunlit-dark-c.jpg)      | C Sunlit Light<br>![C Sunlit Light](../../media/screenshots/sunlit-light-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/sunlit-light-a.jpg) · [搜索与输出面板](../../media/screenshots/sunlit-light-c.jpg)      |
| C GitHub Dark<br>![C GitHub Dark](../../media/screenshots/github-dark-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/github-dark-a.jpg) · [搜索与输出面板](../../media/screenshots/github-dark-c.jpg)      | C GitHub Light<br>![C GitHub Light](../../media/screenshots/github-light-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/github-light-a.jpg) · [搜索与输出面板](../../media/screenshots/github-light-c.jpg)      |
| C Dracula Dark<br>![C Dracula Dark](../../media/screenshots/dracula-dark-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/dracula-dark-a.jpg) · [搜索与输出面板](../../media/screenshots/dracula-dark-c.jpg) | C Dracula Light<br>![C Dracula Light](../../media/screenshots/dracula-light-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/dracula-light-a.jpg) · [搜索与输出面板](../../media/screenshots/dracula-light-c.jpg) |
| C Owl Dark<br>![C Owl Dark](../../media/screenshots/owl-dark-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/owl-dark-a.jpg) · [搜索与输出面板](../../media/screenshots/owl-dark-c.jpg)                     | C Owl Light<br>![C Owl Light](../../media/screenshots/owl-light-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/owl-light-a.jpg) · [搜索与输出面板](../../media/screenshots/owl-light-c.jpg)                     |
| C Moka Dark<br>![C Moka Dark](../../media/screenshots/moka-dark-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/moka-dark-a.jpg) · [搜索与输出面板](../../media/screenshots/moka-dark-c.jpg)                | C Moka Light<br>![C Moka Light](../../media/screenshots/moka-light-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/moka-light-a.jpg) · [搜索与输出面板](../../media/screenshots/moka-light-c.jpg)                |
| C Pale Dark<br>![C Pale Dark](../../media/screenshots/pale-dark-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/pale-dark-a.jpg) · [搜索与输出面板](../../media/screenshots/pale-dark-c.jpg)                | C Pale Light<br>![C Pale Light](../../media/screenshots/pale-light-b.jpg)<br>[资源管理器与问题面板](../../media/screenshots/pale-light-a.jpg) · [搜索与输出面板](../../media/screenshots/pale-light-c.jpg)                |

## 更新后主题不见了

- 症状：更新后 VS Code 换回了默认主题，主题选择器里找不到 `Comfort <Name>` 主题。
- 原因：设置里还写着 v0.0.3 及更早版本的主题名，例如 `Comfort One Dark`；现在主题名是 `C <Name> Dark` 和 `C <Name> Light`。
- 解决：在 **Preferences: Color Theme**（「首选项：颜色主题」）里重新选择，或把 `settings.json` 里 `workbench.colorTheme` 的值改成新名称。
