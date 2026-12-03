"""Author-keyword normalisation (revision 1).

Step 1  automatic cleaning: lower case; remove '#', '>', trademark marks, '(mesh)', '(r)', '(tm)';
        Greek beta and 'beta(3)'/'beta3'/'beta 3' -> 'beta-3'; drop parenthetical abbreviations;
        unify hyphen / space variants; British -> American spelling; singular/plural.
Step 2  manual synonym classes (MERGE) applied to the cleaned key.
Step 3  removal of (a) search terms and their synonyms/abbreviations (SEARCH_CLASS) and
        (b) generic terms without topical content (GENERIC).
build_thesaurus(raw_keywords) returns a table raw -> preferred label, status.
"""
import re
from collections import Counter, defaultdict

UK_US = {"ageing": "aging", "randomised": "randomized", "randomisation": "randomization", "behaviour": "behavior",
         "behavioural": "behavioral", "paediatric": "pediatric", "paediatrics": "pediatrics", "oestrogen": "estrogen",
         "haematuria": "hematuria", "anaesthesia": "anesthesia", "tumour": "tumor", "centre": "center", "programme": "program",
         "characterisation": "characterization", "utilisation": "utilization", "optimisation": "optimization", "colour": "color"}
KEEP_S = {"diabetes", "mellitus", "sclerosis", "cystitis", "nhanes", "aids", "analysis", "syndromes", "status", "virus",
          "stress", "urinalysis", "fibrosis", "prostatitis", "pelvis", "process", "access", "illness", "fitness", "mass",
          "series", "covid", "physics", "dynamics", "kinetics", "ethics", "statistics", "genetics", "economics", "basis",
          "diagnosis", "prognosis", "hypothesis", "synthesis", "meta-analysis", "biofeedback", "urodynamics", "geriatrics",
          "pediatrics", "pharmacokinetics", "pharmacodynamics", "therapeutics", "antimuscarinics", "anticholinergics",
          "metabolomics", "proteomics", "genomics", "bioinformatics", "ergonomics", "gynecology", "lupus", "bph"}

def _sing(w):
    if w in KEEP_S or len(w) <= 3: return w
    if w.endswith("ies") and len(w) > 4: return w[:-3] + "y"
    if w.endswith(("ss", "us", "is", "os")): return w
    if w.endswith("s"): return w[:-1]
    return w

def clean(k):
    k = k.strip().lower()
    k = re.sub(r"[®™]", "", k)
    k = re.sub(r"^[#>*\s]+|[\s.;,:*\]]+$", "", k)
    k = re.sub(r"\((?:mesh|r|tm)\)", "", k)
    k = k.replace("β", "beta-").replace("ß", "beta-")
    k = re.sub(r"beta[\s-]*\(?3\)?[\s-]*", "beta-3 ", k)
    k = re.sub(r"\(s\)", "s", k)
    k2 = re.sub(r"\s*\([^)]*\)\s*", " ", k).strip()      # drop parenthetical abbreviations
    k = k2 if k2 else k
    k = re.sub(r"\s*-\s*", "-", k)
    k = re.sub(r"\s+", " ", k).strip(" -")
    return k

def key(k):
    """Matching key: cleaned, hyphen = space, commas removed, UK->US, singular."""
    k = clean(k).replace("-", " ").replace(",", " ").replace("/", " / ").replace("'", "").replace("’", "")
    w = [UK_US.get(x, x) for x in k.split()]
    w = [_sing(x) for x in w]
    return " ".join(w)

