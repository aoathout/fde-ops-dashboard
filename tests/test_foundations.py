import io
import json
import logging
from pathlib import Path

import pytest

from ops_dashboard.config import Settings
from ops_dashboard.constants import (
    DEFAULT_DAILY_SPEND_CAP_USD,
    DEFAULT_PORT,
    FIXTURE_PROVIDER,
)
from ops_dashboard.llm import (
    FixtureFormatError,
    LlmClient,
    LlmLiveCallsDisabled,
    cost_log_line,
    prompt_sha256,
)
from ops_dashboard.log_config import JsonFormatter
from ops_dashboard.spend import SpendCapExceeded, assert_within_daily_spend_cap
from ops_dashboard.synth import generate_work_orders


def test_settings_defaults_and_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PORT", raising=False)
    monkeypatch.delenv("DAILY_SPEND_CAP_USD", raising=False)
    monkeypatch.delenv("LLM_DAILY_SPEND_CAP_USD", raising=False)
    defaults = Settings(_env_file=None)
    assert defaults.port == DEFAULT_PORT
    assert defaults.daily_spend_cap_usd == DEFAULT_DAILY_SPEND_CAP_USD
    assert defaults.llm_provider == FIXTURE_PROVIDER

    monkeypatch.setenv("PORT", "8123")
    overridden = Settings(_env_file=None)
    assert overridden.port == 8123


def test_seeded_work_orders_are_reproducible_and_marked_synthetic() -> None:
    seed = 7
    count = 4
    first = generate_work_orders(seed, count)
    second = generate_work_orders(seed, count)
    assert first == second
    assert len(first) == count
    assert all(row.synthetic for row in first)
    assert all("SYNTHETIC" in row.note for row in first)
    assert generate_work_orders(seed + 1, count) != first


def test_generate_work_orders_rejects_negative_count() -> None:
    with pytest.raises(ValueError, match="count"):
        generate_work_orders(1, -1)


def test_recorded_fixture_completes_and_live_calls_stay_disabled(repo_root: Path) -> None:
    fixture_path = repo_root / "evals" / "fixtures" / "llm" / "synthetic_completion.json"
    payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert payload["synthetic"] is True
    assert payload["prompt_sha256"] == prompt_sha256(payload["prompt"], payload["model"])

    client = LlmClient(
        recorded_fixtures=True,
        provider=FIXTURE_PROVIDER,
        fixture_dir=fixture_path.parent,
        model=payload["model"],
        spend_cap_usd=DEFAULT_DAILY_SPEND_CAP_USD,
    )
    completion = client.complete(payload["prompt"])
    assert completion.text == payload["text"]
    assert completion.fixture is True
    assert completion.cost_usd == 0
    logged = json.loads(cost_log_line(completion))
    assert logged["synthetic"] is True
    assert logged["cost_usd"] == 0

    live = LlmClient(
        recorded_fixtures=False,
        provider="some-provider",
        fixture_dir=fixture_path.parent,
        model=payload["model"],
        spend_cap_usd=DEFAULT_DAILY_SPEND_CAP_USD,
    )
    with pytest.raises(LlmLiveCallsDisabled):
        live.complete(payload["prompt"])


def test_fixture_hash_mismatch_is_rejected(tmp_path: Path) -> None:
    broken = tmp_path / "broken.json"
    broken.write_text(
        json.dumps(
            {
                "synthetic": True,
                "model": "fixture-replay",
                "prompt": "SYNTHETIC prompt",
                "prompt_sha256": "0" * 64,
                "text": "SYNTHETIC text",
                "input_tokens": 0,
                "output_tokens": 0,
                "cost_usd": 0,
            }
        ),
        encoding="utf-8",
    )
    client = LlmClient(
        recorded_fixtures=True,
        provider=FIXTURE_PROVIDER,
        fixture_dir=tmp_path,
        model="fixture-replay",
        spend_cap_usd=DEFAULT_DAILY_SPEND_CAP_USD,
    )
    with pytest.raises(FixtureFormatError, match="prompt_sha256"):
        client.complete("SYNTHETIC prompt")


def test_spend_cap_allows_the_cap_and_rejects_overage() -> None:
    cap_usd = 1.0
    assert_within_daily_spend_cap(spent_usd=cap_usd, cap_usd=cap_usd)
    with pytest.raises(SpendCapExceeded):
        assert_within_daily_spend_cap(spent_usd=cap_usd + 0.01, cap_usd=cap_usd)


def test_json_formatter_emits_one_object() -> None:
    logger = logging.getLogger("ops_dashboard.test.json")
    logger.handlers.clear()
    logger.setLevel(logging.INFO)
    logger.propagate = False
    buffer = io.StringIO()
    handler = logging.StreamHandler(buffer)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.info("hello", extra={"app_env": "test"})
    payload = json.loads(buffer.getvalue())
    assert payload["message"] == "hello"
    assert payload["level"] == "INFO"
    assert payload["app_env"] == "test"
