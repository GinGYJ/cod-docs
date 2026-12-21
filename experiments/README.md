# cpu-final 复核

使用本组工程归档 `dbd267d`。仿真与实板归档分开保存。原工程通过上板验证，不代表在各仿真器下表现相同。

## XSim

在一份独立的工程副本根目录运行，使用不含空格和中文的短路径。将 `xsim/` 的文件复制到该副本根目录。准备 Python 3.10+，将 Vivado 2024.2 的 bin 及其 RISC-V GNU 工具链 bin 加入 PATH。源文件及程序镜像从工程的 `thinpad_top.srcs`、`sim`、`software` 及 `report/第22组_计算机组成原理大实验报告` 读取。

```sh
python capture.py --original
python capture.py --comb
python verify.py .
```

可以在选项后加程序名，例如 `python capture.py --original dep control`。先后运行两次，将 WDB、VCD 和日志存到各自的目录。相同测试再次运行会更新相应的输出。两次编译都用 xvlog -relax 处理 cod_soc 中先引用后声明的 mem_cpu_ack。仿真第 0 时刻有 unique case 未匹配警告。

- `original` 直接编译归档源文件。第一次采集使用 -debug typical。另试过 -debug all -O0，smoke、zmmul 的失败仍能复现。
- `comb` 将 rv_wb 两个 read_reg 调用放进 always_comb，仅编译时使用临时文件 rv_wb_comb.sv。原始工程文件保持不变。
- `dep` 和 `overlap` 分别由补充实验 dep.S 和新加的 overlap.S 汇编，其他程序使用实板镜像。GPIO 与串口用测试顶层施加激励。第 0 拍是复位释放后的第一个上升沿。原版和对照版部分测试采样时长不同，详见 capture.py。
- verify.py 检查报告列举的现象，包含原版失败复现，返回成功不表示原版整机回归通过。原始失败、采样窗口和上板结果分别见报告第 13～15 章。
- 在 Vivado Tcl 控制台用 `open_wave_database original/dep.wdb` 打开原生波形，选择 /report_tb 下的信号加入 Wave。用独立的仿真会话查看另一份 WDB。
- 在报告网站仓库根目录执行 `python experiments/xsim/plot.py <两组采样所在的上级目录>` 可生成正文的 SVG、CSV 和原始 VCD 压缩包。制图需要 TeX Live 及 Poppler。

## 已归档的实板测试

安装 Pillow。在工程副本中执行下列命令。程序核对位流及镜像摘要、CPU 与矩阵程序串口输出、GPIO 状态、原始 VGA 抓帧和板上五轮计时，不访问云板平台。

```sh
python check_board.py "report/第22组_计算机组成原理大实验报告/实板验证"
```
