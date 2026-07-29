"""
S&P 500 Stock Screener — Configuration

All configurable parameters: metrics, weights, filter rules, caching, and constants.
"""

import os

# ─── Metric Definitions ───────────────────────────────────────────────────────
# Each metric maps a shortname to its configuration.
# - key:            yfinance .info dictionary key (None if computed)
# - weight:         default weight for composite score (must sum to 1.0)
# - lower_is_better: True if a lower raw value = better (e.g., P/E)
# - display_name:   short label for table columns
# - format:         Python format spec for display
# - computed:       True if derived from other fields
# - source_keys:    (only if computed) yfinance keys needed for calculation

METRICS = {
    "trailing_pe": {
        "key": "trailingPE",
        "weight": 0.12,
        "lower_is_better": True,
        "display_name": "P/E",
        "format": "3sf",
        "computed": False,
    },
    "forward_pe": {
        "key": "forwardPE",
        "weight": 0.12,
        "lower_is_better": True,
        "display_name": "Fwd P/E",
        "format": "3sf",
        "computed": False,
    },
    "peg_ratio": {
        "key": "pegRatio",
        "weight": 0.12,
        "lower_is_better": True,
        "display_name": "PEG",
        "format": "3sf",
        "computed": False,
    },
    "price_to_sales": {
        "key": "priceToSalesTrailing12Months",
        "weight": 0.08,
        "lower_is_better": True,
        "display_name": "P/S",
        "format": "3sf",
        "computed": False,
    },
    "price_to_book": {
        "key": "priceToBook",
        "weight": 0.08,
        "lower_is_better": True,
        "display_name": "P/B",
        "format": "3sf",
        "computed": False,
    },
    "ev_to_ebitda": {
        "key": "enterpriseToEbitda",
        "weight": 0.12,
        "lower_is_better": True,
        "display_name": "EV/EBITDA",
        "format": "3sf",
        "computed": False,
    },
    "net_profit_margin": {
        "key": "profitMargins",
        "weight": 0.08,
        "lower_is_better": False,
        "display_name": "Net Margin",
        "format": "3sf%",
        "computed": False,
    },
    "return_on_equity": {
        "key": "returnOnEquity",
        "weight": 0.08,
        "lower_is_better": False,
        "display_name": "ROE",
        "format": "3sf%",
        "computed": False,
    },
    "fcf_yield": {
        "key": None,
        "weight": 0.10,
        "lower_is_better": False,
        "display_name": "FCF Yield",
        "format": "3sf%",
        "computed": True,
        "source_keys": ["freeCashflow", "marketCap"],
    },
    "debt_to_equity": {
        "key": "debtToEquity",
        "weight": 0.10,
        "lower_is_better": True,
        "display_name": "D/E",
        "format": "3sf",
        "computed": False,
    },
}

# ─── CLI Metric Aliases ───────────────────────────────────────────────────────
# Maps short user-facing names (used with --metric flag) to METRICS keys.

METRIC_ALIASES = {
    # Direct matches
    "trailing_pe": "trailing_pe",
    "forward_pe": "forward_pe",
    "peg_ratio": "peg_ratio",
    "price_to_sales": "price_to_sales",
    "price_to_book": "price_to_book",
    "ev_to_ebitda": "ev_to_ebitda",
    "net_profit_margin": "net_profit_margin",
    "return_on_equity": "return_on_equity",
    "fcf_yield": "fcf_yield",
    "debt_to_equity": "debt_to_equity",
    # Short aliases
    "pe": "trailing_pe",
    "fwd_pe": "forward_pe",
    "peg": "peg_ratio",
    "ps": "price_to_sales",
    "pb": "price_to_book",
    "ev_ebitda": "ev_to_ebitda",
    "evebitda": "ev_to_ebitda",
    "margin": "net_profit_margin",
    "npm": "net_profit_margin",
    "roe": "return_on_equity",
    "fcf": "fcf_yield",
    "de": "debt_to_equity",
    "debt": "debt_to_equity",
}

# ─── Soft Pre-Filter Rules ────────────────────────────────────────────────────
# Each rule has: name, conditions (list of (key, operator, value) tuples), logic.
# A stock is excluded if it matches ANY rule.
# Within a rule, "AND" means ALL conditions must be true; "OR" means ANY.

SOFT_FILTERS = [
    {
        "name": "Negative earnings + high debt",
        "conditions": [("trailingPE", "<", 0), ("debtToEquity", ">", 200)],
        "logic": "AND",
    },
    {
        "name": "Negative cash flow combo",
        "conditions": [("operatingCashflow", "<", 0), ("freeCashflow", "<", 0)],
        "logic": "AND",
    },
    {
        "name": "Extreme P/E outlier (>500)",
        "conditions": [("trailingPE", ">", 500)],
        "logic": "OR",
    },
    {
        "name": "Negative book value",
        "conditions": [("priceToBook", "<", 0)],
        "logic": "OR",
    },
]

# ─── Additional yfinance Keys ─────────────────────────────────────────────────
# Keys needed for pre-filtering or computed metrics that aren't already in METRICS.
# The fetcher automatically collects all METRICS[*].key and METRICS[*].source_keys;
# this list adds keys needed ONLY for soft filtering.

EXTRA_FETCH_KEYS = [
    "operatingCashflow",
]

# ─── Always-Fetched Display Fields ────────────────────────────────────────────
# These are always extracted from yfinance .info for display purposes.

DISPLAY_FIELDS = ["shortName", "sector", "marketCap"]

# ─── Defaults ─────────────────────────────────────────────────────────────────

DEFAULT_THRESHOLD = 70
DEFAULT_TOP_N = 50

# ─── Caching ──────────────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
CACHE_FILE_PATH = os.path.join(DATA_DIR, "sp500_fundamentals.json")
CACHE_MAX_AGE_HOURS = 24

# ─── Fetching ─────────────────────────────────────────────────────────────────

BATCH_SIZE = 20
BATCH_DELAY_SECONDS = 2
WIKIPEDIA_SP500_URL = (
    "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
)


# ─── Sector Aliases ──────────────────────────────────────────────────────────
# Maps GICS sector names (e.g., from Wikipedia) to Yahoo Finance sector names.

SECTOR_ALIASES = {
    "information technology": "Technology",
    "financials": "Financial Services",
    "health care": "Healthcare",
    "consumer discretionary": "Consumer Cyclical",
    "consumer staples": "Consumer Defensive",
    "materials": "Basic Materials",
}


# ─── Helpers ──────────────────────────────────────────────────────────────────

def get_all_fetch_keys():
    """Return the complete set of yfinance .info keys the fetcher needs."""
    keys = set()
    for cfg in METRICS.values():
        if cfg.get("key"):
            keys.add(cfg["key"])
        for sk in cfg.get("source_keys", []):
            keys.add(sk)
    keys.update(EXTRA_FETCH_KEYS)
    keys.update(DISPLAY_FIELDS)
    return keys


def resolve_metric_alias(alias):
    """Resolve a CLI metric alias to a METRICS key. Returns None if invalid."""
    return METRIC_ALIASES.get(alias.lower())


def resolve_sector_alias(sector_name):
    """Resolve a sector name or GICS alias to the Yahoo Finance sector name."""
    if not sector_name:
        return sector_name
    return SECTOR_ALIASES.get(sector_name.lower(), sector_name)

