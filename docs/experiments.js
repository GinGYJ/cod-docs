// 采样数据由 MkDocs 在构建时写到对应页面，离线打开也能切换。
(() => {
  const el = id => document.getElementById(id);
  const samples = () => JSON.parse(el("samples").textContent);
  const fmt = n => n.toLocaleString("en-US");
  const buttons = labels => labels.map(s => '<button type="button">' + s + '</button>').join("");

  function choose(root, update, initial) {
    const choices = root.querySelectorAll("button");
    function select(index) {
      choices.forEach((b, i) => b.setAttribute("aria-pressed", String(i === index)));
      update(index);
    }
    choices.forEach((b, i) => b.addEventListener("click", () => select(i)));
    select(initial);
  }

  function slider(root, min, max, value, label, show) {
    const control = document.createElement("div");
    control.className = "stepper";
    control.innerHTML = '<button type="button" aria-label="上一步">−</button>' +
      '<input type="range" step="1"><button type="button" aria-label="下一步">+</button>';
    root.querySelector(".controls").append(control);
    const [back, next] = control.querySelectorAll("button");
    const bar = control.querySelector("input");
    bar.setAttribute("aria-label", label);
    function set(v) {
      bar.value = v;
      back.disabled = +bar.value <= min;
      next.disabled = +bar.value >= +bar.max;
      show(+bar.value);
    }
    bar.min = min;
    bar.max = max;
    bar.addEventListener("input", () => set(bar.value));
    back.addEventListener("click", () => set(+bar.value - 1));
    next.addEventListener("click", () => set(+bar.value + 1));
    set(value);
    return newMax => { bar.max = newMax; set(0); };
  }

  function pipeline(root) {
    const rows = samples();
    const names = ["LW", "ADDI", "ADD", "SUB", "MUL", "ADDI", "BNE"];
    const comments = [
      "本轮从 LW 开始。上一轮的 BNE 已经在 EX 确认回跳。",
      "LW 只算出了地址。ADDI 需要 x7，ID 保留当前指令，下一拍的 EX 留空。",
      "LW 在 MEM 读命中，EX 出现一个气泡。ID 中仍然是上一拍的 ADDI。",
      "WB 送来 x7 = 1，ADDI 在 EX 算出 2。气泡已经移到 MEM。",
      "ADD 的两个源都从 EX/MEM 取得 2。2 + 2 = 4，无需停顿。",
      "SUB 同时从 MEM 取得 4、从 WB 取得 2，结果为 2。",
      "MUL 使用 4 和 2，得到 8。下一拍继续执行循环计数。",
      "MUL 的结果沿 MEM 进入写回级，循环计数器在 EX 减一。",
      "WB 写入 x31 = 8。BNE 判断回跳，下一轮的 LW 已经进入 ID。"
    ];
    root.innerHTML = '<div class="lab-heading"><strong>五级流水线</strong><span>RTL 采样 · 58–66 拍</span><b></b></div>' +
      '<div class="controls"></div><div class="stages"></div><div class="note" aria-live="polite"></div>';
    slider(root, 58, 66, 59, "采样拍号", t => {
      const d = rows[t - 58];
      root.querySelector("b").textContent = "第 " + t + " 拍";
      const slot = (title, valid, pc) => {
        const addr = pc - 0x80000000;
        const content = valid ? names[(addr - 16) / 4] : (title === "IF" ? "暂停" : "气泡");
        const extra = valid ? "+0x" + addr.toString(16) : "—";
        return '<div class="' + (valid ? "live" : "empty") + '"><small>' + title +
          '</small><b>' + content + '</b><span>' + extra + '</span></div>';
      };
      root.querySelector(".stages").innerHTML =
        slot("IF", d.ii, d.ip) + slot("ID", d.idv, d.idpc) + slot("EX", d.exv, d.expc) +
        slot("MEM", d.memv, d.mempc) +
        '<div class="' + (d.wb ? "live" : "empty") + '"><small>WB</small><b>' +
        (d.wb ? "x" + d.rd : "—") + '</b><span>' + (d.wb ? "= " + d.val : "无写回") + '</span></div>';
      root.querySelector(".note").textContent = comments[t - 58] + "　PC 偏移相对 0x80000000。";
    });
  }

  function video(root) {
    const shots = [
      ["copy", "复制", "BTN1", "对角线上是权重 4，每一列都映射回自身。"],
      ["flip", "镜像", "BTN2", "权重移到反对角线。原图第 15 列成为第 0 列，箭头转向左侧。"],
      ["blur", "模糊", "BTN3", "每列取左右相邻列各一份、当前列两份。边缘的颜色变化更平缓。"],
      ["edge", "边缘", "BTN4", "相邻列做差，红色与青色分别标记负值和正值。"],
      ["shift", "右移", "BTN4 · SW = 3", "保留边缘模式，结果循环右移三列。越过右边界的内容从左侧出现。"]
    ];
    root.innerHTML = '<div class="lab-heading"><strong>197 号板</strong><span>VGA 原始抓帧 · 800 × 600</span></div>' +
      '<div class="buttons" role="group" aria-label="实板图像">' + buttons(shots.map(s => s[1])) +
      '</div><a class="capture"><img alt=""></a><div class="note" aria-live="polite"></div>';
    choose(root, i => {
      const [id, name, keys, note] = shots[i];
      const img = root.querySelector("img");
      const path = "board/" + id + ".jpg";
      img.alt = "实板" + name + "模式，依次是输入 A、权重 B 和输出 C";
      img.src = path;
      root.querySelector("a").href = path;
      root.querySelector(".note").textContent = keys + "　" + note;
    }, 1);
  }

  // 每个阶段表示一轮同步边界，不等价于一个时钟周期。
  function banks(root) {
    root.innerHTML = '<div class="lab-heading"><strong>两组输入交替使用</strong>' +
      '<label>K <select aria-label="点积长度 K"><option>8</option><option>16</option><option selected>20</option><option>512</option></select></label>' +
      '<b></b></div><div class="controls"></div><div class="pair"></div><div class="note" aria-live="polite"></div>';
    const select = root.querySelector("select");
    const count = () => Math.ceil(+select.value / 8);
    const reset = slider(root, 0, count() + 1, 2, "调度轮次", r => {
      const k = +select.value;
      const n = count();
      const store = r > n;
      const calc = !store && r > 0;
      root.querySelector("b").textContent = store ? "写回" : "第 " + r + " 轮 / 0–" + n;
      const groups = [0, 1].map(i => {
        const load = r < n && i === r % 2;
        const read = calc && i === (r - 1) % 2;
        const block = load ? r : r - 1;
        const size = Math.min(8, k - 8 * block);
        const active = load || read;
        const a = 8 * block;
        const range = active ? "k = " + a + "–" + (a + size - 1) : "无读写";
        const action = load ? "DMA 写入" : read ? "阵列读取" : "空闲";
        const lanes = Array.from({length:8}, (_, j) =>
          '<i class="' + (active && j >= size ? "pad" : "") + '"></i>').join("");
        return '<div class="' + (load ? "load" : read ? "compute" : "") + '"><small>A/B 组 ' +
          i + '</small><b>' + action + '</b><div class="lanes">' + lanes + '</div>' +
          range + (active && size < 8 ? "，补 " + (8 - size) + " 个零" : "") + '</div>';
      });
      root.querySelector(".pair").innerHTML = groups.join("");
      const note = store ? "STORE_C 写回有效结果，CPU 读取 WAIT 等待完成。" :
        r === 0 ? "先预取第 1 块，阵列等待本轮 SYNC。" :
        (r === 1 ? "第一次计算覆盖 L0C。" : "将这轮部分和累加到 L0C。") +
        (r === n ? "最后一块计算完成后才可写回。" : "两路都到达 SYNC 后交换输入组。");
      root.querySelector(".note").textContent = note;
    });
    select.addEventListener("change", () => reset(count() + 1));
  }

  function timeline(root) {
    const data = samples();
    const names = {single: "顺序队列", dual: "双缓冲"};
    root.innerHTML = '<div class="lab-heading"><strong>128 × 64 × 512</strong>' +
      '<span>RTL · 前 6,000 拍</span><b></b></div><div class="controls"></div>';
    const tracks = [];
    for (const [id, title] of Object.entries(names)) {
      const panel = document.createElement("div");
      panel.className = "timing";
      panel.innerHTML = '<strong>' + title + '</strong>';
      for (const [unit, key] of [["DMA", "LOAD"], ["装权", "b_ld_en"], ["乘加", "TMUL"]]) {
        const spans = data[id].filter(d => d[2] === key);
        const row = document.createElement("div");
        row.className = "timing-row";
        row.innerHTML = '<span>' + unit + '</span><div class="track ' + key + '">' +
          spans.map(([a,b]) => '<i style="left:' + a/60 + '%;width:' + (Math.min(b,6000)-a)/60 + '%"></i>').join("") +
          '</div><b></b>';
        tracks.push({row, id, unit, spans});
        panel.append(row);
      }
      root.append(panel);
    }
    const note = document.createElement("div");
    note.className = "note";
    note.setAttribute("aria-live", "polite");
    root.append(note);
    slider(root, 0, 5999, 2050, "RTL 相对拍号", t => {
      const state = {single:[], dual:[]};
      root.querySelector("b").textContent = "第 " + fmt(t) + " 拍";
      root.style.setProperty("--cursor", (t/60) + "%");
      for(const {row, id, unit, spans} of tracks) {
        const on = spans.some(([a,b]) => a <= t && t < b);
        row.querySelector("b").textContent = on ? "活动" : "—";
        if(on) state[id].push(unit === "DMA" ? "搬入" : unit);
      }
      note.textContent = Object.keys(names).map(id =>
        names[id] + " · " + (state[id].join("和") || "三路均未活动")).join("　 /　");
    });
  }

  function comparison(root) {
    const byShape = samples().shapes;
    const labels = ["初始版本", "扩大 L0", "顺序队列", "双缓冲"];
    root.innerHTML = '<div class="lab-heading"><strong>整机 RTL 周期</strong>' +
      '<label>M × N × K <select aria-label="矩阵形状"></select></label></div>' +
      '<div class="bars"></div><div class="note" aria-live="polite"></div>';
    const select = root.querySelector("select");
    Object.keys(byShape).forEach(k => select.add(new Option(k, k)));
    select.value = "128 × 64 × 512";
    function draw() {
      const rows = byShape[select.value];
      const max = Math.max(...rows.map(d => d.cycles_avg));
      root.querySelector(".bars").innerHTML = rows.map((d, i) =>
        '<div><span>' + labels[i] + '</span><div class="track"><i style="width:' +
        (100 * d.cycles_avg / max) + '%"></i></div><b>' + fmt(d.cycles_avg) + '</b></div>').join("");
      const [base, , fifo, dual] = rows;
      const delta = fifo.cycles_avg - dual.cycles_avg;
      root.querySelector(".note").textContent =
        "初始周期 ÷ 双缓冲周期 = " + (base.cycles_avg / dual.cycles_avg).toFixed(2) +
        "。相对顺序队列，双缓冲" + (delta >= 0 ? "节省 " : "增加 ") + fmt(Math.abs(delta)) +
        " 拍。输入读取从 " + fmt(base.read_words) + " 字变为 " + fmt(dual.read_words) +
        " 字。DMA 与乘加重叠 " + fmt(dual.dma_tmul_overlap) + " 拍，端到端利用率 " +
        dual.util_percent.toFixed(2) + "%。";
    }
    select.addEventListener("change", draw);
    draw();
  }

  const views = {trace: pipeline, video, banks, comparison, timeline};
  for (const [id, render] of Object.entries(views)) {
    const root = el(id);
    if (root) render(root);
  }
})();
