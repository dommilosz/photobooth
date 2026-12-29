// Prints plan.html to PDF, saves the drawings as pictures for the assembly guide, and warns when a page is
// too full. Needs: npm install playwright
//
//   node to_pdf.js [file.pdf] [folder for the pictures]
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const enclosure = path.join(__dirname, '..', '..');
  const pdf = process.argv[2] || path.join(enclosure, 'drilling-foil-and-cable-plan.pdf');
  const pictures = process.argv[3] || path.join(enclosure, 'images');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1123, height: 794 }, deviceScaleFactor: 2 });
  await page.goto('file://' + path.join(__dirname, 'plan.html'));
  await page.evaluate(() => document.fonts.ready);
  const room = await page.evaluate(() => [...document.querySelectorAll('.pg')].map((g) => {
    const foot = g.querySelector('.foot').getBoundingClientRect();
    let end = 0;
    g.querySelectorAll('ol,ul,table,svg,img').forEach((e) => { end = Math.max(end, e.getBoundingClientRect().bottom); });
    return Number(((foot.top - end) / 3.7795).toFixed(1));
  }));
  console.log('room above the footer, mm:', room.join(', '));
  if (Math.min(...room) < 0) process.exitCode = 1;
  await page.pdf({ path: pdf, preferCSSPageSize: true, printBackground: true });
  for (const part of await page.locator('[data-image]').all()) {
    await part.screenshot({ path: path.join(pictures, `${await part.getAttribute('data-image')}.png`) });
  }
  await browser.close();
})();
