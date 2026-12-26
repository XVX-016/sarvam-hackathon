const assert = require("node:assert/strict");
const { chromium } = require(process.env.UNSTUCK_PLAYWRIGHT || "playwright-core");

const BASE = process.env.UNSTUCK_REVIEW_URL || "http://127.0.0.1:8000/";
const RUNS = 5;

async function runOnce(browser, run) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  try {
    await page.goto(BASE);
    await page.locator("#input").fill("I need to apply for this internship, but I keep putting it off.");
    await page.locator("#doc").setInputFiles({
      name: "brief.txt", mimeType: "text/plain", buffer: Buffer.from("Python required."),
    });
    await page.getByRole("button", { name: "Read document" }).click();
    await page.waitForFunction(() => document.querySelector("#input").value.includes("Python required."));

    await page.getByRole("button", { name: "Start task" }).click();
    const answerBox = page.getByRole("textbox", { name: "Missing information" });
    await answerBox.waitFor();
    await page.getByText("Missing:").waitFor();

    const answer = `I built a Python course project. Run ${run}.`;
    await answerBox.fill(answer);
    await page.getByRole("button", { name: "Resume task" }).click();

    const draft = page.getByRole("textbox", { name: "Draft to approve" });
    await draft.waitFor();
    assert.match(await draft.inputValue(), new RegExp(`Run ${run}\\.`));

    await page.getByRole("button", { name: "Approve & export draft" }).click();
    const link = page.getByRole("link", { name: "Download draft" });
    await link.waitFor();
    await page.getByText("Export verified").first().waitFor();
    const receipt = page.locator(".receipt");
    assert.match(await receipt.innerText(), /SHA-256: [0-9a-f]{64}/);

    const response = await page.request.get(new URL(await link.getAttribute("href"), page.url()).href);
    assert.equal(response.ok(), true);
    assert.match(await response.text(), new RegExp(`Run ${run}\\.`));

    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    assert.deepEqual(errors, []);
    console.log(`run ${run}/${RUNS}: upload, plan, blocked, answer, resume, approve, done passed`);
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
    for (let run = 1; run <= RUNS; run++) {
      await runOnce(browser, run);
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
