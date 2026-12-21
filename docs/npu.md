# NPU 结构及接口

| 部件 | 最终配置 | 实现位置 |
| --- | --- | --- |
| 计算阵列 | 8×8 权重驻留，INT8 有符号乘法、INT32 累加，40 MHz 峰值 5.12 GOPS | `npu_core`、`systolic_array`、`pe` |
| 片上存储 | L0A 2 KiB、L0B 1 KiB，输入各两组。L0C 32 KiB，驻留 128×64 输出 | `npu_types`、`blockram_1r1w` |
| 传输 | 32 位二维 DMA，支持非连续行距、输入尾块补零、部分输出行 | `npu_dma`、`sram_arbiter` |
| 控制 | 64 KiB MMIO，16 项 DMA FIFO，32 项计算 FIFO，两队共享同步标记 | `npu_wb`、`npu_dispatch` |
| 驱动 | M 为正整数，N、K 为 4 的倍数，行首按字对齐 | `software/reuse.c` |

[![DMA 读入下一块数据，同时阵列读另一组输入](fig/soc-parallel.svg)](fig/soc-parallel.svg)

<span class="caption">DMA 向第 1 组写入 A、B，阵列从第 0 组读数。完整调度过程见首页。</span>

## NPU 指令

我们沿用了课程代码中的 PE、脉动阵列连接、移位对齐逻辑及 LDTILE、TMUL 指令。我们修改了阵列参数和片上存储的大小，接入 Wishbone 总线，并实现了二维 DMA 和两条命令队列。最终算力与对照结果分别见[实板测试](perf.md)和[分阶段测量](analysis.md)。

| 命令 | 读取 | 写入 | 执行单元 |
| --- | --- | --- | --- |
| LOAD_A | SRAM 输入 | L0A | DMA |
| LOAD_B | SRAM 权重 | L0B | DMA |
| LDTILE | L0B 的 8×8 块 | PE 权重寄存器 | 计算核心 |
| TMUL | L0A 与驻留权重 | L0C，按标志覆盖或累加 | 计算核心 |
| STORE_C | L0C | SRAM 输出 | DMA |

## TMUL 占用与块高选择

LDTILE 逆序装入权重。TMUL 的 A 输入按通道 k 延迟 k 拍，底部第 j 列再延迟 7−j 拍以对齐输出。需要累加时在第 14 拍读旧行，第 15 拍对齐首行。处理 R 行占用 R+16 个忙周期，块高从 8 增至 128 后，有效行占比从 8/24 提高到 128/144。

## DMA 参数与错误处理

A、B、C 的外部行距分别为 K、N 和 4N 字节。L0 按物理行寻址。DMA 对每条命令锁存地址、行数、有效宽度与行距，检查配置和地址范围。尾块无效输入补零，输出只写有效字。DMA 错误保留到空闲时读取状态或 WAIT，寄存器测试覆盖队满反压、错误保留与下一批恢复。

同一 32³ 小矩阵实板程序中，CPU 搬运、DMA 搬运、DMA 加复用分别耗时 **29,082、12,563、7,440 拍**。更大输出块的复用方式见[分块与双缓冲](kernel.md)。
