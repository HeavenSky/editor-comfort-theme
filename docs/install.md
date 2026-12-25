# Install in VS Code or a compatible editor

**English** · [简体中文](../zh/docs/install.md)

This page covers every way to install the extension. You need VS Code 1.101.0 or newer, or an editor compatible with that version.

## Install in VS Code

Search `Editor Comfort Theme` in the Extensions view and click Install. You can also press `⌘P` / `Ctrl+P` and run:

```text
ext install HeavenSky.editor-comfort-theme
```

## Update an existing installation

**If you only use VS Code, update the extension.** The editor, workbench and integrated terminal use the new palette under the same theme ID. If the old colors remain, run `Developer: Reload Window`, then check for [color overrides](customize.md#change-a-color-in-one-theme-only) in your user and workspace settings.

Update only the companion files you use:

- **Terminal.app:** [Import the new profile](terminal-app.md#import-a-profile). If you customized the old profile, keep it until you have compared the two.
- **Codex or Claude Code:** [Regenerate the CLI themes](themes.md#match-your-cli) from the source for the version you installed. The generator stops if an existing file differs, so back up any customizations before replacing it.

## Install in other editors

The extension is published only on the VS Code Marketplace. For editors that cannot install from it:

1. Download the `.vsix` file from the [latest GitHub release](https://github.com/HeavenSky/editor-comfort-theme/releases).
2. Run **Extensions: Install from VSIX…** from the Command Palette and choose the file.
3. Pick a theme as described in [Get started](../README.md#get-started).

## Fix an extension that will not install

- Symptom: installing fails with `Unable to install extension '<extension>' as it is not compatible with VS Code '<version>'.`
- Cause: the extension requires VS Code 1.101.0 or newer.
- Fix: update the editor, then install again.
