"""UN Comtrade Data API v1 client with validation, rate-limiting, and safe errors."""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

from trade_intel.constants import (
    API_MAX_RETRIES,
    API_MIN_REQUEST_INTERVAL_SECONDS,
    API_TIMEOUT_SECONDS,
    COMTRADE_API_URL,
    COMTRADE_PUBLIC_PREVIEW_URL,
    DEFAULT_CMD_CODE,
    DEFAULT_CUSTOMS_CODE,
    DEFAULT_FLOW_CODES,
    DEFAULT_MAX_RECORDS,
    DEFAULT_MOT_CODE,
    DEFAULT_PARTNER2_CODE,
    PUBLIC_PREVIEW_MAX_RECORDS,
    REQUIRED_RAW_FIELDS,
    SAMPLE_FIXTURE_PATH,
)


class ComtradeError(Exception):
    """Base exception for UN Comtrade API failures."""


class ComtradeConfigError(ComtradeError):
    """Raised when the subscription key is missing or invalidly configured."""


class ComtradeAuthError(ComtradeError):
    """Raised on HTTP 401/403 authentication or authorization errors."""


class ComtradeRequestError(ComtradeError):
    """Raised on HTTP 400 or invalid query parameters."""


class ComtradeRateLimitError(ComtradeError):
    """Raised when HTTP 429 persists after bounded retries."""


class ComtradeServerError(ComtradeError):
    """Raised when HTTP 5xx persists after bounded retries."""


class ComtradeTimeoutError(ComtradeError):
    """Raised when a network timeout or connection failure persists."""


class ComtradeResponseError(ComtradeError):
    """Raised when the API payload is malformed, incomplete, or truncated."""


@dataclass(frozen=True)
class ComtradeResult:
    """Validated API (or sample fixture) response bundle with provenance."""

    records: list[dict[str, Any]]
    query_params: dict[str, str]
    retrieved_at: str
    record_count: int
    reported_count: int | None
    is_sample: bool = False
    source_label: str = "UN Comtrade Data API (v1)"


def sanitize_message(message: str, api_key: str | None) -> str:
    """Ensure the subscription key never appears inside logs or error messages."""
    if api_key and api_key in message:
        return message.replace(api_key, "[REDACTED]")
    return message


def _utc_now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def period_frequency(periods: Sequence[int]) -> str:
    formats = set()
    for period in periods:
        if len(str(period)) == 4:
            formats.add("A")
        elif len(str(period)) == 6 and 1 <= int(period) % 100 <= 12:
            formats.add("M")
        else:
            raise ComtradeRequestError("Expected YYYY or YYYYMM.")
    if len(formats) != 1:
        raise ComtradeRequestError("Supply exactly one frequency per request.")
    return formats.pop()


def build_query_params(
    reporter_codes: Sequence[int],
    partner_codes: Sequence[int],
    years: Sequence[int],
    cmd_code: str = DEFAULT_CMD_CODE,
    flow_codes: Sequence[str] = DEFAULT_FLOW_CODES,
    max_records: int = DEFAULT_MAX_RECORDS,
) -> dict[str, str]:
    """Validate inputs and construct UN Comtrade v1 query parameters."""
    if not reporter_codes:
        raise ComtradeRequestError("At least one reporter code must be provided.")
    if not partner_codes:
        raise ComtradeRequestError("At least one partner code must be provided.")
    if not years:
        raise ComtradeRequestError("At least one year must be provided.")
    if not flow_codes:
        raise ComtradeRequestError("At least one flow code must be provided.")
    if max_records <= 0:
        raise ComtradeRequestError("max_records must be a positive integer.")

    clean_reporters = sorted({int(code) for code in reporter_codes})
    clean_partners = sorted({int(code) for code in partner_codes})
    clean_years = sorted({int(year) for year in years})
    clean_flows = [code.strip().upper() for code in flow_codes if code.strip()]
    clean_cmd = cmd_code.strip().upper()

    if not clean_flows or not clean_cmd:
        raise ComtradeRequestError("flow_codes and cmd_code must be non-empty.")

    return {
        "reporterCode": ",".join(str(code) for code in clean_reporters),
        "partnerCode": ",".join(str(code) for code in clean_partners),
        "period": ",".join(str(year) for year in clean_years),
        "cmdCode": clean_cmd,
        "flowCode": ",".join(clean_flows),
        "partner2Code": DEFAULT_PARTNER2_CODE,
        "customsCode": DEFAULT_CUSTOMS_CODE,
        "motCode": DEFAULT_MOT_CODE,
        "includeDesc": "true",
        "maxRecords": str(int(max_records)),
    }


