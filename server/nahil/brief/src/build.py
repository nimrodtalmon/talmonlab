#!/usr/bin/env python3
"""Builds server/nahil/brief/index.html: the research brief on Nahil, a community swarm of
phone-size models. Every number in a chart is read from the saved results in server/nahil/results
(the same files that results/verify.py checks) or, for the counts of pairs and the live room, is the
one stated in RESULTS.md and LIVE.md.

    python3 brief/src/build.py            (from server/nahil)
    python3 brief/src/build.py --single   (one self-contained file, for viewing outside the server)
"""
import base64, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, '..', '..', 'results')
OUT = os.path.join(HERE, '..', 'index.html')
DATE = 'January 2, 2027'
OR, DK, GR, GL, CARD, PALE = '#F7941D', '#26282C', '#5F6368', '#B9BCC1', '#FDFDFB', '#FCE8D2'
FONT = 'font-family="\'Heebo Variable\', Heebo, Arial, sans-serif"'


# ---------- numbers from the saved results ----------
def rows(name):
    return json.load(open(os.path.join(RES, name)))['results']['rows']


def season(folder, name):
    return json.load(open(os.path.join(RES, folder, name + '.json')))['rounds']


def others(size, name, bad):
    r = season('governance' + size, size + '-' + name) + season('governance' + size, size + 's56-' + name)
    return sum(x['correct'] for x in r if x['asker'] not in {'m%d' % i for i in bad})


def six(name, alt=None, skip=()):
    r = season('governance', name) + season('governance56', '56-' + (alt or name))
    return sum(x['correct'] for x in r if x['asker'] not in skip)


READ = {}
for r in rows('2026-12-28-ingredients-seeds234.json') + rows('2026-12-29-confirmation-seeds56.json'):
    READ[r['name']] = READ.get(r['name'], 0) + r['correct']
assert [READ[k] for k in ('alone', 'fast', 'lead', 'noplan', 'rolesc2')] == [110, 115, 141, 153, 168]

_np = season('governance', 'alt-noplan') + season('governance56', '56-alt-noplan')
CLASS = {'m1': 'weak', 'm5': 'weak', 'm2': 'mid', 'm4': 'mid', 'm6': 'mid', 'm3': 'strong'}
SWARM = {c: sum(x['correct'] for x in _np if CLASS[x['asker']] == c) for c in ('weak', 'mid', 'strong')}
JOBS = {c: sum(1 for x in _np if CLASS[x['asker']] == c) for c in ('weak', 'mid', 'strong')}
ALONE = {'weak': 23, 'mid': 64, 'strong': 23}     # each phone alone on the same jobs (RESULTS.md; the paper's table)
assert SWARM == {'weak': 53, 'mid': 75, 'strong': 25} and JOBS == {'weak': 67, 'mid': 100, 'strong': 33}

OPEN, CREDIT, CREDIT200 = six('alt-noplan'), six('alt-credit0'), six('alt-credit200')
assert (OPEN, CREDIT, CREDIT200) == (153, 121, 132)
LAZY = [six('alt-noplan', skip=('m2',)), six('o2-open-noplan', 'o2-noplan', skip=('m2',)),
        six('alt-noplanc2', skip=('m2',)), six('o2-noplanc2', skip=('m2',))]
assert LAZY == [130, 90, 131, 125]

L12, L24 = (2, 4), (2, 4, 14, 16)
LOT = {'12': [others('12', 'alt-noplanc2', L12), others('12', 'o2o4-noplanc2', L12), others('12', 'o2o4-noplanc2lot', L12)],
       '24': [others('24', 'alt-noplanc2', L24), others('24', 'o4-noplanc2', L24), others('24', 'o4-noplanc2lot', L24)]}
assert LOT == {'12': [131, 109, 118], '24': [129, 99, 122]}

SETTINGS = (('12', 'v2v4', (2, 4), 'alt-noplanc2lot-f'), ('12', 'vB', (6, 10), 'alt-noplanc2lot-f'),
            ('24', 'v4', (2, 4, 14, 16), 'alt-noplanc2lot'), ('24', 'vA', (6, 10, 18, 22), 'alt-noplanc2lot'),
            ('24', 'vC', (2, 4, 6, 14, 16, 18), 'alt-noplanc2lot'))
ALTER = [sum(others(s, n if k is None else w + k, b) for s, w, b, n in SETTINGS)
         for k in (None, '-noplanc2lot-f', '-noplanc2lot-p2audit', '-noplanc2lot-sr')]
