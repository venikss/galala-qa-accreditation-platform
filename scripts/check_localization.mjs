/** Guard new interface copy and immutable framework presentation translations. */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
const require = createRequire(new URL('../frontend/package.json', import.meta.url));
const ts = require('typescript');
const root = new URL('../', import.meta.url);
const arabic = JSON.parse(fs.readFileSync(new URL('frontend/src/i18n/ui.ar.json',root)));
const frameworkEnglish = JSON.parse(fs.readFileSync(new URL('frontend/src/i18n/framework.en.json',root)));
const missing = new Set();
function files(directory) { return fs.readdirSync(directory,{withFileTypes:true}).flatMap(entry=>entry.isDirectory()?files(path.join(directory,entry.name)):[path.join(directory,entry.name)]); }
for (const file of files(fileURLToPath(new URL('frontend/src',root))).filter(file=>/\.tsx?$/.test(file)&&!file.includes('/tests/')&&!file.includes('/i18n/'))) {
  const source = ts.createSourceFile(file,fs.readFileSync(file,'utf8'),ts.ScriptTarget.Latest,true,file.endsWith('.tsx')?ts.ScriptKind.TSX:ts.ScriptKind.TS);
  function check(node) {
    if (ts.isCallExpression(node)&&['uiText','label'].includes(node.expression.getText(source))) {
      const argument=node.arguments[0];
      function checkCopy(value) {
        if (!value) return;
        if (ts.isStringLiteral(value)&&!(value.text in arabic)) missing.add(`${path.relative(new URL('.',root).pathname,file)}: ${value.text}`);
        if (ts.isConditionalExpression(value)) { checkCopy(value.whenTrue); checkCopy(value.whenFalse); }
      }
      checkCopy(argument);
    }
    if (ts.isJsxText(node)&&/[A-Za-z\u0600-\u06ff]/.test(node.text)) missing.add(`${path.relative(new URL('.',root).pathname,file)}: untranslated JSX text: ${node.text.trim()}`);
    // Schema-driven fields are rendered through shared localized form controls.
    if (ts.isPropertyAssignment(node)&&node.name.getText(source)==='label'&&ts.isStringLiteral(node.initializer)) {
      const text=node.initializer.text;
      if (/[A-Za-z]/.test(text)&&!(text in arabic)&&!/^([A-D][+]?|[A-D]\d+|\d+)$/i.test(text)) missing.add(`${path.relative(new URL('.',root).pathname,file)}: field label: ${text}`);
    }
    ts.forEachChild(node,check);
  }
  check(source);
}
for (const name of ['program','institutional']) {
  const framework=JSON.parse(fs.readFileSync(new URL(`frameworks/${name}-accreditation-2025.json`,root)));
  for (const standard of framework.standards) for (const indicator of standard.indicators) {
    const messages=[indicator.titleEn,...indicator.guidanceEn,...indicator.requirements.map(item=>item.labelEn)];
    for (const text of messages) if (/\p{Script=Arabic}/u.test(text)&&!frameworkEnglish[text]) missing.add(`Framework English translation: ${text}`);
  }
}
if (missing.size) { console.error([...missing].join('\n')); process.exitCode=1; }
else console.log('Localization coverage is current: UI copy, schema field labels and both framework editions.');
