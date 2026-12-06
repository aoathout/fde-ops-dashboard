"""Recorded-fixture LLM client.

Live provider calls are intentionally absent. The shift briefing is a stretch
goal, and this module only gives the shared client a place to grow.
"""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from ops_dashboard.constants import FIXTURE_PROVIDER
from ops_dashboard.spend import assert_within_daily_spend_cap


class LlmLiveCallsDisabled(RuntimeError):
    """The skeleton has no provider SDK and will not call one."""


class FixtureNotFoundError(FileNotFoundError):
    """No recorded fixture matches this prompt and model."""


class FixtureFormatError(ValueError):
    """A fixture file is missing a required field or fails its own hash."""


@dataclass(frozen=True)
class LlmCompletion:
    synthetic: bool
    text: str
    model: str
    prompt_sha256: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    fixture: bool


def prompt_sha256(prompt: str, model: str) -> str:
    return hashlib.sha256(f"{model}\n{prompt}".encode()).hexdigest()


def cost_log_line(completion: LlmCompletion) -> str:
    payload = {
        "cost_usd": completion.cost_usd,
        "fixture": completion.fixture,
        "input_tokens": completion.input_tokens,
        "model": completion.model,
        "output_tokens": completion.output_tokens,
        "prompt_sha256": completion.prompt_sha256,
        "synthetic": completion.synthetic,
    }
    return json.dumps(payload, sort_keys=True)


class LlmClient:
    def __init__(
        self,
        *,
        recorded_fixtures: bool,
        provider: str,
        fixture_dir: Path,
        model: str,
        spend_cap_usd: float,
    ) -> None:
        self.recorded_fixtures = recorded_fixtures
        self.provider = provider
        self.fixture_dir = fixture_dir
        self.model = model
        self.spend_cap_usd = spend_cap_usd

    def complete(self, prompt: str) -> LlmCompletion:
        if not self.recorded_fixtures or self.provider != FIXTURE_PROVIDER:
            raise LlmLiveCallsDisabled(
                "Live LLM calls are disabled. Set LLM_RECORDED_FIXTURES=true "
                "and LLM_PROVIDER=fixture, then add a synthetic fixture."
            )
        completion = self._from_fixture(prompt)
        assert_within_daily_spend_cap(
            spent_usd=completion.cost_usd,
            cap_usd=self.spend_cap_usd,
        )
        return completion

    def _from_fixture(self, prompt: str) -> LlmCompletion:
        digest = prompt_sha256(prompt, self.model)
        if not self.fixture_dir.is_dir():
            raise FixtureNotFoundError(f"fixture directory does not exist: {self.fixture_dir}")
        matches: list[LlmCompletion] = []
        for path in sorted(self.fixture_dir.glob("*.json")):
            completion = _read_fixture(path)
            if completion.model == self.model and completion.prompt_sha256 == digest:
                matches.append(completion)
        if len(matches) != 1:
            raise FixtureNotFoundError(
                f"expected one fixture for model {self.model} and this prompt, found {len(matches)}"
            )
        return matches[0]


def _read_fixture(path: Path) -> LlmCompletion:
    parsed: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(parsed, dict):
        raise FixtureFormatError(f"{path.name} must be a JSON object")
    payload = _string_key_dict(parsed, path.name)
    if payload.get("synthetic") is not True:
        raise FixtureFormatError(f"{path.name} must set synthetic to true")
    model = _require_str(payload, "model", path.name)
    prompt = _require_str(payload, "prompt", path.name)
    digest = _require_str(payload, "prompt_sha256", path.name)
    if prompt_sha256(prompt, model) != digest:
        raise FixtureFormatError(f"{path.name} prompt_sha256 does not match its prompt")
    return LlmCompletion(
        synthetic=True,
        text=_require_str(payload, "text", path.name),
        model=model,
        prompt_sha256=digest,
        input_tokens=_require_int(payload, "input_tokens", path.name),
        output_tokens=_require_int(payload, "output_tokens", path.name),
        cost_usd=_require_number(payload, "cost_usd", path.name),
        fixture=True,
    )


def _string_key_dict(parsed: dict[object, object], label: str) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in parsed.items():
        if not isinstance(key, str):
            raise FixtureFormatError(f"{label} keys must be strings")
        result[key] = value
    return result


def _require_str(payload: dict[str, object], key: str, label: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise FixtureFormatError(f"{label} field {key} must be a non-empty string")
    return value


def _require_int(payload: dict[str, object], key: str, label: str) -> int:
    value = payload.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise FixtureFormatError(f"{label} field {key} must be a non-negative integer")
    return value


def _require_number(payload: dict[str, object], key: str, label: str) -> float:
    value = payload.get(key)
    if isinstance(value, bool) or not isinstance(value, int | float) or value < 0:
        raise FixtureFormatError(f"{label} field {key} must be a non-negative number")
    return float(value)