assert ALTER == [639, 476, 560, 566]
BOTH12 = sum(others('12', w + '-noplanc2lot-srp2', b) for w, b in (('v2v4', (2, 4)), ('vB', (6, 10))))
assert BOTH12 == 256


# ---------- drawing ----------
def svg(w, h, body):
    return f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" {FONT}>{body}</svg>'


def text(x, y, s, size=30, fill=DK, anchor='middle', weight=400, extra=''):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}" {extra}>{s}</text>')


def head(cx, cy, r, fill):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"/>'
            f'<path d="M{cx-1.6*r} {cy+2.6*r} a{1.6*r} {1.6*r} 0 0 1 {3.2*r} 0 Z" fill="{fill}"/>')


def phone(cx, cy, s, fill=OR):
    """A phone: a rounded upright rectangle with a dot; s is its height."""
    w = s * 0.56
    return (f'<rect x="{cx-w/2:.0f}" y="{cy-s/2:.0f}" width="{w:.0f}" height="{s:.0f}" rx="{s/9:.0f}" fill="{fill}"/>'
            f'<rect x="{cx-w/2+s*.07:.0f}" y="{cy-s/2+s*.1:.0f}" width="{w-s*.14:.0f}" height="{s*.68:.0f}" rx="{s/30:.0f}" fill="{CARD}" opacity=".9"/>'
            f'<circle cx="{cx:.0f}" cy="{cy+s*.39:.0f}" r="{s*.045:.1f}" fill="{CARD}"/>')


def bars(items, top, w=900, h=620, unit='', hi=(), label_size=28, wrap=True):
    """Upright bars. items: (label, value); hi: indices drawn in orange; labels may hold one '|' line break."""
    X0, X1, Y0, Y1 = 40, w - 40, h - 120, 70
    n = len(items); step = (X1 - X0) / n; bw = step * 0.62
    b = f'<line x1="{X0}" y1="{Y0}" x2="{X1}" y2="{Y0}" stroke="{GL}" stroke-width="3"/>'
    for i, (lab, v) in enumerate(items):
        x = X0 + i * step + (step - bw) / 2; bh = v / top * (Y0 - Y1)
        col = OR if i in hi else DK
        b += f'<rect x="{x:.0f}" y="{Y0-bh:.0f}" width="{bw:.0f}" height="{bh:.0f}" rx="8" fill="{col}"/>'
        b += text(x + bw / 2, Y0 - bh - 16, f'{v}{unit}', 40, DK, weight=800)
        for k, part in enumerate(lab.split('|')):
            b += text(x + bw / 2, Y0 + 44 + k * 36, part, label_size, GR, weight=600)
    return svg(w, h, b)


def grouped(groups, series, top, w=900, h=620, cols=(GL, DK, OR)):
    """Groups of bars. groups: (label, [values]); series: names for the legend."""
    X0, X1, Y0, Y1 = 40, w - 40, h - 150, 60
    step = (X1 - X0) / len(groups); k = len(series); bw = step * 0.8 / k
    b = f'<line x1="{X0}" y1="{Y0}" x2="{X1}" y2="{Y0}" stroke="{GL}" stroke-width="3"/>'
    for g, (lab, vals) in enumerate(groups):
        gx = X0 + g * step + step * 0.1
        for j, v in enumerate(vals):
            bh = v / top * (Y0 - Y1); x = gx + j * bw
            b += f'<rect x="{x+3:.0f}" y="{Y0-bh:.0f}" width="{bw-6:.0f}" height="{bh:.0f}" rx="6" fill="{cols[j]}"/>'
            b += text(x + bw / 2, Y0 - bh - 14, str(v), 34, DK, weight=800)
        b += text(gx + k * bw / 2, Y0 + 44, lab, 30, GR, weight=700)
    lx = X0 + 10
    for j, name in enumerate(series):
        b += f'<rect x="{lx}" y="{h-52}" width="30" height="30" rx="6" fill="{cols[j]}"/>'
        b += text(lx + 42, h - 28, name, 28, DK, 'start', 600)
        lx += 60 + len(name) * 15.5
    return svg(w, h, b)


