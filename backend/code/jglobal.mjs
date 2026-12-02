import { spawn } from "node:child_process";

const jgid = process.argv[2];
const port = 9300 + Math.floor(Math.random() * 500);
const chrome = spawn("chromium", ["--headless", "--disable-gpu", `--remote-debugging-port=${port}`, "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function target() {
	for (let i = 0; i < 50; i++) {
		try {
			const page = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find((t) => t.type === "page");
			if (page) return page.webSocketDebuggerUrl;
		} catch {}
		await sleep(200);
	}
	throw new Error("no browser");
}

const ws = new WebSocket(await target());
await new Promise((r) => ws.addEventListener("open", r));
let id = 0;
const waiting = new Map();
ws.addEventListener("message", (e) => {
	const m = JSON.parse(e.data);
	if (m.id && waiting.has(m.id)) { waiting.get(m.id)(m.result); waiting.delete(m.id); }
});
const send = (method, params = {}) => new Promise((r) => { id += 1; waiting.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
const run = async (expr) => ((await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true })).result || {}).value;

await send("Page.enable");
await send("Page.addScriptToEvaluateOnNewDocument", { source: "window.__opened = []; window.open = (u) => { window.__opened.push(String(u)); return null; };" });
await send("Page.navigate", { url: `https://jglobal.jst.go.jp/en/detail?JGLOBAL_ID=${jgid}` });
for (let i = 0; i < 60; i++) { await sleep(500); if (await run("!!document.querySelector('img[src*=\"researchmap\"]') && !!document.querySelector('.search_detail_topbox')")) break; }
await sleep(1500);
const head = await run("(document.querySelector('.contents_in_main') || document.body).innerText.replace(/\\s+/g, ' ').slice(0, 600)");
await run("(() => { const img = document.querySelector('img[src*=\"researchmap\"]'); if (img) img.closest('a').click(); })()");
await sleep(2500);
const link = (await run("window.__opened")).map((u) => decodeURIComponent(u)).join(" ");
console.log(JSON.stringify({ head, researchmap: (link.match(/researchmap\.jp\/([A-Za-z0-9_.-]+)/) || [])[1] || "" }));
ws.close();
chrome.kill();
process.exit(0);
