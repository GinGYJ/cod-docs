"""把公开 CSV 中的图表数据嵌入对应章节，使离线浏览无需发起网络请求。"""
import csv
import json
import re
from pathlib import Path


def records(name):
    path = Path(__file__).parent / "docs" / "measurements" / name
    with path.open(encoding="utf-8-sig", newline="") as data:
        yield from csv.DictReader(data)


def trace():
    keys = "t ii ip idpc idv expc exv mempc memv wb rd val ldu".split()
    rows = [{k: int(row[k]) for k in keys} for row in records("rtl-wave.csv")
            if row["program"] == "dep"]
    if [row["t"] for row in rows] != list(range(58, 67)):
        raise ValueError("依赖测试缺失采样拍")
    return rows


def stages():
    shapes = {}
    for row in records("rtl-stages.csv"):
        name = " × ".join(row[k] for k in ("M", "N", "K"))
        entry = shapes.setdefault(name, {})
        stage = row["stage"].split("-")[0]
        entry[stage] = {k: float(row[k]) for k in (
            "cycles_avg", "read_words", "dma_tmul_overlap", "util_percent"
        )}
    if any(sorted(r) != ["01", "02", "03", "04"] for r in shapes.values()):
        raise ValueError("同一形状需要四阶段数据")
    return {s: [r[key] for key in sorted(r)] for s, r in shapes.items()}


def intervals(version):
    # 只嵌入最初 6000 拍。下载的 CSV 保留完整的算子窗口。
    return [[int(r["begin_inclusive"]), int(r["end_exclusive"]), r["activity"]]
            for r in records(f"rtl-{version}.csv") if int(r["begin_inclusive"]) < 6000]


def performance():
    return {"shapes": stages(), "single": intervals("single"), "dual": intervals("dual")}


def on_page_content(html, page, **kwargs):
    source = {"hazards.md": trace, "analysis.md": performance}.get(page.file.src_uri)
    if source is None:
        return html
    payload = json.dumps(source(), ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("<", r"\u003c")
    return html + f'<script id="samples" type="application/json">{payload}</script>'


def on_post_page(output, **kwargs):
    output = re.sub(r'<meta name="generator"[^>]*>', "", output)
    return re.sub(r"(?m)[ \t]+$", "", output).rstrip() + "\n"


def on_post_template(output, template_name, **kwargs):
    return on_post_page(output) if template_name == "404.html" else output
