// One reproducible, offline build for both archived web releases.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const root = __dirname;
const text = file => fs.readFileSync(path.join(root, file), 'utf8');
const base64 = file => fs.readFileSync(path.join(root, 'assets', file)).toString('base64');
const source = file => text('src/' + file);
const vendor = file => text('vendor/three/' + file);

function libraries() {
  // Adapt the pinned r160 modules to one classic script for local file use.
  const moduleText = name => vendor('examples/jsm/' + name + '.js')
    .replace(/import\s*\{([^}]*)\}\s*from 'three';/g, 'const {$1}=THREE;')
    .replace(/import \{ toTrianglesDrawMode \}.*;/, '')
    .replace(/export\s*\{[^}]*\};?/g, '');
  const utils = moduleText('utils/BufferGeometryUtils').replaceAll('export function', 'function');
  return vendor('build/three.min.js') + '\n/*' + vendor('LICENSE') + '*/\n'
    + moduleText('libs/meshopt_decoder.module')
    + '\nconst toTrianglesDrawMode=(()=>{' + utils + ';return toTrianglesDrawMode})();'
    + 'const GLTFLoader=(()=>{' + moduleText('loaders/GLTFLoader') + ';return GLTFLoader})();';
}

function game(v6) {
  const assets = {
    audio: base64('sfx/engine.wav'),
    m4: base64('models/m4.glb'),
    concept: base64('models/concept-web.glb'),
    skid: base64('sfx/skid.wav')
  };
  if (v6) assets.air = base64('sfx/air6.wav');
  for (const name of ['beijing', 'sanya', 'pass', 'trees', 'road']) {
    assets[name] = 'data:image/png;base64,' + base64('images/' + name + '.png');
  }
  const modules = [
    'tracks', 'routes5',
    ...(v6 ? ['runway6', 'world6', 'road6'] : ['world', 'road']),
    'boulevard', 'beijing', 'east', 'coast', 'pass', 'hdcars', 'cars',
    v6 ? 'physics6' : 'physics5', 'skids',
    ...(v6 ? ['graphics6', 'game6'] : ['graphics', 'game'])
  ];
  const code = modules.map(name => source(name + '.js')).join('\n;\n');
  new Function(code); // Validate syntax without executing browser code.
  return "'use strict';const ASSETS=" + JSON.stringify(assets) + ';\n' + code
    + '\n/*\nEnvironmental artwork prompts • built-in ImageGen\n' + text('assets/prompts.txt') + '\n*/';
}

function assemble(version) {
  const v6 = version === '6';
  const script = code => code.replace(/<\/script/gi, '<\\/script');
  return source(v6 ? 'template6.html' : 'template.html')
    .replace('/*CSS*/', () => source('ui.css') + (v6 ? '\n' + source('v6.css') : ''))
    .replace('/*ENGINE*/', () => script(libraries()))
    .replace('/*GAME*/', () => script(game(v6)));
}

const args = process.argv.slice(2);
const check = args.includes('--check');
if (args.some(arg => !['--check', '5', '6'].includes(arg))) {
  throw new Error('Usage: node build.cjs [--check] [5|6]');
}
const targets = args.filter(arg => arg !== '--check');
for (const version of targets.length ? targets : ['5', '6']) {
  const file = 'Play/Rush-v' + version + '.html';
  const data = Buffer.from(assemble(version), 'utf8');
  if (check) {
    if (!data.equals(fs.readFileSync(path.join(root, file)))) {
      throw new Error(file + ' differs from source. Check the edits and line endings.');
    }
  } else {
    fs.mkdirSync(path.join(root, 'Play'), { recursive: true });
    fs.writeFileSync(path.join(root, file), data);
  }
  console.log(check ? 'Matched' : 'Built', file, data.length, 'bytes');
}
