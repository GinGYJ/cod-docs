# Vivado 仿真波形

我们用 Vivado 2024.2 的 XSim 对 `cpu-final` 进行行为仿真。`report_tb` 实例化工程中的 `sim_top`，系统时钟 40 MHz，像素时钟 50 MHz。复位保持八拍。首个有效上升沿为 212.5 ns，记作第 0 拍，此后每拍间隔 25 ns。这里的拍号从复位释放后开始，原 Verilator 记录沿用各自的时间戳。

波形图从 XSim 导出的 VCD 中抽取各上升沿前的稳定值，用 tikz-timing 排版。周期、寄存器编号和计数器用十进制，数据及地址用十六进制。无效拍保留信号原值，阴影表示未确定的总线值。原生 WDB 随本地报告附件提供，层次路径为 `/report_tb`。

| 目录 | 仿真条件 | 本页采用的波形 |
| --- | --- | --- |
| `original` | `dbd267d` 工程原始 RTL | 前递、BHT、BTB、Cache、显存接口 |
| `comb` | 只将 `rv_wb` 两路读函数调用放入 `always_comb` | 位操作、乘法、计数器、异常、分页、中断、GPIO、DMA |

两种写法使用相同的测试顶层。[原版失败及读口对照](debug.md#wb)保留了两种波形。原工程 `mem_cpu_ack` 的声明在使用之后，编译使用 `xvlog -relax`。仿真 0 ns 时 `rv_ex` 的 `unique case` 产生过未匹配警告。以下只说明所列采样窗口。

原版 `smoke`、`zmmul`、`overlap` 分别在第 100、158、546 拍向串口写 F。`tlb` 原版前 340 拍出现 42 次陷入，未得到预期的页表访问结果。对照版三个程序分别写 B、Z、P，`tlb` 同一时段未陷入。部分测试只取了指定窗口，未见结束字符的窗口只用于分析信号，不能据此判定整个程序通过。

[下载本页及读口对照的原始 VCD](measurements/xsim-vcd.zip)　[逐拍数据 CSV](measurements/xsim.csv)　[测试程序与采样脚本](https://github.com/GinGYJ/cod-docs/tree/main/experiments/xsim)

## 数据相关 {#dep}

[![dep 读后写相关及旁路](fig/xs-dep.svg)](fig/xs-dep.svg)

第 51 拍检测到 load-use 相关，`id_advance` 拉低。第 52 拍 DCache 命中，EX 空一拍。第 53 拍 ADDI 取到 1。第 55 拍 SUB 的两个输入分别为 4、2。第 58 拍 x31 写入 8。`dep.S` 的结束标志为 `D`，第 101 拍可在串口写事务中看到。

## 动态分支预测 {#branch}

[![BHT 循环退出](fig/xs-branch.svg)](fig/xs-branch.svg)

`control` 中地址 `0x80000008` 的 BNE 共执行 1,025 次。第 13 拍首次执行时预测不跳，实际跳转。第 30 拍再次执行时预测正确。图中第 4,122 拍退出循环，预测地址为 `0x80000010`，实际为 `0x8000000C`，第二次发生纠错。

[![JALR 在固定调用点更换目标](fig/xs-jalr.svg)](fig/xs-jalr.svg)

`jalr` 在计时窗口内有 2,048 次 JALR，前两次目标未命中。计时结束后，程序在同一条 JALR 上换了目标。第 5,188 拍 BTB 仍给出 `0x80000038`，EX 算出的地址为 `0x80000040`。这次纠错不计入性能表。

## ICache 和 DCache {#cache}

[![整字写穿及下一拍同址读](fig/xs-cache.svg)](fig/xs-cache.svg)

`cache` 第 81 拍整字写收到 `wb_ack`，`d_fill` 有效。下一拍从相同地址读，`d_hit` 和 `d_done` 同时为 1。

[![取指与连续四字数据读取](fig/xs-data.svg)](fig/xs-data.svg)

`data` 第 79～82 拍从 `0x800000B8` 开始连续读取四个字，返回 1、2、3、4。四拍中指令和数据均命中，没有发出 Wishbone 请求。该图只截取预热后的四次读，完整循环的计数见[缓存专项](memory.md)。

## 位运算、乘法和计数器 {#mul}

[![位操作的操作数和结果](fig/xs-bits.svg)](fig/xs-bits.svg)

`smoke` 第 101 拍 SBSET 取 `0x23` 的低五位，在第 3 位置 1，得到 8。第 102 拍 CTZ 返回 3，第 104 拍 PCNT 返回 1。

[![有符号乘法和相关指令](fig/xs-mul.svg)](fig/xs-mul.svg)

`zmmul` 第 120 拍计算 7 × (−3)，得到 `0xFFFFFFEB`。第 125 拍用该结果自乘得到 `0x1B9`，第 129 拍再加 1，得到 442。

[![条件分支计数与误判计数](fig/xs-perf.svg)](fig/xs-perf.svg)

`perf` 第 62 拍退出循环，`branch` 和 `ex_redirect` 同时为 1。下一拍分支计数由 7 变为 8，误判计数由 0 变为 1。

## Sv32、异常及中断 {#tlb}

[![DTLB 未命中的两级页表访问](fig/xs-tlb.svg)](fig/xs-tlb.svg)

`tlb` 第 195、199 拍分别在 `0x80004000`、`0x80005008` 取得页表项。虚拟地址 `0x2000` 对应的物理地址为 `0x80002000`，第 203 拍读到 3。

[![DIV 触发非法指令异常](fig/xs-div.svg)](fig/xs-div.svg)

`zmmul` 第 170 拍确认非法指令异常，原因码为 2。当前指令不写回，前端改取异常入口。

[![mtime 读数和循环退出](fig/xs-timer.svg)](fig/xs-timer.svg)

`timer` 轮询 `mtime` 低 32 位。第 4,119 拍读到 `0x405`，下一拍比较值相等，退出循环。本例检查计时器读数和频率。

[![UART 接收触发机器外部中断](fig/xs-irq.svg)](fig/xs-irq.svg)

`irq` 中，测试顶层在复位释放 4,000 拍后以 115200 8N1 发送字符 X。第 7,545 拍进入机器外部中断，原因码为 `0x8000000B`，入口为 `0x80000034`。第 7,605 拍串口写入 I。

## GPIO 按键中断 {#gpio}

[![BTN1 与先前的 BTN3 事件合并](fig/xs-gpio.svg)](fig/xs-gpio.svg)

`gpio` 第 524,287 拍确认 BTN1 按下。原来 BTN3 留下的挂起位为 4，下一拍 `pending` 变成 5，外部中断有效。

[![处理程序逐位清除挂起事件](fig/xs-clear.svg)](fig/xs-clear.svg)

第 524,338 拍写 1 清除 BTN1，下一拍仍能读到 4。第 524,375 拍再写 4 清除 BTN3。第 524,400 拍向串口写 G。

## VGA 显存读写 {#vga}

[![高半字写入和同步读回](fig/xs-vga.svg)](fig/xs-vga.svg)

`vga` 先整字写 `0x12345678`，再向字节 1 写 `0x9A`。第 65 拍从偏移 2 写半字 `0xBCDE`，字节使能为 `0xC`。第 71 拍请求读整个字，第 72 拍应答返回 `0xBCDE9A78`。

## 双缓冲与 DMA 写回 {#dual}

为缩短仿真时间，`overlap.S` 取 M = 64、N = 8、K = 16，A、B 中各元素均为 1。沿 K 分两块，第一轮乘加覆盖 C，第二轮累加。

[![DMA 与第一轮乘加并行](fig/xs-dual.svg)](fig/xs-dual.svg)

第 735 拍同时启动下一组输入的搬运和当前组的装权。第 746 拍开始乘加。两轮 TMUL 共忙 160 拍，其中 80 拍与 DMA 重叠。

[![最后一次同步后 DMA 从 L0C 写回](fig/xs-store.svg)](fig/xs-store.svg)

第 1,260 拍写入最后一行 L0C，第 1,261 拍两队越过 SYNC，第 1,268 拍第一个结果字写入 SRAM。整个窗口记录到 512 次 `dma_write_valid`，没有一次与 TMUL 同拍。CPU 逐项检查后，第 8,096 拍向串口写 P。该用例用于验证调度和读回，不计入板上 145 次矩阵乘法。
