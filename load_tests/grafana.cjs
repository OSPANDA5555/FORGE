// Capture the actual local dashboard. No other origins or redirects.
const {chromium} = require('playwright-core');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const phase = process.argv[2];
assert(['B','C','D'].includes(phase));
const directory = 'evidence/phase-11/'+phase;
const origin = 'http://127.0.0.1:13111';
const wait = ms => new Promise(resolve => setTimeout(resolve,ms));

async function capture(label) {
  const browser = await chromium.launch({channel:'chrome',args:['--disable-background-networking']});
  try {
    const page = await browser.newPage({viewport:{width:1650,height:960}});
    await page.route('**/*',route=>new URL(route.request().url()).origin===origin ?
      route.continue() : route.abort());
    const password = fs.readFileSync('.local/forge-perf11/.env','utf8')
      .match(/^GF_SECURITY_ADMIN_PASSWORD=(.+)$/m)[1];
    const login = await page.request.post(origin+'/login',
      {data:{user:'operator',password},maxRedirects:0});
    assert.equal(login.status(),200);
    await page.goto(origin+'/d/forge-ops/forge-operational-overview?orgId=1&from=now-30m&to=now&timezone=utc&kiosk');
    await page.getByText('Waiting in Redis',{exact:true}).first().waitFor({timeout:25000});
    await wait(4500);
    for (let section of ['summary','queue']) {
      if(section==='queue') {
        await page.mouse.move(1140,540);
        await page.mouse.wheel(0,850);
        await page.getByText('Active and waiting jobs',{exact:true}).first().waitFor({timeout:12000});
        await page.mouse.move(1,1);
        await wait(3500);
      }
      const name = phase+'-'+label+'-'+section+'.png';
      await page.screenshot({path:'evidence/phase-11/'+name});
      fs.appendFileSync('evidence/phase-11/captures.txt',new Date().toISOString()+' '+name+'\n');
    }
  } finally { await browser.close(); }
}
(async()=>{
  const deadline = Date.now()+3000000;
  if (!fs.existsSync(directory)) await capture('idle');
  while(!fs.existsSync(directory+'/requests.csv') && Date.now()<deadline) await wait(1000);
  await wait(20000);
  await capture('active');
  while(!fs.existsSync(directory+'/run.json') && Date.now()<deadline) await wait(5000);
  if(fs.existsSync(directory+'/run.json')) {
    await wait(12000);
    await capture('recovery');
  }
})();