def _extract_reported_count(payload: dict[str, Any]) -> int | None:
    raw_count = payload.get("count")
    if raw_count is None and isinstance(payload.get("metaData"), dict):
        raw_count = payload["metaData"].get("count")
    if raw_count is None:
        return None
    try:
        return int(raw_count)
    except (TypeError, ValueError):
        return None


def validate_comtrade_payload(
    payload: Any,
    max_records: int = DEFAULT_MAX_RECORDS,
    required_fields: tuple[str,...] = REQUIRED_RAW_FIELDS,
) -> tuple[list[dict[str, Any]], int | None]:
    """Validate response JSON structure, required fields, and truncation limits."""
    if not isinstance(payload, dict):
        raise ComtradeResponseError(
            "UN Comtrade returned an unexpected response format (expected a JSON object)."
        )

    api_error = payload.get("error")
    if api_error:
        raise ComtradeResponseError(f"UN Comtrade reported an API error: {api_error}")

    data = payload.get("data")
    if not isinstance(data, list):
        raise ComtradeResponseError(
            "UN Comtrade response is missing the 'data' list field."
        )

    reported_count = _extract_reported_count(payload)
    if reported_count is not None and reported_count > len(data):
        raise ComtradeResponseError(
            f"Truncated response detected: API reported {reported_count} matching records "
            f"but only returned {len(data)}. Split the query into smaller year or reporter batches."
        )

    if len(data) >= max_records:
        raise ComtradeResponseError(
            f"Response hit the configured maxRecords limit ({max_records}). "
            "Results may be truncated; split the query into smaller batches."
        )

    for idx, row in enumerate(data):
        if not isinstance(row, dict):
            raise ComtradeResponseError(
                f"Malformed record at index {idx}: expected an object."
            )
        missing = [field for field in required_fields if field not in row]
        if missing:
            raise ComtradeResponseError(
                f"Record at index {idx} is missing required field(s): {', '.join(missing)}."
            )

    return data, reported_count


def _parse_retry_after(
    header_value: str | None,
    default_wait: float,
    body_text: str = "",
) -> float:
    if header_value:
        try:
            parsed = float(header_value.strip())
            return max(0.0, min(parsed, 10.0))
        except ValueError:
            pass
    if body_text:
        match = re.search(r"try again in\s+(\d+(?:\.\d+)?)\s*second", body_text, re.IGNORECASE)
        if match:
            return max(0.0, min(float(match.group(1)) + 0.5, 10.0))
    return default_wait


def _extract_error_detail(response: Any) -> str:
    try:
        payload = response.json()
    except (ValueError, AttributeError):
        return ""
    if isinstance(payload, dict):
        detail = payload.get("error") or payload.get("message")
        if isinstance(detail, str) and detail.strip():
            return detail.strip()
    return ""


