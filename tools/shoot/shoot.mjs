// 全主题窗口截图: 在隔离的 VS Code 实例和临时扩展中调用主题, 不写入工作区的 themes/.
// 用法: node tools/shoot/shoot.mjs <输出目录> [--thumb] [--jpg] [主题名过滤...]
//       node tools/shoot/shoot.mjs --serve | --quit | --job <任务.json> | --help
// 常驻实例自动接收 CLI 请求. 调试端口: SHOOT_PORT(默认 9333); 控制端口: SHOOT_CTL_PORT(默认 9334).
// VS Code 位置: VSCODE_APP. 运行目录: SHOOT_STATE_DIR(默认 ~/.cache, 路径需足够短以容纳 VS Code IPC socket).
// 任务字段: sets: [{dir: 输出目录, src: 主题目录(可省)}], filter: [...], jpg, thumb,
//           audit: "audit-dom" 或 "census-dom"(可省), settings: 本任务叠加的 VS Code 设置(可省).
// --jpg 只转换本次截图.
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { createHash, randomBytes, timingSafeEqual } from "node:crypto";
import { DatabaseSync } from "node:sqlite";
import { fileURLToPath } from "node:url";
import { spawn, spawnSync } from "node:child_process";
import { chromium } from "playwright-core";
import { readJsonBody, RequestError } from "../lib/http-json.mjs";
import {
	app as APP,
	port as PORT,
	profile,
	work,
	settingsFile,
	stateDir,
	contributedThemes,
	readJson,
	sleep,
	tokenColors,
	waitForTheme,
	revisionColor,
} from "./theme-state.mjs";

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const EXTENSION = path.join(work, "extension");
const manifest = readJson(path.join(REPO, "package.json"));
const CODE = path.join(APP, "Contents/MacOS/Code");
const CTL = Number(process.env.SHOOT_CTL_PORT || 9334);
const ws = path.join(work, "workspace");
const mac = process.platform === "darwin";
const mod = mac ? "Meta" : "Control";
const AUDITS = new Map([
	["audit-dom", () => import("../lab/audit-dom.mjs")],
	["census-dom", () => import("../lab/census-dom.mjs")],
]);

const base = {
	"workbench.startupEditor": "none",
	"workbench.tips.enabled": false,
	"telemetry.telemetryLevel": "off",
	"update.mode": "none",
	"security.workspace.trust.enabled": false,
	"extensions.ignoreRecommendations": true,
	"window.restoreWindows": "none",
	"git.openRepositoryInParentFolders": "never",
	"git.autoRepositoryDetection": true,
	"workbench.enableExperiments": false,
	"chat.commandCenter.enabled": false,
	"workbench.secondarySideBar.defaultVisibility": "hidden",
	"chat.disableAIFeatures": true,
	"editor.minimap.enabled": true,
	"editor.fontSize": 13,
	"window.zoomLevel": 0,
	"files.exclude": {},
	"explorer.decorations.badges": true,
	"workbench.editor.enablePreview": false,
	"terminal.integrated.enablePersistentSessions": false,
	// 窗口不在前台时命令面板 / 快速打开不因失焦关闭
	"workbench.quickOpen.closeOnFocusLost": false,
};
// 切换主题只改设置文件, VS Code 监听到后立即应用
// 任务的 settings 只在该任务期间叠加(如普查打开空白符显示), 任务结束清掉, 不影响之后的截图
let jobSettings = {};
const writeSettings = theme =>
	fs.writeFileSync(
		settingsFile,
		JSON.stringify({ ...base, ...jobSettings, "workbench.colorTheme": theme }, null, 1)
	);

const allThemes = contributedThemes(REPO, manifest);
const themeList = only =>
	allThemes.filter(
		theme =>
			!only.length ||
			only.some(value =>
				`${theme.label} ${theme.file}`.toLowerCase().includes(value.toLowerCase())
			)
	);
