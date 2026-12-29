// Run only with generated, escaped markup. Use the runner's bundled Google Chrome.
const {chromium} = require('playwright-core');
const {pathToFileURL} = require('node:url');
const path = require('node:path');
(async () => {
  const browser = await chromium.launch({channel:'chrome'});
  try {
    const page = await browser.newPage({viewport:{width:1200,height:630}});
    await page.route(/^https?:/, route => route.abort());
    for (const input of process.argv.slice(2)) {
      const height = path.basename(input) === 'skybench-community.html' ? 1350 : 630;
      await page.setViewportSize({width:1200, height});
      await page.goto(pathToFileURL(input).href);
      await page.waitForSelector('#ready');
      const ok = await page.evaluate(async () => {
        await document.fonts.ready;
        await Promise.all(Array.from(document.images, i => i.decode()));
        const rows = document.querySelectorAll('.score:not(.head)');
        const limit = document.querySelector('.paired') ? 8 : 7;
        return document.fonts.check('25px Instrument') && rows.length >= 1 && rows.length <= limit &&
          document.querySelectorAll('.score.focus').length === 1 &&
          rows[rows.length-1].getBoundingClientRect().bottom < document.querySelector('.note').getBoundingClientRect().top &&
          document.body.scrollHeight <= innerHeight && document.body.scrollWidth <= 1200;
      });
      if (!ok) throw Error('Card did not fit or the featured setup was missing');
      await page.screenshot({path:path.join('docs',path.basename(input, '.html')+'.png')});
    }
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode=1; });
