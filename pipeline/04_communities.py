"""
PIPELINE STEP 4 of 4  --  run LAST, after 03_sender_resolution.py

WHY THIS STEP EXISTS
  Step 2 already computed `mentions` and `commGroups`, but it had to use the raw radio
  attribution because step 3 had not run yet. Now that text_from/text_to exist, both are
  recomputed on the CORRECTED attribution. This script is what makes the five factions
  shown in the dashboard trustworthy.

THE GOLDEN RULE (identical to DataModel.init in the dashboard)
  If text_from_src AND text_to_src are both 'canon' -> the text wins and corrects the radio.
  Otherwise -> the radio metadata stand.
  The rule is deliberately duplicated here and in the frontend: they must agree, so any
  change has to be applied in both places.

WHY IT CHANGES THE ANSWER, NOT JUST THE NUMBERS
  On the raw radio the top sender was "Green Guardians" with 44 messages -- an artefact of
  the self-loops "Green Guardians, Sentinel reporting", where it is in fact the RECIPIENT.
  After the correction it drops out of the top five and Mako rises from 35 to 52. The old
  macro-faction "Sailor Shift & Logistics" splits into "Vessels & Maritime Operations" and
  "Institutions & Permits" -- and that second one is precisely the corrupt-permits side of
  the Nadia Conti dossier.

  BERTopic topics are NOT recomputed: they depend only on the message text, never on who
  sent it, so the correction cannot affect them.

Usage: python pipeline/04_communities.py   (requires: networkx)
"""
import json, re, os, collections
import networkx as nx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_PATH = os.path.join(ROOT, 'data', 'processed', 'vast_mc3_optimized.json')
DATA_JS = os.path.join(ROOT, 'dashboard', 'data.js')

d = json.load(open(JSON_PATH, encoding='utf-8'))
nodes = {n['id']: n for n in d['nodes']}
ents = {nid: n for nid, n in nodes.items() if n['type'] == 'Entity'}
ent_names = {n['name']: nid for nid, n in ents.items()}

sent, recv = {}, {}
for l in d['links']:
    if l['type'] == 'sent': sent[l['target']] = l['source']
    if l['type'] == 'received': recv[l['source']] = l['target']
comms = [n for n in d['nodes'] if n.get('sub_type') == 'Communication']

# ---------------- Corrected attribution (by name) ----------------
# The golden rule described in the header, applied once and reused by everything below.
corrected = 0
attr = {}   # comm id -> (sender name, recipient name)
for c in comms:
    rf = nodes[sent[c['id']]]['name'] if c['id'] in sent else None
    rt = nodes[recv[c['id']]]['name'] if c['id'] in recv else None
    tf, tt = c.get('text_from'), c.get('text_to')
    canon = c.get('text_from_src') == 'canon' and c.get('text_to_src') == 'canon' and tf != tt
    f, t = (tf, tt) if canon else (rf, rt)
    if canon and (tf != rf or tt != rt): corrected += 1
    attr[c['id']] = (f, t)
print(f"Attribution: {corrected} messages corrected from the text, out of {len(comms)}")

# ---------------- The "about" dimension (entities named in the text) ----------------
# Recomputed here because sender/recipient are excluded from their own mention list, and
# who the sender IS has just changed for the corrected messages.
name_list = sorted(ent_names.keys(), key=len, reverse=True)
mention_counter = collections.Counter()
for c in comms:
    txt = c.get('content') or ''
    f, t = attr[c['id']]
    ment = []
    for name in name_list:
        if name in (f, t): continue
        if re.search(r'\b' + re.escape(name) + r'\b', txt):
            ment.append(ent_names[name])
    c['mentions'] = ment
    for m in ment: mention_counter[m] += 1
print("Most-cited entities:", [(nodes[k]['name'], v) for k, v in mention_counter.most_common(5)])

# ---------------- commGroups (Louvain res=1.3) + per-group topics ----------------
# Same parameters as step 2 (resolution=1.3, seed=42) but over the corrected graph, so any
# difference in the output comes from the attribution and not from the clustering settings.
pairs = collections.Counter()
for c in comms:
    f, t = attr[c['id']]
    a, b = ent_names.get(f), ent_names.get(t)
    if a and b and a != b: pairs[tuple(sorted((a, b)))] += 1
G = nx.Graph()
for (a, b), w in pairs.items(): G.add_edge(a, b, weight=w)
cl = sorted(nx.algorithms.community.louvain_communities(G, weight='weight', seed=42, resolution=1.3),
            key=len, reverse=True)
node2grp = {m: gi for gi, members in enumerate(cl) for m in members}

def label_for(members):
    names = set(ents[m]['name'] for m in members)
    if 'Boss' in names or 'Mrs. Money' in names: return 'Pseudonym Network'
    if 'Green Guardians' in names or 'Reef Guardian' in names: return 'Environment & Conservation'
    if 'Clepper Jensen' in names or 'Miranda Jordan' in names: return 'Journalists'
    # Communities are labelled by looking for known "anchor" members rather than by their
    # index, because Louvain does not guarantee a stable group ordering between runs.
    # After the attribution fix the old macro-faction "Sailor Shift & Logistics" splits in
    # two: those operating at sea (vessels/harbors) and those handling permits (Council,
    # Nadia Conti) -- which is exactly the corrupt-permits side of the Task 4 dossier.
    if 'Nadia Conti' in names or 'Oceanus City Council' in names: return 'Institutions & Permits'
    if 'Mako' in names or 'V. Miesel Shipping' in names: return 'Vessels & Maritime Operations'
    return ents[max(members, key=lambda x: ents[x].get('degree', 0))]['name']

tlabel = {t['id']: t['label'] for t in d['topics']}
commGroups = []
for gi, members in enumerate(cl):
    ms = sorted(members, key=lambda x: ents[x].get('degree', 0), reverse=True)
    tc = collections.Counter()
    for c in comms:
        f = ent_names.get(attr[c['id']][0])
        if f is not None and node2grp.get(f) == gi and c.get('topic', -1) >= 0:
            tc[tlabel[c['topic']]] += 1
    commGroups.append({'id': gi, 'label': label_for(members), 'size': len(ms),
                       'members': [ents[m]['name'] for m in ms],
                       'topics': [{'label': k, 'count': v} for k, v in tc.most_common(4)]})
for nid, n in nodes.items():
    if n['type'] == 'Entity': n['comm_group'] = node2grp.get(nid, -1)
d['commGroups'] = commGroups

# ---------------- Write out both artefacts ----------------
# The JSON is the working copy for the next pipeline step; data.js is the same payload
# wrapped in `window.VAST_DATA = ...` so the dashboard can load it from a file:// page
# with a plain <script> tag, with no server and no CORS problem.
json.dump(d, open(JSON_PATH, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
with open(DATA_JS, 'w', encoding='utf-8') as f:
    f.write('// AUTO-GENERATED from data/processed/vast_mc3_optimized.json — DO NOT EDIT BY HAND.\n')
    f.write(f"// {len(d['nodes'])} nodes, {len(d['links'])} links. BERTopic topics ({len(d['topics'])}). "
            f"'about' mentions. Louvain comm res=1.3 over the CORRECTED attribution.\n")
    f.write('window.VAST_DATA = ')
    json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\n')
print('OK. data.js:', round(os.path.getsize(DATA_JS) / 1024), 'KB')
for g in commGroups:
    print(f"  G{g['id']} {g['label']} ({g['size']}): " + ", ".join(f"{t['label']}({t['count']})" for t in g['topics'][:2]))
    print(f"     {', '.join(g['members'][:8])}")
