"""The GovProj pipeline definition: the DAG of steps, in one place.

Both the CLI (`govproj run-all`) and the optional Dagster wrapper build their
work from this single definition, so there is exactly one source of truth for
"what the pipeline does and in what order".
"""

from __future__ import annotations

from govproj.orchestration import Pipeline


def step_acquire():
    from govproj.acquire import acquire_all

    return acquire_all()


def step_bronze():
    from govproj.bronze import load_all

    return load_all()


def step_transform():
    from govproj.transform import build

    build()
    return "dbt build"


def step_site():
    from govproj.site.generate import generate

    return str(generate())


def build_pipeline() -> Pipeline:
    p = Pipeline()
    p.add("acquire", step_acquire)
    p.add("load-bronze", step_bronze, deps=("acquire",))
    p.add("transform", step_transform, deps=("load-bronze",))
    p.add("generate-site", step_site, deps=("transform",))
    return p
