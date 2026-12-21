# ThinPAD · RV32 与 INT8 NPU

[在线报告](https://gingyj.github.io/cod-docs/) · [流水线逐拍回放](https://gingyj.github.io/cod-docs/hazards.html) · [双缓冲调度](https://gingyj.github.io/cod-docs/kernel.html) · [VGA 实板演示](https://gingyj.github.io/cod-docs/video.html) · [周期对照](https://gingyj.github.io/cod-docs/analysis.html)

第 22 组 `cpu-final` 实验报告，硬件版本 `1e6a8af`，实板记录归档 `dbd267d`。CPU 和 8×8 NPU 共用 40 MHz 系统时钟，VGA 使用独立的 50 MHz 像素时钟。报告区分整机仿真、实现时序和 197 号板实测。

## 本地阅读

```sh
python -m pip install -r requirements.txt
python -m mkdocs serve
python -m mkdocs build --strict
```

构建后可直接打开 `site/index.html`，GitHub Pages 使用 `gh-pages` 分支根目录。构建钩子 `measurements.py` 从 [测量记录](docs/measurements/) 中提取依赖程序和四阶段对照数据，避免离线打开时请求 CSV。架构与输入组图是调度示意，流水线逐拍记录来自整机 RTL，[五幅 VGA 图](docs/board/)来自实板。

本文档仓库不包含硬件工程、位流或用户程序镜像。旧版 `perf` 报告可从 [3a078f6](https://github.com/GinGYJ/cod-docs/tree/3a078f6/docs) 查看。

## 报告插图

[CPU 数据通路](https://gingyj.github.io/cod-docs/cpu.html)的 [TikZ 源文件](diagrams/cpu.tex)中逐项列出了 `rv_pipeline` 的级间信号。安装 TeX Live（含 TikZ、tikz-timing 和 standalone）及 Poppler 后，在仓库根目录执行 `python diagrams/build.py` 可重新导出 SVG 和 CPU 数据通路 PDF。正常构建网站时直接使用仓库内的成图。

时序图读取 `rtl-wave.csv` 及 `rtl-signals.csv`，活动区间读取 `rtl-single.csv`、`rtl-dual.csv`。首页切换的是同一幅整机图的五种标注。板卡照片及 VGA 抓帧沿用原始记录。
