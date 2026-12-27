import re
from vocabulary import INGREDIENTS

# Reviewed brand-only labels. See README for the Janumet mapping.
BRANDS = {
    "janumet": "metformin+sitagliptin",
    "camila": "norethindrone",
    "errin": "norethindrone",
    "jolivette": "norethindrone",
    "estrostep fe": "ethinyl estradiol+norethindrone acetate+ferrous fumarate",
    "kyleena": "levonorgestrel",
    "mirena": "levonorgestrel",
    "liletta": "levonorgestrel",
    "levora": "levonorgestrel+ethinyl estradiol",
    "seasonique": "levonorgestrel+ethinyl estradiol",
    "natazia": "estradiol valerate+dienogest",
    "norinyl": "norethindrone+mestranol",
    "nuvaring": "etonogestrel+ethinyl estradiol",
    "ortho tri-cyclen": "norgestimate+ethinyl estradiol",
    "trinessa": "norgestimate+ethinyl estradiol",
    "yaz": "drospirenone+ethinyl estradiol",
    "pulmozyme": "dornase alfa",
    "verzenio": "abemaciclib",
}


def ingredients(label):
    s = " ".join(label.casefold().split())
    result = set()
    # A brand can also be the only informative text in a bracketed label.
    if re.search(r"\bjanumet\b", s):
        result.update(BRANDS["janumet"].split("+"))
    if re.search(r"\bmetformin\b", s):
        result.add("metformin")
    s = re.sub(r"\[.*?\]|nda\d+|abuse-deterrent|mg/(ml|actuat|hr)|unt/ml", " ", s)
    for part in re.split(r"[/+&;,]|\b(?:and|with)\b", s):
        part = re.sub(r"^\s*(?:[\d.]+\s*(?:ml|hr|actuat)\s+)*", "", part.strip())
        brand = next(
            (v for k, v in BRANDS.items() if (part + " ").startswith(k + " ")), None
        )
        if brand:
            result.update(brand.split("+"))
            continue
        if re.search(r"\bmetformin\b", part):
            continue
        generic = re.split(
            r"\s+\d|\s+(?:transdermal|oral|injection|tablet|capsule|extended|modified|macrocrystals)\b",
            part,
        )[0].strip()
        generic = re.sub(
            r" (hydrochloride|hydrocholoride|bitartrate|hcl|monohydrate)$", "", generic
        )
        if generic == "sitagliptin phosphate":
            generic = "sitagliptin"
        if part.startswith("vitamin b 12"):
            generic = "vitamin b12"
        if re.fullmatch("[a-z][a-z0-9 -]{1,55}", generic):
            result.add(generic)
    return sorted(result)


def unit(code, u):
    u = (u or "").strip()
    if code == "4548-4":
        return ("%", 1) if u.lower() in ("%", "percent") else ("%", None)
    if code in ("1742-6", "1920-8", "6768-6"):
        return ("U/L", 1 if u in ("U/L", "[iU]/L") else None)
    if code == "10834-0":
        return ("g/dL", {"g/L": 0.1, "g/dL": 1}.get(u))
    if code == "33914-3":
        return ("mL/min/{1.73_m2}", 1 if u == "mL/min/{1.73_m2}" else None)
    return u, 1 if u else None


def classify(label):
    names = ingredients(label)
    approved = [n for n in names if n in INGREDIENTS]
    if not approved:
        return [], "unresolved"
    if len(approved) < len(names):
        return approved, "ambiguous"
    if len(approved) > 1:
        return approved, "combination"
    if any((label.lower() + " ").startswith(k + " ") for k in BRANDS):
        return approved, "brand"
    return approved, "ingredient"
