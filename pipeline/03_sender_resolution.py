"""
PIPELINE STEP 3 of 4  --  run after 02_topic_model.py, before 04_communities.py

THE PROBLEM (this is Task 3 of the challenge)
  Every Communication node carries radio metadata: a `sent` edge from the sender and a
  `received` edge to the recipient. Those metadata contradict the message text in 177 of
  584 cases (30%), including 31 impossible self-loops such as "Davis -> Davis", where the
  text plainly reads "Davis, Mako here".

THE SOLUTION -- TRUST THE PROTOCOL, NOT THE METADATA
  Radio procedure forces operators to open with a formula naming BOTH roles:
      "<Recipient>, <Sender> here"        e.g. "Davis, Nadia here."
      "<Recipient>, <Sender> reporting"   e.g. "Green Guardians, Sentinel reporting."
      "<Recipient>, this is <Sender>"     e.g. "Ms. Conti, this is Oceanus City Council."
      "<Sender> here to <Recipient>"      e.g. "Davis here to V. Miesel Shipping."
      "<Sender> to <Recipient>"           e.g. "V. Miesel HQ to Nadia."
  When one of these matches, both roles are pinned without ambiguity and the TEXT WINS over
  the metadata. 541 of the 584 messages carry such a formula.

THREE CONFIDENCE LEVELS, WRITTEN INTO THE DATA
  Every extraction is stamped in text_from_src / text_to_src:
    'canon' -- one of the five opening formulas. Reliable: used to correct the radio.
    'rule'  -- a weaker regex ("X here", "this is X"). Kept for inspection, NEVER corrects.
    'bert'  -- extractive QA fallback. Noisy; recorded for transparency, never corrects.
  The dashboard consumes only 'canon' (see DataModel.init). Keeping the weaker levels in the
  data instead of discarding them is what lets Tab 3 display its own margin of error.

WHY RUN BERT AT ALL IF ITS OUTPUT IS NEVER TRUSTED
  It measures the residual. It shows how many messages the transparent rules fail to cover,
  which is the honest way to report the method's coverage instead of claiming 100%.

Usage: python pipeline/03_sender_resolution.py   (requires: transformers, torch)
"""
import json, re, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_PATH = os.path.join(ROOT, 'data', 'processed', 'vast_mc3_optimized.json')
DATA_JS = os.path.join(ROOT, 'dashboard', 'data.js')

d = json.load(open(JSON_PATH, encoding='utf-8'))
nodes = {n['id']: n for n in d['nodes']}
ent_names = {n['name']: n['id'] for n in d['nodes'] if n['type'] == 'Entity'}

# --- Name matcher: full name + DISCRIMINATING tokens (at word boundaries) ---
# The naive approach -- match on the first token of a name -- fails here, because names
# share tokens: "Sailor" belongs both to the Person "Sailor Shift" and to the Organization
# "Sailor Shifts Team", and the wrong one won ("Remora here to Sailor Shifts" resolved to
# the singer instead of the team). So every AMBIGUOUS token (one appearing in more than one
# entity name) is DISCARDED, keeping only tokens that identify exactly one entity:
#   "shifts" -> Sailor Shifts Team    "shift"  -> Sailor Shift
#   "miesel" -> V. Miesel Shipping    "conti"  -> Nadia Conti
# The "miesel" alias is what lets the abbreviation "V. Miesel HQ" still resolve correctly.
ent_list = [n['name'] for n in d['nodes'] if n['type'] == 'Entity']
tok_owner = {}
for nm in ent_list:
    for t in re.findall(r"[\w'’]+", nm.lower()):
        if len(t) > 3:
            tok_owner.setdefault(t, set()).add(nm)

aliases = [(nm.lower(), nm) for nm in ent_list]
aliases += [(t, list(owners)[0]) for t, owners in tok_owner.items() if len(owners) == 1]
aliases.sort(key=lambda x: -len(x[0]))   # longest (most specific) alias first, so that
                                         # "Sailor Shifts Team" is tried before "shifts"

