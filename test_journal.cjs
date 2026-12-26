const assert = require("node:assert/strict");
const {renderToStaticMarkup} = require("react-dom/server");
const React = require("react");
const js = require("esbuild").buildSync({
  entryPoints:["Journal.tsx"],write:false,format:"cjs"
}).outputFiles[0].text;
const mod = {};
new Function("module","require",js)(mod,require);
const post = {job:"a",platform:"Shorts",hook:"Lesson",views:500,watch:10,fans:"2"};
const rows = [post,{...post,job:"b",fans:"",watch:20},{...post,platform:"Reels",watch:100},
  {job:"a",topic:"Trading"},{job:"b",topic:"Trading"}];
global.localStorage = {getItem:()=>JSON.stringify(rows.map((r,id)=>({...r,id})))};
function render(){
  return renderToStaticMarkup(React.createElement(mod.exports.default,{job:"a",clip:{start:12}}));
}
assert.match(render(),/15.0s mean watch time per post · 4.00 follows per 1,000 views/);
assert.match(render(),/Next practice · Review the entry/);
rows.length=0;
assert.match(render(),/No results yet/);
