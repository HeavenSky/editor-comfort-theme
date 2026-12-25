# Change Log

**English** · [简体中文](./zh/CHANGELOG.md)

## v0.0.8 2026-12-25

### Added

- You can [generate matching Codex and Claude Code themes](docs/themes.md#match-your-cli) for all 16 palettes. The VS Code extension does not install or switch CLI themes.
- Newer VS Code surfaces now use theme colors, including agent session indicators, CI banner buttons and chat badge gradients.
- From the source checkout, you can [compare two versions side by side](docs/how-themes-are-tuned.md#compare-two-versions-on-screen) on macOS using editor, diff and terminal screenshots.

### Changed

- **All 16 palettes have been retuned.** Dark themes tone down near-white text, light themes soften bright backgrounds, and comments and secondary terminal text stand out more clearly. Theme names and IDs are unchanged, so you can keep your current selection.
- Selected code and terminal output retain more contrast, including syntax colors, bracket pairs and ANSI text. Sidebar rows now distinguish hover, inactive selection and active selection.
- Some ANSI colors, Git decorations and diff backgrounds are easier to tell apart under simulated color vision deficiencies. Similar colors can still occur; use the `+` and `-` markers when reviewing diffs.
- Terminal.app profiles now match the integrated terminal's background, text, selection and ANSI palette. [Import the updated profile](docs/terminal-app.md#import-a-profile) to pick up the changes.

### Fixed

- Text on badges and buttons stays legible against the fill, including when you hover over a button. In C One Light, for example, the Source Control count and Commit button use light text on a deeper blue.

## v0.0.7 2026-11-19

### Fixed

- C Owl Dark, C Pale Dark and C Pale Light now use theme colors for more editor details, including whitespace markers, active links and search ranges.
- Terminal profiles now specify the font family `MapleMono-NF-CN` instead of the non-existent `MapleMono-NF-CN-Regular`, so Terminal.app resolves the installed Maple Mono NF CN font; re-import the `.terminal` profile to apply the fix.

## v0.0.6 2026-11-05

### Fixed

- Terminal selections in C Ayu Light, C GitHub Dark, C Owl Light and C Sunlit Light now use colors calculated against the terminal's own background and text, so their visibility and readability no longer depend on the editor's colors. The original theme's terminal selection color is kept when it already meets those requirements ([how selections are adjusted](https://github.com/HeavenSky/editor-comfort-theme/blob/HEAD/docs/how-themes-are-tuned.md#fix-only-what-is-hard-to-read)).

## v0.0.5 2026-10-22

### Changed

- **Kinds of code that should look different no longer share one color.** Where two syntax roles clashed, one of them takes another of the theme's own colors, starting with minor roles such as constants, built-ins and parameters. C Owl Light's strings turn gold, and C Owl Dark's types turn yellow while its peach strings stay ([how roles are separated](https://github.com/HeavenSky/editor-comfort-theme/blob/HEAD/docs/how-themes-are-tuned.md#tell-different-kinds-of-code-apart)).
- Text on colored badges, buttons and status bars that has to flip from light to dark, or the reverse, now uses the theme's editor background or body text color instead of a neutral gray, and reads better: C Dracula Dark's pink badge now has `#282A36` text (contrast 6.1, was 3.1) ([details](https://github.com/HeavenSky/editor-comfort-theme/blob/HEAD/docs/how-themes-are-tuned.md#fix-only-what-is-hard-to-read)).
- Terminal.app profiles now set only colors, font, cursor and a 120 × 30 window, and the title bar no longer shows the profile name or window size. Keyboard and shell-exit behavior follow Terminal.app's defaults, so Option no longer acts as Meta; to keep it, turn on **Use Option as Meta key** under Terminal → Settings → Profiles → Keyboard. Import the profiles again to get the change ([import a profile](https://github.com/HeavenSky/editor-comfort-theme/blob/HEAD/docs/terminal-app.md#import-a-profile)).

### Fixed

- C One Light's terminal yellow is no longer the same green as its terminal green: it now uses One Light's own gold `#986801`, and the git modified marker and class icons follow it.
- Syntax colors raised to the 4.5 minimum now really reach it: many that stopped just below it, as low as 4.45, are a touch darker (light themes) or brighter (dark themes). In C Sunlit Light this also changes which Solarized colors keep clashing roles apart: parameters turn gold, object keys red and constants magenta.
- Bright terminal colors in light themes also reach 4.5 (C GitHub Light's bright cyan and C Sunlit Light's bright magenta were just below), and terminal colors that were already readable keep their exact original values instead of shifting by one step (C Owl Dark's green is `#22DA6E` again).
- About 30 UI colors that VS Code hard-codes now take the theme's own colors instead of VS Code's generic blue, red and green, for example the diff line backgrounds, the command center, the settings modified marker, merge conflict headers and the status bar hover background.
- C GitHub Dark and C GitHub Light: the terminal in the panel uses the panel background, as it does with the original theme.

## v0.0.4 2026-10-16

### Breaking

- Themes are renamed from `Comfort <Name> Dark` / `Comfort <Name> Light` to `C <Name> Dark` / `C <Name> Light` (for example `C One Dark`), both in the theme picker and as the settings ID. VS Code does not recognize the old names, so after updating, pick the theme again (or change `workbench.colorTheme`, `workbench.preferredDarkColorTheme` and `workbench.preferredLightColorTheme` in `settings.json` to the new names).

### Changed

- **Back to the original colors.** v0.0.3 retuned every color; now each theme keeps its original background, body text, syntax, terminal and UI colors and changes only what is hard to read, only as far as needed ([what is adjusted](https://github.com/HeavenSky/editor-comfort-theme/blob/HEAD/docs/how-themes-are-tuned.md#fix-only-what-is-hard-to-read)).
- Missing UI colors and syntax rules are filled in from each theme's own palette without changing any color the original sets, so light themes' git modified markers are no longer pale yellow ([how completion works](https://github.com/HeavenSky/editor-comfort-theme/blob/HEAD/docs/how-themes-are-tuned.md#fill-in-only-what-is-missing)).
- Near-white text, icons, syntax colors and terminal white in dark themes are toned down to OKLCH lightness 0.88 with their hue kept; C Dracula Dark's body text goes from `#F6F6F4` to `#D7D7D6`.
- The terminal selection is clearly visible in every theme: each theme now sets `terminal.selectionBackground` and `terminal.inactiveSelectionBackground` (and the Terminal.app profile's selection color) instead of falling back to the faint editor selection. Where body text is only just readable (C Sunlit), selections are made as visible as they can be while text on them stays at 3.5.
- Shorter file names: `themes/one-dark.json` instead of `themes/comfort-one-dark-color-theme.json`, and the same for screenshots. Terminal.app profiles moved to `assets/terminal/` (for example `assets/terminal/one-dark.terminal`) and import as `C One Dark` and so on; delete the old `Comfort` profiles in Terminal.app ([import a profile](https://github.com/HeavenSky/editor-comfort-theme/blob/HEAD/docs/terminal-app.md#import-a-profile)).

- Docs: the README is now a short overview; theme list, screenshots, Terminal.app profiles, customization and tuning rules each have their own page under [docs](https://github.com/HeavenSky/editor-comfort-theme/blob/HEAD/docs/README.md), and the Chinese pages now live under `zh/`.

### Fixed

- Status colors that VS Code fills in (such as C Dracula's info color) no longer duplicate the warning color.

## v0.0.3 2026-10-12

### Breaking

- Theme names simplified to `Comfort <Name> Dark` / `Comfort <Name> Light`: One Dark Fit → **Comfort One Dark**, One Light Fit → **Comfort One Light**. Theme files and Terminal.app profiles follow the same `comfort-<name>-dark|light` names, using short one-word names; Comfort Solarized Dark / Light are renamed **Comfort Sunlit Dark / Light**; reselect your theme and re-import the `.terminal` files.

### Added

- Seven new themes, adapted automatically from their originals and tuned to the same gate: **Comfort GitHub Dark** (from GitHub Dark Dimmed), **Comfort GitHub Light**, **Comfort Dracula Dark** (from Dracula Soft), **Comfort Owl Dark** (from Night Owl), **Comfort Owl Light** (from Night Owl Light), **Comfort Moka Dark** (from One Monokai) and **Comfort Pale Dark** (from Palenight).
- Three newly designed light themes, generated by `tools/design.py` from dark originals and tuned to the same gate: **Comfort Dracula Light** (Dracula's official Alucard palette), **Comfort Pale Light** (Palenight's hues on a pale lavender background) and **Comfort Moka Light** (the classic Monokai palette, its text color `#F8F8F2` as the background, paired with Comfort Moka Dark).
- Terminal.app profiles for Comfort One Dark and Comfort One Light, so every theme now has one.
- Screenshots of every theme in the README (Source Control, code and terminal colors; Explorer and Problems; Search and Output panels).

### Changed

- UI text and icons are no longer harsher than body text: sidebar, file tree, extension list, tab titles, activity bar icons and file-tree git colors used to be near-white in dark themes (up to twice the body text contrast) and near-black in light themes. Badges in dark themes are dimmer colored dots with body-colored text instead of bright blocks.
- All themes retuned for a softer, less tiring look: accents less saturated, comments brighter and tied to body text contrast, dimmer line numbers, body text no harsher than 7.5 (dark) or 8.0 (light) contrast, light backgrounds dimmed to at most 0.80 luminance (no panel, input or widget brighter than 0.85), panels near neutral and highlights no longer glaring. Bright validation, merge and drop backgrounds that used to flash in some panels are fixed.
- **Comfort One Light** now uses the dimmer `#E7E7E9` background.
- Filter boxes and dropdowns (Problems and Output panels, settings) are calm: outlines near-neutral and at most 2.0 contrast (Comfort Owl Dark drew them at 3.7, Comfort Pale Light at 5.1), placeholder text gray and quieter than typed text (2.8–4.2 contrast; Comfort Pale Light's was brighter than the input text), typed text at least 4.5, and focus outlines between 3.0 contrast and 0.8× body text: a focused input no longer looks dimmer than unfocused ones (Comfort Owl and Pale drew the focus outline at 1.0), and Comfort Ayu Dark's gold outline (10.5) is calmer.
- In themes with a tinted background (Comfort Sunlit, Owl and Pale Dark), hover and selection patches VS Code would fill with plain gray (the active activity bar and toolbar icon background, inactive list selections) now take the background's hue instead of looking gray and out of place.
- Layout borders, such as the line between split editors, are no longer glaring: at most 1.6 contrast against the editor (Comfort Dracula Dark / Light drew it at 6.5 and 4.9, Comfort Pale Dark at 2.8).
- Every theme now validates against VS Code's color theme schema: dropped color keys VS Code ignores or has deprecated (renaming those with a successor), made colors that must be translucent translucent again so they no longer cover text, removed token background colors and other ignored token fields, and themed about 80 more UI colors whose defaults were previously missed.
- Syntax rules now come from one shared pool built from all original themes (about 1,300 selectors, many language-specific), each assigned a role and colored with every theme's own role colors, so all themes share the same rich coverage. Theme-specific semantic token colors are dropped in favor of VS Code's built-in semantic-to-TextMate mapping. Ordinary variables get a derived color of their own in every theme, colorful yet clearly apart from parameters, keywords, strings, functions and types.
- Scopes the original themes deliberately dimmed (punctuation, docstrings, embedded delimiters, scopes inside comments and the like), and hand-annotated scopes that were gray in the originals, now use a dimmed, non-bold variant of their role color instead of the full, sometimes bold role color. Where tuning pushed two distinct syntax colors together (for example strings and constants in Comfort GitHub Light, numbers and types in Comfort One Light), they are pulled apart again in lightness, or slightly in hue.
- Markdown reads cleanly in every theme: list items are no longer tinted with the constant color, list markers are a dimmed heading color, headings are always bold, and headings, inline code, links and quotes no longer share a color.
- Calmer workbench: buttons (such as Commit) are low-chroma instead of saturated blocks, badges are quiet low-chroma dots (within 1.7 contrast of the editor, text at 4.5) in dark and light themes alike, list selections (file tree, Problems) are near-neutral with body-colored text, layout borders are neutral, ignored files are dimmed to comment contrast, and sidebar and title bar headings stay readable.
- Terminal colors in dark themes are no brighter than body text (bright colors and white at most 1.2–1.25×), so bright yellow, cyan and white no longer glare; bright colors that turned gray when dimmed get their hue back.
- Branch labels in the Source Control Graph are readable in every theme: their text uses the panel background again (Comfort One Dark carried over light gray text that nearly vanished on the blue label), and label colors are pushed to at least 4.5 contrast against it.
- Less, CSS and SCSS property names are kept clearly apart from property values (Comfort Moka Dark used the same cyan for both).
- Property names in CSS, Less, SCSS, Sass, JSON and TOML get a calm color of their own in every theme: the hue of declaration keywords, dimmed to the quietest syntax level, never bold or italic (they used to share the keyword color, bold in Comfort Sunlit).
- Syntax coverage unified across all themes: the same 33 common scopes (types, namespaces, variables, parameters, object keys, Markdown headings, bold, italic, quotes, links and more) are colored everywhere, borrowing each theme's own color for the nearest role where its original left them out.

### Removed

- The previous **Comfort One Dark** and **Comfort One Light** were merged into the former Fit themes, which now carry those names.

## v0.0.2 2026-10-08

### Breaking

- **One Dark Pro Lite** is renamed **One Dark Fit**; if you used it, pick it again in Preferences: Color Theme after updating.

### Added

- **One Light Fit**: a full eye-comfort adaptation of Atom One Light 2.3.0, designed the same way as One Dark Fit. Background eased from `#FAFAFA` to `#F3F3F3` to reduce glare, comments unified at 3.2, syntax and terminal colors brought to the contrast floor, chroma capped and every hard-coded UI color themed.

### Changed

- **One Dark Fit** (formerly One Dark Pro Lite): reworked from a near-copy of One Dark Pro into a full eye-comfort adaptation. Comments unified at 3.2, syntax and terminal colors brought to the contrast floor, chroma capped and UI text contrast secured; now passes the clarity and eye-comfort gate.
- Comfort theme files and Terminal.app profiles renamed with a `comfort-` prefix; imported Terminal.app profiles now show the full theme name. Re-import the `.terminal` files to pick up the new names.
- **New icon**: a crescent moon and a sun above a row of theme color dots, drawn in the same flat style and accent palette as the other HeavenSky extensions.

## v0.0.1 2026-10-08

Initial release. All seven themes are tuned and adapted for comfort, with palettes designed after the official themes.

### Added

- **One Dark Pro Lite**: One Dark Pro 3.20.2 as a static, settings-free theme with italic and bold enabled.
- **Comfort themes**: One Dark, One Light, Ayu Dark, Ayu Light, Solarized Dark and Solarized Light, tuned for WCAG contrast and capped chroma with reference hues preserved.
- Full UI color coverage in all seven themes, including bracket pairs, the integrated terminal and every color VS Code would otherwise leave at a hard-coded default.
- macOS Terminal.app profiles for the six Comfort themes.