const extensionTheme = theme => path.join(EXTENSION, path.relative(REPO, theme.source));

// ======== 启动 ========
const profileArg = profile.replace(/[.*+?^$(){}|[\]\\]/g, "\\$&");
const profilePattern = `--user-data-dir ${profileArg}([[:space:]]|$)`;
const shootPids = () =>
	(
		spawnSync("pgrep", ["-f", "--", profilePattern], { encoding: "utf8", timeout: 2000 })
			.stdout || ""
	)
		.split(/\s+/)
		.filter(Boolean);
const frontPid = () =>
	((
		spawnSync(
			"lsappinfo",
			[
				"info",
				"-only",
				"pid",
				(
					spawnSync("lsappinfo", ["front"], { encoding: "utf8", timeout: 2000 }).stdout ||
					""
				).trim(),
			],
			{ encoding: "utf8", timeout: 2000 }
		).stdout || ""
	).match(/pid = (\d+)/) || [])[1];
// VS Code 建窗口, 开终端时会自己激活; 前台变成截图实例时按 pid 切回之前的前台应用(两个 VS Code 同一个 bundle, 只能按 pid 区分).
// 用户自己切到别的应用时不干预. 只在启动与执行任务期间守护, 常驻空闲时不轮询
const guardFront = () => {
	const userPid = mac ? frontPid() : null;
	if (!userPid) return () => {};
	const t = setInterval(() => {
		const f = frontPid();
		if (f && f !== userPid && shootPids().includes(f)) {
			spawnSync(
				"osascript",
				[
					"-l",
					"JavaScript",
					"-e",
					`ObjC.import('AppKit'); $.NSRunningApplication.runningApplicationWithProcessIdentifier(${userPid}).activateWithOptions($.NSApplicationActivateAllWindows)`,
				],
				{ timeout: 2000 }
			);
		}
	}, 300);
	return () => clearInterval(t);
};

function makeWorkspace() {
	fs.rmSync(work, { recursive: true, force: true });
	fs.mkdirSync(path.join(ws, "src"), { recursive: true });
	// 工作区: 提交一版后再制造各种 git 状态
	const git = (...a) =>
		spawnSync("git", ["-c", "user.name=demo", "-c", "user.email=demo@example.com", ...a], {
			cwd: ws,
			timeout: 15000,
		});
	for (const f of fs.readdirSync(path.join(REPO, "tools/samples")))
		fs.copyFileSync(path.join(REPO, "tools/samples", f), path.join(ws, "src", f));
	fs.writeFileSync(
		path.join(ws, "package.json"),
		'{ "name": "theme-demo", "version": "1.0.0", "private": true }\n'
	);
	fs.writeFileSync(path.join(ws, ".gitignore"), "node_modules/\n*.log\n");
	fs.writeFileSync(path.join(ws, "README.md"), "# Theme demo\n");
	git("init", "-q");
	git("add", "-A");
	git("commit", "-qm", "init");
	fs.appendFileSync(
		path.join(ws, "src/sample.ts"),
		'\nexport const broken: number = "not a number";\n'
	);
	fs.appendFileSync(path.join(ws, "src/sample.md"), "\n- 新增的一行\n");
	fs.writeFileSync(path.join(ws, "src/new-file.js"), 'console.log("new")\n');
	fs.writeFileSync(path.join(ws, "debug.log"), "debug\n");
	git("rm", "-q", "README.md");
}

