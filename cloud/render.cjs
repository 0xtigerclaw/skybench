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
        // Fit long setup names after the actual font loads. A clipped model
        // or build would make two different configurations look identical.
        for (const row of rows) {
          for (const cell of Array.from(row.children).slice(0, 2)) {
            let size = parseFloat(getComputedStyle(cell).fontSize);
            while (cell.scrollWidth > cell.clientWidth && size > 18) {
              cell.style.fontSize = --size + 'px';
            }
            if (cell.scrollWidth > cell.clientWidth) {
              Object.assign(cell.style, {whiteSpace:'normal', overflowWrap:'anywhere',
                fontSize:'16px', lineHeight:'1.05'});
            }
            if (cell.scrollWidth > cell.clientWidth || cell.scrollHeight > row.clientHeight) {
              throw Error('Label does not fit the score row: ' + cell.textContent);
            }
          }
        }
        for (const line of document.querySelectorAll('.note small')) {
          if (line.getBoundingClientRect().height > 26) line.style.fontSize = '17px';
        }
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