def motivation_vis():
    w, h, b = 1620, 520, ''
    b += head(150, 170, 44, DK)
    for k in range(4):                                            # her pile of documents
        b += f'<rect x="{70+k*14}" y="{330-k*12}" width="150" height="110" rx="10" fill="{CARD}" stroke="{GL}" stroke-width="3"/>'
    b += text(30, 492, 'a member, her documents', 30, GR, 'start', 600)
    spots = [(560, 130, 120, GL), (760, 110, 170, DK), (980, 120, 230, OR), (620, 350, 170, DK), (830, 370, 120, GL), (1040, 380, 170, DK)]
    for x, y, s, c in spots:
        b += f'<line x1="300" y1="250" x2="{x}" y2="{y}" stroke="{PALE}" stroke-width="6"/>'
    for x, y, s, c in spots:
        b += f'<line x1="{x}" y1="{y}" x2="980" y2="120" stroke="{GL}" stroke-width="3" stroke-dasharray="6 8"/>' if c != OR else ''
    for x, y, s, c in spots:
        b += phone(x, y, s, c)
    b += text(800, 492, 'the members\' phones: weak, mid, strong', 30, GR, weight=600)
    b += f'<line x1="1120" y1="150" x2="1330" y2="230" stroke="{OR}" stroke-width="8"/>'
    b += f'<rect x="1340" y="170" width="250" height="150" rx="24" fill="{CARD}" stroke="{OR}" stroke-width="6"/>'
    b += text(1465, 262, 'answer', 44, DK, weight=800)
    b += text(1465, 492, 'written by the strongest', 30, GR, weight=600)
    return svg(w, h, b)


def signal_vis():
    w, h, b = 900, 560, ''
    for i, (lab, k, n) in enumerate((('two honest phones', 7, 1014), ('an altering and an honest phone', 516, 564))):
        y = 90 + i * 240
        b += text(40, y, lab, 34, DK, 'start', 700)
        b += f'<rect x="40" y="{y+24}" width="820" height="70" rx="14" fill="{CARD}" stroke="{GL}" stroke-width="3"/>'
        b += f'<rect x="40" y="{y+24}" width="{max(10, 820*k/n):.0f}" height="70" rx="14" fill="{OR}"/>'
        b += text(40, y + 142, f'share no figure in {k:,} of {n:,} pairs', 32, GR, 'start', 600)
    return svg(w, h, b)


def contract_vis():
    w, h, b = 900, 600, ''
    steps = [('Ask', 'a question to the group', DK), ('Piece', 'the asker cuts it into pieces', DK),
             ('Assign', 'two readers, by lot', OR), ('Result', 'each reader reports', DK),
             ('Refer', 'a third reader, once two reported', OR), ('Answer', 'the question closes', DK)]
    for i, (name, note, col) in enumerate(steps):
        y = 30 + i * 94
        b += f'<rect x="40" y="{y}" width="230" height="70" rx="35" fill="{col}"/>'
        b += text(155, y + 47, name, 36, CARD if col == DK else DK, weight=800)
        b += text(300, y + 46, note, 32, GR, 'start', 600)
        if i < len(steps) - 1:
            b += f'<line x1="155" y1="{y+70}" x2="155" y2="{y+94}" stroke="{GL}" stroke-width="5"/>'
    return svg(w, h, b)


def shots_vis(single):
    def src(name):
        if single:
            return 'data:image/png;base64,' + base64.b64encode(open(os.path.join(HERE, name), 'rb').read()).decode()
        return 'src/' + name
    return (f'<div class="shots"><img src="{src("shot-room.png")}" alt="the room on a phone">'
            f'<img src="{src("shot-answer.png")}" alt="an answer on a phone"></div>')


def related_vis():
    items = [('Paglieri et al.', '2026 · AI Agents Can Self-Govern', 'Frontier agents police one another. Ours: small phones, and the rules that their owners set.'),
             ('Narayan et al.', '2025 · Minions', 'A small model on the device, a large one in the cloud. Ours: the strongest phone replaces the cloud.'),
             ('Tran and Kiela', '2026 · single agent against several', 'One agent matches several at equal tokens. We agree: the gain is where one phone reads poorly.'),
             ('Żywot et al.', '2026 · small agents and a planner', 'The planner limits the system. Same for our writer; weak readers also lower accuracy.')]
    return '<div class="rw">' + ''.join(
        f'<div class="box"><h3>{a}</h3><p class="who">{b}</p><p class="diff">{c}</p></div>' for a, b, c in items) + '</div>'


