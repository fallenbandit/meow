import fs from "node:fs/promises";
import path from "node:path";
import process from "node:process";

import { chromium } from "playwright-core";

const API_BASE = process.env.API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";
const WEB_BASE = process.env.WEB_BASE_URL ?? "http://localhost:3000";
const CHROME_PATH =
	process.env.CHROME_EXECUTABLE_PATH ??
	"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

const outputDir = path.join(process.cwd(), "public", "captures");

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function waitForUrl(url, label) {
	for (let attempt = 0; attempt < 30; attempt++) {
		try {
			const response = await fetch(url);
			if (response.ok) {
				return;
			}
		} catch {
			// Retry while the local service boots.
		}
		await sleep(1000);
	}
	throw new Error(`${label} did not become ready at ${url}`);
}

async function api(pathname, init = {}) {
	const response = await fetch(`${API_BASE}${pathname}`, {
		headers: {
			"Content-Type": "application/json",
			...(init.headers ?? {}),
		},
		...init,
	});

	if (!response.ok) {
		const body = await response.text();
		throw new Error(
			`${init.method ?? "GET"} ${pathname} failed: ${response.status} ${body}`,
		);
	}

	return response.json();
}

async function prepareState() {
	const seed = await api("/seed", { method: "POST" });

	const session = await api("/sessions", {
		method: "POST",
		body: JSON.stringify({
			child_id: seed.child_id,
			assignment_id: seed.assignment_id,
		}),
	});

	await api("/approvals", {
		method: "POST",
		body: JSON.stringify({
			session_id: session.id,
			requested_target: "youtube.com - triangles tutorial",
			child_reason: "I want to watch a video about triangles.",
		}),
	});

	return {
		assignmentId: seed.assignment_id,
		sessionId: session.id,
	};
}

async function waitForPageState(page, pathname) {
	if (pathname === "/dashboard") {
		await page.waitForFunction(
			() => !document.body.innerText.includes("No sessions yet"),
		);
		return;
	}

	if (pathname.startsWith("/sessions/")) {
		await page.waitForFunction(
			() => !document.body.innerText.includes("Session not found"),
		);
		return;
	}

	if (pathname === "/approvals") {
		await page.waitForFunction(
			() => document.body.innerText.includes("Approve Once"),
		);
		return;
	}

	if (pathname.startsWith("/summaries/")) {
		await page.waitForFunction(
			() => document.body.innerText.includes("Narrative"),
		);
	}
}

async function capture(page, pathname, filename) {
	await page.goto(`${WEB_BASE}${pathname}`, { waitUntil: "networkidle" });
	await page.addStyleTag({
		content: `
			* { scrollbar-width: none !important; }
			*::-webkit-scrollbar { display: none !important; }
			body { background: #f8fafc !important; }
		`,
	});
	await waitForPageState(page, pathname);
	await sleep(500);
	await page.screenshot({
		path: path.join(outputDir, filename),
		fullPage: false,
	});
}

async function main() {
	await fs.mkdir(outputDir, { recursive: true });
	await waitForUrl(`${API_BASE.replace(/\/api\/v1$/, "")}/openapi.json`, "Backend");
	await waitForUrl(WEB_BASE, "Parent web");

	const state = await prepareState();

	const browser = await chromium.launch({
		executablePath: CHROME_PATH,
		headless: true,
	});

	const page = await browser.newPage({
		viewport: { width: 1600, height: 980 },
		deviceScaleFactor: 2,
	});

	try {
		await capture(page, "/dashboard", "dashboard-live.png");
		await capture(page, `/sessions/${state.sessionId}`, "session-live.png");
		await capture(page, "/approvals", "approvals-live.png");

		await api(`/sessions/${state.sessionId}`, {
			method: "PATCH",
			body: JSON.stringify({ status: "ended" }),
		});
		await api(`/sessions/${state.sessionId}/summary`, {
			method: "POST",
		});

		await capture(page, `/summaries/${state.sessionId}`, "summary-live.png");
	} finally {
		await page.close();
		await browser.close();
	}

	console.log(`Saved live captures to ${outputDir}`);
}

await main();
