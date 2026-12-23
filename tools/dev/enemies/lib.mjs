import fs from 'fs';
export const load = page => page.addScriptTag({ path: 'tools/dev/enemies/studio.js' });
export const save = (name, url) => { fs.mkdirSync('shots', { recursive: true }); fs.writeFileSync(`shots/enemy_${name}.png`, Buffer.from(url.split(',')[1], 'base64')); console.log('saved', name); };
