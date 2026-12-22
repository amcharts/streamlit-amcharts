// Draws an amCharts 5 JSON config in a Streamlit app, in the app's own colors and font.

// Which library files a config needs, by the classes it names. "xy" comes before those that build on it.
const FILES = [
  [/^(XYChart|StockChart|RadarChart|Gantt|SpiralChart|CurveChart|SerpentineChart|TimelineChart)$/, "xy"],
  [/^(PieChart|SlicedChart|PieSeries|FunnelSeries|PyramidSeries|PictorialStackedSeries)$/, "percent"],
  [/^MapChart$/, "map"],
  [/^(Sankey|Chord|ChordDirected|ChordNonRibbon|ArcDiagram)$/, "flow"],
  [/^(Treemap|Partition|Sunburst|Pack|Tree|ForceDirected|LinkedHierarchy|VoronoiTreemap)$/, "hierarchy"],
  [/^RadarChart$/, "radar"],
  [/^WordCloud$/, "wc"],
  [/^Venn$/, "venn"],
  [/^StockChart$/, "stock"],
  [/^Gantt$/, "plugins/colorPicker"],
  [/^Gantt$/, "gantt"],
  [/^(SpiralChart|CurveChart|SerpentineChart|TimelineChart)$/, "timeline"],
];
const CARRIED_MAPS = ["worldLow", "usaLow"];
const CDN = "https://cdn.amcharts.com/lib/5/";

const loading = {};
function load(url) {
  loading[url] = loading[url] || new Promise((done, fail) => {
    const script = document.createElement("script");
    script.src = url;
    script.onload = done;
    script.onerror = () => {
      delete loading[url];
      script.remove();
      fail(new Error(`could not load ${url}`));
    };
    document.head.appendChild(script);
  });
  return loading[url];
}
const carried = (name) => new URL(`./lib/${name}.js`, import.meta.url).href;

function walk(value, visit) {
  if (Array.isArray(value)) value.forEach((item) => walk(item, visit));
  else if (value && typeof value === "object") Object.values(value).forEach((item) => walk(item, visit));
  if (value !== null) visit(value);
}

async function loadLibrary(config) {
  const types = new Set(), geodata = new Set(), locales = new Set();
  walk(config, (value) => {
    if (typeof value === "object" && typeof value.type === "string") types.add(value.type);
    if (typeof value === "string" && /^am5geodata_\w+$/.test(value)) geodata.add(value.slice(11));
    if (typeof value === "string" && /^am5locales_\w+$/.test(value)) locales.add(value.slice(11));
  });
  await load(carried("index"));
  const names = ["plugins/json", "themes/Animated", "themes/ResponsiveMax", "themes/Dark"];
  for (const [pattern, file] of FILES) if ([...types].some((type) => pattern.test(type))) names.push(file);
  for (const name of names) await load(carried(name));
  for (const name of geodata) {
    if (!window["am5geodata_" + name]) await load(CARRIED_MAPS.includes(name) ? carried("geodata/" + name) : `${CDN}geodata/${name.replace(/_/g, "/")}.js`);
  }
  for (const name of locales) if (!window["am5locales_" + name]) await load(`${CDN}locales/${name}.js`);
}

const licensed = new Set();

// One chart for each place in the app. Streamlit calls the function again on every rerun of the app
const charts = new WeakMap();

// New charts are built one after another, each up to its first frame, so that an error
// the library throws while it draws belongs to the chart being built
let building = Promise.resolve();

class Chart {
  constructor(box, message) {
    this.box = box;
    this.message = message;
    this.queue = Promise.resolve();
  }

  show(data, look, select) {
    this.select = select;
    const shape = JSON.stringify([data.config, data.utc, look]);
    const rows = JSON.stringify(data.rows ?? null);
    if (shape === this.shape && rows === this.rows) return;
    const same = shape === this.shape;
    this.shape = shape;
    this.rows = rows;
    // In turn, so that a quick second rerun can't build two charts in one box
    this.queue = this.queue.then(async () => {
      if (this.gone || this.shape !== shape || this.rows !== rows) return;
      try {
        if (same && this.series && !this.failed) this.setRows(data.rows);
        else {
          building = building.then(() => this.build(data, look)).catch((error) => this.fail(error));
          await building;
        }
      } catch (error) {
        this.fail(error);
      }
    });
  }

  fail(error) {
    if (this.gone) return;
    this.failed = true;
    this.clear();
    this.message.textContent = `This chart could not be drawn: ${error?.message || error}`;
  }