# ---- manual synonym classes: preferred label -> list of variant keys (already passed through key()) ----
SEARCH_CLASS = {
 "overactive bladder": ["overactive bladder", "oab", "overactive bladder syndrome", "oab syndrome", "urinary bladder overactive",
    "overactive urinary bladder", "bladder overactivity", "bladder hyperactivity", "over active bladder", "overactive bladder symptom",
    "oab symptom", "overactive bladder disease", "overactive bladder condition", "hyperactive bladder", "overactivity bladder",
    "bladder overactive", "urinary bladder overactivity", "overactive bladder oab"],
 "urgency urinary incontinence": ["urgency urinary incontinence", "urge urinary incontinence", "uui", "urge incontinence",
    "urgency incontinence", "urinary incontinence urge", "urinary urge incontinence", "urinary incontinence urgency", "urge",
    "urgency urinary incontinence uui", "urgency incontinence urinary"],
 "urgency": ["urgency", "urinary urgency", "urgency symptom", "bladder urgency"],
}
MERGE = {
 "lower urinary tract symptoms": ["lower urinary tract symptom", "lut", "lower urinary tract symptom lut", "luts", "lower urinary tract symptom luts"],
 "antimuscarinics": ["antimuscarinic", "antimuscarinics", "anticholinergic", "anticholinergics", "muscarinic antagonist",
    "muscarinic receptor antagonist", "cholinergic antagonist", "antimuscarinic agent", "antimuscarinic drug", "anticholinergic drug",
    "anticholinergic agent", "anticholinergic medication", "antimuscarinic medication", "antimuscarinic therapy", "anticholinergic therapy",
    "muscarinic receptor antagonism", "antimuscarinic treatment", "anticholinergic treatment", "anti muscarinic", "anti cholinergic"],
 "beta-3 adrenoceptor agonists": ["beta 3 agonist", "beta 3 adrenoceptor agonist", "beta 3 adrenergic agonist", "beta 3 adrenergic receptor agonist",
    "adrenergic beta 3 receptor agonist", "beta 3 adrenoreceptor agonist", "beta 3 ar agonist", "beta 3 adrenergic receptor agonist",
    "adrenergic beta 3 receptor agonists", "beta 3 receptor agonist", "beta 3 adrenergic agonists"],
 "beta-3 adrenoceptor": ["beta 3 adrenoceptor", "beta 3 adrenergic receptor", "beta 3 adrenoreceptor", "adrenergic beta 3 receptor", "beta 3 receptor"],
 "botulinum toxin": ["botulinum toxin", "botulinum toxin a", "botulinum toxin type a", "onabotulinumtoxina", "onabotulinumtoxin a",
    "onabotulinum toxin a", "onabotulinumtoxin", "botox", "bont a", "btx a", "bont", "botulinum neurotoxin", "botulinum neurotoxin a",
    "botulinum", "botulinum toxin a injection", "intradetrusor botulinum toxin", "intravesical botulinum toxin", "botulinum a toxin",
    "botulinum toxin injection", "onabotulinumtoxina injection", "botulinum neurotoxin type a", "abobotulinumtoxina", "incobotulinumtoxina"],
 "tibial nerve stimulation": ["tibial nerve stimulation", "percutaneous tibial nerve stimulation", "posterior tibial nerve stimulation",
    "transcutaneous tibial nerve stimulation", "ptn", "ptns", "ttns", "tns", "tibial neuromodulation", "tibial nerve", "posterior tibial nerve",
    "percutaneous tibial nerve evaluation", "transcutaneous posterior tibial nerve stimulation", "percutaneous posterior tibial nerve stimulation",
    "tibial nerve neuromodulation", "implantable tibial nerve stimulation", "implantable tibial neuromodulation", "tibial nerve stimulator",
    "posterior tibial nerve stimulator", "transcutaneous tibial nerve stimulator", "ptn stimulation"],
 "sacral neuromodulation": ["sacral neuromodulation", "sacral nerve stimulation", "snm", "interstim", "sacral nerve neuromodulation",
    "sacral neurostimulation", "sacral nerve modulation", "sacral neuromodulation therapy", "sacral nerve stimulator", "sacral neuromodulator"],
 "nhanes": ["nhanes", "national health and nutrition examination survey", "national health and nutrition examination survey nhanes"],
 "cross-sectional study": ["cross sectional study", "cross sectional", "cross sectional analysis", "cross sectional design", "cross sectional survey study"],
 "quality of life": ["quality of life", "qol", "health related quality of life", "hrqol", "hrql", "health related qol"],
 "urodynamics": ["urodynamic", "urodynamics", "urodynamic study", "urodynamics study", "urodynamic testing", "urodynamic test",
    "urodynamic evaluation", "urodynamic investigation", "uds"],
 "detrusor overactivity": ["detrusor overactivity", "do", "detrusor hyperactivity", "detrusor instability", "idiopathic detrusor overactivity", "overactive detrusor"],
 "benign prostatic hyperplasia": ["benign prostatic hyperplasia", "bph", "benign prostatic hypertrophy", "prostatic hyperplasia", "benign prostate hyperplasia"],
 "interstitial cystitis/bladder pain syndrome": ["interstitial cystitis", "ic", "bladder pain syndrome", "painful bladder syndrome", "ic / bp",
    "interstitial cystitis / bladder pain syndrome", "interstitial cystitis / painful bladder syndrome", "ic bp", "bladder pain syndrome / interstitial cystitis"],
 "stress urinary incontinence": ["stress urinary incontinence", "sui", "stress incontinence", "urinary incontinence stress"],
 "mixed urinary incontinence": ["mixed urinary incontinence", "mui", "mixed incontinence", "urinary incontinence mixed"],
 "urinary incontinence": ["urinary incontinence", "ui", "incontinence urinary"],
 "multiple sclerosis": ["multiple sclerosis", "ms", "multiples sclerosis"],
 "spinal cord injury": ["spinal cord injury", "sci", "spinal cord injurie"],
 "parkinson's disease": ["parkinson disease", "parkinsons disease", "parkinson s disease", "pd", "parkinson"],
 "mid-urethral sling": ["midurethral sling", "mid urethral sling", "mus"],
 "pelvic floor muscle training": ["pelvic floor muscle training", "pfmt", "pelvic floor muscle exercise", "pelvic floor exercise",
    "pelvic floor training", "pelvic floor muscle therapy"],
 "older adults": ["older adult", "elderly", "older people", "aged", "older person", "elderly people", "elderly patient", "geriatric",
    "geriatrics", "older patient", "older individual", "aged 80 and over", "frail elderly"],
 "aging": ["aging"],
 "urinary microbiome": ["urinary microbiome", "urobiome", "urinary microbiota", "microbiome", "microbiota", "bladder microbiome", "urinary microbiology"],
 "depression": ["depression", "depressive symptom", "depressive disorder", "major depressive disorder"],
 "meta-analysis": ["meta analysis", "metaanalysi", "meta analyse"],
 "systematic review": ["systematic review"],
 "randomized controlled trial": ["randomized controlled trial", "rct", "randomized clinical trial", "randomised controlled trial"],
 "machine learning": ["machine learning", "machine learning algorithm"],
 "artificial intelligence": ["artificial intelligence", "ai"],
 "mendelian randomization": ["mendelian randomization", "mendelian randomization analysis", "two sample mendelian randomization"],
 "patient-reported outcomes": ["patient reported outcome", "pro", "patient reported outcome measure", "prom"],
 "nocturia": ["nocturia"],
 "bladder outlet obstruction": ["bladder outlet obstruction", "boo", "bladder outflow obstruction"],
 "underactive bladder": ["underactive bladder", "uab"],
 "detrusor underactivity": ["detrusor underactivity", "du"],
 "neurogenic detrusor overactivity": ["neurogenic detrusor overactivity", "ndo"],
 "neurogenic bladder": ["neurogenic bladder", "neurogenic lower urinary tract dysfunction", "nlutd", "neurogenic bladder dysfunction", "urinary bladder neurogenic"],
 "pelvic organ prolapse": ["pelvic organ prolapse", "pop"],
 "body mass index": ["body mass index", "bmi"],
 "radiofrequency": ["radiofrequency", "radio frequency", "radiofrequency therapy"],
 "covid-19": ["covid 19", "covid", "sars cov 2", "coronavirus"],
 "frailty": ["frailty", "frail"],
 "vibegron": ["vibegron"], "mirabegron": ["mirabegron"],
 "rat": ["rat"],
 "electrical stimulation": ["electrical stimulation", "electric stimulation", "electric stimulation therapy", "electrical stimulation therapy", "electrostimulation"],
 "transcutaneous electrical nerve stimulation": ["transcutaneous electrical nerve stimulation", "transcutaneous electric nerve stimulation", "ten"],
 "pediatrics": ["pediatric", "pediatrics", "paediatric", "paediatrics", "child", "children"],
 "solifenacin": ["solifenacin", "solifenacin succinate"],
 "trospium": ["trospium", "trospium chloride"],
 "tension-free vaginal tape": ["tension free vaginal tape", "tvt"],
 "overactive bladder symptom score": ["overactive bladder symptom score", "oabss", "oab symptom score", "oab s"],
 "diabetes mellitus": ["diabetes", "diabetes mellitus"],
 "urinary frequency": ["urinary frequency", "frequency", "daytime frequency"],
 "pelvic floor dysfunction": ["pelvic floor dysfunction", "pelvic floor disorder", "pelvic floor disorders", "pfd"],
 "questionnaire": ["questionnaire", "surveys and questionnaire", "questionnaire survey"],
 "micturition": ["micturition", "urination"],
 "adverse events": ["adverse event", "adverse effect", "side effect"],
}
GENERIC = {"study", "injection", "therapy", "treatment", "bladder", "overactive", "urinary", "urinary bladder", "incontinence",
           "urinary tract", "woman", "women", "man", "men", "efficacy", "safety", "prevalence", "risk factor",
           "association", "management", "diagnosis", "review", "human", "humans", "female", "male", "adult", "outcome", "outcomes",
           "therapeutic", "therapeutics", "treatment outcome", "symptom", "patient", "drug therapy", "type a"}

