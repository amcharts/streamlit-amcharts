"""amCharts 5 for Streamlit: maps and Sankey diagrams from a table, and any chart from a JSON config."""

from __future__ import annotations

import json
import math
import unicodedata
from datetime import date, datetime, timezone
from functools import lru_cache
from typing import Any

import streamlit as st

from ._countries import COUNTRIES

__version__ = "0.1.3"
__all__ = ["amchart", "sankey", "set_license", "world_map"]


@lru_cache(maxsize=1)
def _component():
    # Made on first use: Streamlit finds the package's files only in a running app, and the import should work without one
    return st.components.v2.component(
        "streamlit-amcharts.chart",
        html='<div class="am-chart" role="img"></div><div class="am-message" role="status"></div>',
        css="""
            .am-chart { width: 100%; }
            .am-message { color: var(--st-text-color); font-family: var(--st-font); font-size: 0.875rem; }
            .am-chart:has(+ .am-message:not(:empty)) { display: none; }
        """,
        js="main.js",
    )


_licenses: list[str] = []


def set_license(*keys: str) -> None:
    """Add your amCharts license keys, once, at the top of the app. They remove the amCharts logo.

    The keys are sent to the browser, as in any web page with amCharts.
    """
    for key in keys:
        if key not in _licenses:
            _licenses.append(key)


def _for_json(value: Any, seen: dict) -> Any:
    """A config's values as JSON has them: dates as milliseconds, NumPy numbers as plain ones, missing values as None.

    A date without a time zone is written as if it were UTC, and noted in `seen`, so that the browser shows it as it is
    in the table, wherever it is viewed from.
    """
    if isinstance(value, dict):
        return {key: _for_json(item, seen) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_for_json(item, seen) for item in value]
    if type(value).__name__ == "datetime64":
        value = value.astype("datetime64[ms]").item()
    elif type(value).__module__ == "numpy" and hasattr(value, "tolist"):
        return _for_json(value.tolist(), seen)
    if _is_empty(value):
        return None
    if isinstance(value, date):
        if not isinstance(value, datetime):
            value = datetime(value.year, value.month, value.day)
        if value.tzinfo is None:
            seen["plain_dates"] = True
            value = value.replace(tzinfo=timezone.utc)
        return round(value.timestamp() * 1000)
    return value


def _draw(config: dict, height: int, key: str | None, rows: list | None = None, aspect: float | None = None, description: str | None = None) -> str | None:
    seen: dict = {}
    config = _for_json(config, seen)
    result = _component()(
        data={"config": config, "utc": bool(seen), "rows": rows, "height": height, "aspect": aspect, "description": description, "licenses": _licenses},
        key=key,
        default={"selected": None},
        on_selected_change=lambda: None,
    )
    return result.selected


def amchart(config: dict | str, *, height: int = 400, description: str | None = None, key: str | None = None) -> str | None:
    """Draw any amCharts 5 chart from its JSON config.

    Parameters
    ----------
    config
        The config, as a dict or a JSON string. "$primary", "$secondary", "$background" and "$text"
        as a color stand for the app's own colors. Dates in its data can be Python, pandas or NumPy dates.
    height
        Height in pixels.
    description
        What the chart shows, for screen readers.
    key
        A name for the chart, needed when the app has two that are the same.

    Returns
    -------
    The name of the column, slice, country, word or node that was clicked last, or None. A column on
    a date axis comes back as its date, such as "2026-01-31". Lines don't report clicks.
    """
    if isinstance(config, str):
        try:
            config = json.loads(config)
        except json.JSONDecodeError as error:
            raise ValueError(f"The chart's config is not valid JSON: {error}") from None
    if not isinstance(config, dict) or not isinstance(config.get("type"), str):
        raise ValueError('A chart\'s config needs a "type" at the top, such as "XYChart" or "PieChart".')
    return _draw(config, height, key, description=description)


def _rows(data: Any, columns: dict[str, str]) -> list[dict]:
    """The named columns of a table as rows, without the rows that miss a value."""
    if hasattr(data, "to_pandas"):
        data = data.to_pandas()
    if not hasattr(data, "columns"):
        import pandas as pd

        data = pd.DataFrame(data)
    missing = [column for column in columns.values() if column not in data.columns]
    if missing:
        raise ValueError(f"The table has no column {', '.join(map(repr, missing))}. It has: {', '.join(map(repr, data.columns))}.")
    rows = [dict(zip(columns, row)) for row in zip(*(data[column].tolist() for column in columns.values()))]
    return [row for row in rows if not any(_is_empty(value) for value in row.values())]


def _is_empty(value: Any) -> bool:
    return value is None or type(value).__name__ in ("NAType", "NaTType") or (isinstance(value, float) and not math.isfinite(value))


def _number(value: Any, column: str) -> float:
    try:
        return int(value) if isinstance(value, int) else float(value)
    except (TypeError, ValueError):
        raise ValueError(f"The column {column!r} should hold numbers, but has {value!r}.") from None


def _plain(name: Any) -> str:
    name = unicodedata.normalize("NFKD", str(name)).replace("\u2019", "'")
    return "".join(letter for letter in name if not unicodedata.combining(letter)).strip().lower()


