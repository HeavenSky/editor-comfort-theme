// 采集 VS Code 自带主题下全部颜色键的实际取值(工作台 CSS 变量 --vscode-*), 作为颜色键分层复核页的"系统默认"参考.
// 使用 tools/shoot/shoot.mjs 常驻实例(调试端口 SHOOT_PORT, 默认 9333), 核对生效的主题与颜色后采集.
// 常驻进程正在跑任务时不要运行.
// 用法: node tools/lab/capture-vars.mjs <输出 json> [主题设置 ID...]   默认采 Default Dark Modern / Default Light Modern / Default Dark+ / Default Light+
import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright-core";
import {
	app,
	port,
	settingsFile,
	work,
	contributedThemes,
	waitForTheme,
	captureCssColors,
} from "../shoot/theme-state.mjs";

const [outArg, ...ids] = process.argv.slice(2);
if (!outArg) {
	console.error("用法: node tools/lab/capture-vars.mjs <输出 json> [主题设置 ID...]");
	process.exit(2);
}
const requested = ids.length
	? ids
	: ["Default Dark Modern", "Default Light Modern", "Default Dark+", "Default Light+"];
const extensions = path.join(app, "Contents", "Resources", "app", "extensions");
const builtins = fs
	.readdirSync(extensions)
	.filter(name => name.startsWith("theme-"))
	.flatMap(name => contributedThemes(path.join(extensions, name)));
const available = [...builtins, ...contributedThemes(path.join(work, "extension"))];
const legacyIds = new Map([
	["Default Dark Modern", "Dark Modern"],
	["Default Light Modern", "Light Modern"],
	["Default Dark+", "Dark+"],
	["Default Light+", "Light+"],
]);
const themes = requested.map(id => {
	const theme =
		available.find(t => t.id === id) || available.find(t => t.id === legacyIds.get(id));
	if (!theme) throw new Error(`未知的主题设置 ID: ${id}`);
	return { id, theme };
});

const browser = await chromium.connectOverCDP(`http://127.0.0.1:${port}`, { timeout: 10000 });
let page;
for (const c of browser.contexts())
	for (const p of c.pages())
		if (
			!page &&
			(await p
				.locator(".monaco-workbench")
				.count()
				.catch(() => 0))
		)
			page = p;
if (!page) {
	console.error("没找到截图实例的工作台页面(先开 node tools/shoot/shoot.mjs --serve)");
	process.exit(1);
}
const original = fs.readFileSync(settingsFile);
const settings = JSON.parse(original);
const result = {};
try {
	for (const { id, theme } of themes) {
		fs.writeFileSync(
			settingsFile,
			JSON.stringify({ ...settings, "workbench.colorTheme": theme.id }, null, 1)
		);
		await waitForTheme(page, theme, theme.source);
		const vars = await captureCssColors(page);
		if (!vars["editor.background"]) throw new Error(`主题 ${id} 未采集到编辑区底色`);
		result[id] = vars;
		console.log(
			`${id}: ${Object.keys(vars).length} 个颜色键, editor.background ${vars["editor.background"]}`
		);
	}
} finally {
	fs.writeFileSync(settingsFile, original);
	await browser.close();
}
fs.mkdirSync(path.dirname(path.resolve(outArg)), { recursive: true });
fs.writeFileSync(outArg, JSON.stringify(result, null, 1));
