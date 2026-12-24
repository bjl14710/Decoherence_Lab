// Take the screenshots that scenes/shot.html shows: "4. Why this many rounds?" and "5. Ideal vs. noisy".
//   uv run streamlit run app/main.py --server.port 8765 --server.headless true      (in another terminal)
//   node .claude/skills/video-quantum/examples/app_shots_rounds_noise.js docs/learning/videos/NNNN-topic/data
const {chromium}=require('playwright');const O=process.argv[2];(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:640},deviceScaleFactor:1.5});
const idle=async()=>{await p.waitForTimeout(700);await p.waitForFunction(()=>!document.querySelector('[data-testid="stStatusWidget"]'),null,{timeout:90000});await p.waitForTimeout(700)};
const show=async(n,d=16)=>{await p.getByRole('heading',{name:n}).first().evaluate((el,d)=>{const m=document.querySelector('[data-testid="stMain"]');m.scrollTo({top:el.getBoundingClientRect().top+m.scrollTop-d})},d);await p.waitForTimeout(600)};
await p.goto('http://localhost:8765');await p.waitForSelector('text=3. Measure',{timeout:60000});await idle();
await p.getByTestId('stSidebar').getByRole('combobox').first().click();await p.getByRole('option',{name:"Grover's search"}).click();await p.waitForSelector('text=4. Why this many rounds?',{timeout:60000});await idle();
await show('4. Why this many rounds?');await p.screenshot({path:`${O}/rounds.png`});
await p.getByText('Run the noise comparison').click();await p.waitForSelector('text=Device noise model',{timeout:90000});await p.waitForFunction(()=>document.querySelectorAll('[data-testid="stDataFrame"]').length>=2,null,{timeout:60000});await idle();await p.waitForTimeout(6000);await idle();
await show('5. Ideal vs. noisy');await p.screenshot({path:`${O}/noise.png`});await show('5. Ideal vs. noisy',-520);await p.screenshot({path:`${O}/noise2.png`});await b.close()})()
