import fs from "node:fs";
import path from "node:path";
import { randomUUID } from "node:crypto";

export class RequestError extends Error {
	constructor(status, message) {
		super(message);
		this.status = status;
	}
}

export async function readJsonBody(req, limit) {
	const chunks = [];
	let size = 0;
	for await (const chunk of req.iterator({ destroyOnReturn: false })) {
		size += chunk.length;
		if (size > limit) {
			req.resume();
			throw new RequestError(413, "请求体过大");
		}
		chunks.push(chunk);
	}
	try {
		return JSON.parse(Buffer.concat(chunks).toString("utf8"));
	} catch {
		throw new RequestError(400, "请求体须为有效 JSON");
	}
}

export function writeJsonAtomic(file, value) {
	const tmp = path.join(path.dirname(file), `.${path.basename(file)}-${randomUUID()}.tmp`);
	try {
		fs.writeFileSync(tmp, JSON.stringify(value, null, 1), { flag: "wx", mode: 0o600 });
		fs.renameSync(tmp, file);
	} finally {
		fs.rmSync(tmp, { force: true });
	}
}