def _maps():
    m = {}
    for lab, vs in SEARCH_CLASS.items():
        for v in vs: m[key(v)] = (lab, "excluded: search term or defining symptom")
    for lab, vs in MERGE.items():
        for v in vs + [lab]: m.setdefault(key(v), (lab, "merged"))
    for g in GENERIC: m.setdefault(key(g), (g, "excluded: generic"))
    return m
MAP = _maps()

def preferred(raw):
    """raw author keyword -> (preferred label or None if excluded, status)"""
    kk = key(raw)
    if not kk: return None, "empty"
    if kk in MAP:
        lab, st = MAP[kk]
        return (None if st.startswith("excluded") else lab), st
    return kk, "auto"

def build_thesaurus(raw_counts):
    """raw_counts: Counter of raw keyword strings (lower-cased). Returns rows and a raw->label dict.
    Labels for auto classes = the most frequent cleaned variant."""
    groups = defaultdict(Counter)
    for raw, n in raw_counts.items():
        lab, st = preferred(raw)
        groups[(lab, st if not st.startswith("excluded") else st)][clean(raw)] += n
    best = {}
    for (lab, st), c in groups.items():
        if lab is not None and st == "auto": best[lab] = c.most_common(1)[0][0]
    rows, rmap = [], {}
    for raw, n in raw_counts.items():
        lab, st = preferred(raw)
        final = None if lab is None else best.get(lab, lab)
        rmap[raw] = final
        rows.append(dict(raw_keyword=raw, n=n, preferred_term=final if final else "", status=st))
    return rows, rmap