// SQLite 的写锁随进程退出释放. 保留锁文件使并发进程始终锁定同一个 inode.
const controlDir = path.join(stateDir, "editor-comfort-shoot-control");
const tokenFile = path.join(controlDir, "token");
function lock() {
	fs.mkdirSync(controlDir, { recursive: true, mode: 0o700 });
	const dir = fs.lstatSync(controlDir);
	if (!dir.isDirectory() || (dir.mode & 0o777) !== 0o700) {
		throw new Error("截图控制目录需要为权限 0700 的本地目录");
	}
	const db = new DatabaseSync(path.join(controlDir, "lock.sqlite"));
	try {
		db.exec("BEGIN IMMEDIATE");
	} catch (error) {
		db.close();
		if (error.errcode === 5)
			throw new Error("另一个截图进程正在运行, 请等待常驻启动或任务结束");
		throw error;
	}
	return db;
}
// 按独有的用户目录结束截图实例, 等进程真的退出; TERM 不退时 KILL
async function killShoot() {
	for (const sig of ["-TERM", "-TERM", "-KILL"]) {
		if (!shootPids().length) return;
		spawnSync("pkill", [sig, "-f", "--", profilePattern], { timeout: 2000 });
		for (let i = 0; i < 25 && shootPids().length; i++) await sleep(200);
	}
}
const portBusy = () =>
	(
		spawnSync("lsof", ["-nP", `-iTCP:${PORT}`, "-sTCP:LISTEN"], {
			encoding: "utf8",
			timeout: 2000,
		}).stdout || ""
	).trim() !== "";

async function launch() {
	// 上次没收干净的截图实例(持有者被强杀等)先结束; 之后调试端口仍被占就是别的程序, 报错而不是连上去
	await killShoot();
	if (portBusy()) throw new Error(`调试端口 ${PORT} 被其他程序占用(换端口: SHOOT_PORT)`);
	fs.rmSync(profile, { recursive: true, force: true });
	fs.mkdirSync(path.dirname(settingsFile), { recursive: true });
	makeWorkspace();
	fs.mkdirSync(EXTENSION, { recursive: true });
	for (const theme of allThemes) {
		const target = extensionTheme(theme);
		fs.mkdirSync(path.dirname(target), { recursive: true });
		fs.copyFileSync(theme.source, target);
	}
	fs.writeFileSync(
		path.join(EXTENSION, "package.json"),
		JSON.stringify({
			...manifest,
			contributes: {
				themes: manifest.contributes.themes.map(theme => ({ ...theme, _watch: true })),
				colors: [
					{
						id: revisionColor,
						description: "Revision of the isolated screenshot theme.",
						defaults: { dark: "#00000000", light: "#00000000" },
					},
				],
			},
		})
	);
	// 启动时扩展的主题还没注册, 设成它会被回退到默认主题, 之后写同样的值也不再触发切换; 先用内置主题, 每次截图前的写入都是真切换
	writeSettings("Default Dark Modern");
	// 后台 / 被遮挡的窗口不降频, 不停止绘制, 否则失焦后截到的是旧画面
	const codeArgs = [
		ws,
		"--user-data-dir",
		profile,
		"--extensions-dir",
		path.join(work, "extensions"),
		`--extensionDevelopmentPath=${EXTENSION}`,
		`--remote-debugging-port=${PORT}`,
		"--disable-workspace-trust",
		"--skip-welcome",
		"--skip-release-notes",
		"--new-window",
		"--disable-renderer-backgrounding",
		"--disable-backgrounding-occluded-windows",
		"--disable-background-timer-throttling",
	];
	const stopGuard = guardFront();
	// macOS 用 open -g -n 在后台起一个新实例, 不抢走前台焦点; 结束时按独有的用户目录找到它的进程退出
	const proc = mac
		? spawnSync("open", ["-g", "-n", "-a", APP, "--args", ...codeArgs], { timeout: 15000 })
		: spawn(CODE, codeArgs, { stdio: "ignore" });
	const quit = async () => {
		stopGuard();
		if (mac) await killShoot();
		else proc.kill();
		fs.rmSync(work, { recursive: true, force: true });
	};
	if (mac && proc.status !== 0) {
		await quit();
		throw new Error("无法启动截图用的 VS Code");
	}
	let browser;
	for (let i = 0; i < 60 && !browser; i++) {
		await sleep(1000);
		try {
			browser = await chromium.connectOverCDP(`http://127.0.0.1:${PORT}`, { timeout: 2000 });
		} catch {}
	}
	if (!browser) {
		await quit();
		throw new Error("连不上 VS Code 的调试端口");
	}
	let page;
	for (let i = 0; i < 60 && !page; i++) {
		for (const c of browser.contexts())
			for (const p of c.pages()) {
				if (
					!page &&
					(await p
						.locator(".monaco-workbench")
						.count()
						.catch(() => 0))
				)
					page = p;
			}
		if (!page) await sleep(1000);
	}
	if (!page) {
		await quit();
		throw new Error("没找到工作台页面");
	}
	// 让页面始终认为自己有焦点: 按键经 CDP 送达, 窗口在不在前台都一样, 编辑器与输入框的焦点样式也照常显示
	try {
		const cdp = await page.context().newCDPSession(page);
		await cdp.send("Emulation.setFocusEmulationEnabled", { enabled: true });
		await page.waitForSelector(".monaco-workbench .part.editor", { timeout: 60000 });
		await sleep(6000);
	} catch (error) {
		await browser.close().catch(() => {});
		await quit();
		throw error;
	}
	stopGuard();
	return {
		browser,
		page,
		terminal: false,
		close: async () => {
			await browser.close().catch(() => {});
			await quit();
		},
	};
}

