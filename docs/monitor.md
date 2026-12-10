# 监控程序运行结果展示

PowerShell 通过 WSL 启动 perf 的 Verilator 整机模型，连接真实 RTL 的 UART 收发引脚。三个镜像取自 [supervisor-rv 固定提交](https://github.com/thu-cs-lab/supervisor-rv/tree/0ef788f4e7b54c4fb3f4ac9e48ce1d9417a5b204)。每组先由 `sim/monitor.py` 生成命令并断言，再独立重跑，逐字节比较两次输出。

**以下是 PowerShell 窗口截图。** `PASS (RTL)` 由仿真驱动在脚本完成后打印。RX 和寄存器行是 PowerShell 从本次二进制串口输出解码的摘要，含十六进制字节与十进制结果。未连接云板。

## 基础监控程序 · v1

[![PowerShell 实跑基础监控程序](fig/uart1.png)](fig/uart1.png)

复位收到启动横幅，`?` 返回 04，即每个寄存器 4 字节。T 返回全 1。A 向 `0x80100000` 下载 16 字节代码，D 读回并逐字节核对，G 执行，随后 D 从 `0x80400000` 读回 37。覆盖同一代码地址后再次执行得到 73。若取指仍沿用旧代码，第二次就会错误地返回 37。

执行 UTEST_SIMPLE 后，R 返回 x1～x31 共 124 字节，x30 为 1。额外检查 fib10 的十个结果、从 0x21 到 0x7e 的 ASCII 序列和 64 位 fib60，最终值为 1,548,008,755,920。完整接收流为 356 字节。

## 中断监控程序 · v2

[![PowerShell 实跑中断监控程序](fig/uart2.png)](fig/uart2.png)

在相同的覆盖与寄存器测试后，UTEST_PUTC 返回 `06 4f 4b 07`，其中 4f 4b 是 OK。UTEST_SPIN 故意不返回，`06 81` 表示启动后由超时处理结束。两条路径使用不同的结束码，接收流为 214 字节。

## 中断与分页监控程序 · v3

[![PowerShell 实跑分页监控程序](fig/uart3.png)](fig/uart3.png)

T 返回小端字节 `00 20 00 80`，页表根地址为 `0x80002000`。A/D 仍访问物理地址，G 的用户入口改成虚拟地址 0。用户程序通过 `0x7fc10000` 写数据，监控程序在物理地址 `0x80400000` 读到 37 和 73。PUTC、SPIN 也分别走正常和超时路径，共接收 214 字节。

## 如何复查

在 perf 工程运行 `make monitor`。仿真驱动按 20 MHz / 115200 近似每位 174 拍。每个镜像目录有 monitor.hex、monitor.cmd 和 serial.bin。先看失败发生在 expect、regs 还是内存检查，再定位 UART、寄存器或存储路径。

本页验证三种监控程序的协议与功能。未运行 `--long` 的五个完整性能程序。[短循环结果](tests.md) 单独列出。
