"""Audit saved sitemap coverage only; no network and no claim of whole-site completeness."""
import collections,hashlib,json,xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse
P=Path(__file__).resolve().parent
urls=json.loads((P/'sitemap-urls.json').read_text());unique=set(urls)
xml=[n.text for n in ET.fromstring((P/'raw/sitemap.xml').read_bytes()).findall('{*}url/{*}loc')];assert set(xml)==unique
cases=json.loads((P/'case-studies.json').read_text())['records'];attempted={r['source_url'] for r in cases}
def group(u):
    path=urlparse(u).path.strip('/');bits=path.split('/')
    if path.startswith('https:'):return 'malformed_embedded_external_url'
    if len(bits)==1:return 'root_or_single_segment'
    return bits[0]
remaining=sorted(unique-attempted);groups=collections.Counter(group(u) for u in unique)
blogs=sorted(u for u in unique if urlparse(u).path.startswith('/blog/'))
status=collections.Counter(r['collection_status'] for r in cases)
blog_result=json.loads((P/'blog-resources.json').read_text()).get('coverage') if (P/'blog-resources.json').exists() else None
out={'audit_basis':'Saved public sitemap and local collection records, not fresh verification of the live entire website.','sitemap':{'url_entries':len(urls),'unique_urls':len(unique),'duplicate_entries':len(urls)-len(unique),'raw_xml_sha256':hashlib.sha256((P/'raw/sitemap.xml').read_bytes()).hexdigest(),'groups':dict(sorted(groups.items()))},'written_case_collection':{'collector_filter':'HTTPS www.starterstory.com path starts with /stories/; collect_cases.py line 318','inventoried_story_urls':sum(urlparse(u).path.startswith('/stories/') for u in unique),'attempted_story_urls':len(attempted),'statuses':dict(status),'collected_article_bodies':status['collected'],'non_collected_story_pages':len(cases)-status['collected'],'unattempted_story_urls':len({u for u in unique if urlparse(u).path.startswith('/stories/')}-attempted)},'excluded_from_written_case_collection':{'sitemap_urls':len(remaining),'groups':dict(sorted(collections.Counter(group(u) for u in remaining).items())),'blog_articles':len(blogs),'blog_index_included_separately':'https://www.starterstory.com/blog' in unique,'root_level_breakdown_suffix_pages':sum(group(u)=='root_or_single_segment' and urlparse(u).path.endswith('-breakdown') for u in unique),'blog_urls':blogs},'separate_blog_resource_collection':blog_result,'complete_main_website_coverage':False,'limits':['Collection covers the saved /stories inventory, not every website section or current member directory.','Other URL shapes may include articles, business profiles, idea pages, tool pages and aliases; they were not retrieved or content-classified by the written-case collector.','Malformed embedded external URLs are counted as sitemap defects, not assumed valid missing founder cases.','Blog resources remain separate from founder-business case records.']}
blog_urls_checked={r['url'] for r in json.loads((P/'blog-resources.json').read_text())['records']} if (P/'blog-resources.json').exists() else set()
out['combined_archive_coverage']={'sitemap_urls_with_case_or_blog_record':len(attempted|blog_urls_checked),'sitemap_urls_without_case_or_blog_record':len(unique-attempted-blog_urls_checked),'collected_article_bodies':status['collected']+(blog_result or {}).get('collected',0),'note':'Records include checked nonarticle /stories pages. This count does not include ad hoc browser inspection outside the two systematic archives.'}
(P/'website-coverage-audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
(P/'website-uncollected-url-inventory.json').write_text(json.dumps({'scope':'URLs outside the original /stories collection; later blog resource results are separately reported.','records':[{'url':u,'path_group':group(u),'status':'not_in_written_case_collection'} for u in remaining]},ensure_ascii=False,indent=2))
print(json.dumps({'sitemap_unique':len(unique),'stories_attempted':len(attempted),'written_bodies':status['collected'],'excluded_from_case_collection':len(remaining),'blog_article_urls':len(blogs)}))
