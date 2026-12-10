# rag_text.py - shared Arabic/English text helpers for indexing and search
import re, unicodedata

_AR_DIAC = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
_DIG = str.maketrans("\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669", "0123456789")


def norm(s: str) -> str:
    """Normalise for matching: NFKC (fixes presentation forms), strip diacritics/tatweel,
    unify alef/ya/ta-marbuta, Arabic-Indic digits to ASCII, lowercase."""
    s = unicodedata.normalize("NFKC", s or "")
    s = _AR_DIAC.sub("", s)
    s = re.sub("[\u0623\u0625\u0622\u0671]", "\u0627", s)
    s = s.replace("\u0649", "\u064a").replace("\u0629", "\u0647")
    s = s.translate(_DIG)
    return s.lower()


# concept groups: any variant matches the concept (Arabic and English)
CONCEPTS = [
    ["الزيبار", "مياه الزيبار", "مياه المعاصر", "المياه العادمه للمعاصر", "olive mill wastewater", "omw", "omww", "zibar", "zeebar", "zebar", "vegetation water"],
    ["الجفت", "olive cake", "pomace", "jift", "jeft", "olive mill solid waste"],
    ["معصره", "معاصر", "مطحنه", "معصره زيتون", "mill", "mills", "press", "presses", "olive press", "olive mill", "olive mills"],
    ["ترخيص", "رخصه", "تراخيص", "license", "licence", "licensing", "permit", "تصريح", "اذن", "ترخيص اولي", "ترخيص نهائي", "authorization"],
    ["نبع", "ينابيع", "عيون", "spring", "springs"],
    ["محميه", "محميات", "protected area", "nature reserve", "reserve", "مناطق التنوع الحيوي", "التنوع الحيوي", "biodiversity area", "biodiversity areas"],
    ["مخطط هيكلي", "المخططات الهيكليه", "structure plan", "master plan", "zoning"],
    ["حفره", "حفر", "حفره امتصاصيه", "cesspit", "pit", "evaporation pond", "ponds"],
    ["مياه جوفيه", "الاحواض", "groundwater", "aquifer"],
    ["وادي", "مجاري مائيه", "watercourse", "wadi", "stream"],
    ["تصريف", "التخلص", "disposal", "discharge", "dispose"],
    ["حمايه", "منطقه حمايه", "protection zone", "protection", "buffer"],
    ["المنطقه ج", "area c"],
    ["الزراعيه", "اراضي زراعيه", "agricultural land", "farmland"],
    ["غرامه", "عقوبه", "penalty", "fine", "penalties", "سجن", "عقوبات"],
    ["ضوضاء", "noise"],
    ["ساريه", "نافذه", "تلغي", "يلغي", "الغاء", "ملغاه", "ملغي", "repealed", "superseded", "in force"],
    ["استراتيجيه", "استراتيجيا", "strategy", "strategic plan"],
    ["اولويات", "اولويه", "priorities", "priority"],
    ["بئر", "ابار", "آبار", "well", "wells", "borehole"],
    ["موافقه بيئيه", "الموافقه البيئيه", "تقييم الاثر البيئي", "environmental approval", "environmental impact", "eia"],
    ["صرف صحي", "مياه عادمه", "wastewater", "sewage", "sewer"],
    ["زيت الزيتون", "زيت زيتون", "olive oil"],
    ["انتاج", "طاقه انتاجيه", "capacity", "production capacity", "ton per hour"],
    ["مسافه", "بعد", "distance", "setback", "separation", "ارتداد", "حرم", "المسافات"],
]
STOP = set("يتم بين near between شروط ما هي هو هل كيف اين متي من في علي الي عن مع او ان التي الذي ذلك هذا هذه ماذا كم the a an of for to in on is are what how where which and or with by at from be can do does".split())


def concept_hits(q_norm: str):
    hits, used = [], []
    for grp in CONCEPTS:
        for v in sorted(grp, key=len, reverse=True):
            if re.search(r"(?<!\w)(?:\u0648\u0627\u0644|\u0628\u0627\u0644|\u0644\u0644|\u0627\u0644|\u0648|\u0628|\u0644)?" + re.escape(v) + r"(?!\w)", q_norm):
                hits.append(grp); used.append(v); break
    return hits, used


def lex(word: str) -> str:
    return re.sub(r"[^\w]", "", word)


_AR = re.compile(r"^[\u0621-\u064a]+$")


def _tok(w: str) -> str:
    return w + ":*" if (len(w) >= 4 and _AR.match(w)) else w


def phrase(v: str) -> str:
    parts = [lex(w) for w in v.split() if lex(w)]
    if len(parts) > 1:
        return "(" + " <-> ".join(_tok(p) if i == len(parts) - 1 else p for i, p in enumerate(parts)) + ")"
    return _tok(parts[0]) if parts else ""


