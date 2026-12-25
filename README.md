# Editor Comfort Theme

**English** · [简体中文](./zh/README.md)

Sixteen VS Code themes for reading code and terminal output: dark and light versions of One, Ayu, Sunlit, GitHub, Dracula, Owl, Moka and Pale.

[![VS Marketplace](https://vsmarketplacebadges.dev/version-short/HeavenSky.editor-comfort-theme.svg?label=VS%20Marketplace)](https://marketplace.visualstudio.com/items?itemName=HeavenSky.editor-comfort-theme)
[![Installs](https://vsmarketplacebadges.dev/installs-short/HeavenSky.editor-comfort-theme.svg)](https://marketplace.visualstudio.com/items?itemName=HeavenSky.editor-comfort-theme)
[![License](https://img.shields.io/badge/license-MIT-blue)](./LICENSE.txt)

Read code, review diffs and follow terminal output without tuning each color by hand. Every palette uses the same checks for secondary text, selections and highlights.

![C One Dark: Source Control, TypeScript, Python and the terminal color matrix](media/screenshots/one-dark-b.jpg)

The screenshot shows an earlier palette. Preview the current colors in the theme picker.

## Get started

1. Install from the [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=HeavenSky.editor-comfort-theme), or press `⌘P` / `Ctrl+P` and run `ext install HeavenSky.editor-comfort-theme`.
2. Run **Preferences: Color Theme** from the Command Palette (`⇧⌘P` / `Ctrl+Shift+P`), or press `⌘K ⌘T` / `Ctrl+K Ctrl+T`, and pick a theme named `C <Name> Dark` or `C <Name> Light`, for example `C One Dark`. The editor, the workbench and the integrated terminal switch to the new colors at once.

## Choose a palette

Start with a [color family you know](docs/themes.md#find-your-original-theme). Dark themes tone down near-white text, while light themes soften bright backgrounds. If you already use one of these themes, [check what to update separately](docs/install.md#update-an-existing-installation).

## Read terminal output alongside code

Body text contrasts with its background at 6.5:1 to 8.5:1 in both the editor and integrated terminal. Comments and ANSI bright black reach at least 4.5:1. [How the colors are adjusted](docs/how-themes-are-tuned.md) explains the checks.

## Tell selections and changes apart

In the sidebar, hovering over a row looks different from selecting it. Buttons and badges keep their text readable against colored backgrounds. The palettes also account for color vision differences when separating Git status colors and added or deleted lines.

## Use Terminal.app

The [macOS profiles](docs/terminal-app.md) use the same 16 ANSI colors, text, background and selection as the VS Code integrated terminal.

## Nothing to configure

The extension is static theme files only: no settings, no activation and no runtime code. To turn off italics or override a color, use VS Code's own settings as shown in [Customize a theme](docs/customize.md).

## Match Codex and Claude Code

The extension sets the terminal palette, but a CLI can request its own RGB colors. To match code blocks and diffs, [generate the optional CLI themes](docs/themes.md#match-your-cli) from the repository. Installing the extension alone does not change either tool's settings.

## Learn more

- [Documentation](docs/README.md): installing in other editors, every theme with screenshots, Terminal.app profiles and customization.
- [Changelog](./CHANGELOG.md): what changed in each release.

## License

[MIT](./LICENSE.txt). Built on MIT-licensed themes; the sources and palette credits are listed in [NOTICE.md](./NOTICE.md).
