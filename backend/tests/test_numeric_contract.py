from xml.etree import ElementTree

import pytest

from vayu_engine.tools.data_analysis import analyze_csv, generate_svg_chart


def test_even_median_keeps_zero_and_excludes_missing():
    result = analyze_csv("amount\n0\nnull\n10")
    stats = result["summaries"]["amount"]
    assert stats["mean"] == stats["median"] == "5"
    assert stats["count"] == 2
    assert result["missing_counts"]["amount"] == 1


def test_ambiguous_nonfinite_and_duplicate_columns():
    result = analyze_csv('amount\n"1,25"\n"1,000"\n5\nNaN\nInfinity')
    assert result["summaries"]["amount"]["total"] == "5"
    assert any("separators" in warning for warning in result["warnings"])
    with pytest.raises(ValueError, match="duplicate_column_names"):
        analyze_csv("amount,amount\n5,7")


@pytest.mark.parametrize("series", [[-10, 0, 20], [-10, -20, -30], [0, 0, 0], [0, 5, 10]])
def test_bar_geometry_matches_signed_values(series):
    chart = generate_svg_chart(title="Balance", labels=["A", "B", "C"], values=series, unit="INR")
    svg = ElementTree.fromstring(chart["svg"])
    baseline = float(svg.find("{*}line").get("y1"))
    bars = svg.findall("{*}rect")[1:]
    span = max(0, *series) - min(0, *series) or 1
    for value, bar in zip(series, bars, strict=True):
        y = float(bar.get("y"))
        h = float(bar.get("height"))
        assert h == pytest.approx(212 * abs(value) / span, abs=0.06)
        assert (y + h if value >= 0 else y) == pytest.approx(baseline, abs=0.11)
