const assert = require("node:assert/strict");
const { chromium } = require(process.env.UNSTUCK_PLAYWRIGHT || "playwright-core");

const BASE = process.env.UNSTUCK_TEST_URL || "https://unstuck-beta.vercel.app/";
const RUNS = 5;
const QUESTION_TIMEOUT = 90000;

function decodeBody(email) {
  const cut = email.indexOf("\r\n\r\n");
  const body = email
    .slice(cut >= 0 ? cut + 4 : 0)
    .replace(/=\r?\n/g, "");
  const chunks = [];
  let last = 0;
  for (const match of body.matchAll(/=([0-9A-F]{2})/gi)) {
    chunks.push(Buffer.from(body.slice(last, match.index), "utf8"));
    chunks.push(Buffer.from([parseInt(match[1], 16)]));
    last = match.index + match[0].length;
  }
  chunks.push(Buffer.from(body.slice(last), "utf8"));
  return Buffer.concat(chunks).toString("utf8").replace(/\r\n/g, "\n").trim();
}

async function runOnce(browser, run) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  try {
    await page.goto(BASE, { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Load internship example" }).click();
    await page.getByText("Fictional job brief", { exact: false }).waitFor();
    const questionClock = Date.now();
    await page.getByRole("button", { name: "Start task" }).click();

    const answerBox = page.getByRole("textbox", { name: "Information needed to continue" });
    await answerBox.waitFor({ timeout: QUESTION_TIMEOUT });
    const questionSeconds = ((Date.now() - questionClock) / 1000).toFixed(1);
    console.log(`run ${run}/${RUNS}: question visible after ${questionSeconds}s`);
    const project = `Otterbrook Survey API ${run}`;
    const answer = `Fictional project run ${run}: I built ${project}, a Python API that helped my lab clean survey data.`;
    await answerBox.fill(answer);
    await page.getByRole("button", { name: "Answer & resume" }).click();

    const link = page.getByRole("link", { name: "Download email draft" });
    await link.waitFor({ timeout: 40000 });
    await page.getByText("10 of 10 complete").waitFor({ timeout: 40000 });
    await page.getByText("Verified receipt").first().waitFor();
    const response = await page.request.get(new URL(await link.getAttribute("href"), page.url()).href);
    assert.equal(response.ok(), true);
    const rawEmail = await response.text();
    assert.match(rawEmail.split("\r\n\r\n")[0], /Content-Type: text\/plain; charset="?utf-8"?/i,
      "downloaded email must declare UTF-8");
    const decodedEmail = decodeBody(rawEmail);
    assert.match(decodedEmail, /Python Engineering Intern (?:at|\u2014) Northstar Labs/,
      "email must name the role and company");
    const draft = page.locator("details.result-card", { hasText: "Gmail draft result" }).locator("pre");
    const draftBody = (await draft.innerText()).replace(/\r\n/g, "\n").trim();
    assert.ok(draftBody.length > 100);
    assert.ok(draftBody.includes(project), `draft must include the answer project name: ${project}`);
    assert.ok(decodedEmail.includes(project), `email must include the answer project name: ${project}`);
    assert.equal(decodedEmail, draftBody);

    await page.getByRole("button", { name: "Task history" }).click();
    const history = page.getByRole("dialog", { name: "Task history" });
    await history.locator('a[href="' + new URL(page.url()).pathname + '"]').waitFor();
    await history.getByRole("button", { name: "Close history" }).click();
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    assert.deepEqual(errors, []);
    console.log(`run ${run}/${RUNS}: example, plan, blocked, answer, resume, verified draft, download, history passed`);
  } finally {
    await page.close();
  }
}

async function main() {
  const browser = await chromium.launch({
    channel: "chromium",
    executablePath: chromium.executablePath(),
  });
  try {
    for (let run = 1; run <= RUNS; run++) await runOnce(browser, run);
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
