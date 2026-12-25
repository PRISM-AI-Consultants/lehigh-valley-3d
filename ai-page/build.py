"""Builds site/ai/index.html from the stories below, template.html and kits/*.txt. Run: python3 ai-page/build.py"""
import html,pathlib
R=pathlib.Path(__file__).resolve().parent;e=html.escape
S=[
dict(id='map',lab_at='low',pin=(48.9,62.4),t='See your whole town in 3D',name='Lehigh Valley in 3D',where='Two counties, Pennsylvania',
 img='map-shot',alt='Downtown Allentown in the 3D map, with brick buildings, trees and hills behind.',
 need='A big plan is hard to picture from a drawing. Most neighbors never get to see an idea standing on their own street.',
 ai='AI tools that write computer code built and tested the programs that turn public laser surveys, air photos and street maps into a town you can walk through.',
 ppl='Public agencies and volunteer mappers made the data. The measured heights come from laser surveys, not AI. Anyone can report a mistake.',
 num='346,515',lab='real buildings in the map. 86.3% have a measured height, and the rest are estimates.',
 url='https://valley.prismaiconsultants.com',cta='Walk the Valley',more=('See how it was made','https://github.com/PRISM-AI-Consultants/lehigh-valley-3d'),
 limit='Heights come from surveys flown in 2019 and 2024, so newer buildings are missing. Outside Hamilton Street, wall colors and windows are generic.',
 get='A simple flat map of your places on one web page. It will not be in 3D.',kt='Make a map of places in your town',ks='You need a short list of places with their latitude and longitude. Those two numbers mark an exact spot. In Google Maps, press and hold a spot on a phone, or right-click it on a computer. This kit is easiest on a computer, because you save a file and open it in your web browser.'),
dict(id='game',lab_at='right',pin=(62,62.9),t='Learn a work skill by playing',name='Made in the Valley',where='SteelStacks, Bethlehem',
 img='game',alt='Title screen of Made in the Valley, with three cartoon steelworkers in a glowing mill.',
 need='In a busy shop, helping the wrong machine can slow everyone down. That is hard to learn from a slide.',
 ai='AI image tools drew the starting art for the crew and the mill. The testing used a plain computer script, not AI.',
 ppl='PRISM set the goal: teach players to find the slow spot, catch the bad part and stop when it is not safe. A former steelworker still needs to check the details.',
 num='115 vs 71',lab='beams per round in a computer simulation, not from real players. Helping the slowest machine made about 115. Picking at random made about 71.',
 url='https://valley.prismaiconsultants.com/play/made-in-the-valley/',cta='Play one shift',
 limit='The crew and company are made up. It is a game, not safety training, and it is in English only.',
 get='A short, plain game with six to eight choices, saved as one file.',kt='Turn one job skill into a game',ks='You need someone who knows the job. Ask them for three right calls and three common mistakes. This kit is easiest on a computer, because you save a file and open it in your web browser.'),
dict(id='directory',pin=(80.8,49.3),wide=1,t='Find a local business and trust the list',name='AABLC Black-Owned Business Directory',where='Published by the AABLC, built by PRISM',
 img='directory',alt='The directory front page, titled Black-Owned Businesses of the Lehigh Valley.',
 need='Good businesses get missed when nobody can find them, and a list nobody checks loses trust.',
 ai='AI helps gather proof when a business asks to join. You can also connect the directory to your own AI assistant and ask who does catering in Allentown.',
 ppl='New requests go to a person for review. Ownership is never guessed from a name or a photo.',
 num='271',lab='businesses across 28 communities, as of October 15, 2026.',
 url='https://aablc.prismaiconsultants.com/',cta='Search the directory',more=('Use it in your AI','https://aablc-mcp.srv1030637.hstgr.cloud/'),
 limit='It lists businesses that were checked and added. It is not a count of every Black-owned business here.',
 get='A checklist for one business, with proof for each answer. Run it once for each business on your list.',kt='Check a business before you list it',ks='You need the proof you have found so far, and one person who makes the final call.'),
dict(id='money',lab_at='high',pin=(68.8,40.2),wide=1,t='Find grants without the guesswork',name='Free Money Finder',where='Valley wide',
 img='money',alt='The Free Money Finder front page, titled Money your nonprofit may be missing.',
 need='Small nonprofits miss grants because the rules and dates sit on dozens of different websites.',
 ai='AI helped build the site from a written plan. The daily check is plain code on purpose. It goes back to each source and hides an amount if the proof is gone.',
 ppl='A person searches for unclaimed state money, because the state does not allow bots or AI to do it.',
 num='33 of 41',lab='programs confirmed on the funder’s own website, as of December 25, 2026.',
 url='https://clients.prismaiconsultants.com/free-money-finder/calendar.html',cta='See the grant calendar',
 limit='It can’t promise you will win money. Always check the funder’s page before you apply.',
 get='A clear table for one grant, with the page’s own words as proof.',kt='Read a grant page without guessing',ks='Open the grant page, copy all of its text, and paste it in. This works for any grant in any country.'),
dict(id='training',lab_at='high',pin=(33.3,53.5),t='Practice the job before day one',name='Clean room practice',where='A PRISM demo, shown in Schnecksville',
 img='training',alt='A virtual gowning room with a blue sterile gown, a hand sanitizer stand and glowing floor markers.',
 need='Medicine makers must dress in the right order to keep germs out. New workers need a safe place to get it wrong.',
 ai='AI tools helped build and test a practice room that opens in a web browser or a headset. Mistakes raise a contamination meter right away.',
 ppl='A pharmacist led the project. A real trainer still has to teach and approve each worker.',
 num='7',lab='gowning stations to practice, with a guided mode, a solo mode and a test mode.',
 url='https://vr.prismaiconsultants.com/lccc/',cta='See the clean room demo',
 limit='This is a demo, and so is its certificate. It is not an official product of Lehigh Carbon Community College or any drug company.',
 get='A typed practice session, one step at a time. It will not be a 3D room.',kt='Practice a task with an AI coach',ks='You need the written steps your workplace already approved. Leave out private or secret details.'),
]
def kit(s):
    return e((R/'kits'/f"{s['id']}.txt").read_text().strip())
