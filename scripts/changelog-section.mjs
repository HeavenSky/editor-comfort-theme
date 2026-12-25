// 只读提取 CHANGELOG.md 的版本正文, 将仓库链接指向对应标签, 输出到 stdout.
//
// Usage:
//   node scripts/changelog-section.mjs <版本>
//   node scripts/changelog-section.mjs -h
//
// 版本可带 v 前缀. 标题格式为 ## v<版本> <日期> [标题]. 未找到或正文为空时退出 1.
// GITHUB_REPOSITORY 指定发布仓库 owner/repo, 缺省使用 package.json 的仓库地址.
//
// Examples:
//   node scripts/changelog-section.mjs 0.0.8
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(fileURLToPath(new URL(".", import.meta.url)), "..");

const arg = process.argv[2];
if (!arg || arg === "-h" || arg === "--help") {
	const header = readFileSync(process.argv[1], "utf8").split("\nimport ")[0];
	console.log(header.replace(/^\/\/ ?/gm, ""));
	process.exit(arg ? 0 : 2);
}
const version = arg.replace(/^v/, "");
if (!version || arg.startsWith("-") || process.argv.length !== 3) {
	console.error("请提供一个版本号");
	process.exit(2);
}

const lines = readFileSync(join(ROOT, "CHANGELOG.md"), "utf8").split(/\r?\n/);

const isVersionHeading = line => /^##\s+v?\[?\d+\.\d+\.\d+/.test(line);
const matchesTarget = line => line.match(/^##\s+v?\[?(\d+\.\d+\.\d+[^\]\s]*)\]?/)?.[1] === version;

const start = lines.findIndex(line => isVersionHeading(line) && matchesTarget(line));
if (start === -1) {
	console.error(`CHANGELOG.md 中没有版本 ${version} 的小节`);
	process.exit(1);
}

// 正文范围: 从标题下一行到下一个版本标题之前。
let end = lines.length;
for (let i = start + 1; i < lines.length; i += 1) {
	if (isVersionHeading(lines[i])) {
		end = i;
		break;
	}
}

const body = lines
	.slice(start + 1, end)
	.join("\n")
	.trim();
if (body === "") {
	console.error(`版本 ${version} 的小节正文为空`);
	process.exit(1);
}

// Release 正文不在 CHANGELOG.md 所在目录, 直接复制相对路径会让文档链接失效.
const pkg = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"));
const repository = process.env.GITHUB_REPOSITORY
	? `https://github.com/${process.env.GITHUB_REPOSITORY}`
	: pkg.repository.url.replace(/\.git$/, "");
const notes = body.replace(/(!?\[[^\]\n]*\]\()([^\s)]+)\)/g, (link, prefix, target) => {
	if (/^(?:[a-z][a-z\d+.-]*:|\/\/)/i.test(target)) return link;
	const kind = prefix.startsWith("!") ? "raw" : "blob";
	const url = new URL(target, new URL("/CHANGELOG.md", repository));
	return `${prefix}${repository}/${kind}/v${version}${url.pathname}${url.search}${url.hash})`;
});
process.stdout.write(`${notes}\n`);
