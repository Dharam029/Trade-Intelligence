"""Domain constants, UN Comtrade codes, and API defaults.

Important: UN Comtrade reporting-area codes are not always identical to UN M49
geographic codes. For example, India uses code 699 in UN Comtrade (vs. 356 in M49).
Always use UN Comtrade reference tables for API parameters.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

# UN Comtrade Data API v1 endpoints (goods, annual, HS search classification)
COMTRADE_API_URL = "https://comtradeapi.un.org/data/v1/get/C/A/HS"
COMTRADE_PUBLIC_PREVIEW_URL = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"
PUBLIC_PREVIEW_MAX_RECORDS = 500
COMTRADE_API_DOCS_URL = "https://comtrade.un.org/en/api-docs"
COMTRADE_REFERENCE_URL = "https://comtrade.un.org/en/reference-tables"
COMTRADE_SUBSCRIPTIONS_URL = "https://comtrade.un.org/en/subscriptions"
ASEAN_TIMOR_LESTE_URL = (
    "https://asean.org/forging-a-new-era-timor-leste-admitted-into-asean/"
)

# Data source options shown in the web app UI
MODE_PUBLIC_PREVIEW = "Live (public preview)"
MODE_SUBSCRIPTION_API = "Live (subscription key)"
MODE_OFFLINE_DEMO = "Offline demo (synthetic)"
DATA_MODE_OPTIONS: tuple[str, ...] = (
    MODE_PUBLIC_PREVIEW,
    MODE_SUBSCRIPTION_API,
    MODE_OFFLINE_DEMO,
)

# Curated bilateral corridors displayed on the Overview storefront grid
FEATURED_CORRIDORS: tuple[dict[str, str], ...] = (
    {
        "id": "india_china",
        "reporter": "India",
        "partner": "China",
        "tag": "Major bilateral pair",
        "summary": "See what India sells to and buys from China each year.",
    },
    {
        "id": "asean_india",
        "reporter": "ASEAN-10",
        "partner": "India",
        "tag": "10-country group",
        "summary": "Combined trade reported by 10 Southeast Asian nations with India.",
    },
    {
        "id": "asean_china",
        "reporter": "ASEAN-10",
        "partner": "China",
        "tag": "Largest regional flow",
        "summary": "Combined trade reported by 10 Southeast Asian nations with China.",
    },
    {
        "id": "china_asean",
        "reporter": "China",
        "partner": "ASEAN-10",
        "tag": "Single country view",
        "summary": "China's official view of goods sold to and bought from ASEAN-10.",
    },
    {
        "id": "india_asean",
        "reporter": "India",
        "partner": "ASEAN-10",
        "tag": "Country ranking",
        "summary": "See which Southeast Asian countries trade the most with India.",
    },
    {
        "id": "china_india",
        "reporter": "China",
        "partner": "India",
        "tag": "Other side's view",
        "summary": "China's own records for India (often differs slightly from India's).",
    },
)

# Default MVP query parameters
MIN_YEAR = 2015
MAX_YEAR = date.today().year - 1  # Calendar ceiling, not proof of publication
DEFAULT_YEARS: tuple[int, ...] = tuple(range(MIN_YEAR, MAX_YEAR + 1))
DEFAULT_CMD_CODE = "TOTAL"
DEFAULT_FLOW_CODES: tuple[str, ...] = ("X", "M")
DEFAULT_MAX_RECORDS = 100_000
DEFAULT_PARTNER2_CODE = "0"
DEFAULT_CUSTOMS_CODE = "C00"
DEFAULT_MOT_CODE = "0"

# Resilience / caching defaults
API_TIMEOUT_SECONDS = 30
API_MIN_REQUEST_INTERVAL_SECONDS = 1.0  # Free subscription tier: 1 req/sec
API_MAX_RETRIES = 2
CACHE_TTL_SECONDS = 24 * 60 * 60  # 24 hours

# UN Comtrade reporter / partner codes
INDIA_CODE = 699
CHINA_CODE = 156

# Historical ASEAN-10 membership used for consistent historical comparisons.
# Timor-Leste (code 626) was admitted on 26 October 2025 and is intentionally
# excluded from the fixed ASEAN-10 historical aggregate.
ASEAN_10_MEMBERS: dict[int, str] = {
    96: "Brunei Darussalam",
    116: "Cambodia",
    360: "Indonesia",
    418: "Lao PDR",
    458: "Malaysia",
    104: "Myanmar",
    608: "Philippines",
    702: "Singapore",
    764: "Thailand",
    704: "Viet Nam",
}
TIMOR_LESTE_CODE = 626

ECONOMY_NAMES: dict[int, str] = {
    INDIA_CODE: "India",
    CHINA_CODE: "China",
    **ASEAN_10_MEMBERS,
    TIMOR_LESTE_CODE: "Timor-Leste",
}

# Selectable reporting / partner blocs
BLOCS: dict[str, tuple[int, ...]] = {
    "India": (INDIA_CODE,),
    "China": (CHINA_CODE,),
    "ASEAN-10": tuple(ASEAN_10_MEMBERS),
    "ASEAN-11": (*ASEAN_10_MEMBERS, TIMOR_LESTE_CODE),
}
BLOC_OPTIONS: tuple[str, ...] = tuple(BLOCS)

FLOW_LABELS: dict[str, str] = {
    "X": "Exports",
    "M": "Imports",
}

# Required fields expected in every raw UN Comtrade data row
REQUIRED_RAW_FIELDS: tuple[str, ...] = (
    "period",
    "reporterCode",
    "partnerCode",
    "flowCode",
    "cmdCode",
    "primaryValue",
)

# Canonical normalised schema
NORMALISED_COLUMNS: tuple[str, ...] = (
    "year",
    "reporter_code",
    "reporter_name",
    "partner_code",
    "partner_name",
    "flow_code",
    "flow_label",
    "commodity_code",
    "classification_code",
    "classification_search_code",
    "trade_value_usd",
    "publication_date",
    "retrieved_at",
    "is_sample",
)

# Key identifying a unique annual bilateral total observation
OBSERVATION_KEY_COLUMNS: tuple[str, ...] = (
    "year",
    "reporter_code",
    "partner_code",
    "flow_code",
    "commodity_code",
)

# Status labels used across analytics and UI
STATUS_COMPLETE = "Complete"
STATUS_PARTIAL = "Partial coverage"
STATUS_NO_DATA = "No data"

# Path to bundled offline demo fixture (synthetic illustrative data only)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_FIXTURE_PATH = PROJECT_ROOT / "tests" / "fixtures" / "sample_comtrade_response.json"

# Bundled editorial illustrations matching the paper blueprint theme
ASSETS_DIR = PROJECT_ROOT / "assets"
LOGO_IMAGE_PATH = ASSETS_DIR / "logo_mark.png"
LOGO_FULL_PATH = ASSETS_DIR / "logo_full.png"
HERO_IMAGE_PATH = ASSETS_DIR / "hero_trade_routes.jpg"
GUIDE_IMAGE_PATH = ASSETS_DIR / "guide_trade_flow.jpg"
