from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class MarketLocation:
    country_code: str
    country: str
    city: str
    currency: str


COUNTRY_MARKETS: dict[str, tuple[str, str]] = {
    "IN": ("India", "INR"),
    "US": ("United States", "USD"),
    "GB": ("United Kingdom", "GBP"),
    "IE": ("Ireland", "EUR"),
    "DE": ("Germany", "EUR"),
    "AE": ("United Arab Emirates", "AED"),
}

SALARY_BOUNDS: dict[str, tuple[int, int]] = {
    "USD": (20000, 500000),
    "GBP": (15000, 500000),
    "EUR": (15000, 500000),
    "INR": (100000, 20000000),
    "AED": (30000, 5000000),
}

COUNTRY_ALIASES = {
    "india": "IN",
    "united states": "US",
    "united states of america": "US",
    "usa": "US",
    "us": "US",
    "united kingdom": "GB",
    "uk": "GB",
    "great britain": "GB",
    "ireland": "IE",
    "germany": "DE",
    "deutschland": "DE",
    "united arab emirates": "AE",
    "uae": "AE",
}

CITY_MARKETS: dict[str, tuple[str, ...]] = {
    "IN": ("Bengaluru", "Hyderabad", "Mumbai", "Pune", "Delhi", "Chennai", "Gurugram", "Noida"),
    "US": ("New York", "San Francisco", "Chicago", "Boston", "Seattle", "Austin", "Washington", "Atlanta", "Denver", "Dallas", "Charlotte", "Portland", "Minneapolis", "Phoenix", "Philadelphia"),
    "GB": ("London", "Manchester", "Birmingham", "Edinburgh", "Bristol", "Leeds", "Cambridge"),
    "IE": ("Dublin", "Cork", "Galway", "Limerick"),
    "DE": ("Berlin", "Munich", "Hamburg", "Frankfurt", "Cologne", "Stuttgart"),
    "AE": ("Dubai", "Abu Dhabi", "Sharjah"),
}

US_STATE_MARKERS = {
    "al", "ak", "az", "ar", "ca", "co", "ct", "de", "fl", "ga", "hi", "id", "il", "in", "ia",
    "ks", "ky", "la", "me", "md", "ma", "mi", "mn", "ms", "mo", "mt", "ne", "nv", "nh", "nj",
    "nm", "ny", "nc", "nd", "oh", "ok", "or", "pa", "ri", "sc", "sd", "tn", "tx", "ut", "vt",
    "va", "wa", "wv", "wi", "wy", "dc",
}


def normalize_market_location(
    location: object,
    *,
    country_code: object = None,
    country: object = None,
    city: object = None,
) -> MarketLocation:
    text = str(location or "").strip()
    code = _country_code(country_code, country, text)
    city_name = str(city or "").strip() or _city_for_location(text, code)
    country_name, currency = COUNTRY_MARKETS.get(code, (str(country or "").strip(), ""))
    return MarketLocation(code, country_name, city_name, currency)


def salary_range_is_valid(minimum: object, maximum: object, currency: object) -> bool:
    low = _number_or_none(minimum)
    high = _number_or_none(maximum)
    if low is None and high is None:
        return True
    floor, ceiling = SALARY_BOUNDS.get(str(currency or "USD").upper(), SALARY_BOUNDS["USD"])
    if low is not None and low < floor:
        return False
    if high is not None and high > ceiling:
        return False
    return not (low is not None and high is not None and low > high)


def _number_or_none(value: object) -> float | None:
    try:
        if value is None or str(value).strip() == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _country_code(country_code: object, country: object, location: str) -> str:
    explicit_code = str(country_code or "").strip().upper()
    if explicit_code in COUNTRY_MARKETS:
        return explicit_code

    explicit_country = str(country or "").strip().lower()
    if explicit_country in COUNTRY_ALIASES:
        return COUNTRY_ALIASES[explicit_country]

    lowered = location.lower()
    for alias, code in sorted(COUNTRY_ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
        if re.search(rf"\b{re.escape(alias)}\b", lowered):
            return code
    for code, cities in CITY_MARKETS.items():
        if any(re.search(rf"\b{re.escape(city.lower())}\b", lowered) for city in cities):
            return code
    tokens = set(re.findall(r"\b[a-z]{2}\b", lowered))
    if tokens & US_STATE_MARKERS:
        return "US"
    return ""


def _city_for_location(location: str, country_code: str) -> str:
    if not location or location.lower() in {"remote", "unknown", "unspecified", "worldwide"}:
        return ""
    candidates = CITY_MARKETS.get(country_code, ())
    for city in candidates:
        if re.search(rf"\b{re.escape(city.lower())}\b", location.lower()):
            return city
    first = re.split(r"[,|/]", location, maxsplit=1)[0].strip()
    if country_code and first and first.lower() not in {"remote", "hybrid", "on-site", "onsite"}:
        return first
    return ""
