// Take the app screenshots that scenes/app.html shows: Grover's search, stages 1 to 5, then "3. Measure".
//   uv run streamlit run app/main.py --server.port 8765 --server.headless true      (in another terminal)
//   node .claude/skills/video-quantum/examples/app_shots.js docs/learning/videos/NNNN-topic/data
const { chromium } = require('playwright');
const out = process.argv[2];
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 640 }, deviceScaleFactor: 1.5 });
  const idle = async () => {  // wait until Streamlit has stopped recalculating
    await page.waitForTimeout(700);
    await page.waitForFunction(() => !document.querySelector('[data-testid="stStatusWidget"]'), null, { timeout: 60000 });
    await page.waitForTimeout(700);
  };
  const show = async (heading) => {
    await page.getByRole('heading', { name: heading }).first().evaluate((el) => {
      const main = document.querySelector('[data-testid="stMain"]');
      main.scrollTo({ top: el.getBoundingClientRect().top + main.scrollTop - 16 });
    });
    await page.waitForTimeout(500);
  };
  await page.goto('http://localhost:8765');
  await page.waitForSelector('text=3. Measure', { timeout: 60000 });
  await idle();
  await page.getByTestId('stSidebar').getByRole('combobox').first().click();
  await page.getByRole('option', { name: "Grover's search" }).click();
  await page.waitForSelector('text=4. Why this many rounds?', { timeout: 60000 });
  await idle();
  for (let step = 1; step <= 5; step++) {
    await page.getByRole('slider', { name: 'Step' }).first().focus();
    await page.keyboard.press('ArrowRight');
    await idle();
    await show('2. Step through the math');
    await page.screenshot({ path: `${out}/app${step}.png` });
  }
  await show('3. Measure');
  await page.screenshot({ path: `${out}/app6.png` });
  await browser.close();
})();
