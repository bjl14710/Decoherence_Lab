// Take the app screenshots for examples/what-is-decoherence-lab.py. Retake them after a real run is saved in results/.
//   uv run streamlit run app/main.py --server.port 8765 --server.headless true      (in another terminal)
//   node .claude/skills/video-quantum/examples/app_shots_tour.js docs/learning/videos/NNNN-topic/data
const {chromium}=require('playwright');const O=process.argv[2];(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:640},deviceScaleFactor:1.5});
const idle=async()=>{await p.waitForTimeout(700);await p.waitForFunction(()=>!document.querySelector('[data-testid="stStatusWidget"]'),null,{timeout:90000});await p.waitForTimeout(700)};
const show=async(n,d=16)=>{await p.getByRole('heading',{name:n}).first().evaluate((el,d)=>{const m=document.querySelector('[data-testid="stMain"]');m.scrollTo({top:el.getBoundingClientRect().top+m.scrollTop-d})},d);await p.waitForTimeout(600)};
const shot=n=>p.screenshot({path:`${O}/${n}.png`});
await p.goto('http://localhost:8765');await p.waitForSelector('text=3. Measure',{timeout:60000});await idle();
await p.getByTestId('stSidebar').getByRole('combobox').first().click();await p.getByRole('option',{name:"Grover's search"}).click();await p.waitForSelector('text=4. Why this many rounds?',{timeout:60000});await idle();
await show('1. The circuit');await shot('top');
for(let i=1;i<=5;i++){await p.getByRole('slider',{name:'Step'}).first().focus();await p.keyboard.press('ArrowRight');await idle();if(i==2||i==5){await show('2. Step through the math');await shot('step'+i)}}
await show('3. Measure');await shot('measure');
await p.getByText('Run the noise comparison').click();await p.waitForFunction(()=>document.querySelectorAll('[data-testid="stDataFrame"]').length>=2,null,{timeout:90000});await idle();await p.waitForTimeout(5000);await idle();
await show('5. Ideal vs. noisy');await shot('noise');await show('5. Ideal vs. noisy',-520);await shot('noise2');await show('6. Real hardware');await shot('hardware');await b.close()})()