def find_name(frag):
    f = (frag or '').lower()
    for k, nm in aliases:
        if re.search(r'\b' + re.escape(k) + r'\b', f):
            return nm
    return None

NAME = r"[\w.'’ ]{2,32}?"

# The radio opening formulas that pin BOTH roles without ambiguity -- the core of this
# script. They are anchored to the START of the message (^) on purpose: searching the whole
# body produced false positives, e.g. "...it's a protected area" made the matcher extract
# the Location "Protected areas" as the sender. Ordered most specific -> most generic, and
# the first one that matches wins.
CANON = [
    # "<Recipient>, <Sender> here|reporting|responding"
    #   e.g. "Davis, Nadia here."  ·  "Green Guardians, Sentinel reporting."
    # The verb varies but the structure is identical. Adding reporting/responding mattered:
    # those 13 messages were exactly the ones left unresolved, and they are the same ones
    # carrying an impossible radio self-loop ("Green Guardians -> Green Guardians").
    (re.compile(rf"^\s*(?P<r>{NAME})\s*[,:]\s*(?P<s>{NAME})\s+(?:here|reporting|responding)\b", re.I), 's', 'r'),
    # "<Recipient>, this is <Sender>"   e.g. "Ms. Conti, this is Oceanus City Council."
    (re.compile(rf"^\s*(?P<r>{NAME})\s*[,:]\s*(?:this is|it'?s)\s+(?P<s>{NAME})\s*[.!,]", re.I), 's', 'r'),
    # "<Sender> here to <Recipient>"    e.g. "Davis here to V. Miesel Shipping."
    (re.compile(rf"^\s*(?P<s>{NAME})\s+here\s+to\s+(?P<r>{NAME})\s*[.!,:]", re.I), 's', 'r'),
    # "<Sender> to <Recipient>"         e.g. "V. Miesel HQ to Nadia."
    # Loosest of the five, hence last: without the trailing punctuation requirement it would
    # also swallow ordinary sentences such as "I sent the documents to Nadia".
    (re.compile(rf"^\s*(?:this is\s+)?(?P<s>{NAME})\s+to\s+(?P<r>{NAME})\s*[.!,:]", re.I), 's', 'r'),
]
# Formulas revealing only the SENDER. These are weaker: they never correct the recipient,
# which stays with the radio metadata, and they are stamped as 'rule', not 'canon'.
SENDER_ONLY = [
    re.compile(rf"^\s*(?P<s>{NAME})\s+here\b", re.I),                    # «The Lookout here!»
    re.compile(rf"(?:this is|it'?s)\s+(?P<s>{NAME})\s*[.!,]", re.I),     # «This is Nadia.»
]

def rules(txt):
    # NO sentence splitting. Cutting at the first "." truncated preambles containing
    # abbreviations ("Davis here to V. Miesel Shipping" became "Davis here to V."), which
    # silently lost the recipient. It is unnecessary anyway: the canonical formulas are
    # anchored to the start of the message, so they cannot match mid-text.
    head = (txt or '').strip()

    for rx, gs, gr in CANON:
        m = rx.match(head)
        if not m: continue
        s = find_name(m.group(gs)); r = find_name(m.group(gr))
        if s and r and s != r:
            return s, r, True          # both roles pinned by the preamble -> 'canon', the
                                       # only level allowed to override the radio metadata

    # These patterns use search() rather than match(), i.e. they are NOT anchored, so we
    # restrict them to the first 90 characters. Without that window they would pick up
    # false senders from the body of the message (the "protected area" case again).
    for rx in SENDER_ONLY:
        m = rx.search(head[:90])
        if m:
            s = find_name(m.group('s'))
            if s: return s, None, False
    return None, None, False

comms = [n for n in d['nodes'] if n.get('sub_type') == 'Communication']

