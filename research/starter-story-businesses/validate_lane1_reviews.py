"""Offline provenance validation for this lane's manually authored reviews."""
import json,copy,sys,pathlib,datetime
P=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P))
import review_archive
assigned=set()
for name in ['written-review-root-assignment.json','written-review-root-assignment-2.json','written-review-root-assignment-3.json','written-review-lane1-root-handoff-4.json']:
 assigned.update(r['slug'] for r in json.loads((P/name).read_text())['records'] if r.get('original_lane')==1)
q=[r for r in json.loads((P/'written-review-queue-1.json').read_text())['records'] if r['priority']=='software_candidate' and r['slug'] not in assigned]
drafts=[]
for f in sorted(P.glob('lane1-drafts-*.json')):drafts.extend(json.loads(f.read_text()))
issues=[];metrics=tools=words=0;seen=set()
for d in drafts:
 slug=d['slug']
 try:
  assert slug not in assigned, 'root-assigned source'
  assert slug not in seen, 'duplicate'
  seen.add(slug)
  b=review_archive.bind(copy.deepcopy(d)); saved=json.loads((P/'written-reviews'/f'{slug}.json').read_text())
  for key in ['content_sha256','reported_metrics','tech_stack_review','acquisition','build','description','business_name','business_domain']:
   assert b[key]==saved[key],key+' mismatch'
  assert saved['review_status']=='assistant_read_full_source'
  src=json.loads((P/'case-records'/f'{slug}.json').read_text());words+=src['word_count']
  metrics+=len(saved['reported_metrics']);tools+=len(saved['tech_stack_review']['tools'])
 except Exception as e:issues.append({'slug':slug,'error':str(e)})
remaining=[r['slug'] for r in q if not (P/'written-reviews'/(r['slug']+'.json')).exists()]
out={'validated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'lane_scope_count':len(q),'completed_own_reviews':len(drafts),'source_words_reviewed':words,'metric_references':metrics,'tool_references':tools,'issues':issues,'issue_count':len(issues),'remaining_count':len(remaining),'next_slug':remaining[0] if remaining else None,'completed_slugs':[d['slug'] for d in drafts],'remaining_slugs':remaining,'validation_scope':'Offline raw-text hash and exact source-reference binding, saved-record comparison and assignment isolation. Full-source reading is assistant work; these checks do not independently prove semantic correctness.'}
f=P/'lane1-review-validation.json';tmp=f.with_suffix('.tmp');tmp.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');tmp.replace(f)
print(json.dumps({k:v for k,v in out.items() if k not in ['completed_slugs','remaining_slugs','validation_scope']}))
if issues:sys.exit(1)
