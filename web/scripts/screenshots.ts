import { mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { type Browser, chromium, type Page } from "playwright-core";

type TShot = {
	file: string;
	path: string;
	persona: string;
	locale: string;
	width: number;
	height: number;
	ready: (page: Page) => Promise<void>;
};
type TStorage = { persona: string; locale: string; personaKey: string; localeKey: string };

const BASE_URL = process.env.SCREENSHOT_URL ?? "http://127.0.0.1:8000";
const OUT_DIR =
	process.env.SCREENSHOT_DIR ?? fileURLToPath(new URL("../../docs/screenshots/", import.meta.url));
const CHANNEL = process.env.SCREENSHOT_CHANNEL ?? "chrome";
const ONLY = process.env.SCREENSHOT_ONLY ?? "";
const WITH_PHONE = process.env.SCREENSHOT_PHONE === "1";
const DESKTOP = { width: 1440, height: 900 };
const PHONE = { width: 390, height: 844 };
const SETTLE_MS = 800;
const TIMEOUT_MS = 30000;
const PERSONA_KEY = "copilot.persona";
const LOCALE_KEY = "copilot.locale";
const ANALYST = "analis-pusat";
const EAST = "manajer-wilayah-timur";
const ENGLISH = "en";
const INDONESIAN = "id";
const HERO = "Berapa penjualan bersih per cabang bulan lalu?";
const EAST_QUESTION = "Penjualan bersih per cabang tahun ini";
const REFUSED = "Pelanggan mana yang punya limit kredit terbesar?";

const ask = (question: string): string => `/?q=${encodeURIComponent(question)}`;

const waitFor = async (page: Page, text: string): Promise<void> => {
	await page.getByText(text).first().waitFor({ timeout: TIMEOUT_MS });
	await page.waitForTimeout(SETTLE_MS);
};

const SHOTS: TShot[] = [
	{
		file: "01-answer-workspace.png",
		path: ask(HERO),
		persona: ANALYST,
		locale: ENGLISH,
		...DESKTOP,
		ready: (page: Page): Promise<void> => waitFor(page, "Compiled from the semantic layer"),
	},
	{
		file: "02-row-level-security.png",
		path: ask(EAST_QUESTION),
		persona: EAST,
		locale: INDONESIAN,
		...DESKTOP,
		ready: (page: Page): Promise<void> => waitFor(page, "Ditambahkan oleh guardrail"),
	},
	{
		file: "03-guardrail-refusal.png",
		path: ask(REFUSED),
		persona: ANALYST,
		locale: ENGLISH,
		...DESKTOP,
		ready: (page: Page): Promise<void> => waitFor(page, "Refused by the guardrails"),
	},
	{
		file: "04-semantic-model-erd.png",
		path: "/model",
		persona: ANALYST,
		locale: ENGLISH,
		...DESKTOP,
		ready: (page: Page): Promise<void> => waitFor(page, "Entity relationship diagram"),
	},
	{
		file: "05-evaluation-report.png",
		path: "/evaluation",
		persona: ANALYST,
		locale: ENGLISH,
		...DESKTOP,
		ready: (page: Page): Promise<void> => waitFor(page, "Planner coverage"),
	},
];

const PHONE_SHOTS: TShot[] = [
	{
		file: "phone-answer.png",
		path: ask(HERO),
		persona: ANALYST,
		locale: INDONESIAN,
		...PHONE,
		ready: (page: Page): Promise<void> => waitFor(page, "Disusun dari lapisan semantik"),
	},
];

const remember = (storage: TStorage): void => {
	window.localStorage.setItem(storage.personaKey, storage.persona);
	window.localStorage.setItem(storage.localeKey, storage.locale);
};

const capture = async (browser: Browser, shot: TShot): Promise<void> => {
	const context = await browser.newContext({
		viewport: { width: shot.width, height: shot.height },
		deviceScaleFactor: 1,
	});
	await context.addInitScript(remember, {
		persona: shot.persona,
		locale: shot.locale,
		personaKey: PERSONA_KEY,
		localeKey: LOCALE_KEY,
	});
	const page = await context.newPage();
	try {
		await page.goto(`${BASE_URL}${shot.path}`, { waitUntil: "load" });
		await shot.ready(page);
		await page.screenshot({ path: `${OUT_DIR}${shot.file}` });
		console.info(JSON.stringify({ event: "screenshot_saved", file: shot.file }));
	} finally {
		await context.close();
	}
};

const main = async (): Promise<void> => {
	mkdirSync(OUT_DIR, { recursive: true });
	const browser = await chromium.launch({ channel: CHANNEL, headless: true });
	try {
		for (const shot of WITH_PHONE ? [...SHOTS, ...PHONE_SHOTS] : SHOTS) {
			if (!ONLY || shot.file.includes(ONLY)) {
				await capture(browser, shot);
			}
		}
	} finally {
		await browser.close();
	}
};

await main();
