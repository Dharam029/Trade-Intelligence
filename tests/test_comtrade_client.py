"""Mocked unit tests for the UN Comtrade API client (no live network calls)."""

from __future__ import annotations

import pytest
import requests

from trade_intel.comtrade_client import (
    ComtradeAuthError,
    ComtradeClient,
    ComtradeConfigError,
    ComtradeRateLimitError,
    ComtradeRequestError,
    ComtradeResponseError,
    ComtradeServerError,
    ComtradeTimeoutError,
    build_query_params,
    load_sample_fixture,
    sanitize_message,
    validate_comtrade_payload,
)
from trade_intel.constants import (
    COMTRADE_API_URL,
    COMTRADE_PUBLIC_PREVIEW_URL,
)


class FakeResponse:
    """Minimal requests.Response stand-in for deterministic unit tests."""

    def __init__(self, status_code: int, json_data=None, headers=None, json_error=False):
        self.status_code = status_code
        self._json_data = json_data
        self.headers = headers or {}
        self._json_error = json_error

    def json(self):
        if self._json_error:
            raise ValueError("Invalid JSON")
        return self._json_data


class FakeSession:
    """Minimal requests.Session recording outgoing calls."""

    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append(
            {"url": url, "params": params, "headers": headers, "timeout": timeout}
        )
        item = self._responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def _valid_payload(count=1,period="2024"):
    return {
        "count": count,
        "data": [
            {
                "period": period,
                "reporterCode": 699,
                "partnerCode": 156,
                "flowCode": "X",
                "cmdCode": "TOTAL",
                "primaryValue": 120_000_000.0,
            }
        ],
    }


def test_build_query_params_uses_expected_mvp_defaults():
    params = build_query_params(
        reporter_codes=[699],
        partner_codes=[156, 702],
        years=[2024, 2023],
    )
    assert params["reporterCode"] == "699"
    assert params["partnerCode"] == "156,702"
    assert params["period"] == "2023,2024"
    assert params["cmdCode"] == "TOTAL"
    assert params["flowCode"] == "X,M"
    assert params["partner2Code"] == "0"
    assert params["customsCode"] == "C00"
    assert params["motCode"] == "0"


def test_client_sends_key_in_header_and_parses_valid_response():
    secret = "test-subscription-key-12345"
    session = FakeSession([FakeResponse(200, _valid_payload())])
    client = ComtradeClient(
        api_key=secret,
        session=session,
        sleep_fn=lambda _: None,
    )
    result = client.fetch_bilateral_trade([699], [156], [2024])
    assert result.record_count == 1
    assert result.is_sample is False
    call = session.calls[0]
    assert call["url"] == COMTRADE_API_URL
    assert call["headers"]["Ocp-Apim-Subscription-Key"] == secret
    assert secret not in str(call["params"])


def test_client_rejects_missing_api_key():
    client = ComtradeClient(api_key=None, session=FakeSession([]))
    with pytest.raises(ComtradeConfigError, match="No UN Comtrade API"):
        client.fetch_bilateral_trade([699], [156], [2024])


def test_client_handles_401_without_retrying_or_leaking_key():
    secret = "very-secret-key-xyz"
    session = FakeSession([FakeResponse(401)])
    client = ComtradeClient(api_key=secret, session=session, max_retries=2, sleep_fn=lambda _: None)
    with pytest.raises(ComtradeAuthError) as exc_info:
        client.fetch_bilateral_trade([699], [156], [2024])
    assert len(session.calls) == 1
    assert secret not in str(exc_info.value)


def test_client_handles_400_without_retrying():
    session = FakeSession([FakeResponse(400)])
    client = ComtradeClient(api_key="abc", session=session, max_retries=2, sleep_fn=lambda _: None)
    with pytest.raises(ComtradeRequestError):
        client.fetch_bilateral_trade([699], [156], [2024])
    assert len(session.calls) == 1


def test_client_retries_429_then_succeeds():
    sleeps = []
    session = FakeSession(
        [
            FakeResponse(429, headers={"Retry-After": "1"}),
            FakeResponse(200, _valid_payload()),
        ]
    )
    client = ComtradeClient(
        api_key="abc",
        session=session,
        max_retries=2,
        min_request_interval_seconds=0.0,
        sleep_fn=sleeps.append,
    )
    result = client.fetch_bilateral_trade([699], [156], [2024])
    assert result.record_count == 1
    assert len(session.calls) == 2
    assert sleeps == [1.0]


def test_client_raises_after_exhausting_429_retries():
    session = FakeSession([FakeResponse(429), FakeResponse(429)])
    client = ComtradeClient(
        api_key="abc",
        session=session,
        max_retries=1,
        min_request_interval_seconds=0.0,
        sleep_fn=lambda _: None,
    )
    with pytest.raises(ComtradeRateLimitError):
        client.fetch_bilateral_trade([699], [156], [2024])
    assert len(session.calls) == 2


