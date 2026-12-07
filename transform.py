"""Turn raw/ DataForSEO answers into snapshot-YYYY-MM-DD.json, the only file the page reads.
Every section is optional: a source that failed becomes an empty section, and the page says so."""
import collections, datetime, json, os, re
from urllib.parse import urlparse
import config as C
from dfs import load

NAME = re.compile(C.NAME_RE, re.I)
DOM = re.compile(C.DOMAIN_RE, re.I)
today = datetime.date.today().isoformat()


def res0(name):
    raw = load(name)
    try:
        t = raw["tasks"][0]
        return (t.get("result") or [None])[0] if t.get("status_code") == 20000 else None
    except (TypeError, KeyError, IndexError):
        return None


def host(u):
    try:
        return urlparse(u).netloc.lower().removeprefix("www.")
    except Exception:
        return ""


def is_me(item):
    return bool(NAME.search(item.get("title") or "")) or bool(DOM.search(item.get("domain") or item.get("url") or ""))


# ---------- Google Business Profile ----------
gbp = {"found": False}
g = res0("gbp")
if g and g.get("items"):
    it = g["items"][0]
    rating = it.get("rating") or {}
    gbp = {"found": bool(NAME.search(it.get("title") or "")), "name": it.get("title"), "category": it.get("category"),
           "rating": rating.get("value"), "reviews": rating.get("votes_count") or 0, "photos": it.get("total_photos"),
           "address": it.get("address"), "cid": it.get("cid"), "claimed": it.get("is_claimed"),
           "extra_categories": it.get("additional_categories") or []}

# ---------- Maps grid ----------
grid, leaders = [], collections.Counter()
for tid, v in (load("maps_results", {}) or {}).items():
    tag = json.loads(v.get("tag") or "{}")
    items = [i for i in ((v.get("result") or [{}])[0] or {}).get("items") or [] if i.get("type") == "maps_search"]
    mine = next((i for i in items if (gbp.get("cid") and str(i.get("cid")) == str(gbp.get("cid"))) or is_me(i)), None)
    status = "no_results" if not items else ("ranked" if mine else "not_top20")
    grid.append({"keyword": tag.get("kw"), "row": tag.get("r"), "col": tag.get("c"), "lat": tag.get("lat"), "lng": tag.get("lng"),
                 "rank": mine.get("rank_group") if mine else None, "status": status,
                 "leader": items[0].get("title") if items else None})
    for i in items[:3]:
        if not is_me(i):
            leaders[(tag.get("kw"), i.get("title"))] += 1
grid.sort(key=lambda r: (C.MAPS_KW.index(r["keyword"]) if r["keyword"] in C.MAPS_KW else 99, r["row"], r["col"]))
maps_top3 = [{"keyword": k, "business": b, "top3_points": n} for (k, b), n in leaders.most_common()]

# ---------- Search volumes ----------
vol = {}
for name in ("volume", "volume_us"):
    raw = load(name) or {}
    for t in raw.get("tasks") or []:
        for r in t.get("result") or []:
            if r and r.get("keyword"):
                vol.setdefault(name, {})[r["keyword"].lower()] = {"volume": r.get("search_volume"), "cpc": r.get("cpc"),
                                                                   "competition": r.get("competition")}

