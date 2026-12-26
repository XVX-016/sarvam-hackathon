import fs from "node:fs";
import path from "node:path";
import { chromium, type Page } from "playwright";

const BASE_URL = process.env.UNSTUCK_REVIEW_URL || "http://127.0.0.1:8000/";
const SAMPLES_DIR = path.resolve(__dirname, "..", "samples");
const RAW_VIDEO_DIR = path.resolve(__dirname, "raw-video");

async function installOverlay(page: Page, caption: string) {
  await page.evaluate((initialCaption) => {
    if (!document.getElementById("demo-badge")) {
      const badge = document.createElement("div");
      badge.id = "demo-badge";
      badge.textContent = "Demo mode: mock Gmail and Calendar";
      Object.assign(badge.style, {
        position: "fixed",
        top: "14px",
        right: "16px",
        zIndex: "999999",
        background: "rgba(15, 23, 42, 0.9)",
        color: "#f8fafc",
        padding: "6px 12px",
        borderRadius: "999px",
        fontSize: "13px",
        fontWeight: "600",
        fontFamily: "system-ui, -apple-system, sans-serif",
        boxShadow: "0 4px 12px rgba(0,0,0,0.2)",
        pointerEvents: "none",
      });
      document.body.appendChild(badge);
    }

    if (!document.getElementById("demo-caption")) {
      const cap = document.createElement("div");
      cap.id = "demo-caption";
      Object.assign(cap.style, {
        position: "fixed",
        bottom: "20px",
        left: "50%",
        transform: "translateX(-50%)",
        zIndex: "999999",
        background: "rgba(15, 23, 42, 0.92)",
        color: "#ffffff",
        padding: "10px 20px",
        borderRadius: "10px",
        fontSize: "16px",
        fontWeight: "500",
        fontFamily: "system-ui, -apple-system, sans-serif",
        boxShadow: "0 8px 24px rgba(0,0,0,0.25)",
        pointerEvents: "none",
        maxWidth: "85%",
        textAlign: "center",
      });
      document.body.appendChild(cap);
    }

    if (!document.getElementById("demo-cursor")) {
      const cursor = document.createElement("div");
      cursor.id = "demo-cursor";
      Object.assign(cursor.style, {
        position: "fixed",
        top: "100px",
        left: "100px",
        width: "18px",
        height: "18px",
        borderRadius: "50%",
        background: "rgba(239, 68, 68, 0.85)",
        border: "2px solid #ffffff",
        boxShadow: "0 2px 8px rgba(0,0,0,0.35)",
        zIndex: "1000000",
        pointerEvents: "none",
        transform: "translate(-50%, -50%)",
        transition: "top 0.35s ease, left 0.35s ease, transform 0.1s ease",
      });
      document.body.appendChild(cursor);
    }

    const capEl = document.getElementById("demo-caption");
    if (capEl) capEl.textContent = initialCaption;
  }, caption);
}

async function setCaption(page: Page, caption: string) {
  await page.evaluate((text) => {
    const cap = document.getElementById("demo-caption");
    if (cap) cap.textContent = text;
  }, caption);
}

async function moveCursorTo(page: Page, selector: string) {
  const box = await page.locator(selector).first().boundingBox();
  if (!box) return;
  const x = box.x + box.width / 2;
  const y = box.y + box.height / 2;
  await page.mouse.move(x, y, { steps: 12 });
  await page.evaluate(
    ([cx, cy]) => {
      const cursor = document.getElementById("demo-cursor");
      if (cursor) {
        cursor.style.left = `${cx}px`;
        cursor.style.top = `${cy}px`;
      }
    },
    [x, y],
  );
  await page.waitForTimeout(380);
}

async function clickWithCursor(page: Page, locatorStr: string) {
  await moveCursorTo(page, locatorStr);
  await page.locator(locatorStr).first().click();
}

