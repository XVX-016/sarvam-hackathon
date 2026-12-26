const assert = require("node:assert/strict");
const { chromium } = require(process.env.UNSTUCK_PLAYWRIGHT || "playwright-core");

async function main() {
  const browser = await chromium.launch({
    channel: "chromium",
    executablePath: chromium.executablePath(),
    args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"],
  });
  try {
    for (const width of [390, 1280]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      const errors = [];
      page.on("pageerror", error => errors.push(error.message));
      await page.goto(process.env.UNSTUCK_TEST_URL || "http://127.0.0.1:3000/");
      await page.getByRole("button", { name: "Record voice note" }).click();
      await page.getByText("Recording, up to 25 seconds").waitFor();
      await page.getByRole("button", { name: "Stop recording" }).click();
      await page.getByText("Recording attached").waitFor();
      await page.getByRole("button", { name: "Remove recording" }).click();
      await page.getByRole("button", { name: "Load internship example" }).click();
      await page.locator('input[name="document"]').setInputFiles({
        name: "brief.md", mimeType: "text/markdown", buffer: Buffer.from("Python required."),
      });
      await page.getByRole("button", { name: "Start task" }).click();
      await page.getByRole("textbox", { name: "Information needed to continue" }).fill("I built a Python course project.");
      await page.getByRole("button", { name: "Answer & resume" }).click();
      await page.getByRole("region", { name: "Task conversation" }).getByText("I built a Python course project.").waitFor();
      await page.getByText("Extracted document", { exact: true }).click();
      await page.locator("pre").getByText("Python required.").waitFor();
      const link = page.getByRole("link", { name: "Download email draft" });
      await link.waitFor();
      const response = await page.request.get(new URL(await link.getAttribute("href"), page.url()).href);
      assert.equal(response.ok(), true);
      assert.match(await response.text(), /Python course project/);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      assert.deepEqual(errors, []);
      await page.close();
      console.log(`${width}px: recorder, document, conversation, verification and download passed`);
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
