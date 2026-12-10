# 数据前传与停顿

## 先看单周期访存的情况

假设 IF、MEM 均能在一拍内返回，按顺序执行下面三条指令。图中编号表示相对时钟周期，是按 RTL 推演的理想时序。

```asm
lw   x7,  0(x8)
addi x28, x7, 1
add  x29, x28, x28
```

[![理想周期下的流水与控制信号](fig/ideal.svg)](fig/ideal.svg)

第 3 拍，load 在 EX 得到的是地址，下一条却需要内存数据。ID 保持，EX 在第 4 拍留空，load 正常进入 MEM。第 5 拍 WB 把 x7 交给 ADDI。第 6 拍 ADD 的两路输入同时选择 MEM 的 x28。三条指令中只出现一个由相关导致的气泡。

## 两路独立选择

1. MEM 有效、会写非零 rd 且与源相等时选 `mem_value`。若 MEM 等待，EX 不推进。
2. 否则 WB 有效且同号时取 `wb_value`。其余情况取 ID 锁存的 `ex_a / ex_b`。
3. 两条连续写 x5 的指令后紧跟读 x5 时，最近一次写位于 MEM，所以它优先。MEM 等待时 WB 仍会离开，必须把命中的 WB 值补存到暂停的 EX 操作数中。

`load_use` 还覆盖 CSR。判断只针对 ID 实际使用的源、有效的 ID 和 EX，以及非零目的号。`id_advance = mem_ready && !load_use`。MEM 不能推进时，不会持续向它塞入同一条 EX 指令。

## 实测 · 第 474 至 485 拍

[![smoke 的实际前传波形](fig/trace.svg)](fig/trace.svg)

图中 PC 只保留低 8 位，前缀为 `0x800000`。空格表示该槽无效，操作数行也略去了长地址。原始数据见 [160 拍记录](data/wave.csv)，PC、操作数和 flags 为十六进制。

| 周期 | 观察 | 解释 |
|---|---|---|
| 475～479 | ID=5c，EX=58，MEM=54 | 较老的 SW 占住 MEM。load_use 虽连续为高，仍只在允许推进时插入一次气泡 |
| 479 | 写 ACK 有效 | 记住 ExtRAM 首字和数值 1 |
| 480 | EX 无效，MEM=58 | LW 命中整字写记录，读数为 1 |
| 481 | WB 写 x7=1 | ADDI 取 1，产生 2 |
| 482 | a=b=2 | ADD 两端均取最近的 MEM 结果，得到 4 |
| 483 | a=4，b=2 | SUB 同时取 MEM 和 WB，得到 2 |

[![数据请求和写后读命中](fig/bypass.svg)](fig/bypass.svg)

`storehit` 是有效数据请求与记录命中的交集，`accept` 是 retire。第 480 拍同时出现数据完成和取指命中，两者都无需新的外部总线事务。[逐拍记录](data/bypass.csv)

## 三类冲突如何同时处理

结构冲突由共享总线 owner 和本地命中解决。数据冲突由前传与插泡解决。控制冲突按指令年龄处理。MEM 陷入会阻止 EX 进入 MEM，EX 纠正则让跳转指令自己继续，并清除更年轻的指令。即使同拍取指返回，最终的 redirect 仍覆盖 ID.valid。
