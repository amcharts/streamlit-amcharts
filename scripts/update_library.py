"""Copy the amCharts 5 script files the package carries from an npm copy of the library.

    npm pack @amcharts/amcharts5@5.25.4 && tar -xzf amcharts-amcharts5-5.25.4.tgz
    python scripts/update_library.py package
"""
import json
import shutil
import sys
from pathlib import Path

FILES = [
    "index", "xy", "percent", "map", "flow", "hierarchy", "radar", "wc", "venn", "stock", "gantt", "timeline",
    "plugins/json", "plugins/colorPicker", "plugins/sliceGrouper",
    "themes/Animated", "themes/ResponsiveMax", "themes/Dark",
    "geodata/worldLow", "geodata/usaLow",
]

source = Path(sys.argv[1])
target = Path(__file__).parent.parent / "streamlit_amcharts" / "frontend" / "lib"
for name in FILES:
    copy = target / f"{name}.js"
    copy.parent.mkdir(parents=True, exist_ok=True)
    text = (source / "dist" / f"{name}.js").read_text(encoding="utf-8")
    # The source maps are not carried, so the browser should not look for them
    lines = [line for line in text.splitlines() if not line.startswith("//# sourceMappingURL=")]
    copy.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
shutil.copy(source / "LICENSE", target / "LICENSE")
version = json.loads((source / "package.json").read_text(encoding="utf-8"))["version"]
(target / "VERSION").write_text(version + "\n", encoding="utf-8", newline="\n")
print("amCharts", version, "-", len(FILES), "files")
