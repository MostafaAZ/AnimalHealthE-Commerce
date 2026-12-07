// Render every ```mermaid block of the SRS to PNG (in document order).
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const md = fs.readFileSync(process.argv[2], 'utf8');
const outDir = process.argv[3];
fs.mkdirSync(outDir, { recursive: true });
const blocks = [...md.matchAll(/```mermaid\n([\s\S]*?)```/g)].map((m) => m[1]);

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 2, viewport: { width: 1400, height: 1000 } });
  await page.setContent('<html><body style="margin:0;background:#fff"><div id="c"></div></body></html>');
  await page.addScriptTag({ path: path.join(__dirname, 'node_modules/mermaid/dist/mermaid.min.js') });
  await page.evaluate(() => mermaid.initialize({
    startOnLoad: false,
    theme: 'base',
    themeVariables: {
      fontFamily: 'Arial, sans-serif', fontSize: '15px',
      primaryColor: '#E3F1EC', primaryBorderColor: '#0E4D45', primaryTextColor: '#1B2A28',
      lineColor: '#4F5E5B', secondaryColor: '#F3E9DC', tertiaryColor: '#FAF7F2',
    },
    flowchart: { htmlLabels: true, curve: 'basis' },
  }));
  const dims = [];
  for (let i = 0; i < blocks.length; i++) {
    const svg = await page.evaluate(async ([code, id]) => (await mermaid.render(id, code)).svg, [blocks[i], `d${i}`]);
    await page.evaluate((s) => { document.getElementById('c').innerHTML = s; }, svg);
    const el = await page.$('#c svg');
    const box = await el.boundingBox();
    const file = path.join(outDir, `diagram-${i + 1}.png`);
    await el.screenshot({ path: file });
    dims.push({ file, width: Math.round(box.width), height: Math.round(box.height) });
  }
  fs.writeFileSync(path.join(outDir, 'dims.json'), JSON.stringify(dims, null, 1));
  await browser.close();
  console.log(dims);
})();
