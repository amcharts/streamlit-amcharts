# amCharts for Streamlit

[amCharts 5](https://www.amcharts.com/) charts in [Streamlit](https://streamlit.io/) apps:

- **World maps and globes** from a table, with countries as codes or names.
- **Sankey diagrams** from a table.
- **Any other amCharts 5 chart** from a JSON config.

The charts take the app's colors and font, follow its light and dark theme, and tell your Python code what was clicked.

```
pip install streamlit-amcharts
```

[See the live example](https://amcharts.streamlit.app/)

## World map

```python
import pandas as pd
import streamlit as st
from streamlit_amcharts import world_map

customers = pd.DataFrame({"country": ["United States", "DEU", "br"], "customers": [4210, 2230, 1320]})

clicked = world_map(customers, "country", "customers", label="Customers")
if clicked:
    st.write(customers[customers["country"] == clicked])
```

Countries can be two-letter or three-letter ISO codes, or English names. Names that are not found are listed above the map.
`view="globe"` draws a globe to turn by dragging.

Namibia's code is `NA`, which pandas reads as an empty value. Read such files with
`pd.read_csv(..., keep_default_na=False, na_values=[""])`.

## Sankey diagram

```python
from streamlit_amcharts import sankey

flows = pd.DataFrame([("Sales", "Costs", 773), ("Sales", "Profit", 202)], columns=["from", "to", "amount"])
sankey(flows, "from", "to", "amount")
```

## Any chart, from a JSON config

```python
from streamlit_amcharts import amchart

amchart({
    "type": "PieChart",
    "properties": {
        "series": [{
            "type": "PieSeries",
            "settings": {"valueField": "orders", "categoryField": "channel"},
            "properties": {"data": [{"channel": "Direct", "orders": 46}, {"channel": "Search", "orders": 27}]},
        }]
    },
})
```

Use `"$primary"`, `"$secondary"`, `"$background"` or `"$text"` as a color to get the app's own.

The data can come from a table, with its dates: `"data": df.to_dict("records")`.

All three functions return what was clicked last, or `None`, and take `height` and `key`. A clicked column on a date axis
comes back as its date, such as `"2026-01-31"`. Lines don't report clicks.

## Without internet access

The package carries the library, the world map and the US map, so charts work on closed networks. Other maps and
translations that a config names are loaded from `cdn.amcharts.com`.

## License

Free to use, also commercially, with the small amCharts logo on the charts: see [LICENSE](LICENSE).
A [commercial license](https://www.amcharts.com/pricing/) removes the logo:

```python
from streamlit_amcharts import set_license

set_license("YOUR-KEY")
```

Maps, stock charts and Gantt charts have licenses of their own: give all your keys, `set_license("KEY-1", "KEY-2")`.
The keys are sent to the browser, as on any web page with amCharts.

## Development

```
pip install -e . pytest trove-classifiers
pytest
streamlit run example/streamlit_app.py
```

`scripts/update_library.py` puts a newer amCharts 5 in the package.
