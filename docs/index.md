---
hide:
  - toc
---

# 计算机组成原理大实验报告

## 实验目标

本实验要求在 ThinPAD 上实现五级流水的 RISC-V 处理器，接入两片 SRAM 和串口，运行课程提供的监控程序。我们用 v1 检查指令执行、访存和串口通信，用 v2 检查中断及现场恢复，再用 v3 检查 Sv32 地址翻译和用户程序的执行。

在基本功能通过后，我们希望确定哪些停顿对程序运行时间影响最大。为此选取分支、间接跳转、连续访存和跨页访问等短程序，分别比较加入动态分支预测、DCache 和多项 TLB 前后的周期数，再用完整程序检查优化效果。

矩阵加速部分的目标是在 40 MHz、8×8 阵列规模不变的条件下，减少重复访存，使 DMA 搬运和阵列计算能够同时进行。计时从软件开始分块到 C 全部写回 SRAM，每次计算后逐元素检查结果。最后用按键和拨码改变矩阵变换方式，通过 VGA 观察输出。

[CPU 数据通路图](cpu.md)　[流水线时序](hazards.md)　[地址分配](soc.md)　[矩阵乘法实测](perf.md)

[遇到的问题及解决方法](debug.md)　[Vivado 仿真波形](xsim.md)　[上板测试记录](board-results.md)

## 系统结构

<div id="thinpad-soc-flow" class="lab">
  <div class="buttons" role="group" aria-label="选择矩阵乘法阶段">
    <button type="button" aria-pressed="true">全貌</button>
    <button type="button" aria-pressed="false">预取</button>
    <button type="button" aria-pressed="false">并行</button>
    <button type="button" aria-pressed="false">收尾</button>
    <button type="button" aria-pressed="false">写回</button>
  </div>
  <a href="fig/soc-main.svg"><img src="fig/soc-main.svg" alt="CPU、外设、SRAM 和 NPU 的连接"></a>
  <div class="soc-hint note" aria-live="polite">CPU 和 NPU 的 DMA 共用两片 SRAM，控制寄存器单独编址。</div>
</div>

## 实现的功能及测试结果

| 功能 | 实现与参数 | 验证结果 |
| --- | --- | --- |
| [流水线与指令](cpu.md) | RV32I、Zicsr、Zifencei、Zmmul 和三条位操作。EX 单周期 33×33 乘法，MEM 统一处理异常 | 实板 16³ 标量乘法由 469,259 降至 33,174 拍，加速 14.15 倍 |
| [动态分支预测](memory.md) | 128 项两位 BHT，64 项带标签的 JALR BTB，EX 校验后继 PC | 完整 3CCT 在 RTL 中少用 33.33% 的周期，另外四项变化均小于 0.01% |
| [DCache](memory.md) 与 [Sv32](privilege.md) | 512 B ICache、1 KiB 写穿 DCache，DMA 写失效。Sv32 的 ITLB、DTLB 各 16 项 | 四字读取与跨页循环分别加速 2.19 倍、5.53 倍，均为独立专项对照 |
| [监控程序与中断](monitor.md) | M/U 态，10 MHz 定时器，UART 和 GPIO 共用外部中断 | v1 至 v3 实板通过，v3 两个 G 入口分别读回 37、73 |
| [NPU 与调度](kernel.md) | 64 个 INT8 乘加单元，35 KiB L0，DMA 和计算队列分别为 16、32 项 | 固定输入的 RTL 对照从 357,141 降到 116,410 拍，加速 3.07 倍 |
| [GPIO 与 VGA](video.md) | 200×150 RGB332 双端口显存，4 倍放大到 800×600。按键选变换，拨码控制平移 | 五幅实板抓帧的 1,280 个输出色块全部匹配 |

## 上板测试及资源占用

我们在 197 号板上共做了 145 次矩阵乘法，逐元素比较均正确。按课程要求由 CPU 生成输入时，128×64×512 矩阵乘法后三次均为 116,447 拍，折合 2.882 GOPS，达到理论峰值的 56.28%。[串口记录及计时方法](perf.md)

[优化前后的对比](analysis.md)使用同一组预先生成的输入，最后一版为 116,410 拍。两组测试相差 37 拍。

最终版本使用 XC7A100T 的 11,895 个 LUT、6,001 个 FF、18 个 BRAM Tile 和 4 个 DSP。布局布线后 WNS 为 +0.213 ns，WHS 为 +0.048 ns。[各版资源用量及验证结果](defense.md)

本报告对应 `cpu-final` 分支，硬件版本为 `1e6a8af`，上板记录见 `dbd267d`。
