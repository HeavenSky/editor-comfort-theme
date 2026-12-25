// 校验清单声明的每个颜色主题: 文件存在, 明暗类型与 uiTheme 一致, 颜色值都是合法的十六进制.
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const ROOT = fileURLToPath(new URL("..", import.meta.url));
const pkg = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"));
const contributed: { label: string; uiTheme: string; path: string }[] = pkg.contributes.themes;
const HEX = /^#([0-9A-Fa-f]{3,4}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$/;

function contrast(a: string, b: string) {
	function luminance(hex: string) {
		const [r, g, blue] = [1, 3, 5].map(i => {
			const c = parseInt(hex.slice(i, i + 2), 16) / 255;
			return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
		});
		return 0.2126 * r + 0.7152 * g + 0.0722 * blue;
	}
	const x = luminance(a);
	const y = luminance(b);
	return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}

describe.each(contributed)("$label", ({ uiTheme, path }) => {
	const file = join(ROOT, path);

	it("主题文件存在", () => {
		expect(existsSync(file)).toBe(true);
	});

	const theme = existsSync(file) ? JSON.parse(readFileSync(file, "utf8")) : {};

	it("type 与清单的 uiTheme 一致", () => {
		expect(theme.type).toBe(uiTheme === "vs" ? "light" : "dark");
	});

	it("界面色, 语法色与语义色都是合法的十六进制", () => {
		const values = [
			...Object.values(theme.colors ?? {}),
			...(theme.tokenColors ?? [])
				.map((rule: { settings: { foreground?: string } }) => rule.settings.foreground)
				.filter(Boolean),
			// 语义色有两种写法: "#RRGGBB" 或 { foreground, fontStyle }
			...Object.values(theme.semanticTokenColors ?? {})
				.map(value =>
					typeof value === "string"
						? value
						: (value as { foreground?: string }).foreground
				)
				.filter(Boolean),
		];
		expect(values.length).toBeGreaterThan(0);
		expect(values.filter(value => !HEX.test(String(value)))).toEqual([]);
	});

	it("覆盖编辑区与 16 色终端", () => {
		const colors = theme.colors ?? {};
		for (const key of [
			"editor.background",
			"editor.foreground",
			"terminal.background",
			"terminal.foreground",
		]) {
			expect(colors).toHaveProperty([key]);
		}
		const ansi = Object.keys(colors).filter(key => key.startsWith("terminal.ansi"));
		expect(ansi).toHaveLength(16);
	});

	it("侧栏的悬停、失焦选中、当前选中逐级突出, 行内文字可读", () => {
		const c = theme.colors;
		const side = c["sideBar.background"] ?? c["editor.background"];
		let previous = 1;
		for (const state of ["hover", "inactiveSelection", "activeSelection"]) {
			const fill = c[`list.${state}Background`];
			const ink = c[`list.${state}Foreground`];
			const ratio = contrast(fill, side);
			expect(ratio).toBeGreaterThan(previous);
			expect(contrast(fill, "#000000") > contrast(side, "#000000")).toBe(
				uiTheme === "vs-dark"
			);
			expect(contrast(ink, fill)).toBeGreaterThanOrEqual(4.5);
			previous = ratio;
		}
	});

	it("活动栏的源代码管理计数在徽标底色上清晰可读", () => {
		const c = theme.colors;
		const ink = c["activityBarBadge.foreground"];
		expect(contrast(ink, c["activityBarBadge.background"])).toBeGreaterThanOrEqual(4.5);
	});

	it("嵌入式按钮在常态与悬停时都能读清, 两种状态可区分", () => {
		const c = theme.colors;
		const text = c["agentsCIBanner.buttonForeground"];
		const base = c["agentsCIBanner.buttonBackground"];
		const hover = c["agentsCIBanner.buttonHoverBackground"];
		expect(contrast(text, base)).toBeGreaterThanOrEqual(4.5);
		expect(contrast(text, hover)).toBeGreaterThanOrEqual(4.5);
		expect(hover).not.toBe(base);
	});

	it("中深色按钮和计数徽标用浅字, 悬停后仍然清晰", () => {
		const c = theme.colors;
		for (const role of ["activityBarBadge", "badge", "button"]) {
			const fill = c[role + ".background"];
			if (fill.length !== 7 || contrast(fill, "#FFFFFF") < 4) continue;
			const ink = c[role + ".foreground"];
			expect(contrast(ink, "#000000"), role).toBeGreaterThan(contrast(fill, "#000000"));
			expect(contrast(ink, fill), role).toBeGreaterThanOrEqual(4.5);
			if (role === "button" && c["button.hoverBackground"]) {
				expect(contrast(ink, c["button.hoverBackground"])).toBeGreaterThanOrEqual(4.5);
			}
		}
	});

	it("正文不过亮或过淡, 集成终端的次要文字和选区仍能读清", () => {
		const c = theme.colors;
		for (const area of ["editor", "terminal"]) {
			const ratio = contrast(c[area + ".foreground"], c[area + ".background"]);
			expect(ratio).toBeGreaterThanOrEqual(6.5);
			expect(ratio).toBeLessThanOrEqual(8.5);
		}
		const bg = c["terminal.background"];
		const gray = contrast(c["terminal.ansiBrightBlack"], bg);
		expect(gray).toBeGreaterThanOrEqual(4.5);
		expect(gray).toBeLessThanOrEqual(5.6);
		const selection = c["terminal.selectionBackground"];
		expect(contrast(selection, bg)).toBeGreaterThanOrEqual(1.3);
		expect(contrast(selection, c["terminal.foreground"])).toBeGreaterThanOrEqual(4.5);
	});
});

