const esbuild = require('esbuild'); const path = require('path');
const app = path.join(__dirname, '..', 'application', 'src');
esbuild.build({
  entryPoints: [path.join(app, 'screens/ContactScreen.js')], bundle: true, platform: 'node', format: 'cjs',
  outfile: path.join(__dirname, 'out.cjs'), loader: {'.js': 'jsx'}, jsx: 'automatic', logLevel: 'error',
  external: ['react','react/jsx-runtime'],
  plugins: [{name: 'isolate', setup(b) {
    b.onResolve({filter: /^react-native$/}, () => ({path: path.join(__dirname, 'rn-stub.js')}));
    b.onResolve({filter: /^react-native-safe-area-context$/}, () => ({path: path.join(__dirname, 'safe-stub.js')}));
    b.onResolve({filter: /services\/interests$/}, () => ({path: path.join(__dirname, 'interests-mock.js')}));
  }}],
}).then(() => console.log('bundled with stubs'));
