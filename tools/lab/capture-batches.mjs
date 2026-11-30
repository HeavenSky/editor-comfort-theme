import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { DatabaseSync } from "node:sqlite";
import { writeJsonAtomic } from "../lib/http-json.mjs";

export function readJson(file) {
	try {
		return JSON.parse(fs.readFileSync(file, "utf8"));
	} catch (error) {
		if (error.code === "ENOENT" || error instanceof SyntaxError) return null;
		throw error;
	}
}

const SCENES = ["a", "b", "c"];
export function captureComplete(dir, theme, sets, audit, legacy = false) {
	return sets.every(set => {
		const read = (...segments) => readJson(path.join(dir, ...segments));
		const exists = (...segments) => fs.existsSync(path.join(dir, ...segments));
		if (!read("_themes", set, `${theme}.json`)?.colors) return false;
		if (
			!legacy &&
			audit === "census" &&
			!read(set, audit, `${theme}-vars.json`)?.["editor.background"]
		) {
			return false;
		}
		return SCENES.every(scene => {
			const name = `${theme}-${scene}`;
			const record = read(set, audit, `${name}.json`);
			return (
				Array.isArray(record?.items) &&
				exists(set, `${name}.jpg`) &&
				record.items.every(item => !item.crop || exists(set, audit, item.crop))
			);
		});
	});
}

export function captureIndex(out, sets, audit) {
	const progress = readJson(path.join(out, "progress.json"));
	const done = new Set(progress?.done || []);
	const roots = new Map();
	return {
		progress,
		root(theme) {
			if (roots.has(theme)) return roots.get(theme);
			if (progress && !done.has(theme)) return null;
			const batch = progress?.batches?.[theme];
			const root = batch === undefined ? "" : /^batches\/[\w-]+$/.test(batch) ? batch : null;
			const complete =
				root !== null && captureComplete(path.join(out, root), theme, sets, audit, !root);
			roots.set(theme, complete ? root : null);
			return roots.get(theme);
		},
	};
}

export async function captureBatches({
	out,
	repo,
	themes,
	allThemes,
	sets,
	audit,
	settings,
	prepare,
	updated,
}) {
	if (!themes.length) throw new Error("没有匹配的主题");
	const db = new DatabaseSync(path.join(out, ".capture-lock.sqlite"));
	try {
		db.exec("BEGIN IMMEDIATE");
	} catch (error) {
		db.close();
		if (error.errcode === 5) throw new Error("该输出目录已有采集任务");
		throw error;
	}
	let scratch;
	try {
		const index = captureIndex(out, sets, audit);
		const selected = new Set(themes.map(t => t.file));
		const done = allThemes.filter(t => !selected.has(t.file) && index.root(t.file) !== null);
		const progress = {
			done: done.map(t => t.file),
			batches: Object.fromEntries(
				done.map(t => [t.file, index.root(t.file)]).filter(([, root]) => root)
			),
			total: allThemes.length,
			running: true,
		};
		const publish = () => {
			writeJsonAtomic(path.join(out, "progress.json"), progress);
			updated?.();
		};
		let failures = 0;
		try {
			publish();
			fs.mkdirSync(path.join(out, "batches"), { recursive: true });
			scratch = fs.mkdtempSync(path.join(out, ".capture-input-"));
			const sources = await prepare(scratch);
			for (const theme of themes) {
				const staging = fs.mkdtempSync(path.join(out, "batches", `${theme.file}-`));
				let accepted = false;
				try {
					const snapshots = sets.map(set => {
						const dir = path.join(staging, "_themes", set);
						fs.mkdirSync(dir, { recursive: true });
						fs.copyFileSync(
							path.join(sources[set], `${theme.file}.json`),
							path.join(dir, `${theme.file}.json`)
						);
						return { dir: path.join(staging, set), src: dir };
					});
					const job = path.join(scratch, "job.json");
					writeJsonAtomic(job, {
						sets: snapshots,
						filter: [theme.file],
						jpg: true,
						audit: `${audit}-dom`,
						settings,
					});
					console.log(`== ${theme.label}`);
					const run = spawnSync(
						process.execPath,
						["tools/shoot/shoot.mjs", "--job", job],
						{ cwd: repo, stdio: "inherit", timeout: 20 * 60 * 1000 }
					);
					if (
						run.error ||
						run.status !== 0 ||
						!captureComplete(staging, theme.file, sets, audit)
					) {
						throw new Error(run.error?.message || "截图或采集结果不完整");
					}
					accepted = true;
				} catch (error) {
					failures++;
					console.error(`${theme.label} 采集失败: ${error.message}`);
				} finally {
					if (!accepted) fs.rmSync(staging, { recursive: true, force: true });
				}
				if (accepted) {
					progress.done.push(theme.file);
					progress.batches[theme.file] = path.relative(out, staging);
					publish();
				}
			}
		} finally {
			progress.running = false;
			publish();
		}
		return failures;
	} finally {
		if (scratch) fs.rmSync(scratch, { recursive: true, force: true });
		db.close();
	}
}
