# 现场演示与分工

## 答辩顺序

| 环节 | 当场展示 | 建议讲清的细节 |
|---|---|---|
| CPU | [总图](cpu.md) 和 [第 483 拍](hazards.md) | 为什么 SUB 的两个操作数分别来自 MEM、WB |
| 系统 | [监控程序截图](monitor.md) | 如何排除同址覆盖后仍执行旧代码 |
| NPU | [阵列图](npu.md) 和工程中的 tall.c | 哪些来自课程，哪些是接入与软件优化，ACC 怎样跨 K 保留部分和 |
| 正确性 | bench.c 的 cycle 与对拍循环 | 输入随机化、五次连续调用、输出全部落回 SRAM |
| 性能 | [五种形状](perf.md) 与 [Gantt 图](analysis.md) | 32³ 最快配置、4³ 反例、理论峰值为什么不变 |
| 反思 | [Roofline](analysis.md) | 如何区分带宽上界、实测占用和可归因的收益 |

## FPGA 现场清单

!!! warning "仍需云板实测"
    本站的波形、计数、串口截图均来自 perf 整机仿真。完成 [课程验收](https://lab.cs.tsinghua.edu.cn/cod-lab-docs/labs/ex2/npu-final/) 仍需现场运行、核对正确性并展示 FPGA 串口实测。本站未提供本版本时序收敛或上板通过的结论。

1. 在 Vivado 2024.2 打开 perf 的 thinpad_top.xpr，检查顶层、时钟约束和实现后的时序报告。记录器件、实际时钟与 WNS，再使用对应 bitstream。
2. 将该次构建的 npu.bin 写到 BaseRAM 偏移 0。连续运行时拨码为零，直连串口设 115200 8N1，复位并保留完整串口输出。单步检查单独进行，SW31 置位，BTN5 推进，BTN6 复位。
3. 现场打开 software/bench.c、npu.c 和 tall.c。确认打印 19 行、每行 5 个周期数，最后出现 NPU PASS。若频率变更须同步修改串口参数和换算常数。任选一行手算 OPS 和利用率。
4. 保存同一次构建的逻辑资源、时序、串口、SRAM 读回和监控程序截图。模块仿真、完整长测与机评另列，避免将缩短探针当作完整验收。

## 仿真复现

命令在持有 perf 源码的工程根目录执行。公开文档仓库仅包含报告、图和测量记录。

```bash
ulimit -s 65536
make check
make perf-check
make monitor
make benchmark
TRACE_PC=80000054 TRACE_SKIP=1 build/obj/Vsim_top +image=build/smoke.hex sim/smoke.cmd
```

本次由 PowerShell 调用 WSL Ubuntu 20.04，使用 Verilator 4.028、RV32I/ILP32 GCC 9.3.0、binutils 2.34 和 -O2。在临时副本中将旧工具链的 ISA 参数写为 rv32i，分两步生成模型并用 Make 编译，给旧版 Verilator 补充 sc_time_stamp 链接函数。周期来自驱动 ticks 与芯片 cycle 计数器。额外波形只增加顶层观察端口和采样，未改处理器、外设或阵列逻辑。编译器版本和指令布局会影响周期。

| 验证层次 | 本次状态 |
|---|---|
| 独立模块仿真 | 未单独执行 |
| 整机 RTL | 五项功能、两项探针、三种监控程序、95 次矩阵对拍通过 |
| 五项完整监控性能程序 | 未运行 |
| 综合与布线时序 | 未验证 |
| ThinPAD 云板 | 未验证 |

## 小组分工

| 成员 | 实际负责内容 | 验证与交付 |
|---|---|---|
|  |  |  |
|  |  |  |
|  |  |  |