// ======== 布局 ========
// 布局步骤的固定等待: 常驻进程跑完第一个任务后(文件已索引, 语言服务已就绪)减半
const WARM = 0.5;
const wait = (s, ms) => sleep(s.warm ? ms * WARM : ms);
const command = async (s, label) => {
	await s.page.keyboard.press(`${mod}+Shift+P`);
	await s.page.waitForSelector('.quick-input-widget:not([style*="display: none"]) input', {
		timeout: 10000,
	});
	await s.page.keyboard.type(label, { delay: 5 });
	await wait(s, 600);
	await s.page.keyboard.press("Enter");
	await wait(s, 1200);
};
const open = async (s, group, file) => {
	await s.page.keyboard.press(`${mod}+${group === "First" ? 1 : 2}`);
	await wait(s, 400);
	await s.page.keyboard.press(`${mod}+P`);
	await wait(s, 500);
	await s.page.keyboard.type(file, { delay: 5 });
	await wait(s, 900);
	await s.page.keyboard.press("Enter");
	await wait(s, 1200);
};
// 每个场景都从可重复的状态搭起: 常驻时上一次任务停在场景 C, 新任务的场景 A 先关掉全部编辑器组再重新分栏
const SCENES = {
	// A: 资源管理器(文件树 git 着色) + Markdown | Less + 问题面板
	a: async s => {
		await command(s, "View: Close All Editor Groups");
		await open(s, "First", "sample.md");
		await command(s, "View: Split Editor Right");
		await open(s, "Second", "style.less");
		await open(s, "Second", "sample.ts");
		await open(s, "Second", "style.less");
		await command(s, "View: Show Explorer");
		await command(s, "Problems: Focus on Problems View");
		await wait(s, 4000);
	},
	// B: 源代码管理 + TypeScript(错误波浪线) | Python + 终端 16 色矩阵; 常驻时终端只建一次, 之后切回它
	b: async s => {
		await open(s, "Second", "sample.py");
		await open(s, "First", "sample.ts");
		await command(s, "View: Show Source Control");
		if (s.terminal) {
			await command(s, "Terminal: Focus Terminal");
			await wait(s, 1500);
			return;
		}
		await command(s, "Terminal: Create New Terminal");
		await wait(s, 2500);
		await s.page.keyboard.type(
			`clear; bash '${path.join(REPO, "tools/terminal/terminal-preview.sh")}'`,
			{ delay: 2 }
		);
		await s.page.keyboard.press("Enter");
		await wait(s, 2500);
		s.terminal = true;
	},
	// C: 搜索视图(聚焦的搜索框 vs 未聚焦的包含 / 排除框) + 输出面板(筛选框, 通道下拉框); 搜索框原有的字被选中, 重打不累加
	c: async s => {
		await command(s, "Output: Focus on Output View");
		await wait(s, 1500);
		await command(s, "Search: Find in Files");
		await s.page.keyboard.type("LIMIT", { delay: 5 });
		await s.page.keyboard.press(`${mod}+Shift+F`);
		await wait(s, 2500);
	},
};

