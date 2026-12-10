// Print an HTML file to PDF with Chromium: node render.js in.html out.pdf
const { chromium } = require('playwright');
(async () => {
  const [src, out] = process.argv.slice(2);
  // CHROMIUM_CHANNEL=chrome uses an installed Google Chrome instead of Playwright's own Chromium.
  const browser = await chromium.launch(process.env.CHROMIUM_CHANNEL ? { channel: process.env.CHROMIUM_CHANNEL } : {});
  const page = await browser.newPage();
  await page.goto('file://' + require('path').resolve(src), { waitUntil: 'load' });
  await page.pdf({
    path: out, format: 'Letter', printBackground: true,
    margin: { top: '0.7in', bottom: '0.7in', left: '0.75in', right: '0.75in' },
    displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate: '<div style="font-size:8px;width:100%;text-align:center;color:#666">Björnberg and Pellegrino · Final System and Evidence Package · <span class="pageNumber"></span> / <span class="totalPages"></span></div>',
  });
  await browser.close();
})();
