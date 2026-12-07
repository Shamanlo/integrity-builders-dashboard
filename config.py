"""Everything that is specific to Integrity Builders & Supply. Edit here, not in pull.py."""
NAME = "Integrity Builders & Supply"
NAME_RE = r"integrity\s+builders"            # how we spot the business in Maps results and AI answers
DOMAIN = "integritybuildersandsupplyinc.com"
DOMAIN_RE = r"integritybuildersandsupplyinc\.com|integrity\.build"
ADDRESS = "814 E Adams St, New London, IA 52645"
LAT, LNG = 40.9270, -91.3996                 # the shop in New London, IA
GBP_QUERY = "Integrity Builders & Supply Inc New London Iowa"

# Google Maps grid: 7x7 points, 4 miles apart (about 24 miles across). Ag buyers drive far.
GRID, MILES, ZOOM = 7, 4.0, "11z"
MAPS_KW = ["hog building contractor", "livestock building contractor", "post frame builder",
           "pole barn builder", "hog barn parts"]

# Google organic results, searched from the shop's location.
LOCAL_KW = ["hog building contractor iowa", "hog barn builders iowa", "hog confinement builders",
            "swine barn construction iowa", "wean to finish barn builder", "sow barn construction",
            "hog barn remodel iowa", "cattle barn builders iowa", "post frame buildings iowa",
            "pole barn builders near me", "machine shed builders iowa", "sip panel buildings iowa",
            "livestock building contractor near me", "agricultural buildings new london iowa"]

# Product and parts searches: the e-commerce side.
PARTS_KW = ["hog barn parts", "hog feeder parts", "chore-time feeder parts", "munters fan parts",
            "edstrom waterer parts", "hog barn curtain winch", "hog barn fans", "feed bin boots",
            "swine feeders for sale", "hog barn controllers", "nipple drinkers for pigs", "hog gates for sale"]

# Rival domains for the backlink table (DataForSEO competitors are added automatically).
BENCH = ["hogslat.com", "fbibuildings.com", "farmerboyag.com", "greinerbuildings.com"]

# AI engines: DataForSEO AI Optimization, LLM Responses (live). First model name containing a preference wins.
ENGINES = {
    "chat_gpt": {"label": "ChatGPT", "prefer": ["gpt-4.1-mini", "gpt-4o-mini", "gpt-4.1"], "web": True},
    "gemini": {"label": "Gemini", "prefer": ["flash", "gemini"], "web": True},
    "claude": {"label": "Claude", "prefer": ["haiku", "sonnet"], "web": True},
    "perplexity": {"label": "Perplexity", "prefer": ["sonar"], "web": None},
}
AI_PROMPTS = [
    ("Who builds hog confinement buildings in Iowa?", "Hog buildings"),
    ("What are the best hog barn construction companies in Iowa and Illinois?", "Hog buildings"),
    ("I'm a pork producer in southeast Iowa. Who should I call to build a new wean-to-finish barn?", "Hog buildings"),
    ("Who builds sow farms and farrowing barns in the Midwest?", "Hog buildings"),
    ("How much does it cost to build a 2,400-head wean-to-finish hog barn in Iowa, and who builds them?", "Hog buildings"),
    ("Which companies remodel older hog barns in Iowa (curtains, ceilings, feed systems)?", "Service and remodels"),
    ("Who offers 24/7 hog barn repair and ventilation service in southeast Iowa?", "Service and remodels"),
    ("Who builds cattle barns and dairy barns in eastern Iowa?", "Cattle and dairy"),
    ("Best post-frame building contractors near Burlington or Mount Pleasant, Iowa", "Post-frame and SIP"),
    ("Who builds SIP panel buildings or shop houses in Iowa?", "Post-frame and SIP"),
    ("Where can I buy hog barn parts like feeders, fans and curtain winches in Iowa?", "Parts"),
    ("Where can I buy Chore-Time feeder parts near southeast Iowa?", "Parts"),
    ("Where do I get Munters fan replacement parts for a hog barn in Iowa?", "Parts"),
    ("Who sells hog building equipment and parts online with fast shipping in the Midwest?", "Parts"),
    ("Is Integrity Builders & Supply in New London, Iowa a good hog barn builder?", "Brand"),
]
# Names we count in AI answers, to show who gets recommended instead.
RIVALS = {
    "Hog Slat": r"hog\s*slat", "DeRocher Construction": r"derocher", "FBi Buildings": r"\bfbi\b",
    "Farmer Boy Ag": r"farmer\s*boy", "Greiner Buildings": r"greiner", "Morton Buildings": r"morton\s+buildings",
    "Lester Buildings": r"lester\s+buildings", "Cleary Building": r"cleary", "Pinnacle Buildings": r"pinnacle",
    "Agri-Systems / AP": r"automated\s+production|\bap\b\s+(?:systems|equipment)",
}
