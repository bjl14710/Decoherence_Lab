// Records the demo video. The app must already be running:
//   uv run streamlit run app/main.py --server.headless true --server.port 8765
//   node docs/demo/record.js <video-output-dir> <screenshot-output-dir>
// Needs Node.js with Playwright and Chromium. The captions are an overlay this script
// adds to the page; everything else on screen is the app itself.
const { chromium } = require('playwright');
const W = 1440, H = 810;
let shotNo = 0;
(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: W, height: H }, recordVideo: { dir: process.argv[2], size: { width: W, height: H } } });
  const page = await context.newPage();
  const wait = ms => page.waitForTimeout(ms);
  const caption = text => page.evaluate(t => {
    let el = document.getElementById('demo-caption');
    if (!el) {
      el = document.createElement('div'); el.id = 'demo-caption';
      el.style.cssText = 'position:fixed;left:calc(50% + 150px);bottom:22px;transform:translateX(-50%);background:rgba(25,25,25,.93);color:#fff;font:500 21px/1.35 system-ui,sans-serif;padding:12px 22px;border-radius:10px;z-index:999999;width:max-content;max-width:1020px;text-align:center;box-shadow:0 4px 18px rgba(0,0,0,.3)';
      document.body.appendChild(el);
    }
    el.textContent = t;
  }, text).then(async () => { await page.waitForTimeout(700); await page.screenshot({ path: `${process.argv[3]}/${String(++shotNo).padStart(2, '0')}.png` }); });
  const show = async (name, offset = 70) => {
    await page.getByRole('heading', { name }).first().evaluate((el, off) => {
      const main = document.querySelector('[data-testid="stMain"]') || document.scrollingElement;
      const top = el.getBoundingClientRect().top + main.scrollTop - off;
      main.scrollTo({ top, behavior: 'smooth' });
    }, offset);
    await wait(1200);
  };
  const press = async (label, key, times, pause = 900) => {
    const slider = page.getByRole('slider', { name: label }).first();
    await slider.focus();
    for (let i = 0; i < times; i++) { await page.keyboard.press(key); await wait(pause); }
  };
  const marks = [];
  const t0 = Date.now();
  const mark = name => marks.push([name, ((Date.now() - t0) / 1000).toFixed(1)]);

  try {
  await page.goto('http://localhost:8765');
  await page.waitForSelector('text=3. Measure', { timeout: 60000 });
  await wait(1500);
  mark('start');
  await caption('Decoherence Lab: a quantum circuit simulator written from scratch. Every number is computed live.');
  await wait(3500);

  await show('2. Step through the math', 20);
  await caption('A Bell state. Two qubits start at 00: all the amplitude is on one bitstring.');
  await wait(3000);
  await press('Step', 'ArrowRight', 1);
  await caption('H on qubit 0 splits the amplitude evenly between 00 and 01.');
  await wait(3000);
  await press('Step', 'ArrowRight', 1);
  await caption('CNOT moves 01 to 11. The qubits are now entangled: 00 or 11, never a mix.');
  await wait(4200);

  mark('grover');
  await caption("Now Grover's search: find one marked item among 8.");
  await page.getByTestId('stSidebar').getByRole('combobox').first().click();
  await page.getByRole('option', { name: "Grover's search" }).click();
  await page.waitForSelector('text=4. Why this many rounds?', { timeout: 60000 });
  await wait(3000);
  await show('2. Step through the math', 20); await wait(1500);
  await press('Step', 'ArrowRight', 1);
  await caption('Superposition: all 8 items get the same amplitude, 0.354. Each has a 12.5% chance.');
  await wait(3800);
  await press('Step', 'ArrowRight', 1);
  await caption('The oracle flips the SIGN of the marked item (orange). The probabilities do not change at all.');
  await wait(5000);
  await press('Step', 'ArrowRight', 1);
  await caption('The diffuser reflects every amplitude about the average. The marked item jumps to 78%.');
  await wait(4500);
  await press('Step', 'ArrowRight', 1);
  await caption('Round two. The oracle flips the sign again...');
  await wait(2600);
  await press('Step', 'ArrowRight', 1);
  await caption('...and after the second diffuser: 94.5%, exactly what the theory predicts (121/128).');
  await wait(4200);

  mark('measure');
  await show('3. Measure', 20);
  await caption('1000 simulated measurements: 940 land on the marked item. The gap from 945 is shot noise.');
  await wait(4800);

  await show('4. Why this many rounds?', 20);
  await caption('Why 2 rounds? Each round is a rotation. Too many and you rotate past the answer.');
  await wait(3800);
  await press('Rounds', 'ArrowRight', 1, 1200);
  await caption('With 3 rounds the chance of success falls to 33%.');
  await wait(3600);
  await press('Rounds', 'ArrowLeft', 1, 1500);

  mark('noise');
  await show('5. Ideal vs. noisy', 20);
  await caption('Real devices are noisy. Compare against a noise model built from a real IBM device.');
  await page.getByText('Run the noise comparison').click();
  await page.waitForSelector('text=Distance is total', { timeout: 120000 });
  await show('5. Ideal vs. noisy', -75);
  await wait(1500);
  await caption('On this device model the circuit needs 37 two-qubit gates, and success drops to about 80%.');
  await wait(5500);
  await caption('Now the same search on 4 qubits...');
  await press('Qubits', 'ArrowRight', 1, 1500);
  await page.getByText('Simulating with noise').waitFor({ state: 'hidden', timeout: 120000 });
  await page.locator('td', { hasText: /^161$/ }).first().waitFor({ state: 'attached', timeout: 120000 });
  await show('5. Ideal vs. noisy', -75);
  await wait(1200);
  await caption('...needs 161 two-qubit gates, and only about half the shots find the answer.');
  await wait(5500);

  mark('hardware');
  await show('6. Real hardware', 60);
  await caption('Real hardware results appear here once a run is saved. None exists yet, so nothing is shown.');
  await wait(5500);
  mark('end');
  } finally {
    await context.close();
    await browser.close();
    console.log(JSON.stringify(marks));
  }
})().catch(e => { console.error(e); process.exit(1); });
