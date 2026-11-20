from __future__ import annotations

import json
from collections.abc import AsyncIterator

import asyncpg
import pytest
import pytest_asyncio

from db.session import close_db_pool, get_db_pool
from rag.eligibility import (
    HYBRID_ELIGIBILITY_SQL,
    CallerProfile,
    check_scheme_eligibility,
    embed_need_summary,
    query_eligible_schemes,
)

pytestmark = pytest.mark.asyncio(loop_scope="module")


@pytest_asyncio.fixture(scope="module", loop_scope="module")
async def db_pool() -> AsyncIterator[asyncpg.Pool]:
    pool = await get_db_pool()
    yield pool
    await close_db_pool()


async def test_audience_guard_excludes_institution(db_pool: asyncpg.Pool) -> None:
    """Individual citizens must never be returned institutional schemes like astpss."""
    profile = CallerProfile(state="Maharashtra", age=30)
    result = await check_scheme_eligibility(
        pool=db_pool,
        profile=profile,
        need_summary="AICTE technical training faculty funding",
    )
    slugs = [scheme["slug"] for scheme in result["schemes"]]
    assert "astpss" not in slugs


async def test_exact_positive_match_puducherry_fisherman(db_pool: asyncpg.Pool) -> None:
    """Eligible Puducherry citizen (age 35) must match ira-wrflsncs."""
    profile = CallerProfile(state="Puducherry", age=35)
    result = await check_scheme_eligibility(
        pool=db_pool,
        profile=profile,
        need_summary="missing fisherman family relief",
    )
    assert result["status"] == "matched"
    assert result["count"] >= 1
    slugs = [scheme["slug"] for scheme in result["schemes"]]
    assert "ira-wrflsncs" in slugs


async def test_age_boundary_guard_excludes_over_max_age(db_pool: asyncpg.Pool) -> None:
    """Puducherry citizen aged 75 (above max_age=60) must not receive ira-wrflsncs."""
    profile = CallerProfile(state="Puducherry", age=75)
    result = await check_scheme_eligibility(
        pool=db_pool,
        profile=profile,
        need_summary="missing fisherman family relief",
    )
    slugs = [scheme["slug"] for scheme in result["schemes"]]
    assert "ira-wrflsncs" not in slugs


async def test_state_isolation_guard_excludes_other_state(db_pool: asyncpg.Pool) -> None:
    """Maharashtra citizen must not receive Puducherry-only state scheme ira-wrflsncs."""
    profile = CallerProfile(state="Maharashtra", age=35)
    result = await check_scheme_eligibility(
        pool=db_pool,
        profile=profile,
        need_summary="missing fisherman family relief",
    )
    slugs = [scheme["slug"] for scheme in result["schemes"]]
    assert "ira-wrflsncs" not in slugs


async def test_alloydb_scann_query_latency_under_100ms(db_pool: asyncpg.Pool) -> None:
    """AlloyDB SQL + ScaNN execution time (excluding Vertex embedding & WAN RTT) must be < 100ms."""
    profile = CallerProfile(state="Puducherry", age=35)
    query_embedding = await embed_need_summary("missing fisherman family relief")

    schemes = await query_eligible_schemes(db_pool, profile, query_embedding)
    assert any(s["slug"] == "ira-wrflsncs" for s in schemes)

    async with db_pool.acquire() as conn:
        plan_json = await conn.fetchval(
            "EXPLAIN (ANALYZE, FORMAT JSON) " + HYBRID_ELIGIBILITY_SQL,
            query_embedding,
            profile.state,
            profile.age,
            profile.annual_income,
            profile.gender,
            profile.category,
            profile.is_bpl,
        )
    plan = json.loads(plan_json)[0]
    total_db_ms = float(plan["Planning Time"]) + float(plan["Execution Time"])
    assert total_db_ms < 100.0, (
        f"AlloyDB SQL + ScaNN query took {total_db_ms:.2f}ms "
        f"(planning={plan['Planning Time']:.2f}ms, execution={plan['Execution Time']:.2f}ms)"
    )
