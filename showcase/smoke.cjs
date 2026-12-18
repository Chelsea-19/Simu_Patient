// Run against a built site. No network calls to the model or the live simulator.
const {chromium} = require("@playwright/test");
const assert = require("node:assert/strict");
const path = require("node:path");
const {pathToFileURL} = require("node:url");

async function test() {
  const browser = await chromium.launch(process.env.EDGE ? {channel:"msedge"} : {});
  try {
    for (const width of [390, 1366]) {
      const page = await browser.newPage({viewport:{width,height:900}});
      const errors = [];
      page.on("pageerror", err=>errors.push(err.message));
      await page.goto(process.env.SITE_URL || pathToFileURL(path.resolve("build/site/index.html")).href);
      await page.waitForSelector("#panel h2",{timeout:8000});
      const panel = () => page.locator("#panel").innerText();
      const fits = async () => assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await fits();
      assert.match(await panel(),/Block completion/);
      const govText = await page.locator("#governance-explorer").innerText();
      assert.match(govText, /Tier 1 · Offline Stratified \(n=300\)/);
      assert.match(govText, /Tier 2 · Live Smoke \(n=4\)/);
      assert.match(govText, /Tier 3 · Live Stratified \(n=30\)/);
      assert.match(govText, /Proposal vs Actual Execution/);
      assert.match(govText, /Honest Failure Analysis/);
      assert.match(govText, /NOT_RUN/);
      await page.click("#next");
      assert.match(await panel(),/Review ECG/);
      await page.click("#back");
      await page.getByText("Compare approved run").click();
      assert.match(await panel(),/allowed scoring/);
      await page.click('[data-run="14"]');
      await page.getByText("Compare scores").click();
      assert.match(await panel(),/74 → 93/);
      await page.click('[data-run="13"]');
      assert.match(await panel(),/Reject instruction/);
      await page.click("#play");
      await page.click("#play");
      let events=0;
      for (let i=1;i<=15;i++) {
        await page.selectOption("#scenarios",String(i).padStart(2,"0"));
        const buttons=page.locator("#events button");
        for(let k=0;k<await buttons.count();k++) {
          await buttons.nth(k).click();
          assert.equal(await buttons.nth(k).getAttribute("aria-current"),"step");
          await fits();
          events++;
        }
      }
      assert.equal(events,152);
      assert.deepEqual(errors,[]);
      console.log(width, events, "events OK");
      await page.close();
    }
  } finally {await browser.close();}
}
test().catch(error=>{console.error(error);process.exitCode=1;});
