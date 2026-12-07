// Convert the Zoovita SRS Markdown into a styled Word document.
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell,
  WidthType, ShadingType, AlignmentType, ImageRun, PageBreak, Footer, PageNumber,
  LevelFormat, BorderStyle, PageOrientation, TableLayoutType, LineRuleType,
} = require('docx');

const [, , mdPath, figDir, outPath] = process.argv;
const lines = fs.readFileSync(mdPath, 'utf8').split('\n');
const dims = JSON.parse(fs.readFileSync(path.join(figDir, 'dims.json'), 'utf8'));

const TEAL = '0E4D45', INK = '1B2A28', MUTED = '4F5E5B', MINT = 'E3F1EC', LINE = 'D9D2C5';
const FONT = 'Arial';
const PORTRAIT_W = 9026;   // A4 width 11906 minus 2 × 1440 margins (DXA)
const LANDSCAPE_W = 13958; // A4 height 16838 minus 2 × 1440

// ---------- inline formatting ----------
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...base }));
    const t = m[0];
    if (t.startsWith('**')) out.push(new TextRun({ text: t.slice(2, -2), bold: true, ...base }));
    else if (t.startsWith('`')) out.push(new TextRun({ text: t.slice(1, -1), font: 'Consolas', ...base }));
    else out.push(new TextRun({ text: t.slice(1, -1), italics: true, ...base }));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...base }));
  return out;
}

// ---------- tables ----------
function splitRow(line) {
  return line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim());
}
function table(rowsText, totalW) {
  const rows = rowsText.filter((r, i) => !(i === 1 && /^\|?\s*:?-{3,}/.test(r))).map(splitRow);
  const n = rows[0].length;
  const weights = []; const minW = [];
  for (let c = 0; c < n; c++) {
    const maxLen = Math.max(...rows.map((r) => (r[c] || '').replace(/\*/g, '').length));
    weights.push(Math.max(6, Math.min(maxLen, 70)));
    const longestWord = Math.max(...rows.map((r) => Math.max(0, ...(r[c] || '').replace(/\*/g, '').split(/\s+/).map((w) => w.length))));
    minW.push(Math.max(900, Math.min(2400, longestWord * 110 + 220)));
  }
  const sum = weights.reduce((a, b) => a + b, 0);
  let widths = weights.map((w, c) => Math.max(minW[c], Math.round((w / sum) * totalW)));
  const diff = totalW - widths.reduce((a, b) => a + b, 0);
  const widest = widths.indexOf(Math.max(...widths));
  widths[widest] += diff;
  const border = { style: BorderStyle.SINGLE, size: 4, color: LINE };
  const borders = { top: border, bottom: border, left: border, right: border };
  const headerEmpty = rows[0].every((c) => c === '');
  return new Table({
    width: { size: totalW, type: WidthType.DXA },
    columnWidths: widths,
    layout: TableLayoutType.FIXED,
    rows: rows.filter((r, i) => !(i === 0 && headerEmpty)).map((r, i) => {
      const isHeader = i === 0 && !headerEmpty;
      return new TableRow({
        tableHeader: isHeader,
        cantSplit: true,
        children: r.map((cell, c) => new TableCell({
          width: { size: widths[c], type: WidthType.DXA },
          borders,
          shading: isHeader ? { type: ShadingType.CLEAR, color: 'auto', fill: TEAL } : (c === 0 && n > 2 ? { type: ShadingType.CLEAR, color: 'auto', fill: 'F6F3EE' } : undefined),
          margins: { top: 60, bottom: 60, left: 90, right: 90 },
          children: [new Paragraph({
            spacing: { before: 0, after: 0 },
            children: runs(cell, { size: 18, font: FONT, color: isHeader ? 'FFFFFF' : INK, bold: isHeader || undefined }),
          })],
        })),
      });
    }),
  });
}

// ---------- image ----------
let figIndex = 0;
function image(maxWpx, maxHpx) {
  const d = dims[figIndex++];
  const data = fs.readFileSync(path.join(path.dirname(path.join(figDir, 'x')), path.basename(d.file)));
  let w = d.width, h = d.height;
  const scale = Math.min(maxWpx / w, maxHpx / h, 1.4);
  w = Math.round(w * scale); h = Math.round(h * scale);
  return { para: new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, children: [new ImageRun({ type: 'png', data, transformation: { width: w, height: h } })] }), wide: d.width / d.height > 2 };
}

// ---------- parse ----------
const sections = [];
let children = [];
let listInstance = 0;
const portrait = { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } };
const landscape = { page: { size: { width: 11906, height: 16838, orientation: PageOrientation.LANDSCAPE }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } };
function flushSection(props) { if (children.length) sections.push({ properties: props, children, footers: { default: footer } }); children = []; }
const footer = new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: 'Zoovita · Software Requirements Specification · Page ', size: 16, color: MUTED, font: FONT }), new TextRun({ children: [PageNumber.CURRENT], size: 16, color: MUTED, font: FONT })] })] });

