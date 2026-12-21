(() => {
  const root = document.querySelector('#thinpad-soc-flow');
  if (root) {
    const phases = [
      ['main', 'CPU 通过 MMIO 向两条队列写命令。图中以 16×16×16 矩阵乘法为例，棕线表示 DMA 传输，蓝线表示阵列读写。'],
      ['prefetch', 'DMA 把 A 的前 8 列和 B 的前 8 行装入组 0。计算队列停在第一条 SYNC。'],
      ['parallel', '阵列读组 0，把前 8 项的乘积和写入 L0C。DMA 同时把 A 的后 8 列和 B 的后 8 行装入组 1。'],
      ['drain', '阵列读组 1，将后 8 项的乘积累加到 L0C。此时所有输入都已搬完，DMA 空闲。'],
      ['store', '最后一次同步后，DMA 执行 STORE_C，将 L0C 中的 256 个结果字写回 SRAM。CPU 读 WAIT 等待写回完成。']
    ];
    const buttons = root.querySelectorAll('button');
    const link = root.querySelector('a');
    function show(i) {
      buttons.forEach((b, j) => b.setAttribute('aria-pressed', String(i === j)));
      const [file, text] = phases[i];
      link.href = link.querySelector('img').src = 'fig/soc-' + file + '.svg';
      link.querySelector('img').alt = text;
      root.querySelector('.soc-hint').textContent = text;
    }
    buttons.forEach((b, i) => b.addEventListener('click', () => show(i)));
    show(0);
  }

  if (!window.HTMLDialogElement) return;
  const dialog = document.createElement('dialog');
  dialog.className = 'drawing';
  dialog.setAttribute('aria-label', '查看原图');
  dialog.innerHTML = '<form method="dialog"><button type="button" aria-label="缩小">−</button>' +
    '<button type="button" aria-label="放大">＋</button><button type="button">适应窗口</button>' +
    '<button>关闭</button></form><nav aria-label="定位流水寄存器"></nav>' +
    '<section tabindex="0"><img draggable="false" alt=""></section>';
  const pane = dialog.querySelector('section');
  const nav = dialog.querySelector('nav');
  const img = pane.querySelector('img');
  // 各流水寄存器在整图中的相对横坐标。
  for (const [name, position] of [['IF/ID', .192], ['ID/EX', .402], ['EX/MEM', .689], ['MEM/WB', .933]]) {
    const jump = document.createElement('button');
    jump.textContent = name;
    jump.onclick = () => {
      img.style.width = Math.max(2350, pane.clientWidth) + 'px';
      pane.scrollTo(img.clientWidth * position - pane.clientWidth / 2,
                    img.clientHeight * .45 - pane.clientHeight / 2);
    };
    nav.appendChild(jump);
  }
  function scale(factor) {
    const w = img.clientWidth, h = img.clientHeight;
    const x = (pane.scrollLeft + pane.clientWidth / 2) / Math.max(w, pane.clientWidth);
    const y = (pane.scrollTop + pane.clientHeight / 2) / Math.max(h, pane.clientHeight);
    const fit = Math.min(pane.clientWidth, pane.clientHeight * img.naturalWidth / img.naturalHeight);
    img.style.width = Math.max(fit, Math.min(8000, w * factor)) + 'px';
    pane.scrollLeft = x * img.clientWidth - pane.clientWidth / 2;
    pane.scrollTop = y * img.clientHeight - pane.clientHeight / 2;
  }
  const [minus, plus, reset] = dialog.querySelectorAll('button');
  minus.onclick = () => scale(1 / 1.5);
  plus.onclick = () => scale(1.5);
  reset.onclick = () => scale(0);
  pane.onpointerdown = e => {
    if (e.pointerType !== 'mouse') return;
    pane.setPointerCapture(e.pointerId);
    const left = pane.scrollLeft + e.clientX, top = pane.scrollTop + e.clientY;
    pane.onpointermove = ev => pane.scrollTo(left - ev.clientX, top - ev.clientY);
  };
  pane.onlostpointercapture = () => { pane.onpointermove = null; };
  document.querySelectorAll('article a[href$=".svg"] > img').forEach(source => {
    source.parentElement.addEventListener('click', e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || !source.naturalWidth) return;
      e.preventDefault();
      document.body.appendChild(dialog);
      img.alt = source.alt;
      nav.hidden = !source.src.endsWith('/cpu.svg');
      img.onload = () => {
        scale(0);
        if (!nav.hidden) {
          img.style.width = Math.max(2350, img.clientWidth) + 'px';
          pane.scrollTo(0, 0);
        }
      };
      dialog.showModal();
      img.src = source.src;
    });
  });
})();
