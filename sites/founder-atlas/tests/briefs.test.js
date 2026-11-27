import test from 'node:test';
import assert from 'node:assert/strict';
import {renderOverview,renderCompactStack} from '../dist/briefs.js';

test('overview keeps financial periods distinct and the journey separate from transcripts',()=>{
 const html=renderOverview({headline:'A small app',coverage:'reviewed',reviewed_source_count:1,sections:[{key:'outcomes',label:'Reported money',items:[{text:'USD 14,000 MRR'},{text:'USD 22,000 over 28 days'}]}],journey:[{stage:'growth',label:'First customers',text:'Ten customers from a niche forum.'}],assessments:[]});
 assert.match(html,/USD 14,000 MRR/);assert.match(html,/USD 22,000 over 28 days/);assert.match(html,/Ten customers from a niche forum/);assert.doesNotMatch(html,/Loading saved transcript/);
});
test('overview escapes source text and rejects executable source links',()=>{
 const html=renderOverview({headline:'<img onerror=alert(1)>',coverage:'reviewed',sections:[{key:'customer',label:'Who buys',items:[{text:'<script>x</script>',source_url:'javascript:alert(1)'}]}],assessments:[]});
 assert.doesNotMatch(html,/<script>|<img |href="javascript:/);assert.match(html,/&lt;script&gt;/);
});
test('compact stack preserves former and planned status when details are collapsed',()=>{
 const html=renderCompactStack([{name:'Prior tool',role:'Hosting',status:'former'},{name:'Future tool',role:'Hosting',status:'planned'}]);
 assert.match(html,/<summary>Prior tool <small>Previously used/);assert.match(html,/<summary>Future tool <small>Planned/);
});
test('short clip overview does not repeat the same takeaway as a full founder journey',()=>{
 const takeaway='A portfolio of eight small apps.';
 const html=renderOverview({headline:takeaway,coverage:'short_review',sections:[{key:'product',label:'What it does',items:[{text:takeaway}]}],journey:[{stage:'starting_point',label:'What happened',text:takeaway}],assessments:[]});
 assert.equal(html.split(takeaway).length-1,1);assert.doesNotMatch(html,/How it got here/);
});