# ---------- Organic SERPs ----------
serps = []
for tid, v in (load("organic_results", {}) or {}).items():
    tag = json.loads(v.get("tag") or "{}")
    r0 = (v.get("result") or [{}])[0] or {}
    items = r0.get("items") or []
    org = [i for i in items if i.get("type") == "organic"]
    mine = next((i for i in org if DOM.search(i.get("domain") or "")), None)
    pack = [i for i in items if i.get("type") == "local_pack"]
    mypack = next((i for i in pack if is_me(i)), None)
    types = {i.get("type") for i in items}
    kw = tag.get("kw")
    vv = (vol.get("volume_us") or {}).get((kw or "").lower(), {})
    vi = (vol.get("volume") or {}).get((kw or "").lower(), {})
    serps.append({"keyword": kw, "group": tag.get("group"), "location": tag.get("loc"),
                  "organic_rank": mine.get("rank_group") if mine else None, "ranking_url": mine.get("url") if mine else None,
                  "local_pack_shown": bool(pack), "local_pack_rank": mypack.get("rank_group") if mypack else None,
                  "ai_overview": "ai_overview" in types, "shopping": bool(types & {"shopping", "popular_products", "product_considerations"}),
                  "top_result": host(org[0].get("url")) if org else None,
                  "top3": [host(i.get("url")) for i in org[:3]],
                  "volume": vv.get("volume"), "volume_ia": vi.get("volume"), "cpc": vv.get("cpc") or vi.get("cpc")})
order = C.LOCAL_KW + C.PARTS_KW
serps.sort(key=lambda r: order.index(r["keyword"]) if r["keyword"] in order else 99)

# Who wins the most top-3 organic spots across our searches
top_domains = collections.Counter(d for r in serps if r["group"] == "local" for d in r["top3"] if d)

# ---------- Labs: keywords, traffic, competitors ----------
rk = res0("ranked") or {}
metrics = ((rk.get("metrics") or {}).get("organic") or {})
positions = [{"position": "1", "keywords": metrics.get("pos_1", 0)},
             {"position": "2-3", "keywords": metrics.get("pos_2_3", 0)},
             {"position": "4-10", "keywords": metrics.get("pos_4_10", 0)},
             {"position": "11-20", "keywords": metrics.get("pos_11_20", 0)},
             {"position": "21-50", "keywords": sum(metrics.get(k, 0) or 0 for k in ("pos_21_30", "pos_31_40", "pos_41_50"))},
             {"position": "51-100", "keywords": sum(metrics.get(k, 0) or 0 for k in ("pos_51_60", "pos_61_70", "pos_71_80", "pos_81_90", "pos_91_100"))}]
keywords = []
for it in rk.get("items") or []:
    kd, se = it.get("keyword_data") or {}, ((it.get("ranked_serp_element") or {}).get("serp_item") or {})
    keywords.append({"keyword": kd.get("keyword"), "volume": (kd.get("keyword_info") or {}).get("search_volume"),
                     "position": se.get("rank_group"), "page": se.get("relative_url") or "/", "etv": se.get("etv")})
traffic = []
for it in (res0("hist") or {}).get("items") or []:
    o = ((it.get("metrics") or {}).get("organic") or {})
    traffic.append({"month": f"{it.get('year')}-{int(it.get('month') or 0):02d}", "traffic": round(o.get("etv") or 0),
                    "keywords": o.get("count") or 0, "top10": sum(o.get(k, 0) or 0 for k in ("pos_1", "pos_2_3", "pos_4_10"))})
traffic.sort(key=lambda r: r["month"])
traffic = traffic[-12:]
competitors = [{"domain": it.get("domain"), "shared_keywords": it.get("intersections"), "avg_position": it.get("avg_position")}
               for it in (res0("competitors") or {}).get("items") or [] if it.get("domain") != C.DOMAIN][:12]

# ---------- Backlinks ----------
def bl_row(domain, r):
    r = r or {}
    return {"domain": domain, "rank": r.get("rank"), "backlinks": r.get("backlinks"), "ref_domains": r.get("referring_domains"),
            "spam": r.get("backlinks_spam_score")}
bench = [bl_row(C.DOMAIN, res0("bl_summary"))] + [bl_row(d, res0("bench_" + d.replace(".", "_"))) for d in C.BENCH]
refdomains = [{"domain": it.get("domain"), "rank": it.get("rank"), "backlinks": it.get("backlinks"), "first_seen": (it.get("first_seen") or "")[:10]}
              for it in (res0("bl_refdomains") or {}).get("items") or []][:40]
