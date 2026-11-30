import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import { normalize, offlineCalculate } from "../src/offline.mjs";
const graph=JSON.parse(fs.readFileSync(new URL("../../data/fixtures/demo.json",import.meta.url)));
const stops=["A","B","C"].map(name=>({name,lat:graph.nodes[name][0],lon:graph.nodes[name][1],address:""}));
test("offline normalization rejects weights outside the supported range",()=>{
  assert.deepEqual(normalize([20,30,40,10]),[.2,.3,.4,.1]);
  for(const bad of [[0,0,0,0],[-1,20,30,40],[0,0,0,101],[1,1,1]])assert.throws(()=>normalize(bad));
});
test("the selected criterion changes the training route",()=>{
  const a=offlineCalculate({points:stops,weights:[100,0,0,0],profile:"short"},graph);
  const b=offlineCalculate({points:stops,weights:[0,100,0,0],profile:"fast"},graph);
  assert.ok(a.demo&&b.demo);
  assert.ok(a.variants[0].km<b.variants[0].km);
  assert.ok(a.variants[0].minutes>b.variants[0].minutes);
  assert.notDeepEqual(a.variants[0].shape,b.variants[0].shape);
  assert.equal(b.variants[0].legs.length,2);
});
test("candidates are distinct, ranked and limited",()=>{
  const result=offlineCalculate({points:stops,weights:[25,40,25,10],profile:"volunteer"},graph);
  assert.ok(result.variants.length>1&&result.variants.length<=4);
  assert.ok(result.variants[0].recommended);
  assert.equal(result.variants[0].delta_km,0);
  assert.equal(new Set(result.variants.map(v=>JSON.stringify(v.shape))).size,result.variants.length);
  assert.ok(result.variants.every(v=>v.cost>=result.variants[0].cost));
});
