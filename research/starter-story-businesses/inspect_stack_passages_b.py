import json,re,sys
from pathlib import Path
p=Path(__file__).parent
rows=json.loads((p/'video-case-analysis.json').read_text())['records']
pat=re.compile(r"trello|99.?design|reedsy|rezy|ingram|angel.?list|syndicate|amazon|kindle|gpt.?3|photoshop|illustrator|zoom|premiere|discord|salesforce|pipedrive|calendly|tech.?stack|tools (?:and|or)|what (?:tools|software|languages)|(?:I|we) use|(?:I|we) used|built (?:on|with|using)|host(?:ing|ed)|database|stripe|firebase|supabase|superbase|render|vercel|cloudflare|cloudfare|aws|node.?js|next.?js|react|flutter|bubble|webflow|framer|figma|notion|airtable|cursor|claude|chat.?gpt|open.?ai|posthog|postmark|revenue.?cat|superwall|mailchimp|convertkit|kit.com|mixpanel|amplitude|analytics|twilio|zapier|make.com|hubspot|slack|clickup|loom|camtasia|selenium|puppeteer|svelte|postgres|mongodb|docker|python|django|laravel|php|shopify|wordpress|ahrefs|semrush|capcut|canva|xcode|swift|kotlin|java(?:script)?|typescript",re.I)
for index in range(int(sys.argv[1]),int(sys.argv[2])):
 r=rows[index];s=json.loads((p/'transcripts'/(r['video_id']+'.json')).read_text());t=s['text'];ranges=[]
 for m in pat.finditer(t):
  a=max(0,m.start()-150);b=min(len(t),m.end()+280)
  if ranges and a<=ranges[-1][1]+80:ranges[-1][1]=max(b,ranges[-1][1])
  else:ranges.append([a,b])
 print('\nINDEX',index,r['video_id'],r.get('business_name'));print('BUILD',r.get('build',{}).get('summary'))
 for a,b in ranges:print(f'[{a}:{b}]',t[a:b])
