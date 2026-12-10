# 分块与软件调度

计算 A[M,K] × B[K,N] → C[M,N]。A、B 是按行连续存储的有符号 INT8，C 是 INT32。当前驱动要求尺寸为正的 4 的倍数，输入行按字对齐。v2 还要求 M 是 8 的倍数。非方阵由真实行跨度支持，不使用填充。

## 四种模式共用一个硬件镜像

| 模式 | 一次装 B 后处理 | K 方向的部分和 | 代价 |
|---|---|---|---|
| v1 | 一个 4×4 输出块 | L0C 首段覆盖，其余累加 | 不同行块重复装 B |
| v2 | 两次四行 TMUL，基址分别为 0、4 | 两块分别驻留 | 减少装 B，乘法命令数不变 |
| tall | 一次最多 64 行，四列 | 整个 K 归约完成才读回 | 多一层行循环和配置 |
| overlap | 同 tall，在 LDTILE 后先写 A | 保留 TMUL 前后等待 | 受 CPU 发起 MMIO 的速度限制 |

## 沿着 24×12×20 走一次

行数寄存器写 23。输出列从 0、4、8 开始，共三组。每组沿 K 在 0、4、8、12、16 取五段。每段装入一个 4×4 的 B 子块和 24×4 的 A 条带。第一段覆盖，后四段累加。最终只需 15 次 LDTILE 和 15 次 TMUL，C 的 288 个元素各写回 SRAM 一次。

下面用伪代码标出地址和等待点。实际实现位于 `software/tall.c`，常量位于 `software/npu.h`。

```text
for i in range(0, M, 64)
    H = min(64, M-i)
    M_ROWS = H-1
    for j in range(0, N, 4)
        for p in range(0, K, 4)
            L0B ← B[p:p+4, j:j+4]       # 源行距 N 字节
            issue LDTILE
            if tall: wait_idle()
            L0A ← A[i:i+H, p:p+4]       # 源行距 K 字节
            if overlap: wait_idle()
            issue TMUL(acc = p != 0)
            wait_idle()
        C[i:i+H, j:j+4] ← L0C           # 目标行距 4N 字节
clear_done()
```

### 为什么能把等待移到后面

LDTILE 读 L0B，CPU 写独立的 L0A，二者数据无依赖。但 TMUL 必须等待权重就位，而且上一次 TMUL 结束前不能覆盖它正在使用的数据。overlap 还提前配置了本地基址与行数，直接写命令字，减少重复配置。

### 命令数的推导

令 Q=(N/4)×(K/4)。v1 装载和乘法次数均为 MQ/4。v2 装载为 MQ/8，乘法仍为 MQ/4。tall 和 overlap 两项均为 ⌈M/64⌉Q。32³ 时 Q=64，三组计数分别为 512/512、256/512、64/64。权重复用缩短搬运，增大 H 还摊薄每条 TMUL 的填充与排空。
