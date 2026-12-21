# 验证范围与复现方法

使用 `cpu-final` 分支，最终硬件为 `1e6a8af`，实板记录归档在 `dbd267d`。仿真使用 Verilator 5.054，裸机程序使用 RISC-V GCC 15.1.0、ILP32，C 程序以 `-O2` 编译。基础目标为 RV32I 加 Zicsr、Zifencei，启用乘法的程序另加 Zmmul。FPGA 实现使用 Vivado 2024.2。

## 各阶段验证结果

| 验证范围 | 记录与边界 |
| --- | --- |
| 独立模块仿真 | 未单独列出最终版模块回归结果 |
| 整机 RTL 仿真 | [CPU 专项、缓存与调度](tests.md)、[三版监控程序](monitor.md)、[VGA](video.md)、[矩阵计算](perf.md) |
| Vivado XSim | 原版出现读口差异，原始失败及对照波形见 [XSim 复测](xsim.md) |
| FPGA 实现 | Vivado 已完成布局布线和位流生成，已声明的时序约束满足 |
| 197 号实板 | 2026 年 12 月 21 日，同一份位流验证处理器、外设、145 次矩阵对拍 |
| 课程机评 | 此次租用用于调试与复核，未发起最终版课程机评 |

[Vivado XSim 复测](xsim.md)和[197 号板的原始记录核对](board-results.md)单列。原先的周期表和逐拍回放沿用 Verilator 数据。XSim 中原版读口与组合过程写法有差异，详见[寄存器堆读口对照](debug.md#wb)。

## XC7A100T 布局布线结果

| 整机阶段 | LUT | FF | BRAM Tile | DSP | WNS / ns | WHS / ns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CPU 起点 `6625b83` | 10,072 | 5,088 | 5 | 0 | — | — |
| CPU 扩展完成 | 11,717 | 5,933 | 5 | 4 | +0.143 | +0.053 |
| 加入 GPIO | 11,792 | 6,062 | 5 | 4 | +0.100 | +0.077 |
| 加入 VGA | 11,927 | 6,131 | 13 | 4 | +0.233 | +0.074 |
| 扩大 L0 | 11,817 | 6,028 | 18 | 4 | +0.151 | +0.060 |
| 顺序队列 | 11,875 | 5,989 | 18 | 4 | +0.191 | +0.061 |
| **双缓冲整机** | **11,895** | **6,001** | **18** | **4** | **+0.213** | **+0.048** |

最终用量占器件 LUT、FF、BRAM Tile、DSP 的 18.76%、4.73%、13.33%、1.67%。GPIO 增加 75 个 LUT 和 129 个触发器。显存增加 8 个 BRAM Tile，L0 扩容再增加 5 个。综合器会重新映射存储和组合逻辑，因此版本间的 LUT 差值不能直接解释成单个模块的面积。

最终版本已生成比特流。40 MHz 系统域与 50 MHz 像素域内的最差建立余量分别为 +1.459 ns 和 +5.738 ns。表中 WNS、WHS 取全部已声明约束的最差值。严格 Verilator lint 仍报告 23 条警告并返回非零，功能仿真与时序检查分别记录。

## 软件和仿真

下列命令在 `cpu-final` 工程根目录下运行。`software/` 包含处理器测试、NPU 驱动和外设演示，`sim/` 中有仿真顶层、串口脚本和检查工具。随报告附上使用的测试代码和[复核程序](https://github.com/GinGYJ/cod-docs/tree/main/experiments)。

```bash
make check
make monitor
python3 sim/monitor.py --long
make perf-check cache-check mul-check
make video-check
make benchmark
make large-benchmark
```

小矩阵、固定向量和随机初始化使用不同程序。要复现课程补测，把报告的 `补充实验/supplement` 目录复制到工程根目录，执行 `make -f supplement/course.mk course`。五轮使用不同种子，输入准备与参考答案检查都在计时窗口外。

## 板上演示

1. 在 Vivado 2024.2 打开 `thinpad_top.xpr`，选择 `thinpad_top` 为顶层，下载与软件配套的位流。
2. 用 `make build/matrix_demo.bin` 生成演示镜像，写入 BaseRAM 偏移 0。写完再设拨码，保持 SW31 为 0，按 BTN6 复位。串口设为 115200、8N1。
3. 按 BTN1 至 BTN4，观察复制、水平镜像、模糊和边缘。改变 SW0 至 SW3 检查循环右移。每次串口返回 D 后对照[实板抓帧](video.md)。
4. 将 SW31 置 1，按 BTN5 单步，LED 和数码管显示 PC。VGA 仍按像素时钟继续刷新。
5. 恢复连续运行。分别换用 `npu.bin`、`large.bin` 和 `course.bin`，每次写入后复位，核对串口输出与[实板记录](perf.md)。

## 课程模板与本组工作

| 部分 | 课程提供的起点 | 本组完成的设计与集成 |
| --- | --- | --- |
| 开发板 | ThinPAD 工程、管脚约束、时钟框架、七段译码和独立演示 | 组织系统与像素两个时钟域，连接复位、单步和调试显示 |
| 处理器 | 指令要求、总线规范、实验指导和测试程序 | 实现五级数据通路、冒险处理、CSR、异常中断、Sv32、缓存、预测、计数器和乘法扩展 |
| 存储与串口 | SRAM 控制器实验框架、异步串口收发模块 | 实现 SRAM 读写状态机、仲裁、地址译码和监控程序使用的 UART 寄存器子集 |
| 人机交互 | LED 移位、串口回显、VGA 彩条及时序模块 | 实现 GPIO 寄存器、按键事件、双端口显存、像素对齐和矩阵演示 |
| 矩阵加速 | PE、脉动阵列、移位寄存器、L0、装权与乘加指令、v1/v2 软件 | 完成总线集成，调整阵列参数及存储组织，新增二维 DMA、队列、分块复用和同步机制 |

课程模板版本为 `b038f72`，NPU 参考代码为 `cod-npu@6da881d`。阵列内部 PE、移位寄存器和脉动连接沿用课程实现。CPU 专项的比较基线 `6625b83` 已有本组早期实现的静态预测、取指缓存、最近一字写转发和单项 TLB，不能把它等同于课程模板。

**AI 辅助说明。** 实验过程中使用 AI 辅助 RTL 与软件的实现和重构、测试编写、板卡操作、数据整理、绘图及报告起草。

## 资料来源

[1] 清华大学计算机组成原理教学组．[大实验及实验报告要求](https://lab.cs.tsinghua.edu.cn/cod-lab-docs/labs/lab6/lab6/) 与 [进阶功能提示](https://lab.cs.tsinghua.edu.cn/cod-lab-docs/labs/ex2/hint/)，2026．

[2] 课程讲义《组成原理 Session 3 · 综合实验：流水线 RISC-V 处理器》，2026，第 6–10、19–21、23–35、37–41、49–50 页．

[3] 计算机组成原理教学组．NPU 挑战实验，[性能评测与优化](https://lab.cs.tsinghua.edu.cn/cod-lab-docs/labs/ex2/npu-performance/)，2026．

[4] 计算机组成原理教学组．NPU 挑战实验，[验收、答辩与报告要求](https://lab.cs.tsinghua.edu.cn/cod-lab-docs/labs/ex2/npu-final/)，2026．

[5] 第 22 组．《ThinPAD 系统设计与性能分析》及工程 `cod26-grp22` 的 `report/cpu-final`、`report/peripherals`、`report/npu-simple` 和 `report/npu-final`，2026．

章节编排和制图分别参考了往届的 [CPU 模块说明](https://yukun08042.github.io/cod_docs/cpu/basic/)和[数据通路图](https://yukun08042.github.io/cod_docs/cpu/cpu/)。本组数据通路按 `cpu-final` 重新绘制，图源及波形生成程序见 [diagrams](https://github.com/GinGYJ/cod-docs/tree/main/diagrams)。所用脉动阵列和基础驱动来自[课程 NPU](https://github.com/thu-cs-lab/cod-npu/tree/6da881dc5645a2ae37eba26207daa4a3c4589acc)。