anchors = [{"anchor": it.get("anchor") or "(empty)", "backlinks": it.get("backlinks")} for it in (res0("bl_anchors") or {}).get("items") or []][:15]

# ---------- AI answers ----------
ai_raw = load("ai_responses", {}) or {}
cat = dict(C.AI_PROMPTS)
prompts, engines, cited, rivals, models = [], [], collections.Counter(), collections.Counter(), {}
for p, category in C.AI_PROMPTS:
    row = {"prompt": p, "category": category}
    for eng, cfg in C.ENGINES.items():
        v = (ai_raw.get(eng) or {}).get(p) or {}
        if v.get("status") != 20000 or not v.get("result"):
            row[eng] = None
            continue
        r = v["result"][0] or {}
        models[eng] = r.get("model_name") or v.get("model")
        text, urls = [], []
        for it in r.get("items") or []:
            for s in it.get("sections") or []:
                text.append(s.get("text") or "")
                urls += [a.get("url") for a in s.get("annotations") or [] if a and a.get("url")]
        urls += [s.get("url") for s in r.get("search_results") or [] if s and s.get("url")]
        body = "\n".join(text)
        is_brand = category == "Brand"
        named = bool(NAME.search(body))
        is_cited = any(DOM.search(u) for u in urls)
        row[eng] = "cited" if is_cited and named else "named" if named else "cited" if is_cited else "no"
        if not is_brand:
            for rv, rx in C.RIVALS.items():
                if re.search(rx, body, re.I):
                    rivals[rv] += 1
            for d in {host(u) for u in urls if u}:
                cited[d] += 1
    vals = [row[e] for e in C.ENGINES if row.get(e)]
    row["named"] = sum(1 for x in vals if x in ("named", "cited"))
    row["answers"] = len(vals)
    prompts.append(row)
for eng, cfg in C.ENGINES.items():
    vals = [r[eng] for r in prompts if r.get(eng) and r["category"] != "Brand"]
    engines.append({"engine": cfg["label"], "key": eng, "model": models.get(eng), "answers": len(vals),
                    "named": sum(1 for x in vals if x in ("named", "cited")), "cited": sum(1 for x in vals if x == "cited")})
nb = [r for r in prompts if r["category"] != "Brand"]
answers = sum(r["answers"] for r in nb)
named_total = sum(r["named"] for r in nb)
ai_summary = {"answers": answers, "named": named_total, "visibility": (named_total / answers) if answers else None,
              "prompts": len(nb), "prompts_covered": sum(1 for r in nb if r["named"]),
              "cited": sum(e["cited"] for e in engines)}

snap = {
    "meta": {"pulled": today, "name": C.NAME, "domain": C.DOMAIN, "address": C.ADDRESS, "lat": C.LAT, "lng": C.LNG,
             "grid": C.GRID, "miles": C.MILES, "maps_kw": C.MAPS_KW, "models": models},
    "gbp": gbp, "grid": grid, "maps_top3": maps_top3,
    "serps": serps, "top_domains": [{"domain": d, "top3": n} for d, n in top_domains.most_common(10)],
    "positions": positions, "keywords_total": rk.get("total_count") or 0, "keywords": keywords[:60],
    "traffic": traffic, "competitors": competitors,
    "bench": bench, "refdomains": refdomains, "anchors": anchors,
    "ai_summary": ai_summary, "ai_engines": engines, "ai_prompts": prompts,
    "ai_rivals": [{"name": k, "answers": n} for k, n in rivals.most_common()],
    "ai_cited": [{"domain": d, "answers": n} for d, n in cited.most_common(12)],
    "audit": json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "audit.json"))),
}
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"snapshot-{today}.json")
json.dump(snap, open(out, "w"), indent=1)
print("wrote", os.path.basename(out), {k: (len(v) if isinstance(v, list) else "") for k, v in snap.items()})
