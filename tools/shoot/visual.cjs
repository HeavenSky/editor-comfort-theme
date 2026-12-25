// 仅由隔离测试实例加载. VS Code 自己渲染样例, 外部驱动逐帧确认后才切换.
const fs = require("node:fs");
const path = require("node:path");
const vscode = require("vscode");

const file = name => path.join(__dirname, name);
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const command = vscode.commands.executeCommand;
const { window, workspace } = vscode;

async function render(context) {
	const jobs = JSON.parse(fs.readFileSync(file("jobs.json"), "utf8"));
	const uri = name => vscode.Uri.joinPath(workspace.workspaceFolders[0].uri, name);
	const doc = await workspace.openTextDocument(uri("sample.ts"));
	const editor = await window.showTextDocument(doc);
	editor.selection = new vscode.Selection(4, 0, 6, 0);
	await command("workbench.view.explorer");
	await sleep(1500);
	let write;
	for (const scene of ["editor", "diff", "terminal"]) {
		if (scene === "diff") {
			await command("vscode.diff", uri("sample.ts"), uri("changed.ts"), "Review");
			await sleep(900);
		}
		if (scene === "terminal") {
			const output = new vscode.EventEmitter();
			const opened = new vscode.EventEmitter();
			const terminal = window.createTerminal({
				name: "CLI replay",
				pty: { onDidWrite: output.event, open: () => opened.fire(), close: () => {} },
			});
			context.subscriptions.push(terminal, output, opened);
			const ready = new Promise(resolve => opened.event(resolve));
			terminal.show();
			await ready;
			await command("workbench.action.toggleMaximizedPanel");
			await sleep(1200);
			write = text => output.fire("\x1b[0m\x1b[2J\x1b[H\x1b[?25l" + text);
		}
		for (const { id, replay } of jobs) {
			await workspace.getConfiguration("workbench").update("colorTheme", id, true);
			if (write) write(replay);
			await sleep(680);
			const frame = id + "-" + scene;
			fs.writeFileSync(file("ready"), frame);
			for (let i = 0; !fs.existsSync(file(frame + ".ok")); i++) {
				if (i > 500) throw new Error("等待截图超时: " + frame);
				await sleep(60);
			}
		}
	}
	fs.writeFileSync(file("ready"), "done");
}

exports.activate = context => {
	render(context).catch(error => fs.writeFileSync(file("error"), String(error)));
};
