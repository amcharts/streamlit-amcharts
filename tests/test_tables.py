import pandas as pd
import pytest

import streamlit_amcharts as am


@pytest.fixture
def drawn(monkeypatch):
    """What would be sent to the browser, and what the browser answers."""
    seen = {"clicked": None}

    def draw(config, height, key, rows=None, aspect=None, description=None):
        seen.update(config=config, rows=rows, aspect=aspect)
        return seen["clicked"]

    monkeypatch.setattr(am, "_draw", draw)
    monkeypatch.setattr(am.st, "warning", lambda text: seen.update(warning=text))
    return seen


def table(*countries):
    return pd.DataFrame({"c": countries, "v": range(1, len(countries) + 1)})


@pytest.mark.parametrize("name, code", [("US", "US"), ("usa", "US"), ("United States", "US"), (" Türkiye ", "TR"), ("Turkey", "TR"), ("Côte d’Ivoire", "CI"), ("DEU", "DE"), ("Congo", "CG"), ("DR Congo", "CD"), ("NA", "NA"), ("Kosovo", "XK")])
def test_country_spellings(drawn, name, code):
    am.world_map(table(name), "c", "v")
    assert drawn["rows"] == [{"id": code, "value": 1}]


def test_unknown_countries_are_named(drawn):
    am.world_map(table("France", "Atlantis"), "c", "v")
    assert "Atlantis" in drawn["warning"] and len(drawn["rows"]) == 1


def test_click_comes_back_as_the_table_writes_it(drawn):
    drawn["clicked"] = "US"
    assert am.world_map(table("United States"), "c", "v") == "United States"
    assert am.world_map(table("France"), "c", "v") == "US"


def test_empty_values_are_left_out(drawn):
    am.world_map(pd.DataFrame({"c": ["FR", "DE", None], "v": [1.5, float("nan"), 3]}), "c", "v")
    assert drawn["rows"] == [{"id": "FR", "value": 1.5}]


def test_mistakes_are_explained(drawn):
    with pytest.raises(ValueError, match="no column 'x'"):
        am.world_map(table("FR"), "x", "v")
    with pytest.raises(ValueError, match="more than one row"):
        am.world_map(table("FR", "France"), "c", "v")
    with pytest.raises(ValueError, match="should hold numbers"):
        am.world_map(pd.DataFrame({"c": ["FR"], "v": ["many"]}), "c", "v")
    with pytest.raises(ValueError, match="globe"):
        am.world_map(table("FR"), "c", "v", view="flat")
    with pytest.raises(ValueError, match="type"):
        am.amchart({"series": []})
    with pytest.raises(ValueError, match="not valid JSON"):
        am.amchart("{")


def test_sankey_takes_plain_lists(drawn):
    am.sankey([{"a": "x", "b": "y", "n": 2}], "a", "b", "n")
    assert drawn["rows"] == [{"source": "x", "target": "y", "value": 2}]


def test_json_text_is_read(drawn):
    am.amchart('{"type": "PieChart"}')
    assert drawn["config"] == {"type": "PieChart"}
