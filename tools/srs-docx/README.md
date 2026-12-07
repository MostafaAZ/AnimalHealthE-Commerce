# SRS to Word

Rebuilds `docs/srs/Zoovita_SRS.docx` from `docs/srs/SRS.md`.

```bash
npm install docx mermaid@11 playwright   # once, in this folder
node render_mermaid.js ../../docs/srs/SRS.md ./figures
node md2docx.js ../../docs/srs/SRS.md ./figures ../../docs/srs/Zoovita_SRS.docx
```
