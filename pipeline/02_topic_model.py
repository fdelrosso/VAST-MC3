"""
PIPELINE STEP 2 of 4  --  run after 01_ingestion.ipynb, before 03_sender_resolution.py

WHAT IT DOES
  Adds three derived fields to the graph and rewrites both data/processed/
  vast_mc3_optimized.json and dashboard/data.js:
    topic       BERTopic cluster id for every message (what it is about)
    mentions    entities named inside the message text (the "about" dimension)
    commGroups  Louvain communities over the communication network

WHY BERTOPIC AND NOT LDA/NMF
  584 short radio messages. Classic bag-of-words topic models need long documents and
  produce unreadable topics at this length. BERTopic embeds each message with a sentence
  transformer (semantics, not word counts), reduces the space with UMAP, clusters with
  HDBSCAN, and only then extracts descriptive n-grams with c-TF-IDF.

THE KEY PREPROCESSING DECISION
  Entity names are STRIPPED from the text before modelling. Left in, the topics organise
  themselves around places and people -- "Nemo Reef" alone dominates every cluster --
  instead of around subjects. Removing them forces the model onto the theme: permits,
  payments, movements. Generic maritime words (reef, harbor, bay, ...) go for the same reason.

REPRODUCIBILITY
  UMAP is stochastic, so random_state=42 pins it: the same run yields the same 9 clusters
  and the hand-written labels in CURATED stay aligned with their cluster ids.

WARNING -- DO NOT STOP HERE
  At this point text_from/text_to do not exist yet, so `mentions` and `commGroups` are
  computed on the RAW RADIO attribution, which is wrong in ~30% of cases. Step 4
  (04_communities.py) recomputes both on the corrected attribution. Running only this
  script leaves the dashboard showing the wrong factions.

Usage: python pipeline/02_topic_model.py
"""
import json, re, os, collections, sys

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
raw_texts = [(n.get('content') or '') for n in comms]

# ---------------- Preprocessing (strips entity names + numbers) ----------------
entity_tokens = set()
for n in d['nodes']:
    if n['type'] == 'Entity':
        for tok in re.findall(r'[a-z]+', (n.get('name') or '').lower()):
            if len(tok) > 2: entity_tokens.add(tok)

# Strip ALL entity names (people, vessels, LOCATIONS, orgs, groups) so the topics reflect
# the SUBJECT (permits, payments, movements) and not the place: left in, "Nemo Reef" alone
# is frequent enough to swallow several clusters and make them indistinguishable.
all_names = sorted(ent_names.keys(), key=len, reverse=True)
name_re = re.compile(r'\b(' + '|'.join(re.escape(n) for n in all_names) + r')\b', re.I)
# Same treatment for very frequent generic maritime words: they are the vocabulary of
# every message here, so they carry no discriminating power between topics.
generic = re.compile(r'\b(reef|harbor|harbour|bay|cove|quadrant|zone|zones|dock|point|coastline|island|islands|area|areas|boundary|shoals|waters|route)\b', re.I)

def preprocess(c):
    txt = name_re.sub(' ', (c.get('content') or ''))
    txt = generic.sub(' ', txt)
    txt = re.sub(r'\d+', ' ', txt)              # drop numbers (coordinates, permit ids, times)
    txt = re.sub(r'\s+', ' ', txt).strip()
    return txt

docs = [preprocess(c) for c in comms]

# ---------------- BERTopic ----------------
from bertopic import BERTopic
from bertopic.representation import KeyBERTInspired, MaximalMarginalRelevance
from sklearn.feature_extraction.text import CountVectorizer
from hdbscan import HDBSCAN
from umap import UMAP
from sentence_transformers import SentenceTransformer

print("Loading embedding model all-MiniLM-L6-v2 ...")
emb = SentenceTransformer("all-MiniLM-L6-v2")
vectorizer = CountVectorizer(ngram_range=(2, 3), stop_words="english", max_features=200)
umap_model = UMAP(n_neighbors=15, n_components=5, min_dist=0.0, metric='cosine', random_state=42)  # pinned: UMAP is stochastic, this keeps the run reproducible
hdb = HDBSCAN(min_cluster_size=5, min_samples=3, metric='euclidean', prediction_data=True)
rep = [KeyBERTInspired(), MaximalMarginalRelevance(diversity=0.5)]
topic_model = BERTopic(embedding_model=emb, vectorizer_model=vectorizer, umap_model=umap_model,
                       hdbscan_model=hdb, representation_model=rep,
                       calculate_probabilities=False, verbose=True)
assign, _ = topic_model.fit_transform(docs)
# Reduce to an interpretable number of topics, then re-assign the outliers (-1).
# HDBSCAN deliberately leaves hard cases unclustered; for a dashboard an "unassigned"
# bucket is not useful, so each outlier is pulled into its closest topic via c-TF-IDF.
try:
    topic_model.reduce_topics(docs, nr_topics=10)
except Exception as e:
    print("reduce_topics skip:", e)
assign = topic_model.topics_
try:
    assign = topic_model.reduce_outliers(docs, assign, strategy="c-tf-idf")
    topic_model.update_topics(docs, topics=assign, vectorizer_model=vectorizer, representation_model=rep)
