// Offline capture of saved Locust and ledger results.
const {chromium}=require('playwright-core');
const fs=require('node:fs');
const root='evidence/phase-11/';
(async()=>{
  const browser=await chromium.launch({channel:'chrome',args:['--disable-background-networking']});
  try {
    const p=await browser.newPage({viewport:{width:1480,height:650}});
    await p.route('**/*',r=>r.abort());
    for(const s of ['C','D']){
      const read=f=>fs.readFileSync(root+s+'/'+f,'utf8');
      const m=JSON.parse(read('summary.json'));
      const run=JSON.parse(read('run.json'));
      const data=read('locust.csv').trim().split(/\r?\n/).map(line=>line.split(','));
      await p.setContent(`<style>body{background:#edf4fa;color:#142e47;font:18px system-ui;margin:48px}
      table{width:100%;border-collapse:collapse;background:white;margin:26px 0}
      td{padding:12px;text-align:right;border-bottom:1px solid #cbd7e1}
      tr:first-child{background:#173a59;color:white;font-size:16px}
      footer{padding:20px;background:#d7ece9}</style>FORGE / PHASE 11 / RECORDED LOCUST CSV
      <h1></h1><section></section><table></table><p></p><footer></footer>`);
      await p.evaluate(({data,m,s,start,audit})=>{
        document.querySelector('h1').textContent=s+' · '+m.users+' users · '+m.peak_overlap+' overlapping first submissions';
        document.querySelector('section').textContent=new Date(start*1000).toISOString()+' · POST start spread '+m.start_spread_ms.toFixed(2)+' ms';
        for(const [n,row] of data.entries()){
          const tr=document.querySelector('table').insertRow();
          for(const i of [0,1,2,3,5,6,7,9,11,12,13]){
            tr.insertCell().textContent=n && [5,6,7,9].includes(i)?Number(row[i]).toFixed(2):row[i];
          }
        }
        document.querySelector('p').textContent='Milliseconds, rounded Locust histogram percentiles · 429 responses '+m.http_429+' · 5xx responses '+m.http_5xx;
        document.querySelector('footer').textContent=audit;
      },{data,m,s,start:run.start,audit:read('audit.txt')});
      await p.screenshot({path:root+s+'-locust.png',fullPage:true});
    }
  } finally {await browser.close()}
})();
