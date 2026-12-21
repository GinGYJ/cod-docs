---
hide:
  - toc
---

# CPU 数据通路

[![rv_pipeline 五级流水线数据通路及各级寄存器信号](fig/cpu.svg)](fig/cpu.svg)

<span class="caption">图 1　CPU 数据通路。点击图中任意位置可放大并按级定位。方括号内的单个数字表示位宽。蓝线为控制信号，棕线为写回和前递，紫线为访存接口。</span>

[查看 SVG 原图](fig/cpu.svg)　[下载 PDF](fig/cpu.pdf)　[TikZ 源文件](https://github.com/GinGYJ/cod-docs/blob/main/diagrams/cpu.tex)　[逐拍查看前递和停顿](hazards.md)

我们采用单发射、顺序执行的五级流水线，主频为 40 MHz。实现了 RV32I、Zicsr、Zifencei、Zmmul 及 SBSET、CTZ、PCNT 三条位操作指令，支持 M 态和 U 态。

## 流水寄存器

图中的信号名与 `rv_pipeline.sv` 一致。前三组寄存器在 `rv_types.sv` 中定义，`ex.dec` 的定义见 `rv_decode.sv`。最后一级由 `rv_mem` 直接寄存三个信号。下表按 RTL 声明统计位宽，综合时部分位可能被优化掉。

| 级间寄存器 | 信号 | 字段数 | 位宽 |
| --- | --- | ---: | ---: |
| IF/ID | `id`，类型为 `if_id_t` | 6 | 99 |
| ID/EX | `ex`，类型为 `id_ex_t`，其中 `dec` 占 59 位 | 17 | 222 |
| EX/MEM | `mem`，类型为 `ex_mem_t` | 14 | 184 |
| MEM/WB | `wb_valid`、`wb_rd`、`wb_value` | 3 | 38 |

### IF 阶段

`rv_if` 将取指地址 `i_va`、返回的指令 `i_data` 和预测的下一条指令地址分别存入 `id.pc`、`id.insn` 和 `id.predicted_pc`。取指发生页异常或访问异常时，`page` 或 `error` 置位，预测地址取 `i_va + 4`。

取指请求发出后若未立即返回，我们将 PC、特权级和 `satp` 暂存在 `rv_if` 中。此时发生跳转，只需置 `discard`，等原请求返回后丢弃这条指令。一次实际多等一拍的例子见[非法 DIV 测试](privilege.md)。

### ID 阶段

`rv_id` 调用 `rv_decode::decode`，将操作码、寄存器编号、立即数和访存控制信号一起存入 `ex.dec`。未使用的寄存器编号置 0。两个读口的值存入 `ex.src1` 和 `ex.src2`，寄存器编号仍需保留，供 EX 判断前递。

当 MEM 等待访存时，EX 暂停而 WB 仍在写回。若此时 `wb_rd` 与某个源寄存器相同，`rv_id` 会把 `wb_value` 写进对应的 `ex.src1` 或 `ex.src2`。否则恢复执行时，原来可以从 WB 前递的值就丢了。

### EX 阶段

`rv_ex` 分别为 `a` 和 `b` 选择操作数。若 MEM、WB 都要写同一个寄存器，优先取 `mem.result`。紧跟在 load 或 CSR 之后的相关指令由 `rv_control` 暂停一拍，随后从 WB 取数。

以 `sw x5, 12(x6)` 为例，`a` 取 x6，`b` 取 x5。`use_imm` 置位，故加法器的第二个输入 `rhs` 取 12。这样 `mem.result` 存的是 x6 加 12 得到的地址，`mem.store_data` 存的是前递后的 x5。乘法器则直接取 `a` 和 `b`。

EX 比较 `ex.predicted_pc` 和 `ex_target`，并将[分支预测](memory.md)的更新信息送回 IF。取指异常、非法指令、地址不对齐等在这里编码为 `mem.fault`、`mem.fault_code` 和 `mem.fault_value`。原指令一直传到 MEM，供 CSR 访问和异常处理使用。

### MEM 阶段

`rv_mem` 以 `mem.result` 作为访存地址，按地址低两位和 `fmt` 生成字节使能及写数据。读出的数据先移位，再按 `fmt[2]` 选择符号扩展或零扩展。`mem_ready = !d_req || d_done`，等待应答期间 EX/MEM 保持不变。

写回数据由三选一多路选择器产生。load 取扩展后的 `loaded`，CSR 指令取修改前的 `csr_read`，其余取 `mem.result`。只有指令有效、MEM 就绪且没有陷入时，`retire` 才置位。

### WB 阶段

`wb_valid` 由上一拍的 `retire && mem.rd != 0` 产生。`rv_wb` 实现两读一写的寄存器堆，ID 与 WB 同拍读写同一寄存器时，读口直接输出 `wb_value`。清空流水线时只清有效位，因此[波形](hazards.md)中 PC 和目的寄存器编号在无效拍仍可能有值。

## 乘法与位操作

四种乘法共用一只 33×33 有符号乘法器，按操作类型对两个源分别做符号或零扩展。MUL 取低半，MULH、MULHSU、MULHU 取对应高半。未实现除法，`misa.M` 为零，DIV 按非法指令处理。

| 16³ 标量乘法，同一 C 函数 | 周期 | 条件分支 | 间接跳转 |
| --- | ---: | ---: | ---: |
| RV32I，调用 `__mulsi3` | 469,259 | 138,626 | 8,194 |
| RV32I + Zmmul | 33,174 | 4,386 | 2 |

RTL 专项覆盖 81 对边界数和 4,096 对随机数，四种乘法的 16,708 个结果全部匹配。实板执行同一标量内核加速 14.15 倍。该结果只计 CPU 运算，与 NPU 的吞吐分开统计。

SBSET 的位序号取 rs2 低五位。CTZ 对零返回 32，PCNT 统计置位数。三条指令复用 ALU 前递和写回通路。[位运算 RTL 波形](fig/bits.svg)

## 16 项性能计数器

`rv_perf` 实现机器态只读 CSR，宽度为 32 位，自然回绕。仿真器在两条 rdcycle 提交时采样，避免在测量窗口内新增读数指令。

| CSR 范围 | 记录的事件 |
| --- | --- |
| `0xFC0–0xFC3` | 条件分支与 JALR 各自的总数、错误数 |
| `0xFC4–0xFC7` | 指令和数据缓存各自的读命中、缺失 |
| `0xFC8–0xFCB` | ITLB、DTLB 各自的查询、缺失 |
| `0xFCC–0xFCF` | 相关气泡、取指等待、访存等待、总线占用 |

非法写入测试通过，加入计数器前后五个专项窗口周期保持一致。等待事件可重叠。[计数器 RTL 波形](fig/counter.svg) · [七个窗口的事件数据](measurements/rtl-events.csv)

[Vivado 仿真波形 · 乘法、位操作和计数器](xsim.md#mul)