def thm(label, title, box, why, vis, caption='', wide=False, pic_h=None):
    cap = f'<p class="cap">{caption}</p>' if caption else ''
    return f'''<section class="slide light">
  <p class="eyebrow">{label}</p>
  <h2>{title}</h2>
  <div class="split{' wide' if wide else ''}">
    <div><div class="box">{box}</div><div class="why">{why}</div></div>
    <div class="pic"{f' style="--ph:{pic_h}px"' if pic_h else ''}>{vis}{cap}</div>
  </div>
</section>'''


STYLE = '''<style>
body { font-family: 'Heebo Variable', 'Heebo', Arial, sans-serif; }
.sub { font-size: 42px; color: var(--gray); margin-top: -20px; }
.split { display: grid; grid-template-columns: 1.1fr 0.9fr; gap: 56px; align-items: center; margin-block: auto; }
.split.wide { grid-template-columns: 1.25fr 0.75fr; }
.box { background: var(--card); border-left: 10px solid var(--orange); border-radius: 0 18px 18px 0;
  padding: 24px 32px; font-size: 36px; line-height: 1.33; }
.box p { margin: 0 0 16px; font-size: 36px; line-height: 1.33; } .box p:last-child { margin: 0; }
.why { font-size: 31px; color: var(--gray); line-height: 1.33; margin-top: 22px; }
.why p { margin: 0 0 12px; font-size: 31px; line-height: 1.33; }
.pic svg { width: 100%; height: auto; max-height: var(--ph, 560px); }
.pic .cap { font-size: 28px; color: var(--gray); text-align: center; margin-top: 10px; }
.vis { margin-block: auto; display: flex; justify-content: center; }
.vis svg { width: 100%; height: auto; max-height: 520px; }
.shots { display: flex; gap: 28px; justify-content: center; }
.shots img { height: 600px; border: 3px solid var(--gray-light); border-radius: 22px; }
.rw { display: grid; grid-template-columns: 1fr 1fr; gap: 24px 36px; margin-top: -10px; }
.rw .box { background: var(--card); border: 3px solid var(--gray-light); border-radius: 24px; padding: 26px 32px; }
.rw h3 { font-size: 40px; margin: 0 0 8px; }
.rw .who { font-size: 30px; color: var(--gray); margin: 0 0 10px; }
.rw .diff { font-size: 32px; margin: 0; }
</style>'''

SEARCH = ('<meta name="claude:search" content="A research brief as a slide deck of 16 slides on Nahil, a community '
          'swarm of phone-size language models owned by its members. It gives the model, simulation results as bar '
          'charts, a prototype, related work, and a summary. Tap the right or left half, swipe, or use the arrow keys '
          'to change slides. Dark title slide, light slides with orange accents.">')

TITLE = f'''<section class="slide dark center">
  <p class="eyebrow">Nahil</p>
  <h1>A Community Swarm of Phone-Size Models</h1>
  <p class="big">What members' phones do together, and under which rules</p>
  <p class="muted">Nimrod Talmon · Ben-Gurion University · draft, {DATE}</p>
</section>'''


