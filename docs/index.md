---
hide:
  - toc
---

<div class="eyebrow">计算机组成原理　/　第 22 组　/　CPU-FINAL</div>

# ThinPAD 五级 RV32 与 INT8 矩阵加速器

<p class="lead">在 XC7A100T 上集成 40 MHz 顺序流水 CPU、8×8 脉动阵列和独立的 50 MHz VGA 扫描端。CPU 通过 MMIO 提交命令，二维 DMA 与阵列使用两组输入缓冲，128×64 的 INT32 输出块在片上完成累加。</p>

<div class="results"><div><b>2.882 GOPS</b>实板算力 · 峰值的 56.28%</div><div><b>145 / 145</b>实板矩阵逐元素核对</div><div><b>+0.213 ns</b>布局布线后最差建立余量</div></div>

<div id="thinpad-soc-flow" class="lab">
  <div class="lab-heading"><strong>整机数据流</strong><span>16 × 16 矩阵乘法</span><span class="legend"><i></i>控制命令<i></i>数据传输</span></div>
  <div class="buttons" role="group" aria-label="选择矩阵乘法阶段">
    <button type="button" aria-pressed="true">全貌</button>
    <button type="button" aria-pressed="false">预取</button>
    <button type="button" aria-pressed="false">并行</button>
    <button type="button" aria-pressed="false">收尾</button>
    <button type="button" aria-pressed="false">写回</button>
  </div>
  <svg role="img" aria-label="CPU 通过两条命令队列控制 DMA 和阵列。CPU 与 DMA 共享外部 SRAM。DMA 和阵列通过片上存储交换数据。"></svg>
  <div class="soc-hint note" aria-live="polite">A 和 B 交替使用两组片上存储，C 留在片上累加。</div>
  <noscript><img src="fig/soc-main.svg" alt="整机静态连接图"></noscript>
</div>

图中按调度阶段切换。对照[同一拍的 DMA 与阵列活动](analysis.md#timeline)，或[逐轮核对两组输入读写](kernel.md)。

## 最终配置与实现效果

| 功能 | 实现与参数 | 验证结果 |
| --- | --- | --- |
| [流水线与指令](cpu.md) | RV32I、Zicsr、Zifencei、Zmmul 和三条位操作。EX 单周期 33×33 乘法，MEM 统一处理异常 | 实板 16³ 标量乘法由 469,259 降至 33,174 拍，加速 14.15 倍 |
| [控制流](memory.md) | 128 项两位 BHT，64 项带标签的 JALR BTB，EX 校验后继 PC | 完整 3CCT 在 RTL 中少用 33.33% 的周期，另外四项变化均小于 0.01% |
| [缓存与分页](privilege.md) | 512 B ICache、1 KiB 写穿 DCache，DMA 写失效。Sv32 的 ITLB、DTLB 各 16 项 | 四字读取与跨页循环分别加速 2.19 倍、5.53 倍，均为独立专项对照 |
| [监控程序与中断](monitor.md) | M/U 态，10 MHz 定时器，UART 和 GPIO 共用外部中断 | v1 至 v3 实板通过，v3 两个 G 入口分别读回 37、73 |
| [NPU 与调度](kernel.md) | 64 个 INT8 乘加单元，35 KiB L0，DMA 和计算队列分别为 16、32 项 | 固定输入的 RTL 对照从 357,141 降到 116,410 拍，加速 3.07 倍 |
| [GPIO 与 VGA](video.md) | 200×150 RGB332 双端口显存，4 倍放大到 800×600。按键选变换，拨码控制平移 | 五幅实板抓帧的 1,280 个输出色块全部匹配 |

## 计时口径与硬件代价

**实板算力。** 197 号板上，目标 CPU 逐轮生成 128×64×512 输入。计时从软件分块到全部 8,192 个结果写回 SRAM，后三轮均为 116,447 拍，约 2.911 ms。[五轮串口记录](perf.md) · [原始数据](measurements/board-course.csv)

**优化对照。** 同一形状使用预生成向量，固定 40 MHz 和 8×8 阵列。L0 扩容使 DMA 读量减半，双缓冲使 91.69% 的 TMUL 活动与搬运重叠。最终串行写回仍占总耗时约 29.9%。[四阶段与 13 种形状](analysis.md)

**实现资源。** 整机使用 11,895 LUT、6,001 FF、18 个 BRAM Tile 和 4 个 DSP。最差保持余量 +0.048 ns。硬件版本 `1e6a8af`，2026 年 12 月 21 日实板记录归档于 `dbd267d`。[验证边界与复现条件](defense.md)