def story(i,s):
    m=s.get('more');more=f'<a class="lnk" href="{m[1]}" target="_blank" rel="noopener">{e(m[0])}<span class="sr"> (opens a new tab)</span></a>' if m else ''
    return f'''<article id="{s['id']}" tabindex="-1" aria-labelledby="h-{s['id']}">
<p class="where"><span class="dot" aria-hidden="true">{i}</span>{e(s['name'])}<span class="at">{e(s['where'])}</span></p>
<h2 id="h-{s['id']}">{e(s['t'])}</h2>
<img src="img/{s['img']}.webp" width="960" height="600" alt="{e(s['alt'])}">
<p class="need">{e(s['need'])}</p>
<div class="two"><div><h3>What AI did</h3><p>{e(s['ai'])}</p></div><div><h3>What people did</h3><p>{e(s['ppl'])}</p></div></div>
<p class="num"><b>{e(s['num'])}</b><span>{e(s['lab'])}</span></p>
<p class="act"><a class="btn" href="{s['url']}" target="_blank" rel="noopener">{e(s['cta'])}<span class="sr"> (opens a new tab)</span></a>{more}</p>
<details class="kit"><summary><span>Start smaller in your town</span><strong>{e(s['kt'])}</strong></summary>
<div class="in"><p class="get"><b>What you get:</b> {e(s["get"])}</p><ol><li>{e(s['ks'])}</li><li>Copy the prompt below and paste it into any AI chat.</li><li>Replace each [BRACKET] with your own facts, then send it.</li></ol>
<div class="cp"><button type="button" class="copy" data-for="k-{s['id']}">Copy the prompt</button><span role="status" class="said"></span></div>
<pre id="k-{s['id']}" tabindex="0" role="region" aria-label="Prompt: {e(s['kt'])}">{kit(s)}</pre></div></details>
<p class="limit"><b>Know the limits.</b> {e(s['limit'])}</p>
<p class="up"><a class="lnk" href="#top">Back to the map</a></p>
</article>'''
pins=''.join(f'<li><a class="pin{" wide" if s.get("wide") else ""}{" "+s["lab_at"] if s.get("lab_at") else ""}" style="left:{s["pin"][0]}%;top:{s["pin"][1]}%" href="#{s["id"]}" data-id="{s["id"]}"><span>{i}</span><em>{e(s["name"].replace("AABLC Black-Owned Business Directory","Business directory"))}</em></a></li>' for i,s in enumerate(S,1))
idx=''.join(f'<li><a href="#{s["id"]}" data-id="{s["id"]}"><span aria-hidden="true">{i}</span>{e(s["t"])}</a></li>' for i,s in enumerate(S,1))
page=(R/'template.html').read_text()
for k,v in dict(PINS=pins,INDEX=idx,STORIES='\n'.join(story(i,s) for i,s in enumerate(S,1))).items(): page=page.replace('{{'+k+'}}',v)
assert '{{' not in page
(R.parent/'site/ai/index.html').write_text(page);print(len(page))