# --- BERT QA fallback for the residual cases ---
# The model is loaded directly instead of through pipeline("question-answering"), which was
# removed in transformers 5.x. Framed as extractive QA: the message is the context and the
# question asks who is speaking, so the answer is a span of the text rather than a free
# generation. A softmax confidence below `thr` is rejected rather than guessed.
from transformers import AutoTokenizer, AutoModelForQuestionAnswering
import torch
import torch.nn.functional as F
print("Loading BERT QA (distilbert-base-cased-distilled-squad)...")
_tok = AutoTokenizer.from_pretrained("distilbert-base-cased-distilled-squad")
_model = AutoModelForQuestionAnswering.from_pretrained("distilbert-base-cased-distilled-squad").eval()

def qa_name(question, context, thr=0.15):
    ctx = (context or '').strip()
    if not ctx: return None
    inp = _tok(question, ctx[:400], return_tensors="pt", truncation=True, max_length=384)
    with torch.no_grad():
        out = _model(**inp)
    sp = F.softmax(out.start_logits, -1)[0]
    ep = F.softmax(out.end_logits, -1)[0]
    si = int(sp.argmax()); ei = int(ep.argmax())
    if ei < si: ei = si
    score = float(sp[si] * ep[ei])
    if score < thr: return None
    ans = _tok.decode(inp['input_ids'][0][si:ei + 1], skip_special_tokens=True)
    return find_name(ans)

n_rule_s = n_rule_r = n_bert_s = n_bert_r = 0
for i, c in enumerate(comms):
    txt = (c.get('content') or '').strip()
    ts, tr, is_canon = rules(txt[:160])
    # Provenance of the attribution, on three levels of reliability. This stamp is the most
    # important output of the whole script: the dashboard reads it to decide what it is
    # allowed to correct, and Tab 3 reads it to show how much of the result is solid.
    #   'canon' = canonical preamble "<Recipient>, <Sender> here" -> both roles unambiguous;
    #             here the TEXT BEATS the radio metadata, which are frequently reversed
    #   'rule'  = other regexes ("X here to Y", "this is X") -> useful but ambiguous on
    #             similar names, so recorded and shown, never used to correct
    #   'bert'  = QA fallback -> noisy, kept only to quantify what the rules did not cover
    src_s = ('canon' if is_canon else 'rule') if ts else None
    src_r = ('canon' if is_canon else 'rule') if tr else None
    if ts: n_rule_s += 1
    if tr: n_rule_r += 1
    if not ts:
        ts = qa_name("Who is speaking or sending this message?", txt)
        if ts: n_bert_s += 1; src_s = 'bert'
    if not tr:
        tr = qa_name("Who is this message addressed to?", txt)
        if tr: n_bert_r += 1; src_r = 'bert'
    c['text_from'] = ent_names.get(ts) if ts else None
    c['text_to'] = ent_names.get(tr) if tr else None
    c['text_from_src'] = src_s if c['text_from'] else None
    c['text_to_src'] = src_r if c['text_to'] else None
    if (i + 1) % 100 == 0:
        print(f"  {i+1}/{len(comms)}")

print(f"Sender: rules {n_rule_s} + BERT {n_bert_s} | Recipient: rules {n_rule_r} + BERT {n_bert_r}")

json.dump(d, open(JSON_PATH, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
with open(DATA_JS, 'w', encoding='utf-8') as f:
    f.write('// AUTO-GENERATED from data/processed/vast_mc3_optimized.json — DO NOT EDIT BY HAND.\n')
    f.write(f"// {len(d['nodes'])} nodes. BERTopic topics + mentions + commGroups + text_from/text_to (rules+BERT QA).\n")
    f.write('window.VAST_DATA = ')
    json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\n')
print('OK. data.js:', round(os.path.getsize(DATA_JS) / 1024), 'KB')
print('con text_from:', sum(1 for c in comms if c.get('text_from')),
      '| con text_to:', sum(1 for c in comms if c.get('text_to')))
