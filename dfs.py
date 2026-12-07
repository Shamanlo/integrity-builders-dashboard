"""Thin DataForSEO client. DATAFORSEO_AUTH = base64("login:password"), from an env var or a GitHub secret. Never commit it."""
import base64, json, os, time, urllib.error, urllib.request

API = "https://api.dataforseo.com/v3/"
# Either DATAFORSEO_LOGIN + DATAFORSEO_PASSWORD (from app.dataforseo.com > API Access), or DATAFORSEO_AUTH = base64("login:password").
_LOGIN, _PASS = os.environ.get("DATAFORSEO_LOGIN", "").strip(), os.environ.get("DATAFORSEO_PASSWORD", "").strip()
AUTH = base64.b64encode(f"{_LOGIN}:{_PASS}".encode()).decode() if _LOGIN and _PASS else os.environ.get("DATAFORSEO_AUTH", "").strip()
RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw")
os.makedirs(RAW, exist_ok=True)
SPENT = {"usd": 0.0}


def call(path, body=None, tries=3):
    if not AUTH:
        raise SystemExit("No DataForSEO login: set DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD (or DATAFORSEO_AUTH) as repo secrets")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, method="POST" if body is not None else "GET", data=data,
                                 headers={"Authorization": "Basic " + AUTH, "Content-Type": "application/json"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                res = json.load(r)
            SPENT["usd"] += float(res.get("cost") or 0)
            return res
        except urllib.error.HTTPError as e:
            if e.code in (401, 402, 403):
                raise SystemExit(f"DataForSEO refused the login ({e.code}). Check the API login and password at app.dataforseo.com > API Access.")
            if i == tries - 1:
                raise
            print("retry", path, e)
            time.sleep(5 * (i + 1))
        except (urllib.error.URLError, TimeoutError) as e:
            if i == tries - 1:
                raise
            print("retry", path, e)
            time.sleep(5 * (i + 1))


def save(name, data):
    with open(os.path.join(RAW, name + ".json"), "w") as f:
        json.dump(data, f)


def load(name, default=None):
    p = os.path.join(RAW, name + ".json")
    if not os.path.exists(p):
        return default
    with open(p) as f:
        return json.load(f)


def first_task(res):
    t = (res or {}).get("tasks") or [{}]
    return t[0]
