// node tools/dev/ship/dump.mjs out.json : level 2 layout as json for the Python scripts
import fs from 'fs'; import { layout } from '../../../src/level/ship/layout.js'; fs.writeFileSync(process.argv[2], JSON.stringify(layout));
