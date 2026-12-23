// node tools/dev/level/dump_layout.mjs out.json : layout as json for the Python/Blender scripts
import fs from 'fs'; import { layout } from '../../../src/level/layout.js'; fs.writeFileSync(process.argv[2], JSON.stringify(layout));