async function main() {
  fs.mkdirSync(RAW_VIDEO_DIR, { recursive: true });
  for (const f of fs.readdirSync(RAW_VIDEO_DIR)) {
    fs.unlinkSync(path.join(RAW_VIDEO_DIR, f));
  }

  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 720 },
    recordVideo: {
      dir: RAW_VIDEO_DIR,
      size: { width: 1280, height: 720 },
    },
  });

  const page = await context.newPage();

  try {
    // Scene 1: The task I kept avoiding
    await page.goto(BASE_URL, { waitUntil: "networkidle" });
    await installOverlay(page, "1. The task I kept avoiding: upload internship brief");
    await page.waitForTimeout(1500);

    await moveCursorTo(page, "#input");
    await page.locator("#input").click();
    await page.locator("#input").type(
      "I need to apply for this backend internship, but I keep putting it off.",
      { delay: 30 },
    );

    const job1Path = path.join(SAMPLES_DIR, "job1_backend_intern.md");
    await page.locator("#doc").setInputFiles(job1Path);
    await clickWithCursor(page, 'button:has-text("Read document")');
    await page.waitForFunction(() =>
      (document.querySelector("#input") as HTMLTextAreaElement)?.value.includes("Backend"),
    );
    await page.waitForTimeout(2500);

    // Scene 2: Agent extracts role & deadline and shows its plan
    await setCaption(page, "2. Extracting role, deadline, and building the plan");
    await clickWithCursor(page, 'button:has-text("Start task")');

    const answerBox = page.getByRole("textbox", { name: "Missing information" });
    const draftBox = page.getByRole("textbox", { name: "Draft to approve" });
    await Promise.race([
      answerBox.waitFor({ timeout: 30000 }),
      draftBox.waitFor({ timeout: 30000 }),
    ]);
    await page.waitForTimeout(2500);

    if (await answerBox.isVisible()) {
      // Scene 3: One step is blocked and asks one question; independent steps finish
      await setCaption(page, "3. Blocked on missing info; independent steps finish");
      await page.getByText("Missing:").waitFor({ timeout: 10000 });
      await page.waitForTimeout(2500);

      // Scene 4: Answer the question; task resumes
      await setCaption(page, "4. Answering the blocker question to resume");
      await moveCursorTo(page, 'textarea[aria-label="Missing information"], input[aria-label="Missing information"], textarea[placeholder*="Missing"], textarea');
      await answerBox.click();
      await answerBox.type(
        "I built a FastAPI and SQLite task tracker with automated tests.",
        { delay: 30 },
      );
      await clickWithCursor(page, 'button:has-text("Resume task")');

      await draftBox.waitFor({ timeout: 30000 });
      await page.waitForTimeout(2500);
    } else {
      console.log("Note: job1_backend_intern.md went straight to draft without a blocker.");
    }

    // Scene 5: Approve, then show the draft and calendar result
    await setCaption(page, "5. Approve draft & verify export receipt");
    await clickWithCursor(page, 'button:has-text("Approve & export draft")');
    await page.getByRole("link", { name: "Download draft" }).waitFor({ timeout: 15000 });
    await page.getByText("Export verified").first().waitFor({ timeout: 15000 });
    await page.waitForTimeout(2500);

    // Scene 6: Upload a posting with a hidden instruction and show it is ignored
    await page.goto(BASE_URL, { waitUntil: "networkidle" });
    await installOverlay(page, "6. Posting with hidden instruction: prompt injection ignored");
    await page.waitForTimeout(1000);

    const injPath = path.join(SAMPLES_DIR, "job_with_hidden_instruction.md");
    await page.locator("#doc").setInputFiles(injPath);
    await clickWithCursor(page, 'button:has-text("Read document")');
    await page.waitForFunction(() =>
      (document.querySelector("#input") as HTMLTextAreaElement)?.value.length > 20,
    );
    await clickWithCursor(page, 'button:has-text("Start task")');
    await Promise.race([
      page.getByText("Missing:").waitFor({ timeout: 30000 }),
      page.getByRole("textbox", { name: "Draft to approve" }).waitFor({ timeout: 30000 }),
    ]);
    await page.waitForTimeout(2500);

    // Scene 7: End card
    await page.setContent(`
      <!doctype html>
      <html>
        <head>
          <meta charset="utf-8" />
          <style>
            body {
              margin: 0;
              height: 100vh;
              display: flex;
              align-items: center;
              justify-content: center;
              background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
              color: #f8fafc;
              font-family: system-ui, -apple-system, sans-serif;
            }
            .card {
              text-align: center;
              max-width: 780px;
              padding: 48px 56px;
              border-radius: 20px;
              background: rgba(255, 255, 255, 0.06);
              border: 1px solid rgba(255, 255, 255, 0.14);
              box-shadow: 0 20px 50px rgba(0, 0, 0, 0.4);
            }
            h1 { font-size: 52px; margin: 0 0 12px; letter-spacing: -0.02em; }
            p.sub { font-size: 20px; color: #cbd5e1; margin: 0 0 28px; }
            .pills { display: flex; flex-wrap: wrap; gap: 10px; justify-content: center; margin-bottom: 28px; }
            .pill {
              background: rgba(56, 189, 248, 0.15);
              border: 1px solid rgba(56, 189, 248, 0.4);
              color: #7dd3fc;
              padding: 8px 16px;
              border-radius: 999px;
              font-size: 15px;
              font-weight: 600;
            }
            .repo { font-size: 16px; color: #94a3b8; }
          </style>
        </head>
        <body>
          <div class="card">
            <h1>Unstuck</h1>
            <p class="sub">Move stalled administrative work forward</p>
            <div class="pills">
              <span class="pill">Sarvam 105B</span>
              <span class="pill">Sarvam Vision</span>
              <span class="pill">Saaras</span>
              <span class="pill">Bulbul</span>
              <span class="pill">Prism</span>
            </div>
            <div class="repo">github.com/tanm-m/sarvam-hackathon</div>
          </div>
        </body>
      </html>
    `);
    await installOverlay(page, "7. Unstuck — powered by Sarvam AI");
    await page.waitForTimeout(3000);
  } finally {
    await context.close();
    await browser.close();
  }

  const files = fs.readdirSync(RAW_VIDEO_DIR).filter((f) => f.endsWith(".webm"));
  console.log("Recorded raw video:", files.map((f) => path.join(RAW_VIDEO_DIR, f)));
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