it.each(contributed.filter(t => t.uiTheme === "vs-dark"))(
	"$label 工作台不残留近白字, 终端亮白与正文的亮度接近",
	({ path }) => {
		const c: Record<string, string> = JSON.parse(readFileSync(join(ROOT, path), "utf8")).colors;
		for (const [key, value] of Object.entries(c)) {
			if (!/foreground$|^chat\.thinkingShimmer$/i.test(key) || key.includes("Cursor"))
				continue;
			if (value.length !== 7) continue;
			const channels = [1, 3, 5].map(i => parseInt(value.slice(i, i + 2), 16));
			expect(Math.min(...channels), key).toBeLessThan(204);
		}
		for (const key of ["foreground", "sideBar.foreground", "tab.activeForeground"]) {
			expect(contrast(c[key], c["editor.background"]), key).toBeLessThan(7.5);
		}
		for (const key of [
			"terminal.foreground",
			"terminal.ansiWhite",
			"terminal.ansiBrightWhite",
		]) {
			expect(contrast(c[key], c["terminal.background"]), key).toBeLessThan(7.5);
		}
	}
);

it("Ayu Dark 失焦选中行比侧栏稍亮, 提交按钮和标题不过亮", () => {
	const t = JSON.parse(readFileSync(join(ROOT, "themes/ayu-dark.json"), "utf8"));
	const c = t.colors;
	const row = c["list.inactiveSelectionBackground"];
	const side = c["sideBar.background"];
	expect(contrast(row, "#000000")).toBeGreaterThan(contrast(side, "#000000"));
	expect(contrast(row, side)).toBeGreaterThan(1.15);
	expect(contrast(row, c["list.inactiveSelectionForeground"])).toBeGreaterThanOrEqual(4.5);
	for (const key of ["button.background", "button.hoverBackground"]) {
		expect(contrast(c[key], side)).toBeLessThan(3);
		expect(contrast(c[key], c["button.foreground"])).toBeGreaterThanOrEqual(4.5);
	}
	const heading = t.tokenColors.find((r: { name: string }) => r.name === "Markup heading");
	const ratio = contrast(heading.settings.foreground, c["editor.background"]);
	expect(ratio).toBeGreaterThanOrEqual(4.5);
	expect(ratio).toBeLessThan(7.5);
});

it("Moka Dark 侧栏标题、选中项和标签不比代码正文更亮", () => {
	const c = JSON.parse(readFileSync(join(ROOT, "themes/moka-dark.json"), "utf8")).colors;
	const body = contrast(c["editor.foreground"], "#000000");
	for (const key of [
		"foreground",
		"sideBar.foreground",
		"sideBarTitle.foreground",
		"sideBarSectionHeader.foreground",
		"list.activeSelectionForeground",
		"list.inactiveSelectionForeground",
		"tab.activeForeground",
		"icon.foreground",
	]) {
		expect(contrast(c[key], "#000000")).toBeLessThanOrEqual(body);
		expect(contrast(c[key], c["sideBar.background"])).toBeGreaterThanOrEqual(4.5);
	}
});

it("Moka Dark 的提交按钮和活动栏计数不用高亮蓝底, 悬停时文字仍清楚", () => {
	const c = JSON.parse(readFileSync(join(ROOT, "themes/moka-dark.json"), "utf8")).colors;
	for (const [fill, text, surface] of [
		["button.background", "button.foreground", "sideBar.background"],
		["button.hoverBackground", "button.foreground", "sideBar.background"],
		["activityBarBadge.background", "activityBarBadge.foreground", "activityBar.background"],
	]) {
		const ratio = contrast(c[fill], c[surface]);
		expect(ratio).toBeLessThan(3);
		expect(ratio).toBeGreaterThan(1.7);
		expect(contrast(c[text], c[fill])).toBeGreaterThanOrEqual(4.5);
	}
	expect(c["button.hoverBackground"]).not.toBe(c["button.background"]);
});

it.each(["dark", "light"])("Moka %s 的代码、终端和注释使用同一套阅读色板", mode => {
	const theme = JSON.parse(readFileSync(join(ROOT, "themes", `moka-${mode}.json`), "utf8"));
	const c = theme.colors;
	expect(c["editor.background"]).toBe(c["terminal.background"]);
	expect(c["editor.foreground"]).toBe(c["terminal.foreground"]);
	const comment = theme.tokenColors.find((r: { scope?: string | string[] }) =>
		Array.isArray(r.scope) ? r.scope.includes("comment") : r.scope === "comment"
	);
	expect(comment.settings.foreground).toBe(c["terminal.ansiBrightBlack"]);
});

it("原主题的 null 不会阻止补全 editorWhitespace.foreground", () => {
	for (const name of ["owl-dark", "pale-dark", "pale-light"]) {
		const sourceColors = JSON.parse(
			readFileSync(join(ROOT, "assets/source", `${name}.json`), "utf8")
		).colors;
		const publishedColors = JSON.parse(
			readFileSync(join(ROOT, "themes", `${name}.json`), "utf8")
		).colors;
		expect(sourceColors["editorWhitespace.foreground"]).toBeNull();
		expect(publishedColors["editorWhitespace.foreground"]).toMatch(HEX);
	}
});
