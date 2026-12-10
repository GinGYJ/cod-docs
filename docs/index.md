<div class="eyebrow">THINPAD　 /　 PERF　 /　 BC56E00</div>

# 从一条指令到一次矩阵乘法

<p class="lead">一条 <code>sw</code> 可以把数据写进 ExtRAM，也可以启动 16 个乘加单元。区别发生在物理地址译码之后。这份报告沿着两条路径，追踪指令怎样提交、矩阵怎样搬运，以及时间花在哪里。</p>

<div class="metrics"><div><b>5 级</b>按序执行 · RV32I</div><div><b>95 / 95</b>矩阵逐元素对拍 · RTL</div><div><b>25.67 MOPS</b>32³ · 20 MHz 仿真折算</div></div>

[![五级流水线总图](fig/pipeline.svg)](fig/pipeline.svg)

<span class="caption">图 1　从 IF 到 WB。点击任意图可查看原图。</span>

## 阅读路线

| 要回答的问题 | 从这里开始 | 对应实现 |
|---|---|---|
| 为什么 ADD 不必等写回，LW 却要停一拍？ | [数据通路](cpu.md) · [旁路波形](hazards.md) | rv_pipeline / rv_execute |
| 已发出的取指遇到改道怎么办？ | [预测与缓存](memory.md) · [地址翻译](privilege.md) | rv_core / rv_mmu / rv_csr |
| 同一地址写入新程序后能否执行？ | [三组 PowerShell 截图](monitor.md) · [整机回归](tests.md) | cod_soc / sim_top |
| 32³ 为什么只需要装载 64 次权重？ | [阵列](npu.md) · [算子](kernel.md) | npu_core / tall.c |
| 峰值 640 MOPS，实际为何只达到 4.01%？ | [五种规模](perf.md) · [逐拍分析](analysis.md) | bench.c / run.cpp |

## 实验范围

硬件与软件均取自 `perf/monitor-timing` 工作区，提交锚点 `bc56e00`。所有实验结果均在本次 perf 整机仿真中采集。监控程序的 v1～v3 是三种客体固件，NPU 的 v1、v2、tall、overlap 是同一镜像中的函数选择。处理器与阵列保持不变。

本次未做单模块独立仿真、Vivado 综合布线或云端 FPGA 验收。20 MHz 为设计配置，串口图片来自 RTL 仿真。[现场演示清单](defense.md) 列出了还需要采集的证据。

## 依据与归属

章节编排参考 [CPU 模块报告](https://yukun08042.github.io/cod_docs/cpu/basic/)。图与信号说明按本工程绘制。课程要求见 [Lab 6](https://lab.cs.tsinghua.edu.cn/cod-lab-docs/labs/lab6/lab6/)、[NPU 概述](https://lab.cs.tsinghua.edu.cn/cod-lab-docs/labs/ex2/npu-overview/)、[评测方法](https://lab.cs.tsinghua.edu.cn/cod-lab-docs/labs/ex2/npu-performance/) 和 [验收与答辩](https://lab.cs.tsinghua.edu.cn/cod-lab-docs/labs/ex2/npu-final/)。阵列与基础驱动来源为 [课程 cod-npu](https://github.com/thu-cs-lab/cod-npu/tree/6da881dc5645a2ae37eba26207daa4a3c4589acc)。
