// Exercise only the local, keyless presentation server. Never post to the archive.
const {chromium} = require("../frontend/node_modules/playwright");
const fs = require("node:fs");
const assert = require("node:assert/strict");
const origin="http://127.0.0.1:8090";
const dir="docs/phase9/";
fs.mkdirSync(dir,{recursive:true});
const api=async path=>{
 const response=await fetch(origin+"/api/v1/"+path);assert(response.ok,String(response.status));return response.json()
};
(async()=>{
 assert.equal((await api("config/capabilities")).groq_key_available,false);
 const browser=await chromium.launch({channel:"chrome"});
 const page=await browser.newPage({viewport:{width:1440,height:900}});
 const errors=[],posts=[];
 page.on("pageerror",e=>errors.push(e.message));
 page.on("request",r=>{if(r.method()==="POST")posts.push(new URL(r.url()).pathname)});
 page.setDefaultTimeout(45000);
 const button=name=>page.getByRole("button",{name,exact:true});
 const show=async route=>{await page.locator('.workspaceNav [href="#'+route+'"]').click();await page.locator('.workspaceNav [href="#'+route+'"][aria-current]').waitFor()};
 const shot=async name=>{
   await page.evaluate(()=>document.fonts.ready);
   await page.waitForTimeout(400);
   const extra=await page.evaluate(()=>Array.from(document.querySelectorAll(".workspacePage,html")).map(el=>el.scrollWidth-el.clientWidth));
   console.log(name,extra);assert(extra.every(x=>x<=1),name+" overflow");
   await page.screenshot({path:dir+name+".png",animations:"disabled"});
 };
 try{
 await page.goto(origin+"/");
 await page.locator(".marker").first().waitFor();
 await page.waitForFunction(()=>!document.querySelector('[aria-label="Step day"]').disabled);
 let id=await page.evaluate(()=>localStorage.getItem("urban-water-current-run"));
 const run=()=>api("runs/"+id);
 assert.equal((await run()).mode,"mock");
 await shot("city");
 await button("Focus E-9").click();await page.waitForTimeout(1200);await shot("zone");
 await button("Reset view").click();
 await button("Golden hour").click();await button("Hide panel").click();
 await page.locator(".layers summary").click();
 await page.getByLabel("Laptop rendering").check();
 await page.locator(".layers summary").click();
 await button("Auto orbit").click();
 const fps=await page.evaluate(async()=>{
  const frames=[];const start=performance.now();
  await new Promise(resolve=>{function step(t){frames.push(t);if(t-start<4000)requestAnimationFrame(step);else resolve()}requestAnimationFrame(step)});
  return (frames.length-1)*1000/(frames.at(-1)-frames[0])
 });
 console.log("Orbit browser frame callbacks/s",fps);
 await button("Pause orbit").click();await shot("evening");
 await button("Daylight").click();await button("Reset view").click();
 await show("configuration");await page.getByLabel("Requests",{exact:true}).fill("12");await page.getByLabel("Scenario").selectOption("combined");
 await shot("configuration");
 await Promise.all([page.waitForEvent("load"),button("Start new run with these settings").click()]);
 await page.waitForFunction(()=>document.querySelector('[aria-label="Step day"]')?.disabled===false);
 id=await page.evaluate(()=>localStorage.getItem("urban-water-current-run"));
 assert.equal((await run()).scenario,"combined");
 await button("Hide panel").click();
 await show("agents");
 await page.getByLabel("Recording source").locator("option").nth(1).waitFor({state:"attached"});
 const before=posts.length;
 await page.getByLabel("Recording source").selectOption({index:1});
 await page.locator(".replayStrip").waitFor();
 assert(await button("Step day").isDisabled());
 await button("Play replay").click();await page.waitForTimeout(1600);await button("Pause replay").click();
 const stage=page.getByLabel("Decision stage");
 const opts=await stage.locator("option").allTextContents();
 const seek=async label=>{const i=opts.findLastIndex(t=>t.endsWith(label));assert(i>0,label);await stage.selectOption({index:i})};
 await seek("Fairness");await shot("recording");
 await button("Decision timeline").click();await seek("Validation");await shot("timeline");
 await seek("Approval");await page.getByText(/4,?216 L unmet/).first().waitFor();await shot("receipt");
 assert.equal(posts.length,before);assert.equal((await run()).day,0);
 await page.getByLabel("Recording source").selectOption("");
 await button("Collaboration").click();
 await button("Step day").click();
 await page.locator(".opsStatus").getByText(/pending review/i).waitFor({timeout:120000});
 await page.locator(".flow button").last().click();await shot("agents");
 await show("supervisor");await button("Approve and execute").waitFor();await shot("supervisor");
 const proposal=await run();
 assert.equal(proposal.mode,"mock");assert(proposal.pending.workflow.review.feasible);
 await show("city");await page.locator(".layers summary").click();
 await page.getByLabel("Proposed interventions").check();await shot("proposal");
 await page.getByLabel("Executed routes").check();await page.locator(".layers summary").click();
 await button("Operations").click();await page.getByRole("tab",{name:"supervisor"}).click();
 await page.getByLabel("Visual speed").selectOption("0.5");
 await button("Approve and execute").click();await page.locator(".deliveryBanner").waitFor();
 if(await button("Operations").getAttribute("aria-expanded")==="true")await button("Operations").click();
 await shot("distribution");
 const snap=await api("runs/"+id+"/snapshot");
 assert.equal(snap.day,1);assert.equal(snap.metrics.water_balance_residual_l,0);
 assert(Object.keys(snap.latest.tanker_routes).length>0);
 await button("City overview").click();await page.locator(".shortFocus").click();
 await page.waitForTimeout(1200);await shot("household");
 await show("overview");await page.locator(".tableWrap tbody tr").first().waitFor();await shot("analytics");
 await show("history");await page.getByText("Committed day 1",{exact:true}).waitFor();await shot("history");
 await show("lab");await page.locator(".loadNumber").waitFor();await shot("lab");
 await button("Match batches").click();
 const match=page.getByLabel("Saved comparison");
 await match.locator("option").nth(1).waitFor({state:"attached"});
 await match.selectOption({index:1});
 await page.locator(".barList").waitFor();assert.equal(await page.locator(".barList>div").count(),6);
 await shot("comparison");
 const dl=page.waitForEvent("download");await button("Export comparison").click();await (await dl).saveAs("tmp/phase9-comparison.zip");
 await button("Design").click();
 await page.getByLabel("Seeds, comma separated").fill("42");
 await page.getByLabel("Days per run").fill("1");
 await page.locator(".choices.arms button").last().click();
 await page.getByTestId("workload").getByText("6",{exact:true}).or(page.getByTestId("workload").filter({hasText:/^6$/})).first().waitFor();
 await button("Launch pilot").click();
 await page.locator(".labStatus strong").getByText("complete").or(page.locator(".labStatus strong").filter({hasText:"complete"})).first().waitFor({timeout:100000});
 await page.locator(".labDetail").getByText("Daily metrics").waitFor();await shot("ledger");
 await button("Ground truth").click();await button("Evaluate 15 cases").click();
 await page.getByText("45 / 45 passed").waitFor({timeout:90000});await shot("cases");
 for(const [width,height] of [[1366,768],[390,844]]){
  await page.setViewportSize({width,height});
  for(const view of ["city","configuration","agents","supervisor","overview","history","lab"]){
    await show(view);if(view==="city"&&await button("Hide panel").isVisible())await button("Hide panel").click();
    if(view==="agents")await page.locator(".flow").waitFor();
    await shot(width+"-"+view);
  }
 }
 console.log("mock run",id,"events",(await api("runs/"+id+"/events")).length,"posts",posts,"page errors",errors);
 assert.deepEqual(errors,[]);assert.equal((await run()).day,1);
 } catch(e) {await page.screenshot({path:"tmp/demo-error.png"});console.error(errors);throw e}
 finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