class ComtradeClient:
    """Thin, testable HTTP client for the UN Comtrade Data API v1."""

    def __init__(
        self,
        api_key: str | None,
        api_url: str = COMTRADE_API_URL,
        timeout_seconds: int = API_TIMEOUT_SECONDS,
        max_records: int = DEFAULT_MAX_RECORDS,
        min_request_interval_seconds: float = API_MIN_REQUEST_INTERVAL_SECONDS,
        max_retries: int = API_MAX_RETRIES,
        session: requests.Session | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
        monotonic_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        self._api_key = api_key.strip() if isinstance(api_key, str) else None
        self.api_url = api_url
        self.timeout_seconds = timeout_seconds
        self.max_records = max_records
        self.min_request_interval_seconds = max(0.0, min_request_interval_seconds)
        self.max_retries = max(0, max_retries)
        self._session = session or requests.Session()
        self._sleep = sleep_fn
        self._monotonic = monotonic_fn
        self._last_request_ts: float | None = None

    def _respect_rate_limit(self) -> None:
        if self._last_request_ts is None or self.min_request_interval_seconds <= 0:
            return
        elapsed = self._monotonic() - self._last_request_ts
        remaining = self.min_request_interval_seconds - elapsed
        if remaining > 0:
            self._sleep(remaining)

    def _headers(self) -> dict[str, str]:
        if not self._api_key:
            raise ComtradeConfigError(
                "No UN Comtrade API subscription key is configured. "
                "Add UN_COMTRADE_API_KEY to .env or .streamlit/secrets.toml, "
                "or switch to Offline Demo Mode."
            )
        return {
            "Ocp-Apim-Subscription-Key": self._api_key,
            "Accept": "application/json",
        }

    def fetch_availability(self, frequency: str) -> ComtradeResult:
        """Request the public catalogue once, then partition by reporter locally."""
        if frequency not in ("A", "M"):
            raise ComtradeRequestError("Invalid frequency")
        return self._execute_request(
            url=f"https://comtradeapi.un.org/public/v1/getDA/C/{frequency}/HS",
            params={}, headers={"Accept": "application/json"}, max_records=1_000_000,
            source_label="UN Comtrade availability", is_preview=True,
            required_fields=("period", "reporterCode"),
        )

    def fetch_ranking(self, markets: tuple[int,...], exporter: int, hs: str, period: int) -> ComtradeResult:
        """One product and one period for all destinations with just two partners."""
        if not re.fullmatch(r"[0-9]{6}", hs) or not markets or exporter in markets:
            raise ComtradeRequestError("Invalid ranking product or markets.")
        freq=period_frequency([period])
        params={"reporterCode":",".join(map(str,markets)), "period":str(period),
                "partnerCode":f"0,{exporter}", "cmdCode":hs,"flowCode":"M"}
        public=not self._api_key
        limit=min(self.max_records,PUBLIC_PREVIEW_MAX_RECORDS) if public else self.max_records
        if not public:
            params.update(partner2Code="0",customsCode="C00",motCode="0",includeDesc="true",maxRecords=str(limit))
        base=COMTRADE_PUBLIC_PREVIEW_URL if public else self.api_url
        result=self._execute_request(url=base.replace("/C/A/", f"/C/{freq}/"),params=params,
            headers={"Accept":"application/json"} if public else self._headers(),max_records=limit,
            source_label="UN Comtrade public preview" if public else "UN Comtrade Data API",is_preview=public)
        for row in result.records:
            if (str(row["reporterCode"]) not in params["reporterCode"].split(",")
                or str(row["partnerCode"]) not in ("0",str(exporter))
                or row["flowCode"]!="M" or str(row["cmdCode"]).zfill(6)!=hs or row.get("typeCode","C")!="C"):
                raise ComtradeResponseError("Unrequested ranking observation.")
        return result

    def fetch_market_imports(self, market: int, hs: str, period: int) -> ComtradeResult:
        """One market and HS6 per period. Omit partnerCode for World and all origins."""
        if not re.fullmatch(r"[0-9]{6}", hs):
            raise ComtradeRequestError("Enter six HS digits including leading zeros.")
        freq = period_frequency([period])
        params = {"reporterCode":str(market),"cmdCode":hs,"period":str(period),"flowCode":"M"}
        public = not self._api_key
        limit = min(self.max_records, PUBLIC_PREVIEW_MAX_RECORDS) if public else self.max_records
        if not public:
            params.update(partner2Code="0", customsCode="C00",motCode="0",includeDesc="true",maxRecords=str(limit))
        base = COMTRADE_PUBLIC_PREVIEW_URL if public else self.api_url
        result = self._execute_request(
            url=base.replace("/C/A/", f"/C/{freq}/"), params=params,
            headers={"Accept":"application/json"} if public else self._headers(),
            max_records=limit, source_label="UN Comtrade public preview" if public else "UN Comtrade Data API",
            is_preview=public)
        for row in result.records:
            if (str(row["reporterCode"])!=str(market) or row["flowCode"]!="M"
                or str(row["cmdCode"]).zfill(6)!=hs or row.get("typeCode","C")!="C"):
                raise ComtradeResponseError("Unexpected market, product or trade flow.")
        return result

    def fetch_public_preview(
        self,
        reporter_codes: Sequence[int],
        partner_codes: Sequence[int],
        years: Sequence[int],
        cmd_code: str = DEFAULT_CMD_CODE,
        flow_codes: Sequence[str] = DEFAULT_FLOW_CODES,
    ) -> ComtradeResult:
        """Fetch annual or monthly bilateral trade from UN Comtrade's keyless public preview API.

        The official public preview endpoint (``/public/v1/preview/C/A/HS``) requires
        no subscription key, caps each query at 500 records, and allows **at most 1 period
        per request**, so multi-year selections are fetched one year at a time.
        """
        if not years:
            raise ComtradeRequestError("At least one year must be provided.")

        freq = period_frequency(years)
        preview_limit = min(self.max_records, PUBLIC_PREVIEW_MAX_RECORDS)
        headers = {"Accept": "application/json"}
        clean_years = sorted({int(year) for year in years})
        original_interval = self.min_request_interval_seconds
        # Public preview applies stricter anonymous rate limits (~1 req / 2-3s).
        if original_interval > 0:
            self.min_request_interval_seconds = max(original_interval, 2.0)

        all_records: list[dict[str, Any]] = []
        last_params: dict[str, str] = {}
        try:
            for year in clean_years:
                params = build_query_params(
                    reporter_codes=reporter_codes,
                    partner_codes=partner_codes,
                    years=[year],
                    cmd_code=cmd_code,
                    flow_codes=flow_codes,
                    max_records=preview_limit,
                )
                # Only the five documented public preview query filters.
                params = {k: params[k] for k in ("reporterCode","partnerCode","period","cmdCode","flowCode")}
                last_params = params
                year_result = self._execute_request(
                    url=COMTRADE_PUBLIC_PREVIEW_URL.replace("/C/A/", f"/C/{freq}/"),
                    params=params,
                    headers=headers,
                    max_records=preview_limit,
                    source_label="UN Comtrade Public Preview API (v1, no key required)",
                    is_preview=True,
                )
                all_records.extend(year_result.records)
        finally:
            self.min_request_interval_seconds = original_interval

        combined_params = {
            **last_params,
            "period": ",".join(str(y) for y in clean_years),
        }
        return ComtradeResult(
            records=all_records,
            query_params=combined_params,
            retrieved_at=_utc_now_iso(),
            record_count=len(all_records),
            reported_count=len(all_records),
            is_sample=False,
            source_label="UN Comtrade Public Preview API (v1, no key required)",
        )

    def fetch_bilateral_trade(
        self,
        reporter_codes: Sequence[int],
        partner_codes: Sequence[int],
        years: Sequence[int],
        cmd_code: str = DEFAULT_CMD_CODE,
        flow_codes: Sequence[str] = DEFAULT_FLOW_CODES,
    ) -> ComtradeResult:
        """Fetch annual or monthly bilateral merchandise trade observations from UN Comtrade."""
        headers = self._headers()
        params = build_query_params(
            reporter_codes=reporter_codes,
            partner_codes=partner_codes,
            years=years,
            cmd_code=cmd_code,
            flow_codes=flow_codes,
            max_records=self.max_records,
        )
        return self._execute_request(
            url=self.api_url.replace("/C/A/", f"/C/{period_frequency(years)}/"),
            params=params,
            headers=headers,
            max_records=self.max_records,
            source_label="UN Comtrade Data API (v1)",
            is_preview=False,
        )

    def _execute_request(
        self,
        url: str,
        params: dict[str, str],
        headers: dict[str, str],
        max_records: int,
        source_label: str,
        is_preview: bool = False,
        required_fields: tuple[str,...] = REQUIRED_RAW_FIELDS,
    ) -> ComtradeResult:
        last_error: ComtradeError | None = None
        for attempt in range(self.max_retries + 1):
            self._respect_rate_limit()
            try:
                response = self._session.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=self.timeout_seconds,
                )
            except requests.Timeout as exc:
                last_error = ComtradeTimeoutError(
                    sanitize_message(
                        f"Request to UN Comtrade timed out after {self.timeout_seconds}s.",
                        self._api_key,
                    )
                )
                if attempt < self.max_retries:
                    self._sleep(min(2.0**attempt, 4.0))
                    continue
                raise last_error from exc
            except requests.RequestException as exc:
                last_error = ComtradeTimeoutError(
                    sanitize_message(
                        f"Network error while contacting UN Comtrade: {type(exc).__name__}.",
                        self._api_key,
                    )
                )
                if attempt < self.max_retries:
                    self._sleep(min(2.0**attempt, 4.0))
                    continue
                raise last_error from exc
            finally:
                self._last_request_ts = self._monotonic()

            status = response.status_code

            if status in (401, 403):
                auth_hint = (
                    "The public preview endpoint rejected this request."
                    if is_preview
                    else "Verify your UN_COMTRADE_API_KEY is valid and active."
                )
                raise ComtradeAuthError(f"Authentication failed (HTTP {status}). {auth_hint}")

            if status == 400:
                detail = sanitize_message(_extract_error_detail(response), self._api_key)
                suffix = f" Details: {detail}" if detail else ""
                raise ComtradeRequestError(
                    "UN Comtrade rejected the request parameters (HTTP 400)."
                    f"{suffix}"
                )

            if status == 429:
                last_error = ComtradeRateLimitError(
                    "UN Comtrade rate limit exceeded (HTTP 429). "
                    "Wait a moment and retry, or switch to offline demo mode."
                )
                if attempt < self.max_retries:
                    body_text = getattr(response, "text", "") or ""
                    wait_seconds = _parse_retry_after(
                        response.headers.get("Retry-After"),
                        default_wait=min(2.5 * (attempt + 1), 6.0),
                        body_text=body_text,
                    )
                    self._sleep(wait_seconds)
                    continue
                raise last_error

            if 500 <= status <= 599:
                last_error = ComtradeServerError(
                    f"UN Comtrade service temporarily failed (HTTP {status}). "
                    "Please try again later."
                )
                if attempt < self.max_retries:
                    self._sleep(min(2.0**attempt, 4.0))
                    continue
                raise last_error

            if not (200 <= status < 300):
                raise ComtradeResponseError(
                    f"UN Comtrade returned unexpected HTTP status {status}."
                )

            try:
                payload = response.json()
            except ValueError as exc:
                raise ComtradeResponseError(
                    "UN Comtrade returned invalid JSON that could not be parsed."
                ) from exc

            records, reported_count = validate_comtrade_payload(
                payload, max_records=max_records, required_fields=required_fields
            )
            if required_fields == REQUIRED_RAW_FIELDS:
                freq = period_frequency([int(p) for p in params["period"].split(",")])
                for row in records:
                    if str(row.get("freqCode", freq)) != freq or str(row["period"]) not in params["period"].split(","):
                        raise ComtradeResponseError("Response period or frequency differs from request.")
            return ComtradeResult(
                records=records,
                query_params=params,
                retrieved_at=_utc_now_iso(),
                record_count=len(records),
                reported_count=reported_count,
                is_sample=False,
                source_label=source_label,
            )

        # Defensive fallback (loop always returns or raises above).
        raise last_error or ComtradeResponseError("Unable to retrieve UN Comtrade data.")


def load_sample_fixture(fixture_path: Path = SAMPLE_FIXTURE_PATH) -> ComtradeResult:
    """Load the bundled synthetic fixture for offline demo mode and testing.

    The returned records are explicitly marked with ``is_sample=True`` so the UI
    never presents illustrative values as live official statistics.
    """
    if not fixture_path.exists():
        raise ComtradeResponseError(f"Sample fixture not found: {fixture_path.name}")

    try:
        payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ComtradeResponseError("Sample fixture contains invalid JSON.") from exc

    records, reported_count = validate_comtrade_payload(payload)
    meta_params = {}
    if isinstance(payload.get("metaData"), dict) and isinstance(
        payload["metaData"].get("params"), dict
    ):
        meta_params = {
            str(k): str(v) for k, v in payload["metaData"]["params"].items()
        }

    return ComtradeResult(
        records=records,
        query_params=meta_params,
        retrieved_at="synthetic-fixture",
        record_count=len(records),
        reported_count=reported_count,
        is_sample=True,
        source_label="Illustrative Synthetic Fixture (Offline Demo — NOT live UN Comtrade data)",
    )
