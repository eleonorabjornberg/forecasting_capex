// Print an HTML file to PDF with Chromium: node render.js in.html out.pdf
const { chromium } = require('playwright');
(async () => {
  const [src, out] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + require('path').resolve(src), { waitUntil: 'load' });
  await page.pdf({
    path: out, format: 'Letter', printBackground: true,
    margin: { top: '0.7in', bottom: '0.7in', left: '0.75in', right: '0.75in' },
    displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate: '<div style="font-size:8px;width:100%;text-align:center;color:#666">Björnberg · Final System and Evidence Package · <span class="pageNumber"></span> / <span class="totalPages"></span></div>',
  });
  await browser.close();
})();