except Exception as e:
    print("reduce_outliers skip:", e)
info = topic_model.get_topic_info()
print(info[['Topic', 'Count', 'Name']].to_string())

# HAND-WRITTEN labels per cluster id. BERTopic only outputs keyword lists ("permit,
# clearance, sign off"), which are unreadable as a UI legend, so each cluster was read
# and named by hand. Safe to key by id only because random_state=42 makes ids stable.
CURATED = {
    0: 'Permits & Clearance',
    1: 'Night Operations & Personnel',
    2: 'Suspicious Extraction & Surveillance',
    3: 'Conservation & Wildlife',
    4: 'Environmental Assessments',
    5: 'Music Video Production',
    6: 'Logistics & Vessel Traffic',
    7: 'Operations in Protected Areas',
    8: 'Illicit Access & Contingency',
}

topic_ids = sorted(t for t in set(assign) if t >= 0)
remap = {t: i for i, t in enumerate(topic_ids)}   # BERTopic ids are sparse -> renumber 0..K-1
topics_meta = []
for t in topic_ids:
    words = [w for w, _ in topic_model.get_topic(t)][:6]
    fid = remap[t]
    cnt = sum(1 for a in assign if a == t)
    label = CURATED.get(fid) or ' / '.join(words[:2]).title()
    topics_meta.append({'id': fid, 'label': label, 'keywords': words, 'count': cnt})
for c, a in zip(comms, assign):
    c['topic'] = remap.get(a, -1)
d['topics'] = topics_meta
print(f"\nBERTopic -> {len(topics_meta)} topic (+ {sum(1 for c in comms if c['topic']<0)} outlier)")
for tm in topics_meta:
    print(f"  [{tm['id']}] {tm['label']} ({tm['count']}) :: {', '.join(tm['keywords'][:5])}")

# ---------------- The "about" dimension (entities named in the text) ----------------
# Distinguishes talking WITH someone from talking ABOUT them: an entity can be central to
# the conversation while never sending a single message.
name_list = sorted(ent_names.keys(), key=len, reverse=True)
mention_counter = collections.Counter()
for c in comms:
    txt = (c.get('content') or '')
    s = sent.get(c['id']); r = recv.get(c['id'])
    sn = nodes[s]['name'] if s else None
    rn = nodes[r]['name'] if r else None
    ment = []
    for name in name_list:
        if name in (sn, rn): continue
        if re.search(r'\b' + re.escape(name) + r'\b', txt):
            ment.append(ent_names[name])
    c['mentions'] = ment
    for m in ment: mention_counter[m] += 1
print(f"Mentions extracted. Most-cited entities: {[(nodes[k]['name'], v) for k, v in mention_counter.most_common(5)]}")

# ---------------- commGroups (Louvain res=1.3) + per-group topics ----------------
# resolution=1.3 (above the default 1.0) deliberately favours SMALLER, more numerous
# communities: at 1.0 the network collapses into 2-3 giant blobs that say nothing about
# who works with whom. seed=42 keeps the partition reproducible.
import networkx as nx
pairs = collections.Counter()
for c in comms:
    s = sent.get(c['id']); r = recv.get(c['id'])
    if s and r and s != r: pairs[tuple(sorted((s, r)))] += 1
G = nx.Graph()
for (a, b), w in pairs.items(): G.add_edge(a, b, weight=w)
cl = sorted(nx.algorithms.community.louvain_communities(G, weight='weight', seed=42, resolution=1.3), key=len, reverse=True)
node2grp = {m: gi for gi, members in enumerate(cl) for m in members}

def label_for(members):
    names = set(ents[m]['name'] for m in members)
    if 'Green Guardians' in names or 'Reef Guardian' in names: return 'Environment & Conservation'
    if 'Boss' in names or 'Mrs. Money' in names: return 'Pseudonym Network'
    if 'Sailor Shifts Team' in names or 'V. Miesel Shipping' in names or 'Mako' in names: return 'Sailor Shift & Logistics'
    if 'Serenity' in names or 'Marlin' in names: return 'Fishing & Boating'
    if 'Clepper Jensen' in names or 'Miranda Jordan' in names: return 'Journalists'
    return ents[max(members, key=lambda x: ents[x].get('degree', 0))]['name']

tlabel = {t['id']: t['label'] for t in topics_meta}
commGroups = []
for gi, members in enumerate(cl):
    ms = sorted(members, key=lambda x: ents[x].get('degree', 0), reverse=True)
    tc = collections.Counter()
    for c in comms:
        s = sent.get(c['id'])
        if s in node2grp and node2grp[s] == gi and c.get('topic', -1) >= 0:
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
    f.write(f"// {len(d['nodes'])} nodes, {len(d['links'])} links. BERTopic topics ({len(topics_meta)}). 'about' mentions. Louvain comm res=1.3.\n")
    f.write('window.VAST_DATA = ')
    json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\n')
print('OK. data.js:', round(os.path.getsize(DATA_JS) / 1024), 'KB')
for g in commGroups:
    print(f"  G{g['id']} {g['label']} ({g['size']}): " + ", ".join(f"{t['label']}({t['count']})" for t in g['topics'][:2]))