  async build(data, look) {
    if (this.gone) return;
    this.clear();
    this.failed = false;
    this.message.textContent = "";
    await loadLibrary(data.config);
    if (this.gone) return;
    const am5 = window.am5;
    for (const key of data.licenses || []) {
      if (!licensed.has(key)) am5.addLicense(key);
      licensed.add(key);
    }

    const root = (this.root = am5.Root.new(this.box));
    // Dates without a time zone come as UTC: shown as such, they read as in the table
    if (data.utc) root.utc = true;
    // A mistake in a config can also show only when the chart is drawn
    this.onError = (event) => { if (/\/lib\/[\w/]+\.js/.test(event.filename || "") && !this.drawn) { this.fail(event.error || event.message); this.firstFrame?.(); } };
    window.addEventListener("error", this.onError);

    const color = (value, fallback) => { try { return am5.color(value || fallback); } catch { return am5.color(fallback); } };
    const background = color(look.background, "#ffffff"), primary = color(look.primary, "#ff4b4b");
    const dark = background.r * 0.3 + background.g * 0.59 + background.b * 0.11 < 128;
    const app = am5.Theme.new(root);
    app.rule("Label").setAll({ fontFamily: look.font });
    if (look.palette.length) app.rule("ColorSet").setAll({ colors: look.palette.map((value) => color(value, "#0068c9")), reuse: true });
    root.setThemes([
      window.am5themes_Animated.new(root),
      window.am5themes_ResponsiveMax.new(root),
      ...(dark ? [window.am5themes_Dark.new(root)] : []),
      app,
    ]);
    root.interfaceColors.set("text", color(look.text, "#31333f"));

    // "$primary" and the like in a config are the app's own colors
    const named = {
      $primary: primary,
      $background: background,
      $secondary: color(look.secondary, "#f0f2f6"),
      $text: color(look.text, "#31333f"),
      $low: am5.Color.interpolate(0.15, background, primary),
    };
    const paint = (value, key) => {
      if (key === "data") return value;
      if (typeof value === "string") return Object.hasOwn(named, value) ? { type: "Color", value: named[value].toCSSHex() } : value;
      if (Array.isArray(value)) return value.map((item) => paint(item));
      if (value && typeof value === "object") return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, paint(v, k)]));
      return value;
    };

    const chart = await window.am5plugins_json.JsonParser.new(root).parse(paint(data.config), { parent: root.container });
    if (this.gone) return;
    if (!chart) throw new Error('the config has no chart. It needs a "type" at the top, such as "XYChart"');
    this.chart = chart;
    if (data.rows) {
      this.series = data.config.type === "MapChart" ? chart.series.getIndex(chart.series.length - 1) : chart;
      if (data.config.type === "MapChart") {
        // A country without a value shows only its name
        this.series.mapPolygons.template.adapters.add("tooltipText", (text, target) => (target.dataItem?.get("value") == null ? "{name}" : text));
      }
      this.setRows(data.rows);
    }
    // A browser tab in the background draws no frames, so don't wait for long
    await new Promise((done) => {
      this.firstFrame = done;
      root.events.once("frameended", () => setTimeout(done, 50));
      setTimeout(done, 1500);
    });
    if (this.gone || this.failed) return;
    this.drawn = true;
    this.listen();
  }

  setRows(rows) {
    const isMap = this.series.isType("MapPolygonSeries");
    // A country that had a value and has none now goes back to the plain color
    const now = new Set(rows.map((row) => row.id));
    const emptied = isMap ? [...(this.shown || [])].filter((id) => !now.has(id)).map((id) => ({ id, value: null })) : [];
    this.shown = isMap ? new Set([...now, ...(this.shown || [])]) : undefined;
    this.series.data.setAll([...rows, ...emptied].map((row) => ({ ...row })));
    if (this.drawn) setTimeout(() => !this.gone && !this.failed && this.listen(), 100);
  }

  // A click goes back to Python as the id, name or category of what was clicked
  listen() {
    const utc = this.root.utc;
    const heard = (this.heard = this.heard || new WeakSet());
    const on = (sprite, id) => {
      if (!sprite || heard.has(sprite)) return;
      heard.add(sprite);
      sprite.events.on("click", () => { const value = id(sprite.dataItem); if (value !== undefined && value !== null) this.select(String(value)); });
    };
    const each = (list, id) => list && list.each && list.each((sprite) => on(sprite, id));
    // The date of a column on a date axis, written as in the table: 2026-01-31, or with its time
    const place = (item, axis, field) => {
      const value = item.get(field);
      if (value == null || !item.component?.get(axis)?.isType("DateAxis")) return value;
      const text = new Date(value).toISOString();
      return utc ? text.replace("T00:00:00.000Z", "").replace(/(\.000)?Z$/, "") : text;
    };
    const listenTo = (series) => {
      each(series.mapPolygons, (item) => item.get("id"));
      each(series.slices, (item) => item.get("category"));
      each(series.columns, (item) => item.get("categoryX") ?? item.get("categoryY") ?? (item.component?.get("yAxis")?.isType("DateAxis") ? place(item, "yAxis", "valueY") : place(item, "xAxis", "valueX")));
      if (series.isType?.("WordCloud")) each(series.labels, (item) => item.get("category"));
      if (series.nodes?.dataItems) series.nodes.dataItems.forEach((item) => on(item.get("node"), () => item.get("id")));
      else each(series.nodes, (item) => item.get("category"));
    };
    // A chart can also be inside a container, next to a legend or a title
    const find = (part) => {
      if (part.series?.each) part.series.each(listenTo);
      else {
        listenTo(part);
        part.children?.each?.(find);
      }
    };
    find(this.chart);
  }

  clear() {
    window.removeEventListener("error", this.onError);
    this.root?.dispose();
    this.root = this.chart = this.series = this.shown = this.heard = undefined;
    this.drawn = false;
  }

  dispose() {
    this.gone = true;
    this.clear();
  }
}

export default function ({ data, parentElement, setStateValue }) {
  const box = parentElement.querySelector(".am-chart");
  const message = parentElement.querySelector(".am-message");
  box.style.maxHeight = `${data.height}px`;
  box.style.aspectRatio = data.aspect ? String(data.aspect) : "";
  box.style.height = data.aspect ? "" : `${data.height}px`;
  box.setAttribute("aria-label", data.description || "Chart");

  let chart = charts.get(box);
  if (!chart) charts.set(box, (chart = new Chart(box, message)));

  const draw = () => {
    const css = getComputedStyle(box);
    const get = (name) => css.getPropertyValue(`--st-${name}`).trim();
    chart.show(
      data,
      {
        background: get("background-color"),
        secondary: get("secondary-background-color"),
        primary: get("primary-color"),
        text: get("text-color"),
        font: get("font"),
        palette: get("chart-categorical-colors").match(/#[0-9a-f]{6}/gi) || [],
      },
      (value) => setStateValue("selected", value)
    );
  };
  draw();

  return () => {
    chart.dispose();
    charts.delete(box);
  };
}