async function apply(s, theme, content) {
	const file = extensionTheme(theme);
	// 标记也会改变仅删除了颜色键或只改了语义色的主题, 可核实同名主题已重新加载.
	const revision = createHash("sha256").update(content).digest("hex").slice(0, 6);
	const source = JSON.parse(content);
	const staged = JSON.stringify({
		...source,
		colors: { ...source.colors, [revisionColor]: `#${revision}` },
	});
	const refresh = () => fs.writeFileSync(file, staged);
	if (fs.readFileSync(file, "utf8") !== staged) refresh();
	writeSettings(theme.id);
	s.theme = theme.id;
	await waitForTheme(s.page, theme, file, { retry: refresh, tokens: tokenColors(file) });
}

function compress(dir, pngs, thumb, jpg) {
	if (thumb) {
		// 1024 宽的 jpg 缩略图, 便于批量目视或交给看图工具; 依赖 macOS 自带的 sips
		const t = path.join(dir, "thumb");
		fs.mkdirSync(t, { recursive: true });
		for (const f of pngs) {
			const result = spawnSync(
				"sips",
				[
					"-s",
					"format",
					"jpeg",
					"-s",
					"formatOptions",
					"70",
					"-Z",
					"1024",
					f,
					"--out",
					path.join(t, path.basename(f, ".png") + ".jpg"),
				],
				{ timeout: 30000 }
			);
			if (result.status !== 0) throw new Error("生成缩略图失败(需要 sips)");
		}
	}
	if (jpg && pngs.length) {
		// 压缩: 缩到 1600 宽(Lanczos), jpg 质量 75 + 优化霍夫曼表 + 渐进式, 每张约 100KB(sips 质量 82 约 230KB), 文字仍清晰; 经 uv 调 Pillow
		const py = `import sys, os, tempfile
from PIL import Image
for f in sys.argv[1:]:
    with Image.open(f) as png:
        im = png.convert('RGB')
    im.thumbnail((1600, 1600), Image.LANCZOS)
    with tempfile.NamedTemporaryFile(dir=os.path.dirname(f), suffix='.jpg', delete=False) as tmp:
        staged = tmp.name
    try:
        im.save(staged, quality=75, optimize=True, progressive=True)
        os.replace(staged, f[:-4] + '.jpg')
    finally:
        if os.path.exists(staged):
            os.unlink(staged)
    os.remove(f)`;
		const r = spawnSync("uv", ["run", "-q", "--with", "pillow", "python", "-c", py, ...pngs], {
			stdio: "inherit",
			timeout: 120000,
		});
		if (r.status !== 0) throw new Error("压缩截图失败(需要 uv)");
	}
}

function normalizeJob(job) {
	const settings = job?.settings;
	const valid =
		job &&
		Array.isArray(job.sets) &&
		job.sets.length > 0 &&
		job.sets.every(
			x =>
				x &&
				typeof x.dir === "string" &&
				x.dir &&
				(x.src == null || (typeof x.src === "string" && x.src))
		) &&
		(job.filter == null ||
			(Array.isArray(job.filter) && job.filter.every(x => typeof x === "string"))) &&
		[job.jpg, job.thumb].every(flag => flag == null || typeof flag === "boolean") &&
		(settings == null || (typeof settings === "object" && !Array.isArray(settings))) &&
		(job.audit == null || AUDITS.has(job.audit));
	if (!valid) throw new RequestError(400, "截图任务格式无效或审计名称未登记");
	return {
		...job,
		sets: job.sets.map(x => ({ dir: path.resolve(x.dir), src: x.src && path.resolve(x.src) })),
	};
}

