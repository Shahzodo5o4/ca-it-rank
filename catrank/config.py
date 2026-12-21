"""Configuration loading and validation for CA-IT Rank Phase I.

The configuration is the machine-readable form of Nizom v5.1 Appendix 3 and
chapters 2-5.  Loading it validates the invariants that the Nizom states as
hard requirements, so a malformed configuration fails loudly rather than
producing a plausible-looking but wrong ranking.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"

VALID_KINDS = {"ratio_ta", "share", "balanced_share", "absolute", "criteria_sum"}


class ConfigError(ValueError):
    """Raised when the configuration violates a Nizom invariant."""


@dataclass(frozen=True)
class Pillar:
    id: str
    max_score: float
    name_uz: str
    name_en: str
    tiebreak_order: int


@dataclass(frozen=True)
class Indicator:
    id: int
    pillar: str
    max_score: float          # Bm, Nizom §34
    kind: str
    log_transform: bool       # Nizom §35
    period_years: int
    name_uz: str
    name_en: str
    formula: str
    inputs: tuple[str, ...]
    coefficients: dict[str, float]
    criteria: dict[str, dict[str, Any]]
    sources: tuple[str, ...]
    always_active: bool
    kref_min: float | None
    extra_activation: dict[str, Any]
    rules: tuple[str, ...] = ()
    input_notes: dict[str, str] = field(default_factory=dict)

    @property
    def is_share(self) -> bool:
        """Size-independent indicator, protected by the §37 composition rule."""
        return self.kind in {"share", "balanced_share"}


@dataclass(frozen=True)
class Config:
    indicators: tuple[Indicator, ...]
    pillars: tuple[Pillar, ...]
    settings: dict[str, Any]
    uncertainty: dict[str, Any]
    meta: dict[str, Any]

    # -- lookups ----------------------------------------------------------
    def indicator(self, ind_id: int) -> Indicator:
        for ind in self.indicators:
            if ind.id == ind_id:
                return ind
        raise KeyError(f"unknown indicator id: {ind_id}")

    def pillar(self, pillar_id: str) -> Pillar:
        for p in self.pillars:
            if p.id == pillar_id:
                return p
        raise KeyError(f"unknown pillar id: {pillar_id}")

    def indicators_of(self, pillar_id: str) -> tuple[Indicator, ...]:
        return tuple(i for i in self.indicators if i.pillar == pillar_id)

    # -- convenience for settings ----------------------------------------
    def s(self, *path: str, default: Any = None) -> Any:
        """Read a nested settings value: cfg.s('kref', 'percentile')."""
        node: Any = self.settings
        for key in path:
            if not isinstance(node, dict) or key not in node:
                return default
            node = node[key]
        return node


def _parse_indicator(raw: dict[str, Any]) -> Indicator:
    activation = raw.get("activation") or {}
    always = bool(activation.get("always_active", False))
    kref_min = activation.get("kref_min")

    if not always and kref_min is None:
        raise ConfigError(
            f"indicator {raw.get('id')}: Nizom §36 b) requires an explicit "
            f"kref_min unless the indicator is always_active"
        )

    kind = raw["kind"]
    if kind not in VALID_KINDS:
        raise ConfigError(f"indicator {raw['id']}: unknown kind {kind!r}")

    return Indicator(
        id=int(raw["id"]),
        pillar=str(raw["pillar"]),
        max_score=float(raw["max_score"]),
        kind=kind,
        log_transform=bool(raw.get("log_transform", False)),
        period_years=int(raw.get("period_years", 5)),
        name_uz=raw.get("name_uz", ""),
        name_en=raw.get("name_en", ""),
        formula=raw.get("formula", ""),
        inputs=tuple(raw.get("inputs", ())),
        coefficients={k: float(v) for k, v in (raw.get("coefficients") or {}).items()},
        criteria=dict(raw.get("criteria") or {}),
        sources=tuple(raw.get("sources", ())),
        always_active=always,
        kref_min=None if kref_min is None else float(kref_min),
        extra_activation=dict(activation.get("extra") or {}),
        rules=tuple(raw.get("rules", ())),
        input_notes=dict(raw.get("input_notes") or {}),
    )


def _validate(cfg: Config) -> None:
    """Enforce the invariants the Nizom states as non-negotiable."""
    # Appendix 3, note 1: pillar scores sum to 100.
    pillar_total = sum(p.max_score for p in cfg.pillars)
    expected = float(cfg.meta.get("total_score", 100))
    if not math.isclose(pillar_total, expected):
        raise ConfigError(
            f"pillar weights sum to {pillar_total}, expected {expected} "
            f"(Nizom Appendix 3, note 1)"
        )

    # Each pillar's indicators must sum to that pillar's weight.
    for p in cfg.pillars:
        got = sum(i.max_score for i in cfg.indicators_of(p.id))
        if not math.isclose(got, p.max_score):
            raise ConfigError(
                f"pillar {p.id}: indicators sum to {got}, declared {p.max_score}"
            )

    # Nizom §35: log transform applies to indicators 1, 2, 4 and 8.
    logged = {i.id for i in cfg.indicators if i.log_transform}
    if logged != {1, 2, 4, 8}:
        raise ConfigError(
            f"log-transformed indicators are {sorted(logged)}, "
            f"Nizom §35 specifies {{1, 2, 4, 8}}"
        )

    # Appendix 3, note 3: share indicators are 3, 5, 6, 7, 9, 10, 11 (48 points).
    shares = {i.id for i in cfg.indicators if i.kind in ("share", "balanced_share")}
    if shares != {3, 5, 6, 7, 9, 10, 11}:
        raise ConfigError(
            f"share indicators are {sorted(shares)}, Appendix 3 note 3 "
            f"specifies {{3, 5, 6, 7, 9, 10, 11}}"
        )
    share_points = sum(i.max_score for i in cfg.indicators if i.kind in ("share", "balanced_share"))
    if not math.isclose(share_points, 54):
        raise ConfigError(f"share indicators total {share_points} points, expected 54")

    ta_points = sum(i.max_score for i in cfg.indicators if i.kind == "ratio_ta")
    if not math.isclose(ta_points, 27):
        raise ConfigError(f"TA-denominated indicators total {ta_points} points, expected 27")

    # A ratio_ta or absolute indicator builds its numerator from the declared
    # coefficients. An input with no coefficient would silently contribute
    # nothing, so require every numerator input to carry an explicit weight
    # even when that weight is 1.
    for ind in cfg.indicators:
        if ind.kind not in {"ratio_ta", "absolute"}:
            continue
        numerator_inputs = [n for n in ind.inputs if n != "TA"]
        missing = [n for n in numerator_inputs if n not in ind.coefficients]
        if missing:
            raise ConfigError(
                f"indicator {ind.id}: inputs {missing} have no coefficient; "
                f"declare them explicitly (use 1 for an unweighted term) so "
                f"the formula in the config matches Appendix 3"
            )

    # Unique ids.
    ids = [i.id for i in cfg.indicators]
    if len(ids) != len(set(ids)):
        raise ConfigError("duplicate indicator ids")
    if sorted(ids) != list(range(1, 14)):
        raise ConfigError(f"expected indicators 1..13, got {sorted(ids)}")

    # Nizom §16 as rewritten in v5.1: Phase I runs a single league.
    if cfg.s("leagues", "mode") != "single":
        raise ConfigError(
            "Nizom v5.1 §16 mandates a single common league in Phase I; "
            "set leagues.mode: single"
        )


def load_config(config_dir: Path | str | None = None) -> Config:
    """Load and validate indicators.yaml + settings.yaml."""
    directory = Path(config_dir) if config_dir else CONFIG_DIR

    with (directory / "indicators.yaml").open(encoding="utf-8") as fh:
        ind_doc = yaml.safe_load(fh)
    with (directory / "settings.yaml").open(encoding="utf-8") as fh:
        settings = yaml.safe_load(fh)

    pillars = tuple(
        Pillar(
            id=str(p["id"]),
            max_score=float(p["max_score"]),
            name_uz=p.get("name_uz", ""),
            name_en=p.get("name_en", ""),
            tiebreak_order=int(p.get("tiebreak_order", 99)),
        )
        for p in ind_doc["pillars"]
    )
    indicators = tuple(_parse_indicator(r) for r in ind_doc["indicators"])

    cfg = Config(
        indicators=indicators,
        pillars=pillars,
        settings=settings,
        uncertainty=ind_doc.get("uncertainty", {}),
        meta=ind_doc.get("meta", {}),
    )
    _validate(cfg)
    return cfg