def test_client_retries_5xx_and_raises_server_error():
    session = FakeSession([FakeResponse(503), FakeResponse(502)])
    client = ComtradeClient(
        api_key="abc",
        session=session,
        max_retries=1,
        min_request_interval_seconds=0.0,
        sleep_fn=lambda _: None,
    )
    with pytest.raises(ComtradeServerError):
        client.fetch_bilateral_trade([699], [156], [2024])
    assert len(session.calls) == 2


def test_client_handles_timeout():
    session = FakeSession([requests.Timeout("timed out"), requests.Timeout("timed out")])
    client = ComtradeClient(
        api_key="abc",
        session=session,
        max_retries=1,
        min_request_interval_seconds=0.0,
        sleep_fn=lambda _: None,
    )
    with pytest.raises(ComtradeTimeoutError, match="timed out"):
        client.fetch_bilateral_trade([699], [156], [2024])


def test_client_rejects_invalid_json():
    session = FakeSession([FakeResponse(200, json_error=True)])
    client = ComtradeClient(api_key="abc", session=session, sleep_fn=lambda _: None)
    with pytest.raises(ComtradeResponseError, match="invalid JSON"):
        client.fetch_bilateral_trade([699], [156], [2024])


def test_validate_payload_detects_truncation():
    with pytest.raises(ComtradeResponseError, match="Truncated response"):
        validate_comtrade_payload(_valid_payload(count=50))


def test_validate_payload_rejects_missing_required_field():
    payload = {"count": 1, "data": [{"period": "2024", "reporterCode": 699}]}
    with pytest.raises(ComtradeResponseError, match="missing required field"):
        validate_comtrade_payload(payload)


def test_sanitize_message_redacts_secret():
    assert sanitize_message("bad key MY_SECRET here", "MY_SECRET") == "bad key [REDACTED] here"


def test_client_public_preview_omits_key_batches_by_year_and_caps_max_records():
    session = FakeSession(
        [
            FakeResponse(200, _valid_payload(period="2023")),
            FakeResponse(200, _valid_payload()),
        ]
    )
    client = ComtradeClient(
        api_key="should-not-be-sent",
        session=session,
        min_request_interval_seconds=0.0,
        sleep_fn=lambda _: None,
    )
    result = client.fetch_public_preview([699], [156], [2023, 2024])
    assert result.record_count == 2
    assert result.is_sample is False
    assert "Public Preview" in result.source_label
    assert len(session.calls) == 2
    assert [c["params"]["period"] for c in session.calls] == ["2023", "2024"]
    for call in session.calls:
        assert call["url"] == COMTRADE_PUBLIC_PREVIEW_URL
        assert "Ocp-Apim-Subscription-Key" not in call["headers"]
        assert set(call["params"]) == {"reporterCode", "partnerCode", "flowCode", "cmdCode", "period"}


def test_load_sample_fixture_is_valid_and_flagged_as_sample():
    result = load_sample_fixture()
    assert result.is_sample is True
    assert result.record_count > 0
    assert result.reported_count == result.record_count


@pytest.mark.parametrize("period,freq",[(2025,"A"),(202601,"M")])
def test_finder_imports(period,freq):
    from trade_intel.market import batch
    payload=_valid_payload(period=str(period))
    row=payload["data"][0]
    row.update(reporterCode=156,partnerCode=699,flowCode="M",cmdCode="090230",primaryValue=194348 if freq=="A" else None)
    session=FakeSession([FakeResponse(200,payload)])
    result=ComtradeClient(api_key=None,session=session).fetch_market_imports(156,"090230",period)
    call=session.calls[0]
    assert call["url"].endswith(f"/preview/C/{freq}/HS")
    assert call["params"]=={"reporterCode":"156","flowCode":"M","period":str(period),"cmdCode":"090230"}
    values=batch({"records":result.records,"retrieved_at":result.retrieved_at})["values"]
    assert values==({699:194348} if freq=="A" else {})


def test_finder_rejects_wrong_product_and_flow():
    session=FakeSession([FakeResponse(200,_valid_payload())])
    with pytest.raises(ComtradeResponseError):
        ComtradeClient(api_key=None,session=session).fetch_market_imports(156,"090240",2024)

def test_market_batch_retry_and_scope():
    payload=_valid_payload(period="202601")
    payload["data"][0].update(reporterCode=702,partnerCode=699,cmdCode="090230",flowCode="M",classificationCode="H6",primaryValue=233486.681)
    session=FakeSession([FakeResponse(429,headers={"Retry-After":"3"}),FakeResponse(200,payload)])
    waits=[]
    result=ComtradeClient(api_key=None,session=session,sleep_fn=waits.append,min_request_interval_seconds=0).fetch_ranking((156,702),699,"090230",202601)
    assert result.record_count==1 and waits==[3]
    assert session.calls[0]["url"].endswith("/C/M/HS")
    assert session.calls[0]["params"]=={"reporterCode": "156,702","partnerCode": "0,699","cmdCode": "090230","period": "202601","flowCode": "M"}
    with pytest.raises(ComtradeResponseError):
        ComtradeClient(api_key=None,session=FakeSession([FakeResponse(200,payload)])).fetch_ranking((156,458),699,"090230",202601)