async function runJob(s, job, log) {
	const themes = themeList(job.filter || []);
	if (!themes.length) throw new Error("没有匹配的截图主题");
	const baseline = new Map(themes.map(t => [t.file, fs.readFileSync(t.source)]));
	const pngs = new Map(job.sets.map(x => [x.dir, new Set()]));
	const sets = job.sets.map(x => ({
		...x,
		content: x.src
			? new Map(
					themes.map(t => [t.file, fs.readFileSync(path.join(x.src, `${t.file}.json`))])
				)
			: baseline,
	}));
	const audit = job.audit ? (await AUDITS.get(job.audit)()).audit : null;
	jobSettings = job.settings || {};
	const stopGuard = guardFront();
	const t0 = Date.now();
	try {
		for (const x of sets) fs.mkdirSync(x.dir, { recursive: true });
		for (const [tag, setup] of Object.entries(SCENES)) {
			await setup(s);
			for (const x of sets) {
				for (const t of themes) {
					await apply(s, t, x.content.get(t.file));
					const file = path.join(x.dir, `${t.file}-${tag}.png`);
					await s.page.screenshot({ path: file });
					pngs.get(x.dir).add(file);
					log(`截图 ${t.label} ${tag} -> ${path.basename(x.dir)}`);
					if (audit)
						await audit(s.page, {
							dir: x.dir,
							name: `${t.file}-${tag}`,
							theme: t.file,
							scene: tag,
							log,
						});
				}
			}
		}
	} finally {
		jobSettings = {};
		stopGuard();
		if (job.settings && s.theme) writeSettings(s.theme);
	}
	s.warm = true;
	for (const [dir, files] of pngs) compress(dir, [...files], job.thumb, job.jpg);
	log(
		`完成 ${themes.length} 个主题 x ${sets.length} 组 x 3 场景, 用时 ${Math.round((Date.now() - t0) / 1000)} 秒`
	);
}

function cachedToken() {
	try {
		const file = fs.lstatSync(tokenFile);
		if (!file.isFile() || (file.mode & 0o777) !== 0o600) return null;
		return fs.readFileSync(tokenFile, "utf8");
	} catch (error) {
		if (error.code === "ENOENT") return null;
		throw error;
	}
}

async function control(route, token, job) {
	return fetch(`http://127.0.0.1:${CTL}/${route}`, {
		method: route === "ping" ? "GET" : "POST",
		headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
		body: job && JSON.stringify(job),
		signal: AbortSignal.timeout(job ? 20 * 60 * 1000 : 1000),
	});
}

async function ping(token) {
	if (!token) return false;
	try {
		const response = await control("ping", token);
		return response.ok && (await response.text()) === "ok";
	} catch {
		return false;
	}
}

async function remote(job, token) {
	const response = await control("job", token, job);
	if (!response.ok) throw new Error((await response.text()).trim() || "常驻截图服务拒绝任务");
	let pending = "";
	let last = "";
	for await (const chunk of response.body.pipeThrough(new TextDecoderStream())) {
		process.stdout.write(chunk);
		pending += chunk;
		let newline;
		while ((newline = pending.indexOf("\n")) >= 0) {
			last = pending.slice(0, newline);
			pending = pending.slice(newline + 1);
		}
	}
	return last === "OK" ? 0 : 1;
}

