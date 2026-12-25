# Editor Comfort Theme

[English](../README.md) · **简体中文**

> VS Code 插件市场页只显示英文版；扩展视图里的插件简介会随 VS Code 的显示语言显示中文。

16 套为阅读代码和终端输出调校的 VS Code 主题：One、Ayu、Sunlit、GitHub、Dracula、Owl、Moka 和 Pale 各有深浅两版。

[![VS Marketplace](https://vsmarketplacebadges.dev/version-short/HeavenSky.editor-comfort-theme.svg?label=VS%20Marketplace)](https://marketplace.visualstudio.com/items?itemName=HeavenSky.editor-comfort-theme)
[![Installs](https://vsmarketplacebadges.dev/installs-short/HeavenSky.editor-comfort-theme.svg)](https://marketplace.visualstudio.com/items?itemName=HeavenSky.editor-comfort-theme)
[![License](https://img.shields.io/badge/license-MIT-blue)](../LICENSE.txt)

阅读代码、审阅改动、跟进终端输出，不用自己逐项调色。每套主题都按相同的标准检查次要文字、选区和高亮，尽量让长时间阅读时的画面清晰、柔和。

![C One Dark：源代码管理、TypeScript、Python 与终端 16 色对照](../media/screenshots/one-dark-b.jpg)

截图展示的是调整前的配色，当前颜色请在主题选择器里预览。

## 快速上手

1. 从 [VS Code 插件市场](https://marketplace.visualstudio.com/items?itemName=HeavenSky.editor-comfort-theme)安装，或按 `⌘P` / `Ctrl+P` 后执行 `ext install HeavenSky.editor-comfort-theme`。
2. 在命令面板（`⇧⌘P` / `Ctrl+Shift+P`）执行 **Preferences: Color Theme**（中文界面为「首选项：颜色主题」），或直接按 `⌘K ⌘T` / `Ctrl+K Ctrl+T`，选一套名为 `C <Name> Dark` 或 `C <Name> Light` 的主题，例如 `C One Dark`。编辑区、工作台和集成终端会立刻换成新配色。

## 挑选配色

从[你熟悉的配色系列](docs/themes.md#找到你的原主题)开始。深色主题压低近白文字的亮度，浅色主题柔化过亮的底色。已经在用其中一套？看看[哪些配套配置需要单独更新](docs/install.md#更新已安装的主题)。

## 对照终端输出和代码

编辑器和集成终端的正文对比度都在 6.5:1 到 8.5:1 之间。注释和终端亮黑色（ANSI Bright Black）至少达到 4.5:1。检查方法见[配色怎么调整](docs/how-themes-are-tuned.md)。

## 区分选中状态和代码改动

在侧栏中，鼠标悬停的行与选中的行有不同的底色。按钮和徽标上的文字在彩色背景上也能读清。Git 状态标记和代码增删行的配色还会考虑不同色觉下的辨识度。

## 使用 Terminal.app

[macOS 终端配置](docs/terminal-app.md)与 VS Code 集成终端共用 16 个 ANSI 色、文字色、底色和选区色。

## 装上即用，无需配置

插件只有静态主题文件：没有设置项，不需要激活，也没有运行时代码。想关掉斜体或改某个颜色，用 VS Code 自带的设置即可，写法见[自定义主题](docs/customize.md)。

## 搭配 Codex 和 Claude Code

插件设置终端色板，但命令行工具可以自行指定 RGB 颜色。如果想让代码块和差异视图也用相近的颜色，可以从仓库源码[生成配套主题](docs/themes.md#搭配命令行工具)。单独安装插件不会修改这两款工具的设置。

## 进一步阅读

- [文档](docs/README.md)：在其他编辑器里安装、全部主题与截图、Terminal.app 配置和自定义。
- [更新日志](./CHANGELOG.md)：每个版本改了什么。

## 许可证

[MIT](../LICENSE.txt)。改编自若干采用 MIT 许可的主题，来源与配色出处见 [NOTICE.md](../NOTICE.md)。
