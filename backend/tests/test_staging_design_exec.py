"""Render staging design review. No deployment."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_exec_301_to_306_staging_design_stays_isolated_and_unapproved():
    render = _read("render.yaml")
    plan = _read("staging/PLAN.md")
    deployment = _read("docs/deployment.md")
    review = _read("docs/parallel/staging-design-review.md")
    workflow = _read(".github/workflows/ci.yml")
    isolated = "\n".join(
        (
            render,
            _read("staging/compose.yaml"),
            plan,
            _read("docker-compose.yml"),
            workflow,
        )
    )

    assert "srit" not in isolated.lower()
    assert "Never deploy" in deployment
    assert "without explicit owner approval" in deployment
    assert "zero references to SRIT services" in deployment
    assert "name: vayu-engine" in render
    assert "region: singapore" in render
    assert "Singapore" in review
    assert "India is not a listed region" in review
    assert "plan: free" in render
    assert "disk:" not in render
    assert "lacks durable storage" in plan
    assert 'autoDeployTrigger: "off"' in render
    assert "github.ref == 'refs/heads/main'" in workflow
    assert "awaiting owner approval" in plan.lower()
    assert "No deployment was attempted" in review
    assert "EXEC-307" in review

    for name in ("VAYU_PAIRING_KEY", "VAYU_ENCRYPTION_KEY", "VAYU_CORS_ORIGINS"):
        assert f"key: {name}" in render
        assert "sync: false" in render
    assert "value:" not in render
    for name in ("OPENAI_API_KEY", "GEMINI_API_KEY", "TAVILY_API_KEY", "BRAVE_API_KEY"):
        assert name in review
        assert name not in render
