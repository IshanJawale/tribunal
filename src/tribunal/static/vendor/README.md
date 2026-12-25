`three.min.js` is built from [three](https://www.npmjs.com/package/three) 0.188.0, and holds
only what `three.entry.js` lists. To rebuild it after changing the list:

```
npm install three@0.188.0
npx esbuild@0.25 three.entry.js --bundle --minify --format=esm --outfile=three.min.js
```
