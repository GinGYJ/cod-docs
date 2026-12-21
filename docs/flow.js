(()=>{
    const root=document.getElementById('thinpad-soc-flow');
    if (!root) return;
    const svg=root.querySelector('svg'), buttons=[...root.querySelectorAll('button')], hint=root.querySelector('.soc-hint');
    const info=[
      ['分块与调度','SYNC 同步','64 个乘加单元','各 4 MiB','按行距搬运','输入双缓冲'],
      ['提交搬运命令','首个 SYNC','等待组 0','读取 A、B','装入第 1 块','写入组 0'],
      ['可继续发命令','两队各自推进','计算第 1 块','读取 A、B','装入第 2 块','读组 0，写组 1'],
      ['可继续发命令','末轮 SYNC','累加第 2 块','无新输入','等待计算完成','读组 1，累加 C'],
      ['读 WAIT 等完成','执行 STORE_C','计算完成','接收结果 C','写回 256 个字','读出 L0C']
    ];
    const labels=[
      'CPU 下发命令，DMA 负责搬运。每个点积的 16 项分两轮计算，每轮 8 项。',
      'DMA 把前 8 项对应的 A 和 B 装入组 0。计算队列等到第一个 SYNC 才会启动。',
      '阵列读组 0，算出前 8 项的部分和。同时 DMA 把后 8 项搬进组 1。',
      '搬运结束。阵列改读组 1，将后 8 项的乘积累加到 L0C 中。',
      'DMA 把 256 个 INT32 结果写回 SRAM。CPU 等到 WAIT 返回后，才能读取完整的 C。'
    ];
    let step=0;
    const fg='var(--foreground)',bg='var(--background)',line='var(--line)',fine='var(--fine)',ctrl='var(--ctrl)',data='var(--data)';
    const tint=(color,v)=>'color-mix(in srgb,'+color+' '+v+'%,'+bg+')';
    function render(){
      const width=svg.getBoundingClientRect().width;
      const w=Math.floor(width/Math.max(1,Math.min(1.23,width/810)));
      if(w<1)return;
      const narrow=w<560,cols=narrow?2:3,rows=narrow?3:2,space=narrow?Math.min(80,w*.165):Math.min(96,w*.128);
      const bw=Math.min(narrow?178:196,(w-space*(cols-1)-8)/cols), bh=127, sep=52, height=rows*bh+(rows-1)*sep+10;
      const ox=(w-bw*(cols-1)-space*(cols-1))/2;
      svg.setAttribute('viewBox','0 0 '+w+' '+height);svg.setAttribute('height',height*width/w);
      let s='';
      function rect(x,y,a,b,fill,stroke='none',r=2){s+='<rect x="'+x+'" y="'+y+'" width="'+a+'" height="'+b+'" rx="'+r+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width=".9"/>'}
      function path(d,color,thick=1,dash=''){s+='<path d="'+d+'" fill="none" stroke="'+color+'" stroke-width="'+thick+'" stroke-dasharray="'+dash+'" stroke-linejoin="round" stroke-linecap="round"/>'}
      function text(x,y,label,sz=12,bold=false,color=fg){s+='<text x="'+x+'" y="'+y+'" fill="'+color+'" font-size="'+sz+'" font-weight="'+(bold?500:400)+'" text-anchor="middle">'+label+'</text>'}
      let pos=Array.from({length:6},(_,i)=>[ox+(narrow?Math.floor(i/3):i%3)*(bw+space),5+(narrow?i%3:Math.floor(i/3))*(bh+sep)]);
      function link(i,j,label,c,dir,active){
        let [x,y]=pos[i],[u,v]=pos[j],flat=y===v;
        x+=flat?bw/2+8:0;y+=flat?bh/2:bh+8;u-=flat?bw/2+8:0;v+=flat?bh/2:-8;
        const color=active?c:fine,sz=active?1.9:1.1;
        path('M'+x+' '+y+'L'+u+' '+v,color,sz,c===ctrl?'5 4':'');
        function head(a,b,k){path('M'+a+' '+b+(flat?'l'+(k*6)+' -4m'+(-k*6)+' 4l'+(k*6)+' 4':'l-4 '+(k*6)+'m4 '+(-k*6)+'l4 '+(k*6)),color,sz)}
        if(dir>=0)head(u,v,-1);
        if(dir<=0)head(x,y,1);
        if(active)text((x+u)/2+(flat?0:34),(y+v)/2+(flat?-10:4),label,11.5);
      }
      const all=step===0,run=step===2||step===3,load=step===1||step===2,store=step===4;
      link(0,1,'MMIO',ctrl,1,true);
      link(1,2,'计算',ctrl,1,all||run);
      link(0,3,'访存',data,0,all);
      link(1,4,'搬运',ctrl,1,all||load||store);
      link(2,5,all?'A/B、C':'读写',data,0,all||run);
      link(3,4,'仲裁',data,all?0:store?-1:1,all||load||store);
      link(4,5,store?'C':all?'读写':'A/B',data,all?0:store?-1:1,all||load||store);
      function group(i,title,c,active){
        const [x,y]=pos[i],edge=active?tint(c,64):line;
        s+='<g transform="translate('+x+' '+y+')">';
        rect(-bw/2,0,bw,bh,bg,edge,9);
        text(0,20,title,bw<140?13:15,true);
        text(0,115,info[step][i],12,false,active?fg:'var(--md-default-fg-color--light)');
      }
      const end=()=>{s+='</g>'};
      const inner=Math.min(164,bw-16);
      group(0,'RV32 CPU',ctrl,true);
      const stages=['IF','ID','EX','M','W'],p=inner/5;
      for(let i=0;i<5;i++){
        const a=(i-2)*p;
        rect(a-p/2+1,33,p-2,26,tint(ctrl,14+i*4));text(a,50,p>27?['IF','ID','EX','MEM','WB'][i]:stages[i],11.3,true);
      }
      for(let i=0;i<2;i++){
        const x=(i-.5)*inner/2;
        rect(x-inner/4+1,66,inner/2-2,23,tint(ctrl,7),fine,3);
        text(x,82,inner>140?(i?'D$ · 1 KiB':'I$ · 512 B'):(i?'D$':'I$'),11.3)
      }
      end();
      group(1,'NPU 命令队列',ctrl,true);
      for(let j=0;j<2;j++){
        const y=39+j*36,n=j?16:32,on=all||(j?load||store:run);
        text(0,y,j?'DMA · 16 项':'计算 · 32 项',12);
        for(let i=0;i<n;i++)rect(-inner/2+i*inner/n,y+5,inner/n-1,11,on?tint(ctrl,55):fine,'none',.6);
      }
      end();
      group(2,'8×8 脉动阵列',ctrl,all||run);
      for(let i=0;i<8;i++)for(let j=0;j<8;j++)rect(-34+i*8.5,27+j*8.5,7.2,7.2,all||run?tint(ctrl,((i+j)%8===4)?83:37):fine,'none',1.1);
      text(-inner/2+6,54,'A',11);text(-inner/2+6,68,'→',12);
      text(inner/2-6,55,'Σ',12);text(inner/2-6,70,'↓',12);
      end();
      group(3,'共享 SRAM',data,all||load||store);
      for(let i=0;i<2;i++){
        let y=29+36*i,a=Math.min(inner-8,122);
        for(let k=0;k<10;k++)rect(-a/2+4+k*(a-8)/10,y,(a-8)/10-3,29,line,'none',.4);
        rect(-a/2,y+4,a,21,bg,line,3);
        rect(-a/2+2,y+5,a-4,19,tint(data,11));text(0,y+19,i?'ExtRAM':'BaseRAM',12);
      }
      end();
      group(4,'二维 DMA',data,all||load||store);
      const pitch=inner/9;
      for(let j=0;j<4;j++)for(let i=0;i<9;i++){
        let on=i>=2&&i<6&&(all||load||store);
        rect(-inner/2+i*pitch,32+j*15,pitch-2,12,on?tint(data,67):fine,'none',1.5)
      }
      end();
      group(5,'NPU 片上存储',data,all||load||run||store);
      const fill=step===1?0:step===2?1:-1,read=step===2?0:step===3?1:-1;
      for(let i=0;i<3;i++){
        let y=28+24*i,write=fill===i,calc=read===i,acc=i===2&&run;
        let tone=calc||acc?ctrl:data, on=all||write||calc||acc||(store&&i===2);
        rect(-inner/2,y,inner,20,on?tint(tone,19):tint(fg,4),on?tint(tone,45):fine,3);
        text(0,y+14,i===2?'L0C · 32 KiB':'A/B 组 '+i+(write?' · 写':calc?' · 读':''),12);
      }
      end();
      svg.innerHTML=s;
      hint.textContent=labels[step];
      buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(step===i)));
    }
    buttons.forEach((b,i)=>b.addEventListener('click',()=>{
      step=i; render();
    }));
    render();
    let last=0;
    new ResizeObserver(entries=>{
      const next=entries[0].contentRect.width;
      if(next!==last){last=next;render()}
    }).observe(root);
  })();
