// 从 stdin 读取注册表, 只给新键分层和推导底色, 不覆盖实测配对或已标定的门槛.
import { readFileSync } from "node:fs";
import { classify } from "../lab/key-levels.mjs";
import { rulePairs } from "../lab/rule-pairs.mjs";

const registry = JSON.parse(readFileSync(0, "utf8"));
const data = JSON.parse(readFileSync(new URL("../../assets/levels.json", import.meta.url), "utf8"));
const { keyLevels, pairs, pairsFrom } = data;
const added = Object.keys(registry).filter(k => !registry[k].deprecated && !keyLevels[k]);
for (const key of added) {
	const { group, level } = classify(key);
	if (group === "未归类") throw new Error(`请先补充颜色键分层规则: ${key}`);
	keyLevels[key] = group + level;
}
const ruled = rulePairs(
	added.filter(k => !pairs[k] && /^(内容|暗化|线条|底色)/.test(keyLevels[k])),
	new Set(Object.keys(registry)),
	k => keyLevels[k]
);
for (const [key, backgrounds] of Object.entries(ruled)) {
	pairs[key] = backgrounds;
	pairsFrom[key] = "rule";
}
data.keyLevels = Object.fromEntries(Object.entries(keyLevels).sort());
data.pairsFrom = Object.fromEntries(Object.entries(pairsFrom).sort());
process.stdout.write(JSON.stringify(data, null, 1) + "\n");
