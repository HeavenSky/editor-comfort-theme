# Choose a theme

**English** · [简体中文](../zh/docs/themes.md)

This page helps you pick one of the sixteen themes and set it in `settings.json`. It assumes the extension is already installed ([Get started](../README.md#get-started)).

## Find your original theme

Each pair starts from a source palette and uses the same tuning rules.

- Moka: One Monokai 0.5.2 and a light palette based on classic Monokai.
- One: One Dark Pro 3.20.2 and Atom One Light 2.3.0.
- Ayu: ayu Mirage and ayu Light.
- Sunlit: Solarized Dark and Light.
- GitHub: GitHub Dark Dimmed and Light Default 6.3.5.
- Dracula: Dracula Soft 2.25.1 and the Alucard palette.
- Owl: Night Owl and Night Owl Light 2.1.1.
- Pale: Palenight 2.0.5 and a light palette based on its hues.

See [how the colors are adjusted](how-themes-are-tuned.md) for the shared contrast targets.

## Set a theme in settings.json

The theme ID in `settings.json` is the same as the name in the theme picker. The `C` prefix keeps the names apart from the original themes, so both can be installed side by side.

```jsonc
"workbench.colorTheme": "C One Dark"
```

## Match your CLI

Use the repository checkout and uv to install companion files for **both tools**. The VS Code extension alone does not install them.

1. From the repository root, run:

```sh
uv run tools/gen/gen_cli.py
```

2. Restart the CLI you use and open `/theme`. For example, if you chose `C One Dark` above, select `comfort-one-dark`. Codex applies syntax colors to code blocks and diffs. Claude Code also styles messages and prompts.

The script installs all 16 pairs in `~/.codex/themes` and `~/.claude/themes`, respecting `CODEX_HOME` and `CLAUDE_CONFIG_DIR`. It skips identical files and stops before writing if a file differs. Back up and move conflicting files before retrying. It does not change your selected theme.

## Compare the themes in screenshots

These screenshots predate the reading adjustments. Preview the current colors in the VS Code theme picker.

| Dark                                                                                                                                                                                                        | Light                                                                                                                                                                                                            |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| C One Dark<br>![C One Dark](../media/screenshots/one-dark-b.jpg)<br>[Explorer & Problems](../media/screenshots/one-dark-a.jpg) · [Search & Output](../media/screenshots/one-dark-c.jpg)                     | C One Light<br>![C One Light](../media/screenshots/one-light-b.jpg)<br>[Explorer & Problems](../media/screenshots/one-light-a.jpg) · [Search & Output](../media/screenshots/one-light-c.jpg)                     |
| C Ayu Dark<br>![C Ayu Dark](../media/screenshots/ayu-dark-b.jpg)<br>[Explorer & Problems](../media/screenshots/ayu-dark-a.jpg) · [Search & Output](../media/screenshots/ayu-dark-c.jpg)                     | C Ayu Light<br>![C Ayu Light](../media/screenshots/ayu-light-b.jpg)<br>[Explorer & Problems](../media/screenshots/ayu-light-a.jpg) · [Search & Output](../media/screenshots/ayu-light-c.jpg)                     |
| C Sunlit Dark<br>![C Sunlit Dark](../media/screenshots/sunlit-dark-b.jpg)<br>[Explorer & Problems](../media/screenshots/sunlit-dark-a.jpg) · [Search & Output](../media/screenshots/sunlit-dark-c.jpg)      | C Sunlit Light<br>![C Sunlit Light](../media/screenshots/sunlit-light-b.jpg)<br>[Explorer & Problems](../media/screenshots/sunlit-light-a.jpg) · [Search & Output](../media/screenshots/sunlit-light-c.jpg)      |
| C GitHub Dark<br>![C GitHub Dark](../media/screenshots/github-dark-b.jpg)<br>[Explorer & Problems](../media/screenshots/github-dark-a.jpg) · [Search & Output](../media/screenshots/github-dark-c.jpg)      | C GitHub Light<br>![C GitHub Light](../media/screenshots/github-light-b.jpg)<br>[Explorer & Problems](../media/screenshots/github-light-a.jpg) · [Search & Output](../media/screenshots/github-light-c.jpg)      |
| C Dracula Dark<br>![C Dracula Dark](../media/screenshots/dracula-dark-b.jpg)<br>[Explorer & Problems](../media/screenshots/dracula-dark-a.jpg) · [Search & Output](../media/screenshots/dracula-dark-c.jpg) | C Dracula Light<br>![C Dracula Light](../media/screenshots/dracula-light-b.jpg)<br>[Explorer & Problems](../media/screenshots/dracula-light-a.jpg) · [Search & Output](../media/screenshots/dracula-light-c.jpg) |
| C Owl Dark<br>![C Owl Dark](../media/screenshots/owl-dark-b.jpg)<br>[Explorer & Problems](../media/screenshots/owl-dark-a.jpg) · [Search & Output](../media/screenshots/owl-dark-c.jpg)                     | C Owl Light<br>![C Owl Light](../media/screenshots/owl-light-b.jpg)<br>[Explorer & Problems](../media/screenshots/owl-light-a.jpg) · [Search & Output](../media/screenshots/owl-light-c.jpg)                     |
| C Moka Dark<br>![C Moka Dark](../media/screenshots/moka-dark-b.jpg)<br>[Explorer & Problems](../media/screenshots/moka-dark-a.jpg) · [Search & Output](../media/screenshots/moka-dark-c.jpg)                | C Moka Light<br>![C Moka Light](../media/screenshots/moka-light-b.jpg)<br>[Explorer & Problems](../media/screenshots/moka-light-a.jpg) · [Search & Output](../media/screenshots/moka-light-c.jpg)                |
| C Pale Dark<br>![C Pale Dark](../media/screenshots/pale-dark-b.jpg)<br>[Explorer & Problems](../media/screenshots/pale-dark-a.jpg) · [Search & Output](../media/screenshots/pale-dark-c.jpg)                | C Pale Light<br>![C Pale Light](../media/screenshots/pale-light-b.jpg)<br>[Explorer & Problems](../media/screenshots/pale-light-a.jpg) · [Search & Output](../media/screenshots/pale-light-c.jpg)                |

## Fix a theme that disappeared after an update

- Symptom: after updating, VS Code shows its default theme and the theme picker has no `Comfort <Name>` entries.
- Cause: your settings still name a theme from v0.0.3 or earlier, such as `Comfort One Dark`; the themes are now named `C <Name> Dark` and `C <Name> Light`.
- Fix: pick the theme again in **Preferences: Color Theme**, or update `workbench.colorTheme` in `settings.json` to the new name.
