import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { Readable } from "node:stream";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { captureComplete, captureIndex } from "../tools/lab/capture-batches.mjs";
import { readJsonBody, writeJsonAtomic } from "../tools/lib/http-json.mjs";

it("Release 说明的文档链接指向发布仓库的版本标签, 不混入前一版", () => {
	const notes = execFileSync(process.execPath, ["scripts/changelog-section.mjs", "v0.0.8"], {
		encoding: "utf8",
		env: { ...process.env, GITHUB_REPOSITORY: "example/themes" },
		timeout: 5000,
	});
	expect(notes).toContain(
		"https://github.com/example/themes/blob/v0.0.8/docs/themes.md#match-your-cli"
	);
	expect(notes).not.toContain("](docs/");
	expect(notes).not.toContain("## v0.0.7");
});

describe("采集批次", () => {
	let out;
	const theme = "one-dark";
	const set = "new_close";
	const audit = "census";
	function put(relative, value) {
		const file = path.join(out, relative);
		fs.mkdirSync(path.dirname(file), { recursive: true });
		writeJsonAtomic(file, value);
	}
	function scene(root, name) {
		put(path.join(root, set, audit, `${theme}-${name}.json`), { items: [] });
		fs.writeFileSync(path.join(out, root, set, `${theme}-${name}.jpg`), "截图存在");
	}
	beforeEach(() => {
		out = fs.mkdtempSync(path.join(os.tmpdir(), "editor-comfort-capture-"));
	});
	afterEach(() => fs.rmSync(out, { recursive: true, force: true }));

	it("索引忽略未完成的旧场景和未发布的新批次", () => {
		put(`_themes/${set}/${theme}.json`, { colors: {} });
		scene("", "a");
		scene("", "b");
		expect(captureIndex(out, [set], audit).root(theme)).toBeNull();
		scene("", "c");
		expect(captureIndex(out, [set], audit).root(theme)).toBe("");

		const root = `batches/${theme}-test`;
		put(`${root}/_themes/${set}/${theme}.json`, { colors: {} });
		for (const name of ["a", "b", "c"]) scene(root, name);
		put("progress.json", { done: [], batches: {}, running: true });
		expect(captureIndex(out, [set], audit).root(theme)).toBeNull();
		expect(captureComplete(path.join(out, root), theme, [set], audit)).toBe(false);
		put(`${root}/${set}/${audit}/${theme}-vars.json`, { "editor.background": "#000" });
		expect(captureComplete(path.join(out, root), theme, [set], audit)).toBe(true);
		put("progress.json", { done: [theme], batches: { [theme]: root }, running: false });
		expect(captureIndex(out, [set], audit).root(theme)).toBe(root);
	});
});

describe("标定请求", () => {
	const stream = (...parts) => Readable.from(parts.map(part => Buffer.from(part)));

	it("分块读取有效 JSON", async () => {
		await expect(readJsonBody(stream('{"a":', "1}"), 16)).resolves.toEqual({ a: 1 });
	});

	it("返回无效 JSON 和超限请求的状态", async () => {
		await expect(readJsonBody(stream("{"), 16)).rejects.toMatchObject({ status: 400 });
		await expect(readJsonBody(stream('{"a":', "1}"), 6)).rejects.toMatchObject({ status: 413 });
	});
});