def build(single=False):
    slides = [TITLE]
    S = slides.append

    S(f'''<section class="slide light">
  <p class="eyebrow">Motivation</p>
  <h2>Many small phones, one question</h2>
  <p class="sub">Each member owns a small model on her phone. Are the phones better together?</p>
  <div class="vis">{motivation_vis()}</div>
</section>''')

    S('''<section class="slide light">
  <p class="eyebrow">Model</p>
  <h2>Members, phones, jobs</h2>
  <div class="box" style="margin-top:20px">
<p>A <b>community</b> of members. Each owns a phone with a model: <b>weak</b>, <b>mid</b>, or <b>strong</b> (0.8, about 2, and 4 billion parameters). Six members: two weak, three mid, one strong.</p>
<p>A <b>job</b> is one member's question over a pile of 16 short documents, with a known right answer.</p>
<p>A <b>work constitution</b> says which phones read, how many read each passage, which phone writes the answer, and what is checked.</p>
<p><b>Measures:</b> correct answers; the asker's wait, on a clock simulated from measured speeds; the phones' total work.</p>
  </div>
</section>''')

    S('''<section class="slide light">
  <p class="eyebrow">Model</p>
  <h2>Seasons, governance, faults</h2>
  <div class="box" style="margin-top:20px">
<p>A <b>season</b> is 200 jobs; the members ask in turn, and the phones of the members who come do the work.</p>
<p><b>Governance:</b> <b>open</b> (every member may ask); <b>credit</b> (a member asks within the work her phone gave); <b>audit</b> (a phone found faulty is set aside).</p>
<p><b>Faults:</b> a <b>lazy</b> phone reports nothing; an <b>altering</b> phone changes the figures it reports.</p>
<p><b>Measure:</b> correct answers on the jobs of the other members.</p>
  </div>
</section>''')

    S(thm('Simulation', 'The swarm beats the phone alone',
          f'''<p>200 reading jobs, six members.</p>
<p>One phone alone: {READ['alone']} correct, wait 54 s.</p>
<p><b>No-plan:</b> the strongest phone writes, the weakest do not read: {READ['noplan']} correct, wait 16 s.</p>''',
          '<p>Job by job, no-plan gains 52, loses 9. Fresh 80 jobs: 62 to 45.</p><p>A plan and a second reader reach 168, at 1.8 times the work.</p>',
          bars([('one phone|alone', READ['alone']), ('reading|divided', READ['fast']), ('strongest|writes', READ['lead']),
                ('weakest|do not read', READ['noplan']), ('plan and|two readers', READ['rolesc2'])], 200, hi=(3,)),
          'Correct answers of 200; each bar adds to the one before.'))

    S(thm('Simulation', 'The members with weak phones gain',
          f'''<p>No-plan against the asker's own phone:</p>
<p><b>weak:</b> {SWARM['weak']} of {JOBS['weak']} against {ALONE['weak']}.</p>
<p><b>mid:</b> {SWARM['mid']} of {JOBS['mid']} against {ALONE['mid']}.</p>
<p><b>strong:</b> {SWARM['strong']} of {JOBS['strong']} against {ALONE['strong']}.</p>''',
          '<p>The members who gain most give the least work.</p><p>On short reasoning questions only weak phones gain (37 against 17 of 41).</p>',
          grouped([('weak', [ALONE['weak'], SWARM['weak'], JOBS['weak']]), ('mid', [ALONE['mid'], SWARM['mid'], JOBS['mid']]),
                   ('strong', [ALONE['strong'], SWARM['strong'], JOBS['strong']])], ['alone', 'swarm', 'jobs'], 105,
                  cols=(DK, OR, GL)),
          'Correct answers by the asker\'s phone; the gray bar is the number of jobs.'))

    S(thm('Simulation', 'Open beats asking tied to work',
          f'''<p><b>Credit:</b> a member may ask only within the work her phone has given.</p>
<p>Six members, 200 jobs: open {OPEN} correct; credit {CREDIT}; credit with an allowance {CREDIT200}.</p>''',
          '<p>Credit shuts out the members with weak phones, who gain most and whose phones do little of the work.</p>',
          bars([('open', OPEN), ('credit with|an allowance', CREDIT200), ('credit', CREDIT)], 200, hi=(0,), w=760),
          'Correct answers of 200.', wide=True))

    S(thm('Simulation', 'A lazy phone, and a second reader',
          f'''<p>One lazy mid phone of six, 166 jobs of the other members.</p>
<p>One reader: {LAZY[0]} correct when all are honest, {LAZY[1]} with the lazy phone.</p>
<p>Two readers for each passage: {LAZY[2]} and {LAZY[3]}.</p>''',
          '<p>Audit: a phone that reported nothing in nine of ten passages where its co-reader found something is set aside. It found the lazy phone in 8 of 8 seasons, and no honest phone in 16.</p>',
          grouped([('one reader', LAZY[:2]), ('two readers', LAZY[2:])], ['all honest', 'one lazy phone'], 166, cols=(DK, OR), w=760),
          'Correct answers of 166.', wide=True))

    S(thm('Simulation', 'In larger communities, deal the reading by lot',
          f'''<p>Twelve and twenty-four members, a sixth of the phones lazy, two readers, 166 jobs.</p>
<p><b>Free taking:</b> lazy phones are free first and read the same passages together.</p>
<p><b>Lot:</b> readings are dealt at random, the same number to each phone.</p>''',
          '<p>Job by job the lot gains 58 and loses 26. Its price: the asker waits 26 s against 17 s in twelve members.</p>',
          grouped([('12 members', LOT['12']), ('24 members', LOT['24'])], ['honest', 'lazy, free taking', 'lazy, lot'], 166),
          'Correct answers of 166 on the other members\' jobs.'))

    S(thm('Observation', 'Two honest readers agree on a figure',
          '''<p>Two phones read the same passage and both report figures.</p>
<p>Two honest phones share a figure in all but 7 of 1,014 pairs.</p>
<p>An altering and an honest phone share none in 516 of 564.</p>''',
          '<p>Two readers alone do not protect: with a sixth of twelve phones altering, the others fall from 132 to 99 of 166.</p>',
          signal_vis(), 'Pairs from seasons of twelve and twenty-four members.'))

    S(thm('Simulation', 'A third reader where two reports differ',
          f'''<p><b>Third reader:</b> if two reports share no figure, then a third phone reads, and its report stands.</p>
<p><b>Set-aside:</b> a phone that differs from most of the phones it read with is set aside.</p>
<p>Five settings, 815 jobs: see the chart. Twelve members, both rules: {BOTH12} of 333 (honest 267).</p>''',
          '<p>The third reader adds 1% work and wrongs no honest phone. Set-aside was never wrong in twelve members; in twenty-four it set aside an honest phone in 2 of 4 new seasons.</p>',
          bars([('honest', ALTER[0]), ('no|protection', ALTER[1]), ('set-aside', ALTER[2]), ('third|reader', ALTER[3])], 815, hi=(3,)),
          'Correct answers of 815, in five settings.'))

    S(f'''<section class="slide light">
  <p class="eyebrow">Prototype</p>
  <h2>Real devices: a model in the browser joins a room</h2>
  <div class="split wide">
    <div><div class="box">
<p>A member opens one page; a model downloads and runs in the browser; the device joins a room.</p>
<p>Rules: two readers by lot, and the strongest device writes.</p>
<p>Tested: four browsers at once, 4 to 9 s a job; the engine of Safari; one small device reading and the lab's strong model writing: 4 of 4 sample jobs right.</p>
    </div><div class="why"><p>Built and not yet on the server. No phone in a hand was measured.</p></div></div>
    <div class="pic">{shots_vis(single)}</div>
  </div>
</section>''')

    S(thm('Observation', 'The rules as a grassroots contract',
          '''<p>Three drafts extend the contract of groups: members take pieces; the asker assigns pieces by lot; a third reading once two results are in.</p>
<p>Each draft passes the project's checker and pipeline, and ran in a live world of four persons.</p>''',
          '<p>In the live world, Refer was refused with no result and with one, and accepted with two. The lot and the third reading are undertakings of the asker.</p>',
          contract_vis(), 'The acts of the third draft.', pic_h=600))

    S(f'''<section class="slide light">
  <p class="eyebrow">Related work</p>
  <h2>Closest work, and the difference</h2>
  {related_vis()}
  <p class="why" style="margin-top:0">New here: phones of unequal strength owned by members, and what rules of work and of governance give each member.</p>
</section>''')

    S('''<section class="slide light">
  <p class="eyebrow">Summary</p>
  <h2>Who writes and who reads decide the gain</h2>
  <div class="rows ruled">
    <div class="row"><span class="n">1</span><p>Strongest writes, weakest rest: 153 of 200 against 110, a third of the wait</p></div>
    <div class="row"><span class="n">2</span><p>Stay open; protect with two readers, the lot, and a third reader</p></div>
    <div class="row"><span class="n">3</span><p>Open: real phones and people; altering phones in large communities</p></div>
    <div class="row"><span class="n">4</span><p>Next: the live room on the server; the third reader in the constitution</p></div>
  </div>
</section>''')

    slides.append(TITLE)

    def asset(name, kind):
        if single:
            data = open(os.path.join(HERE, '..', 'assets', name)).read()
            if kind == 'js':                      # outside the server there is no home page: Esc goes to the first slide
                assert "location.href = '../../'" in data
                data = data.replace("location.href = '../../'", "location.hash = '#1'")
            return f'<style>{data}</style>' if kind == 'css' else f'<script>{data}</script>'
        return f'<link rel="stylesheet" href="assets/{name}">' if kind == 'css' else f'<script src="assets/{name}"></script>'

    html = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>A Community Swarm of Phone-Size Models · Nahil</title>
''' + (SEARCH if single else '') + '''
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource-variable/heebo@5/index.css">
''' + asset('deck.css', 'css') + '\n' + STYLE + '''
</head>
<body>
<div id="stage">
''' + '\n'.join(f'<!-- {i+1} -->{s}' for i, s in enumerate(slides)) + '''
</div>
''' + asset('deck.js', 'js') + '''
</body>
</html>
'''
    return html, len(slides)


if __name__ == '__main__':
    single = '--single' in sys.argv
    html, n = build(single)
    out = os.path.join(HERE, '..', 'single.html') if single else OUT
    open(out, 'w').write(html)
    print(n, 'slides ->', os.path.relpath(out))
