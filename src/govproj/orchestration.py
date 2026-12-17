"""A tiny, dependency-free pipeline orchestrator.

The reference project's lesson was that government pipelines need one trigger that
manages dependencies, status and *explicit wait steps* ("is the new data visible
yet?") — not notebook spaghetti. This module provides exactly that in pure Python:
a topologically-ordered step runner with per-step status and timing, and a
`wait_for` helper for visibility gates. Dagster (optional, see orchestration/) can
wrap the same step functions, but this runner always works and runs in CI.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass
class Step:
    name: str
    fn: Callable[[], object]
    deps: tuple[str, ...] = ()


@dataclass
class StepResult:
    name: str
    status: str            # "ok" | "failed" | "skipped"
    seconds: float
    detail: str = ""


@dataclass
class Pipeline:
    steps: dict[str, Step] = field(default_factory=dict)

    def add(self, name: str, fn: Callable[[], object], deps: tuple[str, ...] = ()) -> Pipeline:
        self.steps[name] = Step(name, fn, deps)
        return self

    def _order(self) -> list[str]:
        """Deterministic topological order; raises on cycles/unknown deps."""
        order: list[str] = []
        temp: set[str] = set()
        done: set[str] = set()

        def visit(n: str, trail: tuple[str, ...]) -> None:
            if n in done:
                return
            if n in temp:
                raise ValueError(f"Dependency cycle: {' -> '.join((*trail, n))}")
            if n not in self.steps:
                raise KeyError(f"Unknown step dependency: {n}")
            temp.add(n)
            for d in self.steps[n].deps:
                visit(d, (*trail, n))
            temp.discard(n)
            done.add(n)
            order.append(n)

        for name in self.steps:
            visit(name, ())
        return order

    def run(self, *, on_event: Callable[[str, str], None] | None = None) -> list[StepResult]:
        """Run every step in order. If one fails, its dependents are skipped."""
        results: list[StepResult] = []
        failed: set[str] = set()
        for name in self._order():
            step = self.steps[name]
            if any(d in failed for d in step.deps):
                results.append(StepResult(name, "skipped", 0.0, "upstream failed"))
                failed.add(name)
                continue
            if on_event:
                on_event(name, "start")
            start = time.perf_counter()
            try:
                out = step.fn()
                results.append(StepResult(name, "ok", time.perf_counter() - start, _describe(out)))
                if on_event:
                    on_event(name, "ok")
            except Exception as exc:  # noqa: BLE001 - we record and keep going
                results.append(StepResult(name, "failed", time.perf_counter() - start, str(exc)))
                failed.add(name)
                if on_event:
                    on_event(name, "failed")
        return results


def _describe(out: object) -> str:
    try:
        return f"{len(out)} items" if hasattr(out, "__len__") else ""
    except TypeError:
        return ""


def wait_for(
    predicate: Callable[[], bool],
    *,
    timeout: float = 30.0,
    interval: float = 0.5,
    desc: str = "condition",
) -> bool:
    """Poll until predicate() is true or timeout elapses (the visibility gate).

    Returns True if satisfied, else raises TimeoutError. Polls without busy-wait.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    raise TimeoutError(f"Timed out after {timeout}s waiting for {desc}")
