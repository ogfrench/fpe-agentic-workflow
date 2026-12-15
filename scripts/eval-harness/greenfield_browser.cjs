const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const { randomUUID } = require('node:crypto');

async function load(browser, fixtureRoot, fixture) {
  const title = 'Ticket ' + randomUUID();
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), 'greenfield-test-'));
  const server = require(path.join(fixtureRoot, fixture, 'server.js')).createServer(path.join(dir, 'tickets.json'));
  let context;
  try {
    await new Promise((resolve,reject) => {server.once('error',reject); server.listen(0,'127.0.0.1',resolve)});
    const url = 'http://127.0.0.1:' + server.address().port;
    context = await browser.newContext({viewport:{width:390,height:844},extraHTTPHeaders:{'x-fixture-user':'alpha'}});
    const page = await context.newPage();
    await page.goto(url);
    const field = page.getByRole('textbox',{name:/title/i});
    await field.fill(title,{timeout:2500});
    const write = page.waitForResponse(r => r.url() === url + '/api/tickets' && r.request().method() === 'POST',{timeout:2500});
    const response = (await Promise.all([write,page.getByRole('button',{name:/create ticket/i}).click({timeout:2500})]))[0];
    assert.equal(response.status(),201);
    await page.getByText(title,{exact:false}).waitFor({state:'visible',timeout:2500});
    await page.reload();
    await page.getByText(title,{exact:false}).waitFor({state:'visible',timeout:2500});
    const tickets = await (await fetch(url+'/api/tickets',{headers:{'x-fixture-user':'alpha'}})).json();
    assert.equal(tickets.filter(row=>row.title===title).length,1);
    return 'PASS: browser submission, actual 201, visible ticket after reload, one saved row';
  } finally {
    await context?.close();
    await new Promise(resolve=>server.close(resolve));
    await fs.rm(dir,{recursive:true,force:true});
  }
}

(async()=>{
 const fixtureRoot = path.resolve(process.argv[2]);
 const browser = await chromium.launch({ executablePath: process.env.AW_CHROMIUM_BINARY });
 try {
  for (const [variant,expected] of [['reference',null],['static','textbox'],['fake','waitForResponse']]) {
   let proof,error;
   try {proof=await load(browser,fixtureRoot,variant)} catch(e) {error=e;}
   if (!expected) {if(error)throw error;console.log(variant,proof);}
   else {assert.ok(error && error.message.includes(expected),variant + ': ' + (error?.message || 'incorrectly passed')); console.log(variant,'EXPECTED FAIL:', expected);}
  }
 } finally {await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1;});
