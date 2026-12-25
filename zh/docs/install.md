# 在 VS Code 或兼容编辑器中安装

[English](../../docs/install.md) · **简体中文**

本页列出全部安装方式。需要 VS Code 1.101.0 及以上，或与该版本兼容的编辑器。

## 在 VS Code 中安装

在扩展视图搜索 `Editor Comfort Theme`，点安装。也可以按 `⌘P` / `Ctrl+P` 后执行：

```text
ext install HeavenSky.editor-comfort-theme
```

## 更新已安装的主题

**只使用 VS Code 的话，更新插件即可。** 主题 ID 不变，编辑器、工作台和集成终端会沿用当前选择并应用新配色。如果仍显示旧颜色，先执行 `Developer: Reload Window`，再检查用户和工作区设置中是否有[颜色覆盖项](customize.md#只改某一套主题的颜色)。

如果还使用了配套文件，只需更新用到的部分：

- **Terminal.app**：[导入新配置](terminal-app.md#导入配置)。如果改过旧配置，建议先保留，比较后再决定是否替换。
- **Codex 或 Claude Code**：用与已安装插件版本对应的源码[重新生成配套主题](themes.md#搭配命令行工具)。遇到同名但内容不同的文件，生成器会停止写入。替换前请先备份自己的改动。

## 在其他编辑器中安装

插件只发布在 VS Code 插件市场。编辑器无法从那里安装时：

1. 从 [GitHub Release](https://github.com/HeavenSky/editor-comfort-theme/releases) 下载最新的 `.vsix` 文件。
2. 在命令面板执行 **Extensions: Install from VSIX…**（中文界面为「扩展：从 VSIX 安装…」），选中该文件。
3. 按[快速上手](../README.md#快速上手)里的做法选一套主题。

## 插件装不上

- 症状：安装失败，提示 `无法安装扩展“<extension>”，因为它与 VS Code“<version>”不兼容。`
- 原因：插件要求 VS Code 1.101.0 及以上。
- 解决：升级编辑器后重新安装。
