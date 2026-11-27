import test from 'node:test';import assert from 'node:assert/strict';import {economics} from '../dist/economics.js';
const base={price:30,variableCost:6,churn:5,cpc:1,clickToTrial:10,trialToPaid:20,paybackMonths:3};
test('uses paid customer conversion, contribution, and churn within payback',()=>{const r=economics(base);assert.ok(Math.abs(r.cac-50)<1e-8);assert.ok(Math.abs(r.contributionWithinPayback-(24+22.8+21.66))<1e-8);assert.ok(Math.abs(r.maxCpc-1.3692)<1e-8);assert.equal(r.contributionLtv,480)});
test('does not make zero churn look like infinite certain value',()=>assert.ok(economics({...base,churn:0}).error));
test('rejects impossible inputs and nonfinite numbers',()=>{for(const patch of [{variableCost:40},{trialToPaid:0},{clickToTrial:101},{price:NaN},{cpc:-1}])assert.ok(economics({...base,...patch}).error)});
test('zero contribution is explicitly unprofitable under positive CAC',()=>{const r=economics({...base,variableCost:30});assert.equal(r.maxCpc,0);assert.ok(r.headroom<0)});
