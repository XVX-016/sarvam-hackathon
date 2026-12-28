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
      const examples = page.getByRole("group", { name: "Try an example" });
      for (const [label, expected] of [["Assignment plan", "student assignment"], ["Extension email", "Do not send"], ["Project meeting", "3 PM"]]) {
        await examples.getByRole("button", { name: label }).click();
        const composer = page.getByLabel("Task description");
        assert.ok((await composer.inputValue()).includes(expected));
        await composer.fill("");
      }
      await examples.getByRole("button", { name: "Demo checklist" }).click();
      await page.getByRole("button", { name: "Start task" }).click();
      const result = page.getByRole("region", { name: "Task result" });
      await result.locator("li").first().waitFor();
      assert.equal(await result.locator("li").count(), 3);
      await result.getByRole("checkbox").first().check();
      await page.reload();
      await result.getByText("1 of 3 checked on this device").waitFor();
      const download = page.waitForEvent("download");
      await result.getByText("Download text").click();
      const file = await download;
      assert.match(require("node:fs").readFileSync(await file.path(), "utf8"), /^\[x\] /);
      assert.equal(await page.locator(".execution-plan li").count(), 1);
      await page.goto(process.env.UNSTUCK_TEST_URL || "http://127.0.0.1:3000/");
      await examples.getByRole("button", { name: "Project meeting" }).click();
      await page.getByRole("button", { name: "Start task" }).click();
      await page.locator('input[type="datetime-local"]').fill("2027-02-02T15:00");
      await page.getByRole("button", { name: "Answer & resume" }).click();
      await page.getByText("Verified receipt", {exact: false}).waitFor();
      assert.equal(await page.getByText("Gmail draft result").count(), 0);
      await page.getByRole("link", {name:"New task"}).click();
      await page.waitForTimeout(1500);
      const orbit = page.locator(".orbit");
      await page.emulateMedia({ reducedMotion: "no-preference" });
      await orbit.evaluate(svg => {
        const motion = svg.getAnimations({ subtree: true }).find(a => a.animationName === "orbit");
        motion.pause();
        motion.currentTime = motion.effect.getTiming().duration;
      });
      assert.deepEqual(await orbit.boundingBox(), { x: 0, y: 0, width, height: 900 });
      await page.emulateMedia({ reducedMotion: "reduce" });
      assert.equal(await orbit.evaluate(svg => svg.getAnimations({ subtree: true }).length), 0);
      await page.emulateMedia({ reducedMotion: "no-preference" });
      await page.getByRole("button", { name: "Task history" }).click();
      const history = page.getByRole("dialog", { name: "Task history" });
      await history.waitFor();
      await page.keyboard.press("Escape");
      await history.waitFor({ state: "hidden" });
      await page.locator('input[name="audio"]').setInputFiles({
        name: "interview".repeat(12) + ".wav", mimeType: "audio/wav", buffer: Buffer.from("fixture"),
      });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      await page.getByRole("button", { name: "Remove audio" }).click();
      await page.getByRole("button", { name: "Record voice note" }).click();
      await page.getByText("Recording, up to 25 seconds").waitFor();
      await page.getByRole("button", { name: "Stop recording" }).click();
      await page.getByText("Recording attached").waitFor();
      const preview = page.getByLabel("Preview recording");
      await preview.waitFor();
      assert.match(await preview.getAttribute("src"), /^blob:/);
      await page.getByRole("button", { name: "Remove recording" }).click();
      await preview.waitFor({ state: "detached" });
      await page.getByRole("button", { name: "Load internship example" }).click();
      await page.getByText("Fictional job brief", { exact: false }).waitFor();
      if (width === 390) {
        await page.getByRole("button", { name: "Remove brief" }).click();
        await page.locator('input[name="document"]').setInputFiles({
          name: "brief.md", mimeType: "text/markdown", buffer: Buffer.from("Python required."),
        });
      }
      await page.getByRole("button", { name: "Start task" }).click();
      await page.getByRole("textbox", { name: "Information needed to continue" }).waitFor();
      await page.reload();
      await page.getByRole("textbox", { name: "Information needed to continue" }).fill("I built a Python course project.");
      await page.getByRole("button", { name: "Answer & resume" }).click();
      await page.getByRole("region", { name: "Task conversation" }).getByText("I built a Python course project.").waitFor();
      await page.getByText("Extracted document", { exact: true }).click();
      await page.locator("pre").getByText(width === 390 ? "Python required." : "Developer tools").waitFor();
      const link = page.getByRole("link", { name: "Download email draft" });
      await link.waitFor();
      const response = await page.request.get(new URL(await link.getAttribute("href"), page.url()).href);
      assert.equal(response.ok(), true);
      const email = await response.text();
      assert.match(email, /Python course project/);
      assert.doesNotMatch(email, /resume attached/i);
      if (width === 1280) {
        assert.match(email, /Python Engineering Intern at Northstar Labs/);
        await page.getByText("Mock draft and calendar event verified.", { exact: false }).waitFor();
      }
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      await page.getByRole("button", { name: "Task history" }).click();
      const search = history.getByRole("searchbox");
      await search.fill("unmatched-search-8374");
      await history.getByText("No matching tasks.").waitFor();
      await search.fill("Northstar");
      await history.locator('a[href="' + new URL(page.url()).pathname + '"]').waitFor();
      await history.getByRole("button", { name: "Close history" }).click();
      await history.waitFor({ state: "hidden" });
      assert.deepEqual(errors, []);
      await page.close();
      console.log(`${width}px: recorder, document, conversation, verification and download passed`);
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