async function serve() {
	const token = randomBytes(32).toString("hex");
	const expected = Buffer.from(`Bearer ${token}`);
	let s;
	let closing = false;
	let queue = Promise.resolve();
	let finish;
	const finished = new Promise(resolve => {
		finish = resolve;
	});
	async function bye(code = 0) {
		if (closing) return;
		closing = true;
		fs.rmSync(tokenFile, { force: true });
		server.close();
		await queue;
		try {
			await s?.close();
		} catch (error) {
			console.error(error.message);
			code = 1;
		}
		finish(code);
	}
	const server = http.createServer(
		{ requestTimeout: 10000, headersTimeout: 5000 },
		async (req, res) => {
			const auth = Buffer.from(req.headers.authorization || "");
			if (auth.length !== expected.length || !timingSafeEqual(auth, expected)) {
				res.writeHead(401).end();
				return;
			}
			if (req.method === "GET" && req.url === "/ping" && s && !closing) {
				res.end("ok");
				return;
			}
			if (req.method === "POST" && req.url === "/quit") {
				res.end("bye\n");
				void bye();
				return;
			}
			if (req.method !== "POST" || req.url !== "/job") {
				res.writeHead(404).end();
				return;
			}
			let job;
			try {
				job = normalizeJob(await readJsonBody(req, 1024 * 1024));
			} catch (error) {
				res.writeHead(error.status || 400).end(
					error instanceof RequestError ? error.message : "无法读取任务"
				);
				return;
			}
			if (!s || closing) {
				res.writeHead(503).end("常驻截图暂时无法接收任务");
				return;
			}
			res.writeHead(200, { "content-type": "text/plain; charset=utf-8" });
			res.flushHeaders();
			queue = queue.then(async () => {
				try {
					await runJob(s, job, line => {
						res.write(line + "\n");
						console.log(line);
					});
					res.end("OK\n");
				} catch (error) {
					console.error(error.message);
					res.end(`ERROR ${error.message}\n`);
				}
			});
		}
	);
	await new Promise((resolve, reject) => {
		server.once("error", reject);
		server.listen(CTL, "127.0.0.1", resolve);
	});
	try {
		s = await launch();
		fs.writeFileSync(tokenFile, token, { flag: "wx", mode: 0o600 });
	} catch (error) {
		server.close();
		await s?.close();
		throw error;
	}
	process.on("SIGINT", () => void bye());
	process.on("SIGTERM", () => void bye());
	s.browser.on("disconnected", () => {
		if (closing) return;
		console.error("VS Code 已退出, 常驻截图结束");
		void bye(1);
	});
	console.log(`常驻截图已就绪: 127.0.0.1:${CTL}(VS Code 调试端口 ${PORT})`);
	return finished;
}

async function main(args) {
	const [first, ...rest] = args;
	if (!first || first === "--help" || first === "-h") {
		const help = fs.readFileSync(fileURLToPath(import.meta.url), "utf8").split("\n");
		console.log(
			help
				.slice(
					0,
					help.findIndex(line => !line.startsWith("// "))
				)
				.map(line => line.slice(3))
				.join("\n")
		);
		return first ? 0 : 2;
	}
	const token = cachedToken();
	if (first === "--quit") {
		if (!(await ping(token))) throw new Error("未找到可访问的常驻截图进程");
		return (await control("quit", token)).ok ? 0 : 1;
	}
	const serveMode = first === "--serve";
	let job;
	if (!serveMode) {
		job = normalizeJob(
			first === "--job"
				? readJson(rest[0])
				: {
						sets: [{ dir: first }],
						filter: rest.filter(value => value !== "--thumb" && value !== "--jpg"),
						jpg: rest.includes("--jpg"),
						thumb: rest.includes("--thumb"),
					}
		);
		if (await ping(token)) return remote(job, token);
	}
	const db = lock();
	try {
		fs.rmSync(tokenFile, { force: true });
		if (serveMode) return await serve();
		const s = await launch();
		try {
			await runJob(s, job, console.log);
		} finally {
			await s.close();
		}
		return 0;
	} finally {
		db.close();
	}
}

try {
	process.exitCode = await main(process.argv.slice(2));
} catch (error) {
	console.error(error.message);
	process.exitCode = 1;
}
