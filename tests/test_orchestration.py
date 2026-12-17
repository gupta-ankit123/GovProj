"""Tests for the lightweight pipeline orchestrator."""

from __future__ import annotations

import pytest

from govproj.orchestration import Pipeline, wait_for
from govproj.pipeline import build_pipeline


def test_topological_order() -> None:
    p = Pipeline()
    order_seen: list[str] = []
    p.add("c", lambda: order_seen.append("c"), deps=("b",))
    p.add("a", lambda: order_seen.append("a"))
    p.add("b", lambda: order_seen.append("b"), deps=("a",))
    p.run()
    assert order_seen == ["a", "b", "c"]


def test_failure_skips_dependents() -> None:
    p = Pipeline()

    def boom():
        raise RuntimeError("nope")

    p.add("a", lambda: 1)
    p.add("b", boom, deps=("a",))
    p.add("c", lambda: 1, deps=("b",))
    results = {r.name: r.status for r in p.run()}
    assert results == {"a": "ok", "b": "failed", "c": "skipped"}


def test_cycle_detected() -> None:
    p = Pipeline()
    p.add("a", lambda: 1, deps=("b",))
    p.add("b", lambda: 1, deps=("a",))
    with pytest.raises(ValueError):
        p.run()


def test_unknown_dependency() -> None:
    p = Pipeline()
    p.add("a", lambda: 1, deps=("ghost",))
    with pytest.raises(KeyError):
        p.run()


def test_wait_for_success_and_timeout() -> None:
    assert wait_for(lambda: True, timeout=1, interval=0.01) is True
    with pytest.raises(TimeoutError):
        wait_for(lambda: False, timeout=0.05, interval=0.01, desc="never")


def test_build_pipeline_shape() -> None:
    p = build_pipeline()
    assert set(p.steps) == {"acquire", "load-bronze", "transform", "generate-site"}
    assert p.steps["generate-site"].deps == ("transform",)
    # it is a valid DAG (no cycle / unknown dep)
    assert p._order()[0] == "acquire"
    assert p._order()[-1] == "generate-site"
