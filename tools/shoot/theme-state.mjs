import fs from "node:fs";
import os from "node:os";
import path from "node:path";

export const stateDir = path.resolve(
	process.env.SHOOT_STATE_DIR || path.join(os.homedir(), ".cache")
);
export const profile = path.join(
	stateDir,
	process.env.SHOOT_STATE_DIR ? "p" : "editor-comfort-shoot"
);
export const work = path.join(stateDir, "editor-comfort-shoot-work");
export const settingsFile = path.join(profile, "User", "settings.json");
export const app = process.env.VSCODE_APP || "/Applications/Visual Studio Code.app";
export const port = Number(process.env.SHOOT_PORT || 9333);
export const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

export const readJson = file => JSON.parse(fs.readFileSync(file, "utf8"));
export const revisionColor = "editorComfortShoot.revision";
export const revisionCssVar = `--vscode-${revisionColor.replace(/\./g, "-")}`;

export function contributedThemes(dir, manifest = readJson(path.join(dir, "package.json"))) {
	const extension = `${manifest.publisher}.${manifest.name}`;
	return (manifest.contributes?.themes || []).map(theme => {
		const selector = `${extension}-${theme.path.replace(/^\.\//, "")}`.replace(/[^\w-]/g, "-");
		return {
			id: theme.id || theme.label,
			label: theme.label,
			selector: /^[0-9-]/.test(selector) ? `_${selector}` : selector,
			source: path.resolve(dir, theme.path),
			file: path.basename(theme.path, ".json"),
		};
	});
}

function expectedColors(file) {
	const theme = readJson(file);
	return {
		...(theme.include ? expectedColors(path.resolve(path.dirname(file), theme.include)) : {}),
		...theme.colors,
	};
}

export async function waitForTheme(page, theme, file, { retry, tokens = [] } = {}) {
	const colors = Object.entries(expectedColors(file)).filter(
		([, value]) =>
			typeof value === "string" && /^#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$/i.test(value)
	);
	let state;
	for (let attempt = 0; attempt < 60; attempt++) {
		state = await page.evaluate(
			({ selector, colors, tokens }) => {
				const root = document.querySelector(".monaco-workbench");
				if (!root?.classList.contains(selector)) return { active: false };
				const style = getComputedStyle(root);
				const channels = value => {
					if (value.startsWith("#")) {
						let hex = value.slice(1);
						if (hex.length <= 4) hex = [...hex].map(c => c.repeat(2)).join("");
						const [r, g, b, a = 255] = hex.match(/../g).map(x => parseInt(x, 16));
						return [r, g, b, a / 255];
					}
					return value
						.match(/^rgba?\(([^)]+)\)$/i)?.[1]
						.split(",")
						.map(Number);
				};
				const bad = colors
					.filter(([key, value]) => {
						const actual = channels(
							style.getPropertyValue("--vscode-" + key.replace(/\./g, "-")).trim()
						);
						return (
							!actual ||
							channels(value).some((channel, i) => {
								const observed = i === 3 ? (actual[i] ?? 1) : actual[i];
								// VS Code 输出的 rgba 小数透明度保留两位.
								return (
									!Number.isFinite(observed) ||
									Math.abs(channel - observed) > (i === 3 ? 0.00501 : 0)
								);
							})
						);
					})
					.map(([key]) => key);
				const have = new Set(
					[...document.querySelectorAll("style")].flatMap(el =>
						[
							...el.textContent.matchAll(
								/\.mtk\d+\s*\{\s*color:\s*(#[0-9a-f]{6})\b/gi
							),
						].map(match => match[1].toLowerCase())
					)
				);
				return { active: true, bad, missing: tokens.filter(color => !have.has(color)) };
			},
			{ selector: theme.selector, colors, tokens }
		);
		if (state.active && !state.bad.length && !state.missing.length) return;
		if (attempt === 10 || attempt === 30) retry?.();
		await sleep(200);
	}
	const detail = state?.active
		? `界面色不符 ${state.bad.length} 处(${state.bad.slice(0, 5).join(", ")}), 语法色缺 ${state.missing.length} 个`
		: "工作台未切换到该主题";
	throw new Error(`主题 ${theme.id} 没有生效: ${detail}`);
}

export const tokenColors = file => [
	...new Set(
		(readJson(file).tokenColors || [])
			.map(rule => rule.settings?.foreground)
			.filter(value => typeof value === "string" && /^#[0-9a-f]{6}$/i.test(value))
			.map(value => value.toLowerCase())
	),
];

export const captureCssColors = page =>
	page.evaluate(revision => {
		const wb = document.querySelector(".monaco-workbench");
		const style = getComputedStyle(wb);
		const names = new Set();
		for (const sheet of document.styleSheets) {
			try {
				for (const rule of sheet.cssRules) {
					if (!rule.style) continue;
					for (let i = 0; i < rule.style.length; i++) {
						const name = rule.style[i];
						if (name.startsWith("--vscode-")) names.add(name);
					}
				}
			} catch {}
		}
		for (let i = 0; i < wb.style.length; i++) {
			const name = wb.style[i];
			if (name.startsWith("--vscode-")) names.add(name);
		}
		names.delete(revision);
		return Object.fromEntries(
			[...names].flatMap(name => {
				const value = style.getPropertyValue(name).trim();
				return /^(?:#[0-9a-f]{3,8}$|rgba?\()/i.test(value)
					? [[name.slice(9).replace(/-/g, "."), value]]
					: [];
			})
		);
	}, revisionCssVar);