_country_ids = {spelling: two for two, three, names in COUNTRIES for spelling in (two.lower(), three.lower(), *names.split("|"))}


def _text(value: str) -> str:
    """Text to show as it is: brackets and braces mean something in amCharts labels."""
    return value.replace("[", "[[").replace("]", "]]").replace("{", "(").replace("}", ")")


def world_map(data: Any, country: str, value: str, *, label: str | None = None, view: str = "map", height: int = 450, key: str | None = None) -> Any:
    """Color the countries of a world map by value.

    Parameters
    ----------
    data
        A table: a pandas or Polars DataFrame, or anything pandas can make one from.
    country
        The column with countries: two-letter or three-letter ISO codes, or English names.
    value
        The column with numbers.
    label
        What the numbers are, for the tooltip. The column's name if left out.
    view
        "map", or "globe" to turn by dragging.
    height
        The greatest height in pixels. On a narrow screen a map is less high.
    key
        A name for the chart, needed when the app has two that are the same.

    Returns
    -------
    The country that was clicked last, as the table writes it, or None. A country that is
    not in the table comes back as its two-letter code.
    """
    if view not in ("map", "globe"):
        raise ValueError(f'view should be "map" or "globe", not {view!r}.')
    rows, spelled, unknown = [], {}, []
    for row in _rows(data, {"country": country, "value": value}):
        code = _country_ids.get(_plain(row["country"]))
        if code is None:
            unknown.append(str(row["country"]))
        elif code in spelled:
            raise ValueError(f"The table has more than one row for {row['country']!r}. Add them up first, for example with groupby().")
        else:
            spelled[code] = row["country"]
            rows.append({"id": code, "value": _number(row["value"], value)})
    if unknown:
        more = f" and {len(unknown) - 5} more" if len(unknown) > 5 else ""
        st.warning(f"Not found on the map: {', '.join(unknown[:5])}{more}")

    globe = view == "globe"
    series: list[dict] = []
    if globe:
        series.append({"type": "MapPolygonSeries", "properties": {"mapPolygons": {"properties": {"template": {"settings": {"fill": "$secondary", "fillOpacity": 0.4, "strokeOpacity": 0}}}}, "data": [{"geometry": {"type": "Sphere"}, "__parse": False}]}})
    label = _text(str(label or value))
    series.append(
        {
            "type": "MapPolygonSeries",
            "settings": {
                "geoJSON": "am5geodata_worldLow",
                "exclude": ["AQ"],
                "valueField": "value",
                "calculateAggregates": True,
                "heatRules": [{"target": "#country", "dataField": "value", "min": "$low", "max": "$primary", "key": "fill", "__parse": True}],
            },
            "properties": {"mapPolygons": {"properties": {"template": "#country"}}},
        }
    )
    config = {
        "type": "MapChart",
        "settings": {"projectionName": "geoOrthographic", "panX": "rotateX", "panY": "rotateY", "rotationX": -10, "rotationY": -20, "wheelY": "none"} if globe else {"projectionName": "geoNaturalEarth1", "wheelY": "none"},
        "refs": [
            {
                "country": {
                    "type": "Template",
                    "settings": {"fill": "$secondary", "stroke": "$background", "strokeWidth": 0.5, "tooltipText": "{name}\n" + label + ": [bold]{value}[/]", "cursorOverStyle": "pointer"},
                    "states": [{"key": "hover", "settings": {"fillOpacity": 0.75}}],
                }
            }
        ],
        "properties": {"series": series},
    }
    clicked = _draw(config, height, key, rows, None if globe else 1.9, f"World map: {label} by country")
    return spelled.get(clicked, clicked)


def sankey(data: Any, source: str, target: str, value: str, *, height: int = 420, key: str | None = None) -> str | None:
    """Draw flows between things as a Sankey diagram.

    Parameters
    ----------
    data
        A table with a row for each flow: a pandas or Polars DataFrame, or anything pandas can make one from.
    source, target
        The columns with the names a flow goes from and to.
    value
        The column with the size of the flow.
    height
        Height in pixels.
    key
        A name for the chart, needed when the app has two that are the same.

    Returns
    -------
    The name of the node that was clicked last, or None.
    """
    rows = [
        {"source": str(row["source"]), "target": str(row["target"]), "value": _number(row["value"], value)}
        for row in _rows(data, {"source": source, "target": target, "value": value})
    ]
    config = {
        "type": "Sankey",
        "settings": {"sourceIdField": "source", "targetIdField": "target", "valueField": "value", "nodePadding": 18, "paddingRight": 120, "paddingTop": 10, "paddingBottom": 10},
        "properties": {
            "nodes": {"properties": {"rectangles": {"properties": {"template": {"settings": {"cursorOverStyle": "pointer"}}}}}},
            "links": {"properties": {"template": {"settings": {"fillStyle": "gradient", "fillOpacity": 0.35}}}},
        },
    }
    return _draw(config, height, key, rows, description=f"Sankey diagram: {value} from {source} to {target}")
