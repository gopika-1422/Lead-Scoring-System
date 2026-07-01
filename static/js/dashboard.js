// dashboard.js — Premium UI interactions
(function(){
  'use strict';

  // Counter animation
  function animateCounters(){
    document.querySelectorAll('.counter').forEach(el=>{
      const target=parseFloat(el.textContent.replace(/[^0-9.]/g,''));
      if(isNaN(target)||target===0)return;
      const dur=900, start=performance.now();
      const isFloat=el.textContent.includes('.');
      function tick(now){
        const p=Math.min((now-start)/dur,1);
        const ease=1-Math.pow(1-p,3);
        el.textContent=isFloat?(target*ease).toFixed(1):Math.round(target*ease).toLocaleString();
        if(p<1)requestAnimationFrame(tick);
      }
      requestAnimationFrame(tick);
    });
  }

  // Progress bars animate in
  function animateBars(){
    document.querySelectorAll('.stat-bar-fill, .score-fill, .lb-card-bar-fill').forEach(bar=>{
      const w=bar.style.width; bar.style.width='0%';
      requestAnimationFrame(()=>setTimeout(()=>{
        bar.style.transition='width .9s cubic-bezier(.4,0,.2,1)'; bar.style.width=w;
      },100));
    });
  }

  // Status select colors
  function colorStatusSelects(){
    const pal={'New':'#2563EB','Contacted':'#0284c7','Interested':'#10B981','Proposal Sent':'#F59E0B','Negotiation':'#8B5CF6','Converted':'#059669','Lost':'#dc2626'};
    document.querySelectorAll('.status-select,.status-sel').forEach(sel=>{
      function upd(){ const c=pal[sel.value]||'#64748B'; sel.style.borderColor=c; sel.style.color=c; }
      upd(); sel.addEventListener('change',upd);
    });
  }

  // Ripple on buttons
  function initRipple(){
    document.querySelectorAll('.btn-predict,.btn-primary,.btn-danger,.btn-success').forEach(btn=>{
      btn.addEventListener('click',function(e){
        const r=document.createElement('span');
        const rect=this.getBoundingClientRect();
        const sz=Math.max(rect.width,rect.height);
        r.style.cssText=`position:absolute;width:${sz}px;height:${sz}px;border-radius:50%;background:rgba(255,255,255,.25);transform:translate(-50%,-50%) scale(0);left:${e.clientX-rect.left}px;top:${e.clientY-rect.top}px;pointer-events:none;transition:transform .5s ease,opacity .5s ease;`;
        this.style.position='relative'; this.style.overflow='hidden';
        this.appendChild(r);
        requestAnimationFrame(()=>{ r.style.transform='translate(-50%,-50%) scale(2.5)'; r.style.opacity='0'; });
        setTimeout(()=>r.remove(),600);
      });
    });
  }

  // Slide-up with IntersectionObserver
  function initSlideUp(){
    if(!window.IntersectionObserver)return;
    const obs=new IntersectionObserver(entries=>{
      entries.forEach(e=>{ if(e.isIntersecting){ e.target.style.opacity='1'; e.target.style.transform='none'; obs.unobserve(e.target); } });
    },{threshold:.08});
    document.querySelectorAll('.slide-up,.slide-up-1,.slide-up-2,.slide-up-3,.slide-up-4').forEach(el=>{
      el.style.opacity='0'; el.style.transform='translateY(14px)';
      const dl=el.classList.contains('slide-up-4')?.24:el.classList.contains('slide-up-3')?.18:el.classList.contains('slide-up-2')?.12:el.classList.contains('slide-up-1')?.06:0;
      el.style.transition=`opacity .42s ${dl}s ease,transform .42s ${dl}s ease`;
      obs.observe(el);
    });
  }

  // Tooltips
  function initTooltips(){
    if(typeof bootstrap==='undefined')return;
    document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(el=>new bootstrap.Tooltip(el));
  }

  function init(){
    animateCounters();
    animateBars();
    colorStatusSelects();
    initRipple();
    initSlideUp();
    initTooltips();
  }

  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',init);
  else init();
})();
