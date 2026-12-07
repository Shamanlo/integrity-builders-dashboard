"""Pull fresh data from DataForSEO into raw/.  Usage: python3 pull.py [serps|live|ai|all]
A full run costs roughly $3-5 (Maps grid, ~26 Google searches, ~60 AI answers, Labs and backlinks)."""
import json, math, sys, time
from concurrent.futures import ThreadPoolExecutor
import config as C
from dfs import call, save, load, first_task, SPENT

ORG_LOCATIONS = ["Burlington,Iowa,United States", "Iowa,United States"]


def grid_points():
    dlat = C.MILES / 69.0
    dlng = C.MILES / (69.0 * math.cos(math.radians(C.LAT)))
    h = C.GRID // 2
    return [(r, c, round(C.LAT + (h - r) * dlat, 7), round(C.LNG + (c - h) * dlng, 7))
            for r in range(C.GRID) for c in range(C.GRID)]


def post(kind, tasks):
    ids, failed = [], []
    for i in range(0, len(tasks), 100):
        res = call(f"serp/google/{kind}/task_post", tasks[i:i + 100])
        for t, sent in zip(res.get("tasks") or [], tasks[i:i + 100]):
            if t.get("status_code") == 20100:
                ids.append(t["id"])
            else:
                failed.append((sent, t.get("status_code"), t.get("status_message")))
    return ids, failed


def wait(kind, ids, limit_s=1500):
    got, start = {}, time.time()
    while len(got) < len(ids) and time.time() - start < limit_s:
        for tid in [i for i in ids if i not in got]:
            t = first_task(call(f"serp/google/{kind}/task_get/advanced/{tid}"))
            if t.get("status_code") == 20000:
                got[tid] = {"tag": (t.get("data") or {}).get("tag"), "result": t.get("result")}
            elif t.get("status_code") not in (40601, 40602, 40100):
                print(kind, tid, t.get("status_code"), t.get("status_message"))
                got[tid] = {"tag": (t.get("data") or {}).get("tag"), "result": None, "error": t.get("status_message")}
        print(kind, len(got), "/", len(ids))
        if len(got) < len(ids):
            time.sleep(30)
    return got


def serps():
    maps = [{"keyword": kw, "language_code": "en", "depth": 20, "location_coordinate": f"{la},{ln},{C.ZOOM}",
             "tag": json.dumps({"kw": kw, "r": r, "c": c, "lat": la, "lng": ln})}
            for kw in C.MAPS_KW for r, c, la, ln in grid_points()]
    maps_ids, bad = post("maps", maps)
    print("maps posted", len(maps_ids), "failed", len(bad), bad[:2])
    org_ids = []
    for group, kws in (("local", C.LOCAL_KW), ("parts", C.PARTS_KW)):
        for loc in ORG_LOCATIONS:
            tasks = [{"keyword": k, "language_code": "en", "location_name": loc, "depth": 20, "device": "desktop",
                      "tag": json.dumps({"kw": k, "group": group, "loc": loc})} for k in kws]
            ids, bad = post("organic", tasks)
            print("organic", group, loc, "posted", len(ids), "failed", len(bad), bad[:1])
            if ids:
                org_ids += ids
                break
    save("maps_results", wait("maps", maps_ids))
    save("organic_results", wait("organic", org_ids))


def run(name, path, body):
    try:
        res = call(path, [body])
        t = first_task(res)
        print(name, t.get("status_code"), t.get("status_message"), "cost", t.get("cost"))
        save(name, res)
    except Exception as e:  # keep going: one failed source must not stop the report
        print(name, "ERR", e)


def live():
    US = {"location_name": "United States", "language_code": "en"}
    run("gbp", "business_data/google/my_business_info/live",
        {"keyword": C.GBP_QUERY, "location_coordinate": f"{C.LAT},{C.LNG}", "language_code": "en"})
    run("ranked", "dataforseo_labs/google/ranked_keywords/live",
        {"target": C.DOMAIN, **US, "limit": 300, "order_by": ["keyword_data.keyword_info.search_volume,desc"]})
    run("competitors", "dataforseo_labs/google/competitors_domain/live", {"target": C.DOMAIN, **US, "limit": 20})
    run("hist", "dataforseo_labs/google/historical_rank_overview/live", {"target": C.DOMAIN, **US})
    run("bl_summary", "backlinks/summary/live", {"target": C.DOMAIN, "include_subdomains": True})
    run("bl_refdomains", "backlinks/referring_domains/live", {"target": C.DOMAIN, "limit": 100, "order_by": ["rank,desc"]})
    run("bl_anchors", "backlinks/anchors/live", {"target": C.DOMAIN, "limit": 30, "order_by": ["backlinks,desc"]})
    for d in C.BENCH:
        run("bench_" + d.replace(".", "_"), "backlinks/summary/live", {"target": d, "include_subdomains": True})
    kws = list(dict.fromkeys(C.LOCAL_KW + C.PARTS_KW + C.MAPS_KW))
    run("volume", "keywords_data/google_ads/search_volume/live",
        {"keywords": kws, "location_name": "Iowa,United States", "language_code": "en"})
    run("volume_us", "keywords_data/google_ads/search_volume/live",
        {"keywords": kws, "location_name": "United States", "language_code": "en"})


def model_names(res):
    out = []
    def walk(x):
        if isinstance(x, dict):
            n = x.get("model_name") or x.get("name")
            if isinstance(n, str):
                out.append(n)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk((res or {}).get("tasks"))
    return list(dict.fromkeys(out))


def pick_model(engine, cfg):
    try:
        names = model_names(call(f"ai_optimization/{engine}/llm_responses/models"))
    except Exception as e:
        print(engine, "models ERR", e)
        names = []
    for p in cfg["prefer"]:
        for n in names:
            if p in n.lower():
                return n
    return names[0] if names else cfg["prefer"][0]


def ask(engine, model, web, prompt):
    base = {"user_prompt": prompt, "model_name": model, "max_output_tokens": 1500}
    tries = [{**base, "web_search": True, "web_search_country_iso_code": "US"}, {**base, "web_search": True}, base] if web else [base]
    for i, body in enumerate(tries):  # some models refuse the country field, some refuse web search: step down
        t = first_task(call(f"ai_optimization/{engine}/llm_responses/live", [body]))
        if t.get("status_code") == 20000 or i == len(tries) - 1:
            break
        print(engine, "retrying with fewer web fields:", t.get("status_message"))
    return {"status": t.get("status_code"), "message": t.get("status_message"), "result": t.get("result"),
            "web": body.get("web_search", False)}


def ai():
    out = load("ai_responses", {}) or {}
    for engine, cfg in C.ENGINES.items():
        model = pick_model(engine, cfg)
        print("AI", engine, "model", model)
        todo = [p for p, _ in C.AI_PROMPTS if not (out.get(engine, {}).get(p, {}).get("status") == 20000)]
        with ThreadPoolExecutor(6) as ex:
            res = list(ex.map(lambda p: (p, ask(engine, model, cfg["web"], p)), todo))
        out.setdefault(engine, {}).update({p: {**r, "model": model} for p, r in res})
        ok = sum(1 for v in out[engine].values() if v.get("status") == 20000)
        print("AI", engine, ok, "/", len(C.AI_PROMPTS), "answered")
        save("ai_responses", out)


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in (("serps", serps), ("live", live), ("ai", ai)):
        if step in (name, "all"):
            fn()
    try:
        bal = first_task(call("appendix/user_data"))["result"][0]["money"]["balance"]
    except Exception:
        bal = "?"
    print(f"spent this run ${SPENT['usd']:.2f}, balance ${bal}")
