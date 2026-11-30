// Run `npm ci && npm run build` here only when maintaining the bundled viewer.
const path = require('node:path');
require('esbuild').build({
  entryPoints:[path.join(__dirname,'viewer.js')], outfile:path.resolve(__dirname,'../../assets/companion/model/viewer.bundle.js'),
  bundle:true, format:'iife', target:'es2020', minify:true, legalComments:'eof',
  nodePaths:[path.resolve(path.dirname(require.resolve('three')),'../..')],
  plugins:[require('./embedded-images.cjs')],
}).catch(e => {console.error(e);process.exitCode=1;});
