import pandas as pd
import streamlit as st
from streamlit_amcharts import amchart, sankey, world_map

st.title("amCharts for Streamlit")
st.caption("The numbers are made up.")

st.subheader("World map")
customers = pd.DataFrame(
    {
        "country": ["United States", "Canada", "Mexico", "Brazil", "Argentina", "UK", "France", "Germany", "Spain", "Italy", "Poland", "Sweden", "Lithuania", "Türkiye", "South Africa", "Nigeria", "India", "China", "Japan", "Australia"],
        "customers": [4210, 980, 610, 1320, 340, 1890, 1460, 2230, 870, 910, 520, 430, 190, 480, 350, 290, 2640, 1750, 1580, 940],
    }
)
view = st.segmented_control("View", ["map", "globe"], default="map") or "map"
at_least = st.slider("Countries with at least this many customers", 0, 2000, 0, 100)
clicked = world_map(customers[customers["customers"] >= at_least], "country", "customers", label="Customers", view=view, key="map")
st.write("You clicked:", clicked or "nothing yet")

st.subheader("Sankey diagram")
flows = pd.DataFrame(
    [("Sales", "Costs", 773), ("Sales", "Profit", 202), ("Costs", "Salaries", 480), ("Costs", "Hosting", 120), ("Costs", "Marketing", 173)],
    columns=["from", "to", "amount"],
)
sankey(flows, "from", "to", "amount", key="flows")

st.subheader("Any chart from a JSON config")
orders = [{"channel": "Direct", "orders": 46}, {"channel": "Search", "orders": 27}, {"channel": "Partners", "orders": 18}, {"channel": "Email", "orders": 9}]
amchart(
    {
        "type": "PieChart",
        "properties": {"series": [{"type": "PieSeries", "settings": {"valueField": "orders", "categoryField": "channel"}, "properties": {"data": orders}}]},
    },
    height=340,
    description="Orders by channel",
    key="orders",
)
