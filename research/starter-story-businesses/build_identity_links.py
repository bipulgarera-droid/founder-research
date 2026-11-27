"""Build manually adjudicated cross-source identities, without network or fuzzy merging.

Only the explicitly reviewed pairs below can become links. New videos remain
unresolved. Source hashes are pinned so changed text requires another identity review.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
WRITTEN = {r['id']: r for r in json.loads((ROOT/'case-studies.json').read_text())['records']}
VIDEOS = {r['video_id']: r for r in json.loads((ROOT/'video-case-analysis.json').read_text())['records']}
REGULAR_CATALOGUE_INDEX = {r['id']:i for i,r in enumerate(json.loads((ROOT/'raw/youtube-catalogue.json').read_text())['entries'])}

# This is an allowlist established by reading the identity passages on both sides.
PAIRS = [
 ('pwvnH9S4j60','story-excel-exercises-fun-hands-on-excel-practice-problems','Excel Exercises','Jake Shimota',
  'Named product and matching founder given name; both sources describe interactive browser-based Excel practice. The video explicitly mentions discovering the business in Starter Story’s case-study database.',
  [('my name is Jake','The speaker identifies himself as Jake.'),('Excel Exercises','The interviewer names Excel Exercises and refers to its written Starter Story case study.')],
  'My name is Jake Shimota','Jake Shimota identifies ExcelExercises.com as his interactive Excel-training business.'),
 ('RSlhgyAXsBI','story-liinks-supercharge-your-link-in-bio','Liinks','Charlie Clark',
  'Exact full founder name plus the same link-in-bio website-builder product. The video caption spelling Links is resolved to the written business spelling Liinks; the correction is not based on name similarity alone.',
  [('my name is Charlie Clark','Charlie Clark identifies himself as founder of the link-in-bio and website-builder product captioned Links.')],
  'My name is Charlie Clark','Charlie Clark identifies himself as solo founder of Liinks, a link-in-bio mini-site builder.'),
 ('BA_fC95p43c','story-fastlane-create-winning-short-form-content-in-seconds','Fastlane','Gaurav',
  'Exact product name and matching founder given name, reinforced by the same AI short-form marketing workflow for solo builders.',
  [('My name is Gaurav','Gaurav identifies Fastlane as his AI short-form marketing tool for solo builders.')],
  "I'm Gaurav",'Gaurav identifies himself as co-founder of Fastlane, an AI short-form content engine.'),
 ('2_lpZ503ZGg','story-live-tourney','Live Tourney','Matt Robinson',
  'Matching founder given name and the same named golf-tournament SaaS. Caption spelling Live Turney is resolved using the written product name and matching function, not by fuzzy matching alone.',
  [('owner of Live Turney','The interviewer identifies the guest as owner of the golf-course tournament SaaS captioned Live Turney.'),('So Matt has been facing','The same guest is named Matt later in the episode.')],
  'My name is Matt Robinson','Matt Robinson identifies himself as founder of Live Tourney, golf-tournament management and live-scoring SaaS.'),
 ('vbEKEWtnndU','story-pep-ai-stay-on-track-with-your-peptides','Pep AI','Cedric Roberge',
  'Same product name with spacing normalized and matching founder given name; both describe a peptide-protocol tracking app built by a college student.',
  [('my name is Cedric','Cedric identifies himself as the college student who built the app captioned Pepai.')],
  "I'm Cedric Roberge",'Cedric Roberge identifies himself as a college student and founder of Pep AI, a peptide-protocol tracking app.'),
 ('LKARRA0MvY4','story-lancer','Lancer','Ivan Nedelkovski',
  'Exact product name and founder given name in the opening, plus the same Upwork job-discovery, qualification and bidding workflow. Later inconsistent caption versions of Ivan do not replace the clear opening.',
  [('My name is Ivan','The opening names Ivan as the builder of Lancer.'),('an AI agent that automates the job discovery','The product automates discovery, qualification and bidding on Upwork.')],
  "I'm Ivan Nedelkovski",'Ivan Nedelkovski identifies himself as co-founder of Lancer, which automates Upwork job discovery, qualification and bidding.'),
 ('4KfFB-dh71Y','story-followbuddy-track-instagram-unfollowers-instantly-securely','FollowBuddy','Ben',
  'Same named Instagram-unfollower tool and matching founder given name. Spacing differs between Follow Buddy captions and FollowBuddy in the written source.',
  [('This is Ben','The episode introduces the founder as Ben.'),('called Follow Buddy','The founder identifies the Instagram unfollower tool as Follow Buddy.')],
  'My name is Ben','Ben identifies FollowBuddy as the Instagram unfollower-tracking app he built.'),
 ('axH1e2cZSrw','story-kayelleapps-com','Harpagia','Ken Law',
  'Exact Harpagia name occurs later in the captions, alongside founder Ken and the same idle RPG. The written page is titled for Kayelle Apps but explicitly centers on its game Harpagia.',
  [('my name is Ken','The game’s builder identifies himself as Ken.'),('Harpagia is a textbased','The founder describes Harpagia as a text-based idle RPG.')],
  'I’m Ken','Ken identifies himself as the developer behind Kayelle Apps and explicitly names Harpagia as the game being developed.'),
 ('qIlX7cQ2UdU','story-duck','DuckMath','Maddox Schmidlkofer',
  'Exact website duckmath.org is stated in the transcript and listed as the written business website. The matching DuckMath product and founder given name independently support the link; the written source supplies the surname spelling.',
  [('This website is duckmath.org','The founder explicitly identifies the business website as duckmath.org.'),('This is Maddox','The founder is introduced as Maddox.')],
  'My name is Maddox Schmidlkofer','Maddox Schmidlkofer identifies himself as founder of DuckMath, an unblocked browser-game platform.'),
 ('9sJ2R0rM3CA','story-we-quit-our-jobs-and-now-we-make-1-2m-year-developing-wordpress-woocommerce-plugins','Barn2 Plugins','Katie Keith',
  'Exact full founder name, the named Barn2 business and matching WordPress plugin portfolio. Both sources name Document Library Pro, reinforcing that this is the same company rather than an unrelated portfolio.',
  [('My name is Katie Keith','Katie Keith identifies herself as builder of the software-product company.'),("doing at Barn 2",'The interviewer names the company Barn 2.'),('document library pro','The portfolio includes Document Library Pro, also named in the written case.')],
  'Katie from Barn2 Plugins','Katie identifies Barn2 Plugins as the WordPress and WooCommerce software company, including Document Library Pro.'),
 ('Adl5_lJfkEE','story-sitegpt','SiteGPT','Bhanu Teja Pachipulusu',
  'Same SiteGPT website-trained chatbot, phonetic founder caption Banu/Bhanu, and the same founder’s preceding Notion-blogging product Feather. The two named products and matching transition into SiteGPT resolve the caption spelling; this is not a generic similar-name match.',
  [('My name is Banu','The founder identifies himself with the caption spelling Banu and names his product Site GPT.'),("It's called Feather",'The founder identifies his preceding SaaS as Feather and describes building SiteGPT after the AI wave in early 2023.')],
  'I am Bhanu Teja','Bhanu Teja identifies himself as founder of SiteGPT, a chatbot trained on website content.'),
 ('k2jecxFu2as','story-audiopen','AudioPen','Louis Pereira',
  'Same AudioPen voice-note transformation product and founder name Louis, despite other caption passages saying Lewis. Both identify a part-time builder and the distinctive twelve-hour initial build; the written source supplies the surname.',
  [('I built Audio Pen','The founder identifies the product as Audio Pen and describes its initial twelve-hour build.'),('Louis story is amazing','Later narration explicitly uses the spelling Louis for the same founder.')],
  'I’m Louis','Louis identifies himself as the part-time founder of AudioPen, which transcribes and transforms voice notes.'),
 ('88BbTpbWVpY','story-yadaphone','Yadaphone','Denis Iurchak',
  'Manually resolved caption variants Yaphone/Yadafhone/Yataphone to Yadaphone using the matching founder name Denis/Dennis, the same browser-based international-calling product, and the distinctive weekend build after the Skype shutdown announcement. Both sources describe the same seven-month customer snapshot; financial claims remain separately dated.',
  [('my name is Dennis','The founder identifies himself with the caption spelling Dennis and names his international-calling app.'),('Yadafhone users','The captions include the close product spelling Yadafhone in the same interview.'),('cheap international calls right in browser','The founder describes browser-based international calls, matching the written product.')],
  "It's called Yadaphone",'The written source names Yadaphone as the browser-based international-calling alternative launched after the Skype shutdown announcement.'),
 ('NvtsM8Nk72c','story-how-i-built-an-airtable-plugin-will-lets-users-visualize-and-manage-their-data-better-60k-year','Data Fetcher','Andy Cloke',
  'Exact Data Fetcher product name, same Andy Cloke/Cloak founder identity with a phonetic caption spelling, and the same Airtable API-import extension. The written source establishes the surname spelling and canonical website.',
  [("I'm Andy Cloak",'The speaker identifies himself as Andy Cloak in captions and founder of Data Fetcher.'),('extension that lets you connect to any other platform','The product is an Airtable extension that imports data from other platforms through APIs.')],
  'My name is Andy Cloke','Andy Cloke identifies himself as founder of Data Fetcher, which imports external data into Airtable.'),
 ('3X4VneEHvig','story-savewise','Savewise','Avneesh Kohli',
  'Same Savewise name and distinctive shopping workflow combining credit-card points, airline miles and stacked online offers. The video’s fragmented OV niche/Ovnish/Anish founder captions resolve to the written Avneesh identity through the matching business and product, not spelling similarity alone.',
  [("a product called Save Wise",'The founder names Save Wise and immediately describes earning credit-card points and airline miles on existing online purchases.'),('This is OV niche','The introduction contains the phonetic founder caption OV niche; other caption passages vary.')],
  "I'm Avneesh",'Avneesh identifies himself as the sole founder/operator of Savewise, which stacks shopping-portal and credit-card offers.'),
 ('ZGwQoRw7mh8','story-ban-unwanted-content-from-your-technology-tech-lockdown','Tech Lockdown','Ben Bozzay',
  'Exact Tech Lockdown product name and founder given name Ben, with the same adult-focused content-policy and DNS-filtering service. The written source supplies the full surname Bozzay for the video caption Ben Boz.',
  [('My name is Ben Boz','Ben identifies himself as the software developer who created Tech Lockdown.'),('content policy which lets you schedule','The product applies a scheduled content policy to websites and apps across connected devices.')],
  'My name is Ben Bozzay','Ben Bozzay identifies himself as founder of Tech Lockdown, an adult-focused internet filtering and content-policy platform.'),
 ('EF3uyvHHBfM','story-bankstatementconverter','Bank Statement Converter','Angus Cheng',
  'Exact Bank Statement Converter product name, founder Angus with a Cheng/Chang phonetic caption variation, and the same PDF-to-transaction-data utility. Written source establishes the surname spelling.',
  [('My name is Angus Chang','The founder identifies himself as Angus Chang in captions.'),('the idea for Bank Statement Converter','The interviewer names the business, whose founder describes extracting bank transactions from PDFs.')],
  'I’m Angus Cheng','Angus Cheng identifies himself as builder of Bank Statement Converter, which extracts transaction data from PDF bank statements.'),
 ('E_sPvPHwpuk','story-chatbase-breakdown','Chatbase','Yasser Elsaid',
  'Exact Chatbase product name and matching Yasser/Yaser founder given name, with the same data-trained chatbot business. The written case explicitly identifies Yasser Elsaid as founder. Its business website is not saved, so business_domain remains unknown.',
  [('this guy named Yasser','The episode introduces the founder as Yasser.'),('this idea for Chatbase','The interviewer names Chatbase, and the founder describes launching a chatbot for users’ data.')],
  'Yasser Elsaid is a software engineer','The written profile explicitly identifies Yasser Elsaid as founder and CEO of Chatbase.'),
 ('HBCwzfFbopE','story-stagetimer-io-11b472c9-5746-4fea-ae5f-8c82cd389346','Stagetimer','Lukas Hermann and Liz',
  'Matching website stagetimer.io, spoken in captions as stage timer.io, plus Lukas Hermann/Lucas Herman and the same shared countdown-timer product. The written interview is by co-founder Liz and explicitly identifies her husband Lukas.',
  [('Lucas Herman','The founder introduces himself with the caption spelling Lucas Herman.'),('the name stage timer.io','The founder explicitly identifies the product website shown in its logo as stage timer.io.')],
  'co-founder of Stagetimer together with my husband Lukas Hermann','Liz identifies herself and Lukas Hermann as Stagetimer co-founders and describes the shared countdown-timer product.'),
 ('npcL7oRZQlI','story-sync2sheets-give-notion-the-superpowers-of-google-sheets','Sync2Sheets','Leandro Zubrezki',
  'Same founder given name Leandro and the same Notion-to-Google-Sheets Workspace add-on. The video’s Synto Sheets/Cto Sheets caption variants are resolved using the written Sync2Sheets name, exact workflow and matching founder.',
  [('My name is Leandro','The founder identifies himself as Leandro.'),('Synto sheets is an add-on','The founder names the app in captions and describes its Sheets sidebar and Notion-database sync.')],
  'My name is Leandro','Leandro identifies himself as founder of Sync2Sheets, a Workspace add-on syncing Notion databases with Google Sheets.'),
 ('tMkpiFIW8Xg','story-boot-dev','Boot.dev','Lane Wagner',
  'Exact website boot.dev, exact full founder name Lane Wagner, and the same interactive backend-programming education product in both saved sources.',
  [('my name is Lane Wagner','Lane Wagner introduces himself as founder of boot.dev.'),('side project called boot.dev','The episode explicitly names the business website boot.dev.')],
  'I’m Lane Wagner','Lane Wagner identifies himself as founder of Boot.dev, an interactive backend-development learning platform.'),
 ('yue9in5oh64','story-sheets-resume','Sheets AI Resume Builder','Colin McIntosh',
  'Same Sheets Resume AI-resume product and full founder name Colin McIntosh, captioned Macintosh. The video explicitly distinguishes this new resume business from his prior Sheets & Giggles bedding company; the link is only to the resume case.',
  [("I'm Colin Macintosh",'Colin introduces himself; the transcript separately distinguishes the resume tool from his bedding company.'),('you launched sheets resume','The interviewer explicitly names the resume business Sheets Resume.')],
  "I'm Colin McIntosh",'Colin McIntosh identifies himself as creator of SheetsResume.com and its AI job-search tools.'),
 ('ZEIPj7QbZeI','story-how-we-hit-3m-annual-revenue-and-grew-our-team','lemlist','Guillaume Moubeche',
  'Same lemlist sales-outreach product and Paris-based founder story. The full phonetic caption Gam/Guam Mubes is manually resolved to the written founder Guillaume Moubeche; the match uses the named product and founder role as well as the name, not an automatic fuzzy comparison.',
  [('this is gam mubes','The episode identifies its central founder with the phonetic caption gam mubes.'),('yesterday I love lemlist','The founder discusses customers of his named lemlist business during a product crisis.')],
  'I’m Guillaume, Co-Founder & CEO at lemlist','Guillaume identifies himself as co-founder and CEO of lemlist, the Paris-based cold-email and sales-automation platform.'),
 ('VfNRd5Rk0cM','story-rootd','Rootd','Ania Wysocka',
  'Same anxiety and panic-attack support app and founder Ania/Anya, with the product name pronounced Rooted in captions. The written Rootd source establishes the spelling and founder surname.',
  [('my name is Anya','Anya identifies herself as founder of the app captioned Rooted for Panic Attack and Anxiety Relief.')],
  'My name is Ania','Ania identifies herself as founder and creator of Rootd, an app for anxiety and panic-attack relief.'),
 ('TCGXT7ySco8','story-screenshotone','ScreenshotOne','Dmytro Krasun',
  'Same screenshot API product and founder Dmytro, rendered phonetically as Demitro in captions. Both identify the developer-built service that turns website URLs into automated screenshots.',
  [('demitro started his journey','The episode introduces the developer founder with the phonetic caption Demitro.'),("screenshot one it's my main focus",'The founder identifies Screenshot One and describes automated screenshots for companies.')],
  'I am Dmytro Krasun','Dmytro Krasun identifies himself as founder of ScreenshotOne, an API that turns website URLs into screenshots.'),
 ('WuzxmeUP6ro','story-notionforms','NoteForms','Julien Nahum',
  'Same Notion-integrated form builder and founder Julien Nahum, captioned Julian Nom. The written source itself uses both NoteForms and NotionForms, supporting the product naming variation.',
  [('Julian Nom started his journey','The episode identifies the founder with the phonetic caption Julian Nom.'),('the story of how you found the idea for note forms','The interviewer explicitly names Note Forms as the Notion form-building business.')],
  'my name is Julien Nahum','Julien Nahum identifies himself as founder of NoteForms, a form-builder integration for Notion; the same introduction also names NotionForms.'),
 ('v-uhjlMg9L0','story-starter-story-breakdown','Starter Story','Pat Walls',
  'Exact full founder name Pat Walls, the explicit starterstory.com website in the video, and the same named founder-interview media business. The written breakdown has no stored business website, so its business-domain field remains null rather than being inferred from the publisher host.',
  [('my name is Pat Walls','The speaker explicitly identifies himself as Pat Walls and says he works on starterstory.com.'),('selling my company, Starter Story','The speaker identifies Starter Story as the company he is considering selling.')],
  'Pat Walls, the founder of Starter Story','The written breakdown explicitly identifies Pat Walls as founder of the Starter Story media business.'),
 ('GFnBp8lMIf4','story-starter-story-breakdown','Starter Story','Pat Walls',
  'The speaker explicitly says his name is Pat and he is the founder of Starter Story. The written business breakdown names Pat Walls as that founder, establishing the same business independently of its publisher host.',
  [("my name is Pat I'm the founder of starter story",'Pat explicitly identifies himself as founder of Starter Story before discussing its operating tools.')],
  'Pat Walls, the founder of Starter Story','The written business breakdown explicitly names Pat Walls as founder of Starter Story.'),
 ('8yCXyCN_NR0','story-stealthgpt-breakdown','StealthGPT','Jozef Gherman',
  'Same StealthGPT text-generation/rewriting product and founder Jozef/Joseph, a phonetic caption variation. The written source explicitly names Jozef Gherman as creator and CEO. No canonical website is saved in the written record.',
  [('hi Joseph thank you','The interviewer addresses the business founder as Joseph.'),('we made uh stealth GPT','The founder names Stealth GPT and describes its AI-text product.')],
  'Jozef Gherman, a self-taught AI engineer','The written profile identifies Jozef Gherman as creator and CEO of StealthGPT.'),
 ('WctFUP4w0sc','story-listkit-breakdown','ListKit','Andre Haykal Jr',
  'Same ListKit cold-outreach lead-list product and full founder Andre Haykal Jr, rendered phonetically as Andre Heckle Jr in captions. The written breakdown supplies the founder spelling; its website field remains unknown.',
  [('my name is Andre Heckle Jr','The founder identifies himself as Andre Heckle Jr in captions and names List Kit as his app.')],
  'Andre Haykal Jr is the Co-Founder & CEO of ListKit','The written profile explicitly names Andre Haykal Jr as ListKit co-founder and CEO.'),
 ('dphK9rh2F5U','story-starting-a-bed-sheet-business-making-600k-in-first-8-months','Sheets & Giggles','Colin McIntosh',
  'Same Sheets & Giggles bedding brand, matching founder given name Colin and explicit business website in the video. This is separate from Colin’s SheetsResume.com software business.',
  [('before the money Colin worked','The episode introduces the bedding-business founder as Colin.'),('CEO of sheets and giggles','The guest identifies himself as founder and CEO of Sheets and Giggles.'),('website sheets giggles.com','The founder explicitly names the bedding company website, transcribed with a space.')],
  'I’m Colin McIntosh','Colin McIntosh identifies himself as founder and CEO of the Sheets & Giggles bedding brand.'),
 ('7pCgbhUWW54','story-swim-university-breakdown','Swim University','Matt Giovanisci',
  'Same Swim University pool-care education business, founder given name Matt and explicit matching swimuniversity.com domain. The written build section states the domain even though structured business_url metadata is missing.',
  [('my name is Matt','The founder introduces himself as Matt and names Swim university.com as his pool and hot-tub education site.')],
  'Matt Giovanisci, the founder of Swim University','The written breakdown explicitly identifies Matt Giovanisci as founder of Swim University.'),
 ('OKl0C3zg0LU','story-thomas-frank','Thomas Frank','Thomas Frank',
  'Exact Thomas Frank creator identity and the same two named Notion templates, Ultimate Brain and Creator’s Companion. The written case and video both cover this template-and-education business, rather than unrelated businesses sharing an owner.',
  [('the main Channel which is just called Thomas Frank','The founder identifies his Thomas Frank channel and the related Notion-teaching business.'),('one is called ultimate brain','The video names Ultimate Brain and then Creator’s Companion as its two premium templates.')],
  'My name is Thomas Frank','Thomas Frank identifies his Notion education/template business, naming Ultimate Brain and Creator’s Companion in the same introduction.'),
 ('7LZ0MTkNr34','story-fin-vs-fin','Fin vs Fin','Alex Goldberg',
  'Same Fin vs Fin name, founder Alex and health-product comparison publishing model. The written introduction explicitly defines Fin vs Fin as a portfolio of review sites, matching the video’s company scope.',
  [("I'm Alex I am the founder",'Alex identifies himself as founder of the health-and-wellness comparison publishing business.'),('you started Finn versus Finn','The interviewer explicitly names the business, captioned Finn versus Finn.')],
  'My name is Alex Goldberg','Alex Goldberg identifies himself as founder of Fin vs Fin and explicitly describes its portfolio of product-review websites.'),
 ('GGxUH6EXF9I', 'story-qalo', 'QALO', 'KC Holiday and Ted Baker', 'The captioned Casey Holiday/Kao identity is resolved to KC Holiday/QALO using both cofounder Ted and the same distinctive silicone wedding-ring business started while working in a Beverly Hills restaurant. The saved written interview explicitly names KC Holiday and Ted Baker; this is not a name-only similarity match.', [('Casey holiday went from working a restaurant to selling over $100 million worth of silicone wedding rings', 'The video identifies Casey Holiday as the founder of the silicone wedding-ring business.'), ('Casey and Ted are excited and they even come up with a name for their brand Kao', 'The video names the two partners Casey and Ted and their brand captioned Kao.')], 'My name is KC Holiday and I am the co-founder of QALO', 'The written interview identifies KC Holiday as co-founder of QALO.'),
 ('IZsQqarWXtY', 'story-excelformulabot', 'Formula Bot (formerly Excel Formula Bot)', 'David Bressler', 'Same Excel/Sheets AI formula tool and founder David Bressler, rendered daveid brusser in captions. The video describes a change from the prior Excel Formula Bot name and the written interview explicitly identifies Excelformulabot. Both recount a paternity-leave build followed by Excel subreddit and InternetIsBeautiful launches. Changed written header metadata says Better Analyst, but no saved prose establishes that later domain transition, so business_domain is withheld.', [("sure daveid brusser built what was called XL for real bot now it's just called for real bot", 'The founder introduces himself with the caption spelling daveid brusser and describes the product name changing.'), ('as I understand you started formula bot while you had a full-time job', 'The interviewer explicitly names Formula Bot.'), ('translates text into formulas with the help of AI', 'The product translates written instructions into spreadsheet formulas using AI.')], 'My name is David Bressler and I am the founder of Excelformulabot', 'The written interview explicitly identifies David Bressler as founder of Excelformulabot.'),
 ('T_wEmB5MapE', 'story-starter-story-breakdown', 'Starter Story', 'Pat Walls', 'Exact founder name Pat Walls and explicit Starter Story name/domain in the first-person founding narrative. The written breakdown independently identifies Pat Walls as founder of the same interview/media business.', [("I'm Pat walls and this is my starter", 'The narrator explicitly identifies himself as Pat Walls.'), ("I'm going to call it starter story and I land the domain starterstory.com", 'Pat explicitly names his business Starter Story and its website starterstory.com.')], 'Pat Walls, the founder of Starter Story', 'The written breakdown explicitly identifies Pat Walls as founder of Starter Story.'),
 ('IuoscQiQQLg', 'story-how-we-launched-new-products-and-scaled-our-advertising', 'Hush Blankets', 'Aaron Spivak', 'Exact full founder name Aaron Spivak, explicit Hush Blankets name, and the same weighted-blanket/cooling-bedding business. The saved written follow-up independently identifies Aaron Spivak as co-founder and names Hush Iced products.', [('this is Aaron Spivak', 'The episode explicitly identifies the founder as Aaron Spivak.'), ('they want to acquire hush blankets', 'The narrator explicitly names the company Hush Blankets.'), ('in 2019 we launched the 1.0 the hush ice', 'The founder names the Hush Ice cooling weighted blanket, corresponding to the written Hush Iced product.')], 'my name is Aaron Spivak and I am the Co-Founder of Hush Blankets', 'The written follow-up explicitly identifies Aaron Spivak as co-founder of Hush Blankets.'),
 ('5C3YCTL-36c', 'story-tabs-chocolate-breakdown', 'Tabs Chocolate', 'Oliver Brocato', 'Exact full founder name Oliver Brocato, exact Tabs Chocolate product name, and the same college-apartment origin and social-video-driven chocolate brand. The written profile has no saved business website, so the domain remains unknown.', [('Oliver brocato started tabs chocolate in his college apartment', 'The episode explicitly names Oliver Brocato, Tabs Chocolate and its college-apartment origin.')], 'Oliver Brocato is a serial entrepreneur who founded Tabs Chocolate', 'The written profile explicitly identifies Oliver Brocato as founder of Tabs Chocolate.'),
 ('dXKzST0FE-A', 'story-design-joy-breakdown', 'Design Joy', 'Brett Williams', 'Same named Design Joy agency, founder given name Brett, solo asynchronous design-subscription model and one-request-at-a-time workflow. This reviewed business_case is scoped to the design agency and its agency metrics; brief side-project discussion is background. The separate broader Brett portfolio episode remains unresolved. The written source supplies the founder surname and has no saved canonical website.', [("all right Brett it's absolutely amazing what you've built", 'The interviewer addresses the founder as Brett.'), ('costs me precisely $176 a month to run design Joy', 'The founder explicitly identifies the business as Design Joy.'), ('basically every client gets a Trello board', 'The founder describes the agency’s asynchronous Trello-based request workflow.')], 'Brett Williams is a senior UX/UI Designer and the CEO and Founder of Design Joy', 'The written profile explicitly identifies Brett Williams as founder of Design Joy.'),
 ('i6kCkGmJc9M', 'story-draft-dev', 'Draft.dev', 'Karl Hughes', 'Exact Draft.dev name/domain spoken with spacing and phonetic Carl/Karl Hughes founder match, reinforced by the same technical-content agency for software-developer marketing. After checking the structured review, its metrics and acquisition entries are agency-specific, so the link is scoped to Draft.dev. The briefly discussed unnamed acquired business and holding-company target are not treated as this agency’s identity or results.', [('my name is Carl Hughes I run draft. deev primarily', 'The founder identifies himself as Carl Hughes in captions and says Draft.dev is his primary business.'), ('what we do there is we create technical content aimed at software Engineers for marketing purposes', 'The founder describes Draft.dev’s technical marketing content for software engineers.')], 'I’m Karl and last year during the pandemic, I started Draft.dev', 'The written follow-up explicitly identifies Karl as founder of Draft.dev, the technical-marketing content agency.'),
]

EXAMINED_VIDEO_IDS = set(['-OPKa8DIzKU', '-VlJIgj6gM4', '0T55DRYqeeA', '0pp4X58q_0s', '0sO2OSN3jZw', '1nfPvJKrYYQ', '2_lpZ503ZGg', '2dfMUtHlQik', '32vqaJa90kw', '3X4VneEHvig', '3eY71OS4MFw', '47QXbPGyzBI', '4BsxnGRbF4k', '4KfFB-dh71Y', '4hMg_CZauJs', '5-G9WHwQMwQ', '5C3YCTL-36c', '5MaPEK-yVVY', '5u9u8yzPEpA', '67zh8_yiPh4', '6iqo7lNR_m0', '7KqlwjBM_tM', '7LZ0MTkNr34', '7pCgbhUWW54', '7vz6b_Ohdl0', '88BbTpbWVpY', '8BtHk-oNlN0', '8kM-JcKpcDs', '8xgnm6SynH4', '8yCXyCN_NR0', '9WWvLj-NqEE', '9pP4qSrt5GU', '9r0qPeSJGog', '9sJ2R0rM3CA', 'Adl5_lJfkEE', 'AoE1yX9ogCM', 'B7b_2LaWOzs', 'BA_fC95p43c', 'BHhg-l9AZpM', 'BNr1JOQdSN0', 'BaWUPamqWlA', 'BeRKQkU5Ceo', 'BskeAo66er0', 'CnE_fLDqa7M', 'CoqAxV6b6j4', 'CwHD6Fg-Mjs', 'D4fkiQfzw_I', 'DPb-M0Vt4uI', 'DV7bBCAABg4', 'DZTApvWzMuY', 'DiRxTfnHTaY', 'DkmStHS8NP0', 'EF3uyvHHBfM', 'EQfZCe3MkTU', 'E_rX4JJrYkY', 'E_sPvPHwpuk', 'Eg93po_DAYo', 'En34iY-rQc0', 'F8i0kkrQ8_o', 'FCGpgPZqmkY', 'Fk2J2U7669o', 'G4nsGvL4Fo0', 'G5cbMnFXcj0', 'GFnBp8lMIf4', 'GGxUH6EXF9I', 'GQ27QVp3SzQ', 'Gv2fzC96Z40', 'HBCwzfFbopE', 'ICTRNFIdZvc', 'IZsQqarWXtY', 'IuoscQiQQLg', 'KcCnqLBhvXY', 'KgS3hbpxTzE', 'Km0FNcBI9CM', 'KpVPST_P4W8', 'LKARRA0MvY4', 'LRX8TWC2hTM', 'LWPN-PAhtLA', 'LYdJ3dfNCVs', 'L_FY6aW9cJ4', 'LrLDsvbdPr0', 'MLAH5OZ5FO8', 'NFWV9wxRuv4', 'NPpky92ZfjA', 'Nnpz1wsTjBI', 'NuYO7DWzlaM', 'NvtsM8Nk72c', 'OKl0C3zg0LU', 'OV09yPLf8BI', 'OoFqTMPW_3E', 'P3RVeg8YCg0', 'P4QodeA_lQ0', 'PIXXEAfo6MY', 'PSx0vcUY-sk', 'PmyXmpkTIdc', 'Q4k8JNYKJT0', 'QXxESN94Y6s', 'R4BS_UiTBPw', 'RPM4ImzcIFc', 'RSlhgyAXsBI', 'RypUD_Fuaqw', 'SJOFUBNHYqU', 'ST2ROUFbdvU', 'T5zMsTw8GWQ', 'TCGXT7ySco8', 'TNZmNIYv050', 'TUN8Y8__QGU', 'T_wEmB5MapE', 'VYT-ip21P08', 'VZ1XspToV1E', 'V_4kiR3R4QU', 'VfNRd5Rk0cM', 'W48emwbUlUE', 'WGVxAmmJUmY', 'WctFUP4w0sc', 'WuzxmeUP6ro', 'X2T92MVx7xs', 'XifgHi9R5Rc', 'YtyJ4reSQY0', 'ZEIPj7QbZeI', 'ZGwQoRw7mh8', '_KaFS4Dxs5k', 'a1EXyJlSx9g', 'aLidq3_FwW0', 'akM6P97_0B8', 'axH1e2cZSrw', 'b5JhfGHafZA', 'bq3-qH-CpYQ', 'd8PdJJcEtE0', 'dWeoSKLt_fc', 'dXKzST0FE-A', 'dphK9rh2F5U', 'e6COsh5wfNA', 'g9J_-5w9Nrs', 'gU9FtZIfb_M', 'gpn1jEoWT4A', 'h9R6ZeNruuI', 'hKqLceTPLWM', 'hYF4fQYlrso', 'hYW9YDwHE20', 'hnxn16HtLIk', 'i6kCkGmJc9M', 'iVy5J7iE-3Q', 'irEi7DVBHdA', 'jjUf7lrb_xQ', 'jpSY4MlWX50', 'k-aEdS28AH0', 'k2jecxFu2as', 'l4WEqPX52Cg', 'lWwZ-fsD8gM', 'laRliIVNZgU', 'loXc0Tyi4R4', 'miEUhwSR2-0', 'mjCa8IFjM2E', 'mr4YV-9MY0Q', 'n7Obxh9-Rc8', 'npcL7oRZQlI', 'nsn94Ad47GY', 'nzVcbrLl9VU', 'orYTlk_BhW8', 'p3xa6mpxvOY', 'plrni3IBEyI', 'ptT0tfzeu8I', 'pvjalHFNM9Q', 'pwvnH9S4j60', 'qIlX7cQ2UdU', 'qeY283nBhIA', 'r4R_Hlw7sbo', 'rCV-TVCnF6Q', 'rGLXc1GmsaI', 'rPguT9z6kRQ', 's9aLA4IOSZE', 'sAr9FWEQZAk', 'spiC5m6AJNs', 'tMkpiFIW8Xg', 'trNGj1BN1GU', 'ty9ZcimL6VE', 'u8sW-NhGfXw', 'uBGbvKScavk', 'uvIcGuN2iO8', 'v-uhjlMg9L0', 'v6IF-lVuvbs', 'vLLBzUZr6-s', 'vbEKEWtnndU', 'vedkm3ZmHIE', 'vw2Yc4Y1PsU', 'w3zxMrwWrt0', 'w8oUlfgvcTI', 'wqN-gjnpns8', 'wvYej-2KWDg', 'x9TUDb4sLE0', 'xEoLsAQFnOY', 'xWnqY2Mav4s', 'xZDofUHbZHA', 'xeUhKuJbeWQ', 'yBjcmMhXSDk', 'yue9in5oh64', 'zPijWd9uk-I', 'zTKYJWAEl78', 'zrsGDDLP7WM'])

WRITTEN_DOMAIN_EVIDENCE = {'story-swim-university-breakdown':'swimuniversity.com'}
WRITTEN_DOMAIN_WITHHELD = {
 'story-excelformulabot': 'The written interview identifies Excelformulabot, but saved header metadata now says Better Analyst at betteranalyst.com. The saved prose does not establish that later domain/name transition. The identity link is to the interview business; no canonical domain is inferred from the changed header.'
}

SPECIAL_UNRESOLVED = {
 'BskeAo66er0': ('unnamed_business', 'The source identifies the founder only as Scott and describes a SaaS video-ad service without naming the agency or its website. Unrelated written founders named Scott do not establish a business match.', []),
 'CnE_fLDqa7M': ('portfolio_scope', 'The video combines Greek House, College Thread, Threadly and Athlete’s Thread under a shared operator. No saved written case establishes the same multi-brand scope; common apparel category would not identify a matching business.', []),
 'v6IF-lVuvbs': ('identity_not_explicit', 'The written Justin Welsh case is a strong candidate with the same LinkedIn/content-course, newsletter-sponsorship and copywriting-email portfolio. However, the video explicitly identifies only Justin and no business name, surname, website or exact product names. Preserved as a candidate under the strict named-business/founder or website criterion; not a forced identity merge.', ['story-justin-welsh', 'story-justin-welsh-59a49f39-2b71-4dd0-8ecf-07ced4f87428']),
 '9pP4qSrt5GU': ('portfolio_scope', 'The episode includes an unnamed freelance practice, unnamed email agency and Copy MBA education. No same-scope written business is established.', []),
 '5MaPEK-yVVY': ('portfolio_scope', 'The episode combines five marketing newsletters and emerging products. No saved written case establishes the same portfolio identity.', []),
 'wqN-gjnpns8': ('rejected_name_collision', 'The video Assembly is Hunter Hammets’ creator-partnered agency group. The written Assembly is Jonathan Fields’ employee-experience intranet at joinassembly.com. Same name but different founders, products and business scopes; no merge.', ['story-assembly']),
 'irEi7DVBHdA': ('unnamed_business', 'The AI ebook brand is not named in the saved transcript. A founder caption and business category cannot identify a specific written business.', []),
 'G5cbMnFXcj0': ('portfolio_scope', 'The episode combines several separately named YouTube channels and the newer Paired staffing company. No saved written case establishes the same aggregate business scope.', []),
 'vedkm3ZmHIE': ('portfolio_scope', 'The video combines Design Joy, Scribbles templates and Productize Yourself course income. The written Design Joy case identifies Brett Williams and mentions the course, but does not establish the full aggregate scope including Scribbles. Retained as a candidate rather than collapsing portfolio income into the agency.', ['story-design-joy-breakdown']),
 'lWwZ-fsD8gM': ('portfolio_scope', 'The episode combines a self-published book, Strategy U and freelance/workshop activities. No saved written case establishes the same business scope.', []),
 'p3xa6mpxvOY': ('unnamed_business', 'The video identifies the founder through a captioned name and describes an investment syndicate, but does not name the syndicate. No specific written-business identity is established.', []),
 'nzVcbrLl9VU': ('different_primary_business', 'The video primarily concerns Story ARB and a planned holding company. The written Morning Brew case shares Alex Lieberman and briefly mentions Storyarc, but covers his different prior newsletter business; it cannot represent the new venture or combined portfolio.', ['story-morning-brew-breakdown']),
 'e6COsh5wfNA': ('portfolio_scope', 'The source combines the Clip.co animation-services business with the Smart Nonsense content venture. No same-scope written identity is established.', []),
 'zTKYJWAEl78': ('portfolio_scope','The video spans an agency, healthcare/local media assets, writing education and minority investments. No matching written case for the same aggregate business scope is established.', []),
 'akM6P97_0B8': ('holding_company_scope','The episode combines several agencies, communities and tools under a holding company; no same-scope written case is established.', []),
 'ptT0tfzeu8I': ('no_direct_written_founder_identity','The narrative names Starter Story and its website, but not the speaker. A written Starter Story case exists, but its metadata has no business website. Kept without a direct manual link; the explicitly saved video website may independently match another approved video business.', ['story-starter-story-breakdown']),
 'OoFqTMPW_3E': ('portfolio_scope','Several writing courses, coaching offers, a newsletter and publishing software are combined. No same-scope written business is established.', []),
 'WGVxAmmJUmY': ('different_primary_business','The video centers on ShipFast and earlier projects. The written Habits Garden case shares the founder but describes a different primary product, so it is not a ShipFast identity match.', ['story-habits-garden']),
 'G4nsGvL4Fo0': ('portfolio_scope','The episode combines ResumeMaker.online and aiCarousels, two separately operated and sold products. Each has a written case, but neither alone represents the combined portfolio.', ['story-resumemaker-online','story-aicarousels']),
 'xZDofUHbZHA': ('speaker_identity_not_explicit','The first-person story explicitly names Starter Story, and the saved review attributes the narrator to Pat Walls. The transcript itself does not name the speaker or spell out a business website, so the strict name-plus-founder/domain identity link remains unapproved.', ['story-starter-story-breakdown']),
 '5u9u8yzPEpA': ('portfolio_scope','The episode combines dating assistance, appearance/self-improvement and a nutrition app with different cofounders. These are distinct businesses, not one written-case identity.', []),
 'h9R6ZeNruuI': ('unnamed_portfolio','Individual app names are absent. The founder’s portfolio and aggregate cash flow cannot identify a specific written business.', []),
 'KpVPST_P4W8': ('portfolio_scope','The episode combines car hardware, an interview assistant, website testing and another job-search tool. The written ParakeetAI article covers only the interview-assistant business; it cannot stand for the whole portfolio.', ['story-parakeetai']),
 'zPijWd9uk-I': ('portfolio_scope','Make Logo AI and Talk Notes are two separately operated and sold products. The written Talknotes case covers one product, not the combined portfolio.', ['story-talknotes-the-ai-voice-notes-app']),
 'qeY283nBhIA': ('portfolio_scope','The episode combines a habit app and separate social publishing software. No same-scope written case is established.', []),
 '8xgnm6SynH4': ('multiple_businesses_and_founders','The episode combines two Roblox games and a separate agency operated by different founders. Do not collapse these into one written-business identity.', []),
 'L_FY6aW9cJ4': ('demonstration_not_operating_business','The source is a niche-research and landing-page demonstration, not an established founder business. Do not merge a prototype name into an operating-business case.', []),
 'En34iY-rQc0': ('portfolio_scope','John Rush discusses several products and co-makers. Written MarsX and Unicorn Platform cases do not establish identity with the combined portfolio; their individual histories and founders must remain separate.', ['story-marsx','story-how-referrals-grew-revenue-from-2-5k-to-7-2k-month']),
 'CoqAxV6b6j4': ('portfolio_scope','The video covers both Supermeme and a quiz tool captioned Question.ai. The written Questgen.ai case shares the Ramsri founder and quiz product but is only one portfolio business; do not merge the whole mixed episode into it.', ['story-questgenai']),
 'x9TUDb4sLE0': ('rejected_category_collision','Faceless Video is Jacob and Alex’s explicitly named faceless.video business. The saved Autoshorts.ai case describes Eric Smith’s different business; shared faceless-video functionality does not establish identity.', ['story-autoshorts-ai-breakdown']),
 'miEUhwSR2-0': ('founder_alias_unverified','Neural Frames and its AI music-video product match the written case, and both founders describe physics backgrounds. However, the video only says Nico while the written source says Nicolai Klemke; no saved explicit alias or matching spoken website establishes that name link. Kept as a strong candidate rather than a forced merge.', ['story-neural-frames']),
 '8BtHk-oNlN0': ('portfolio_scope','The video covers several separately named software products; no same-scope written business is established.', []),
 'laRliIVNZgU': ('unnamed_business','The software company is not named in the reviewed transcript; founder identity or an influencer-income story cannot establish a business link.', []),
 'w8oUlfgvcTI': ('portfolio_scope','Two separately named SaaS companies are covered, Uplead and Signaturely. No same-scope written case is established and common ownership does not make them one business.', []),
 'YtyJ4reSQY0': ('unnamed_business','The video does not identify the design agency. A common founder given name cannot establish a written-business match.', []),
 'VZ1XspToV1E': ('different_product_candidate','The saved Vasco case is Vettted, a marketplace for productized marketing services, whereas the video describes an AI SEO-writing product captioned Arvo/Argo/Arbor. A possible shared founder does not establish business identity.', ['story-vettted']),
 'plrni3IBEyI': ('portfolio_scope','Several distinct tools and exits are discussed together; no same-scope written case is established. Do not merge the portfolio into a single product.', []),
 '9WWvLj-NqEE': ('portfolio_scope','Two distinct apps are covered, one already sold; no matching written primary-business identity was found.', []),
 'CwHD6Fg-Mjs': ('portfolio_scope','The named Payout app appears alongside a broader app portfolio; no matching written primary-business identity is established.', []),
 'PmyXmpkTIdc': ('portfolio_scope','The video covers several separately built or sold consumer apps. The portfolio is not one established written-business identity.', []),
 '67zh8_yiPh4': ('portfolio_scope','The video combines several separately operated SaaS businesses and a future product. Even explicit individual domain names do not make the combined portfolio one business.', []),
 '-OPKa8DIzKU': ('portfolio_scope','The video combines several e-commerce products; no same-scope written case is established.', []),
 'wvYej-2KWDg': ('title_only_candidate','A saved Letterly episode page has only a title and no written body, founder or website evidence. A matching title alone is insufficient for a business identity link.', ['story-how-he-makes-250k-per-month-from-a-simple-app-letterly']),
 'vw2Yc4Y1PsU': ('unnamed_portfolio','The video covers 28 unnamed mobile apps; no individual written business can be identified from the portfolio description.', []),
 'xeUhKuJbeWQ': ('portfolio_scope','Tibo discusses several current and previously sold products. A common operator does not make these different businesses a single written-case identity.', []),
 'SJOFUBNHYqU': ('portfolio_scope','Several distinct wellness apps are discussed together; no same-scope written case is established.', []),
 '47QXbPGyzBI': ('unnamed_portfolio','The episode combines unnamed courses, content, software and consulting. A founder resemblance cannot identify a primary business.', []),
 'X2T92MVx7xs': ('portfolio_scope','The video covers Sanskar’s multi-product portfolio. The saved Blurweb article establishes one portfolio member, not identity with the entire portfolio.', ['story-i-built-a-tool-that-helps-blur-sensitive-information-with-just-5']),
 'g9J_-5w9Nrs': ('unnamed_product','The product name is intentionally withheld; founder identity alone cannot identify the app.', []),
 '5-G9WHwQMwQ': ('portfolio_scope','The episode covers several contact-database products; no matching written primary business is established.', []),
 'AoE1yX9ogCM': ('portfolio_and_unclear_name','Two products and an uncertain captioned founder name are present; no verified written match was found.', []),
 'NFWV9wxRuv4': ('lifestyle_episode','The named SuperX lifestyle episode supplies little product identity, and no same-business written match is established.', []),
 'zrsGDDLP7WM': ('portfolio_scope','The video combines Glowy and another app with uncertain caption spelling; no written match is established.', []),
 'k-aEdS28AH0': ('portfolio_and_unclear_name','Multiple apps and uncertain captioned names; no written primary-business identity is established.', []),
 'jjUf7lrb_xQ': ('lifestyle_portfolio','This is a person’s routine and portfolio, not one identified business. Mentions of Sam Parr in other founders’ reading lists do not establish identity.', []),
 'xWnqY2Mav4s': ('portfolio_scope','The video covers two different card apps. Neither is established as the same primary business in a written case.', []),
 '32vqaJa90kw': ('portfolio_scope','The video combines GlamUp and Sprout; no matching written primary business is established.', []),
 'D4fkiQfzw_I': ('portfolio_scope','The video covers Marc/Mark Lou’s portfolio and a differently named marketplace. A Habits Garden case shares the founder but is not the same business scope.', ['story-habits-garden']),
 'iVy5J7iE-3Q': ('portfolio_scope','The episode covers a Taskmagic-related product ecosystem; no written case establishes the same business scope.', []),
 'spiC5m6AJNs': ('portfolio_scope','A portfolio of agency and software businesses cannot be merged into a single written case solely through founder identity.', []),
 'bq3-qH-CpYQ': ('rejected_name_collision','Parakeet Chat is Jordan’s prison-email AI service. The saved ParakeetAI case is Jure Sotosek’s job-interview assistant; different founder and product, so no merge.', ['story-parakeetai']),
 'BHhg-l9AZpM': ('founder_alias_unverified','Savvy Nomad and its domicile-service description match closely, but video calls the founder Bo and the written case says Bohdan Drozdov. Saved sources do not explicitly establish that alias or a matching video website, so this remains a candidate, not a merge.', ['story-your-passport-to-tax-savings']),
}

# Shared publishing/store hosts are identities only with account, app or shop paths.
SHARED_HOSTS = {'youtube.com','youtu.be','linktr.ee','instagram.com','facebook.com','tiktok.com','twitter.com','x.com','linkedin.com','apps.apple.com','play.google.com','etsy.com','gumroad.com','medium.com','substack.com','github.com','notion.site','shopify.com','beacons.ai'}

def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()

def paragraph_evidence(source, needle, fact):
    for index, section in enumerate(source.get('sections',[])):
        start=section['text'].casefold().find(needle.casefold())
        if start>=0:
            end=start+len(needle)
            return {'source_url':section['source_url'],'field_or_section':section['heading'],'matching_fact':fact,'source_sha256':source['content_sha256'],'hash_field':'content_sha256','section_index':index,'char_start':start,'char_end':end,'support_sha256':sha(section['text'][start:end])}
    raise AssertionError((source['id'],needle))

def transcript_evidence(transcript, needle, fact):
    text=transcript['text']; start=text.casefold().find(needle.casefold())
    assert start>=0,(transcript['video_id'],needle)
    end=start+len(needle); cursor=0; start_segment=end_segment=None
    for i,segment in enumerate(transcript['segments']):
        segment_end=cursor+len(segment['text'])
        if cursor<=start<segment_end: start_segment=i
        if cursor<end<=segment_end: end_segment=i
        cursor=segment_end+1
    assert start_segment is not None and end_segment is not None
    time=transcript['segments'][start_segment]['start']
    return {'source_url':f"https://www.youtube.com/watch?v={transcript['video_id']}&t={int(time)}s",'field_or_section':f'Transcript, segment {start_segment} at {time:g}s','matching_fact':fact,'source_sha256':transcript['sha256'],'hash_field':'transcript_sha256','char_start':start,'char_end':end,'segment_start':start_segment,'segment_end':end_segment,'support_sha256':sha(text[start:end])}

def build():
    links=[]
    pins=json.loads((ROOT/'identity-source-hashes.json').read_text())
    for video_id,written_id,name,founder,basis,video_needles,written_needle,written_fact in PAIRS:
        if video_id not in VIDEOS: continue
        assert video_id in REGULAR_CATALOGUE_INDEX and REGULAR_CATALOGUE_INDEX[video_id] <= 200, 'Only the authorized regular-video identity scope is approved'
        written=WRITTEN[written_id]
        transcript=json.loads((ROOT/'transcripts'/f'{video_id}.json').read_text())
        assert written['content_sha256']==pins[written_id], 'Written identity source changed; reread before linking'
        assert transcript['sha256']==pins[video_id], 'Transcript identity source changed; reread before linking'
        assert sha(transcript['text'])==transcript['sha256']==VIDEOS[video_id]['transcript_sha256']
        assert hashlib.sha256((ROOT/written['raw_text_path']).read_bytes()).hexdigest()==written['content_sha256']
        evidence=[transcript_evidence(transcript,needle,fact) for needle,fact in video_needles]
        evidence.append(paragraph_evidence(written,written_needle,written_fact))
        if video_id=='Adl5_lJfkEE':
            evidence.append(paragraph_evidence(written,'a different product of mine called Feather','The SiteGPT founder names his earlier product Feather and describes the same transition from a Notion blogging tool into a website chatbot.'))
        if video_id=='k2jecxFu2as':
            evidence.append(paragraph_evidence(written,'The MVP took me about 12 hours','The written AudioPen source independently reports the same twelve-hour MVP build described in the video.'))
        if video_id=='GGxUH6EXF9I':
            evidence.append(paragraph_evidence(written,'Ted Baker (my co-founder)','The written QALO interview explicitly names the other co-founder as Ted Baker.'))
        host=None
        if written_id in WRITTEN_DOMAIN_WITHHELD:
            domain_note=WRITTEN_DOMAIN_WITHHELD[written_id]
        elif written.get('business_url'):
            parsed=urlparse(written['business_url']);host=(parsed.hostname or '').removeprefix('www.').lower()
            assert '.' in host and host not in SHARED_HOSTS, 'Shared host requires account-specific identity review'
            assert host==written['business_domain']
        elif written_id in WRITTEN_DOMAIN_EVIDENCE:
            host=WRITTEN_DOMAIN_EVIDENCE[written_id]
            assert '.' in host and host not in SHARED_HOSTS
            evidence.append(paragraph_evidence(written,host,'The written product-build section explicitly names the business domain '+host+'.'))
        else:
            assert written.get('business_domain') is None, 'Do not infer a missing website from a domain-only field'
        evidence.append({'source_url':written['source_url'],'field_or_section':'Saved business_url and founder metadata','matching_fact':f"Saved website: {written['business_url']}; saved founder metadata: {written.get('founder')}.",'record_sha256':sha(json.dumps(written,sort_keys=True,ensure_ascii=False,separators=(',',':')))})
        link={'video_id':video_id,'written_source_url':written['source_url'],'written_source_id':written_id,'business_domain':host,'canonical_name':name,'canonical_founder':founder,'basis':basis,'evidence':evidence,'decision':'manual_same_business','scope_note':'This identity link combines sources only; their dated revenue, costs and claims remain separate.'}
        if written_id in WRITTEN_DOMAIN_WITHHELD:
            link['domain_status']='withheld_metadata_conflict'
            link['domain_note']=domain_note
        if video_id=='i6kCkGmJc9M':
            link['scope_note']='Identity link applies only to the primary Draft.dev agency and its explicitly attributed metrics. The unnamed acquired second business and holding-company target remain separate; neither is a Draft.dev result.'
        links.append(link)
    linked={r['video_id'] for r in links}
    unresolved=[]
    for video_id,video in VIDEOS.items():
        if video_id in linked: continue
        code,reason,candidates=SPECIAL_UNRESOLVED.get(video_id,('no_established_written_match','No same-business written case was established from the saved product, founder and website evidence. This does not establish that none exists.',[]))
        if video_id not in EXAMINED_VIDEO_IDS:
            code,reason,candidates='new_review_not_identity_checked','This video review arrived after the manual identity pass; keep separate until its saved evidence is checked.',[]
        unresolved.append({'video_id':video_id,'source_url':video['source_url'],'business_name':video.get('business_name'),'founder':video.get('founder'),'website':video.get('website'),'transcript_sha256':video.get('transcript_sha256'),'reason_code':code,'reason':reason,'candidate_written_sources':[{'source_url':WRITTEN[key]['source_url'],'business_name':WRITTEN[key].get('business_name'),'founder':WRITTEN[key].get('founder'),'content_sha256':WRITTEN[key].get('content_sha256')} for key in candidates if key in WRITTEN],'merge_allowed':False})
    return {'schema_version':1,'created_at':datetime.now(timezone.utc).isoformat(),'method':'Offline manual identity adjudication using saved transcript identity passages and written-source identity passages. Text search retrieved candidates; no fuzzy search result creates a merge. Identity work is not a full-source business review.','scope':{'reviewed_video_records':len(VIDEOS),'identity_examined_video_records':len(EXAMINED_VIDEO_IDS.intersection(VIDEOS)),'identity_pending_video_ids':sorted(set(VIDEOS)-EXAMINED_VIDEO_IDS),'regular_scope_records':sum(i<=200 for i in REGULAR_CATALOGUE_INDEX.values()),'regular_scope_without_review':[{'video_id':vid,'catalogue_index':i,'saved_transcript_exists':(ROOT/'transcripts'/f'{vid}.json').exists()} for vid,i in REGULAR_CATALOGUE_INDEX.items() if i<=200 and vid not in VIDEOS],'regular_catalogue_last_examined_index':max((REGULAR_CATALOGUE_INDEX[v] for v in EXAMINED_VIDEO_IDS if v in REGULAR_CATALOGUE_INDEX),default=None),'identity_scope':'Regular-video catalogue indices 0–200; Shorts are not treated as complete founder interviews.','written_records_available':len(WRITTEN),'written_records_with_sections':sum(bool(r.get('sections')) for r in WRITTEN.values()),'linked_videos':len(links),'linked_written_sources':len({row['written_source_url'] for row in links}),'unresolved_videos':len(unresolved)},'shared_host_policy':'A shared social, publishing, marketplace or app-store host is not a business identity. Preserve the account, channel, shop or app-specific path/query identifier; never merge all records on that host. No approved link here uses a shared host.','links':links,'unresolved':unresolved}

if __name__=='__main__':
    result=build(); target=ROOT/'identity-links.json'; temp=target.with_suffix('.json.tmp');temp.write_text(json.dumps(result,ensure_ascii=False,indent=2));temp.replace(target)
    print(json.dumps(result['scope']))