def clauses(query: str):
    """returns (concept-group clauses, plain-word clauses) as tsquery fragments"""
    qn = norm(query)
    groups, used = concept_hits(qn)
    rest = qn
    for u in used:
        rest = re.sub(r"(?<!\w)(?:\u0648\u0627\u0644|\u0628\u0627\u0644|\u0644\u0644|\u0627\u0644|\u0648|\u0628|\u0644)?" + re.escape(u) + r"(?!\w)", " ", rest)
    # strip definite article prefix for plain words so 'الاحواض' also matches 'احواض'
    words = [lex(w) for w in re.split(r"\s+", rest) if lex(w) and lex(w) not in STOP and len(lex(w)) > 1]
    gcl = []
    for g in groups:
        alts = [phrase(norm(v)) for v in g]
        gcl.append("(" + " | ".join(a for a in alts if a) + ")")
    wcl = []
    for w in words:
        alts = {w}
        for pre in ("\u0648\u0627\u0644", "\u0628\u0627\u0644", "\u0644\u0644", "\u0627\u0644", "\u0648"):
            if w.startswith(pre) and len(w) > len(pre) + 2:
                alts.add(w[len(pre):])
        wcl.append("(" + " | ".join(sorted(alts)) + ")")
    return gcl, wcl


def build_queries(query: str):
    """returns (strict_tsquery, loose_tsquery) strings for to_tsquery('simple', ...)"""
    gcl, wcl = clauses(query)
    allc = gcl + wcl
    if not allc:
        return None, None
    strict = " & ".join(gcl[:3]) if gcl else " & ".join(wcl[:3])
    return strict, " | ".join(allc)


def medium_query(query: str):
    """middle tier: any two clauses together (when the all-concepts query finds too little)."""
    import itertools
    gcl, wcl = clauses(query)
    allc = (gcl + wcl)[:6]
    if len(allc) < 3:
        return None
    return " | ".join("(" + a + " & " + b + ")" for a, b in itertools.combinations(allc, 2))



def group_queries(query: str):
    """one tsquery per matched concept group (used to pull the best legal passage for EACH concept
    when a question spans several documents, e.g. mill + protected area)."""
    groups, _ = concept_hits(norm(query))
    out = []
    for g in groups:
        alts = [phrase(norm(v)) for v in g]
        out.append("(" + " | ".join(a for a in alts if a) + ")")
    return out


GENERIC_Q = set(norm(w) for w in ("قانون تعليمات نظام قرار لسنه لسنة رقم يجب يجوز الا اذا لم لن متطلبات تحديات اهم اولويات ما زالت سارية ساريه كم كيف ماذا اين متي "
                                  "مسموحه المسموحه مطلوبه المطلوبه المطلوب يزيد").split())


def words_query(query: str):
    """OR-query of the non-concept content words (with simple prefix/stem variants). Used to rank passages by how
    well they match the specific wording of the question (e.g. 'who grants the annual operating permit')."""
    qn = norm(query)
    groups, used = concept_hits(qn)
    rest = qn
    for u in used:
        rest = re.sub(r"(?<!\w)(?:\u0648\u0627\u0644|\u0628\u0627\u0644|\u0644\u0644|\u0627\u0644|\u0648|\u0628|\u0644)?" + re.escape(u) + r"(?!\w)", " ", rest)
    out = []
    for w in re.split(r"\s+", rest):
        w = lex(w)
        if not w or w in STOP or w in GENERIC_Q or len(w) < 3:
            continue
        alts = {w}
        for pre in ("\u0648\u0627\u0644", "\u0628\u0627\u0644", "\u0644\u0644", "\u0627\u0644", "\u0648"):
            if w.startswith(pre) and len(w) > len(pre) + 2:
                alts.add(w[len(pre):])
        for a in list(alts):
            if len(a) > 4 and a[0] in "\u064a\u062a\u0646\u0627":   # verb prefixes ي ت ن ا
                alts.add(a[1:])
        out.append("(" + " | ".join((a + ":*") if (len(a) >= 5 and not a.isdigit()) else a for a in sorted(alts)) + ")")
    return " | ".join(out) if out else None


def word_alts(query: str):
    """list of alternative-spelling sets (normalised, without wildcard) for each non-concept content word"""
    qn = norm(query)
    groups, used = concept_hits(qn)
    rest = qn
    for u in used:
        rest = re.sub(r"(?<!\w)(?:\u0648\u0627\u0644|\u0628\u0627\u0644|\u0644\u0644|\u0627\u0644|\u0648|\u0628|\u0644)?" + re.escape(u) + r"(?!\w)", " ", rest)
    out = []
    for w in re.split(r"\s+", rest):
        w = lex(w)
        if not w or w in STOP or w in GENERIC_Q or len(w) < 3:
            continue
        alts = {w}
        for pre in ("\u0648\u0627\u0644", "\u0628\u0627\u0644", "\u0644\u0644", "\u0627\u0644", "\u0648"):
            if w.startswith(pre) and len(w) > len(pre) + 2:
                alts.add(w[len(pre):])
        out.append(alts)
    return out
