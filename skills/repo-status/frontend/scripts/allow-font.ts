// Secret scanners read the base64 font as a random credential. Mark those lines, which the
// CSS minifier would do to any comment written in the source.
const file = new URL('../../templates/index.html', import.meta.url);
const html = await Bun.file(file).text();
await Bun.write(file, html.replaceAll('@font-face{', '@font-face{/* pragma: allowlist secret */'));