let i = 0;
let h1Count = 0;
let inTitle = true;
while (i < lines.length) {
  const line = lines[i];
  if (!line.trim()) { i++; continue; }

  // Title block: everything before "# Table of Contents"
  if (inTitle) {
    if (line.startsWith('# Table of Contents')) { inTitle = false; continue; }
    if (line.startsWith('# ')) {
      children.push(new Paragraph({ spacing: { before: 2400, after: 120 }, children: [new TextRun({ text: 'ZOOVITA', bold: true, size: 26, color: 'C2412D', font: FONT, characterSpacing: 60 })] }));
      children.push(new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun({ text: 'Software Requirements Specification', font: FONT })] }));
    } else if (line.startsWith('**')) {
      children.push(new Paragraph({ spacing: { after: 600 }, children: runs(line.replace(/\*\*/g, ''), { size: 28, color: MUTED, font: FONT }) }));
    } else if (line.startsWith('|')) {
      const block = []; while (i < lines.length && lines[i].startsWith('|')) block.push(lines[i++]);
      children.push(table(block, PORTRAIT_W));
      continue;
    }
    i++; continue;
  }

  // Headings
  const hm = line.match(/^(#{1,4}) (.*)$/);
  if (hm) {
    const level = hm[1].length;
    const text = hm[2].trim();
    if (level === 1) {
      h1Count++;
      children.push(new Paragraph({ children: [new PageBreak()] }));
    }
    const heading = [HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3, HeadingLevel.HEADING_4][level - 1];
    children.push(new Paragraph({ heading, children: [new TextRun({ text })] }));
    i++; continue;
  }

  // Mermaid diagram
  if (line.startsWith('```mermaid')) {
    i++; while (!lines[i].startsWith('```')) i++; i++;
    const peekWide = dims[figIndex].width / dims[figIndex].height > 2;
    if (peekWide) {
      flushSection(portrait);
      const img = image(930, 560);
      children.push(img.para);
      // keep the caption with the landscape image
      while (i < lines.length && !lines[i].trim()) i++;
      if (lines[i] && /^\*Exhibit/.test(lines[i])) {
        children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 }, children: runs(lines[i].replace(/^\*|\*$/g, ''), { italics: true, size: 18, color: MUTED, font: FONT }) }));
        i++;
      }
      flushSection(landscape);
    } else {
      children.push(image(602, 840).para);
    }
    continue;
  }

  // Caption
  if (/^\*Exhibit .*\*$/.test(line.trim())) {
    children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 240 }, children: runs(line.trim().slice(1, -1), { italics: true, size: 18, color: MUTED, font: FONT }) }));
    i++; continue;
  }

  // Table
  if (line.startsWith('|')) {
    const block = []; while (i < lines.length && lines[i].startsWith('|')) block.push(lines[i++]);
    children.push(table(block, PORTRAIT_W));
    children.push(new Paragraph({ spacing: { before: 0, after: 120 }, children: [] }));
    continue;
  }

  // Bullet list
  if (/^- /.test(line)) {
    while (i < lines.length && (/^- /.test(lines[i]) || /^  \S/.test(lines[i]) || (!lines[i].trim() && /^- /.test(lines[i + 1] || '')))) {
      if (!lines[i].trim()) { i++; continue; }
      let text = lines[i].replace(/^- /, ''); i++;
      while (i < lines.length && /^  \S/.test(lines[i])) text += ' ' + lines[i++].trim();
      children.push(new Paragraph({ numbering: { reference: 'bullets', level: 0 }, spacing: { after: 80 }, children: runs(text) }));
    }
    continue;
  }

  // Numbered list
  if (/^\d+\. /.test(line)) {
    listInstance++;
    while (i < lines.length && (/^\d+\. /.test(lines[i]) || /^ {3,4}\S/.test(lines[i]) || (!lines[i].trim() && /^\d+\. /.test(lines[i + 1] || '')))) {
      if (!lines[i].trim()) { i++; continue; }
      let text = lines[i].replace(/^\d+\.\s+/, ''); i++;
      while (i < lines.length && /^ {3,4}\S/.test(lines[i])) text += ' ' + lines[i++].trim();
      children.push(new Paragraph({ numbering: { reference: 'numbers', level: 0, instance: listInstance }, spacing: { after: 60 }, children: runs(text) }));
    }
    continue;
  }

  // Paragraph (joined lines)
  let text = line.trim(); i++;
  while (i < lines.length && lines[i].trim() && !/^(#|\||- |\d+\. |```|\*Exhibit)/.test(lines[i])) text += ' ' + lines[i++].trim();
  const boldOnly = /^\*\*[^*]+\*\*$/.test(text);
  children.push(new Paragraph({ spacing: { before: boldOnly ? 160 : 0, after: boldOnly ? 60 : 140 }, keepNext: boldOnly || undefined, children: runs(text) }));
}
flushSection(portrait);

const heading = (size, color, before, after) => ({ run: { font: FONT, size, bold: true, color }, paragraph: { spacing: { before, after }, keepNext: true } });
const doc = new Document({
  creator: 'Mostafa Ammar Abdelazim',
  title: 'Zoovita: Software Requirements Specification',
  styles: {
    default: { document: { run: { font: FONT, size: 22, color: INK }, paragraph: { spacing: { line: 276, lineRule: LineRuleType.AUTO } } } },
    paragraphStyles: [
      { id: 'Title', name: 'Title', basedOn: 'Normal', next: 'Normal', run: { font: FONT, size: 56, bold: true, color: TEAL }, paragraph: { spacing: { before: 0, after: 200, line: 240, lineRule: LineRuleType.AUTO } } },
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, ...heading(36, TEAL, 0, 240), paragraph: { spacing: { before: 0, after: 240 }, keepNext: true, outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 28, bold: true, color: TEAL }, paragraph: { spacing: { before: 320, after: 140 }, keepNext: true, outlineLevel: 1 } },
      { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 24, bold: true, color: '12584F' }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 2 } },
      { id: 'Heading4', name: 'Heading 4', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 23, bold: true, color: 'A33424' }, paragraph: { spacing: { before: 320, after: 120 }, keepNext: true, outlineLevel: 3 } },
    ],
  },
  numbering: {
    config: [
      { reference: 'bullets', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
      { reference: 'numbers', levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] },
    ],
  },
  sections,
});

Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(outPath, buf); console.log('written', outPath, buf.length, 'bytes; figures used', figIndex); });
