# How the colors are adjusted

**English** · [简体中文](../zh/docs/how-themes-are-tuned.md)

This page explains which colors differ from the original theme and why, so you can predict what a theme will look like. Contrast values are WCAG contrast ratios against the background the color sits on.

## Start from the original theme

Every theme starts as the original theme exactly as published. The three new light designs, C Dracula Light, C Moka Light and C Pale Light, are first generated from their dark originals and then go through the same steps. The theme-by-theme list of originals is in [Choose a theme](themes.md#find-your-original-theme).

## Fill in only what is missing

**Completion adds colors the original leaves unset and never recolors one it sets.**

Completion treats a `null` color as unset. It fills colors in the generated themes while preserving the original theme files.

- UI colors that VS Code would otherwise hard-code, such as terminal, diff and git decoration colors, take the hue of the theme's own terminal colors. Text on them is at least as readable as with VS Code's defaults; where the defaults exceed 4.5, the requirement is capped at 4.5.
- Syntax rules come from a pool merged from all original themes and are added only for scopes the original leaves uncolored.
- Some pool rules would recolor, through an outer scope, a token the original already colors. The build finds them by tokenizing sample files and skips them.
- Bracket pair colors 1–3 use the theme's own colors; 4–6 stay unset, as in VS Code.
- Missing terminal colors come from the theme's syntax palette. The terminal background defaults to the panel background before tuning.

<a id="fix-only-what-is-hard-to-read"></a>

## Balance contrast in VS Code

Body text stays between 6.5:1 and 8.5:1. The palette softens very light or dark backgrounds and limits the chroma of syntax and terminal accents. Sidebar rows get progressively more visible from hover to inactive selection to active selection. The text must retain at least 4.5:1 contrast on each fill.

| What                                                       | Minimum |
| ---------------------------------------------------------- | ------- |
| Body text                                                  | 6.5     |
| Syntax colors                                              | 4.5     |
| Terminal normal and bright colors                          | 4.5     |
| Comments                                                   | 4.5     |
| Terminal dim gray (ANSI `90m`)                             | 4.5     |
| Body text on selections, find matches and other highlights | 3.5     |

- The editor checks syntax colors, comments, semantic tokens and bracket colors against the selection. If the faintest text falls below 3.5:1, the selection moves closer to the background while remaining visible.
- In the terminal, selected body text retains at least 4.5:1 contrast. The six ANSI accents, their bright variants and the secondary gray must reach 3.5:1 on the selection. Terminal.app uses the active selection color.
- Buttons with registered normal and hover colors must keep text contrast at or above 4.5:1 in both states. The target color difference between fills is 2–10 (CIEDE2000), so hovering is noticeable without a large jump.
- The current find match stands out more than the other matches.
- UI text and lines are raised until they read well next to the theme's body text. Each UI color falls into one of four tiers: content (sidebar text, text on badges and buttons), dimmed (line numbers, input placeholders), line (borders, focus outlines) and background (selected rows). Each tier's minimum is set relative to the contrast of the theme's own body text and calibrated on eight UI reference themes.
- Translucent colors first gain opacity; after that, only their lightness changes.
- On medium to dark buttons and badges, the palette can deepen the background to keep light text legible. In C One Light, the Source Control count uses `#EDEDED` on `#435BE2`.
- Colors the theme leaves unset, which VS Code works out from other colors, are left as VS Code computes them.
- Borders and background layers that the original makes indistinguishable from the surface they sit on (OKLab ΔE below 0.02) are left alone, because the original does not mean to draw them; focus outlines, selections and the current match are still made visible.

## Tell different kinds of code apart

**When two kinds of code that should look different share one color, one of them takes another color from the same theme, until the theme is as clear as the five clearest syntax themes.**

- Kinds are syntax roles such as keywords, functions, strings, types, numbers, constants, tags and comments. Which pairs must differ is decided by surveying 25 popular theme families: a pair that at least 75% of them clearly separate must be separated. Any other pair is separated only if at least three of the five clearest syntax themes (SynthWave '84, Ayu, Atom One Dark, Noctis and Tomorrow Night Blue) separate it.
- Pairs are checked on 20 short code samples, such as a YAML config, a shell script and Markdown with code blocks, wherever both kinds appear in the same sample, not only on the same line.
- The new color always comes from the theme itself: a color its syntax already uses, or one of its six terminal colors (red, green, yellow, blue, magenta and cyan) raised to the 4.5 syntax minimum, clearly different from the old one (CIEDE2000 ΔE of at least 10).
- Minor roles such as constants, built-ins and parameters change first. Keywords, functions, strings, types and tags, which usually carry a theme's identity, change only when nothing else is enough. Where the theme's dark or light counterpart is clearer, the new color follows it: C Owl Light's strings turn gold because Night Owl gives strings a warm peach.
- A theme stops changing once it has no more clashes than the median of the five clearest syntax themes.
- One exception: two identity roles that at least 90% of the families separate, such as strings and types, are separated even after that point, as long as recoloring the role with fewer tokens is enough. That is why C Owl Dark's types turn yellow while its peach strings stay.

## Tone down near-white in dark themes

In all eight dark themes, neutral text in the workbench, code and integrated terminal uses the theme's body text as a brightness reference. If gray text would be hard to read on a button, badge or selected row, the background can darken instead of pushing the text back toward white. Terminal white and bright white stay below 7.5:1 against the terminal background.

## Compare two versions on screen

Use a checkout with Node.js and uv. The color check runs without a window. It simulates three kinds of color vision deficiency using the [Machado model](https://doi.org/10.1109/TVCG.2009.113). A minimum CIEDE2000 difference below 5 flags a pair for review, not a diagnosis.

```sh
npm run visual:colors
```

For a side-by-side comparison, keep a copy of the earlier theme JSON files in a separate directory. On macOS, capture requires VS Code, Codex, Claude Code and an authorized Cua Driver. **Capture opens a separate window and may interrupt your work.** Run it only when you are ready.

```sh
npm run visual:capture -- .ai-ctx/cache/visual/run1 /path/to/previous/themes
npm run visual:check -- .ai-ctx/cache/visual/run1
```

Use a new output directory each time. Open its `index.html` to compare editor, diff and terminal screenshots. The terminal replays local CLI help and generated examples without sending prompts. To substitute short, sanitized output for help, pass `--samples /path/to/samples` to capture. Supply `codex.ansi` and `claude.ansi` with up to six lines of text and SGR styles each. Their contents will appear in screenshots.

The report highlights pixel mismatches, new color vision risks and increases in high-contrast areas or brightness range. Inspect flagged images before changing the palette: focus, overlays and window geometry also affect pixels.

## What the theme cannot control

These measurements use the generated palettes, not the final pixels. A CLI may set RGB colors directly, and the terminal may adjust contrast. [Install the companion themes](themes.md#match-your-cli) for Codex and Claude Code.
