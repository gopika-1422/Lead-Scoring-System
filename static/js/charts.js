// charts.js — Plotly charts for Adz4Needz CRM
(function(){
  'use strict';
  function dark(){return document.documentElement.getAttribute('data-theme')==='dark';}
  function tc(){return{font:dark()?'#8B949E':'#64748B',grid:dark()?'#30363D':'#E2E8F0',paper:'transparent'};}
  const CFG={responsive:true,displayModeBar:false};
  const P={primary:'#2563EB',success:'#10B981',warning:'#F59E0B',danger:'#EF4444',purple:'#8B5CF6',teal:'#14B8A6',secondary:'#4F7BFF'};
  function base(extra){const t=tc();return Object.assign({paper_bgcolor:t.paper,plot_bgcolor:t.paper,font:{family:'Inter,sans-serif',size:11.5,color:t.font},margin:{t:14,b:36,l:40,r:20},showlegend:false},extra||{});}

  function renderPriority(d){
    const el=document.getElementById('chartPriority');if(!el||!d.priority_dist)return;
    const t=tc(),labels=Object.keys(d.priority_dist),values=Object.values(d.priority_dist);
    const colors=labels.map(l=>l==='High'?P.danger:l==='Medium'?P.warning:P.secondary);
    Plotly.newPlot(el,[{type:'pie',labels,values,hole:.56,marker:{colors,line:{color:t.paper,width:3}},textinfo:'percent',textfont:{size:11.5,color:'#fff',family:'Inter,sans-serif'},hovertemplate:'<b>%{label}</b><br>%{value} leads · %{percent}<extra></extra>'}],Object.assign(base(),{showlegend:true,legend:{orientation:'h',y:-0.18,font:{size:11}},annotations:[{text:'Priority',x:.5,y:.5,xref:'paper',yref:'paper',showarrow:false,font:{size:12,color:tc().font,family:'Inter,sans-serif'}}],margin:{t:10,b:10,l:10,r:10}}),CFG);
  }

  function renderStatus(d){
    const el=document.getElementById('chartStatus');if(!el||!d.status_dist)return;
    const {labels,values}=d.status_dist,t=tc();
    const cmap={'New':P.primary,'Contacted':'#0284c7','Interested':P.success,'Proposal Sent':P.warning,'Negotiation':P.purple,'Converted':P.teal,'Lost':P.danger};
    Plotly.newPlot(el,[{type:'pie',labels,values,hole:.50,marker:{colors:labels.map(l=>cmap[l]||'#9CA3AF'),line:{color:'rgba(255,255,255,.4)',width:2}},textinfo:'percent',textfont:{size:11,family:'Inter,sans-serif'},hovertemplate:'<b>%{label}</b><br>%{value} · %{percent}<extra></extra>'}],Object.assign(base(),{showlegend:true,legend:{orientation:'h',y:-0.22,font:{size:10.5}},margin:{t:10,b:10,l:10,r:10}}),CFG);
  }

  function renderScore(d){
    const el=document.getElementById('chartScore');if(!el||!d.score_dist)return;
    const {labels,values}=d.score_dist,t=tc();
    const colors=[P.danger,'#F97316',P.warning,P.success,P.primary];
    Plotly.newPlot(el,[{type:'bar',x:labels,y:values,marker:{color:colors,line:{color:'rgba(255,255,255,.3)',width:1},opacity:.9},text:values.map(String),textposition:'outside',hovertemplate:'<b>%{x}</b><br>%{y} leads<extra></extra>'}],base({xaxis:{gridcolor:t.grid,tickfont:{size:10.5},zeroline:false},yaxis:{gridcolor:t.grid,tickfont:{size:10.5},zeroline:false},margin:{t:18,b:48,l:36,r:16}}),CFG);
  }

  function renderBizType(d){
    const el=document.getElementById('chartBizType');if(!el||!d.biz_type_dist)return;
    const {labels,values}=d.biz_type_dist,t=tc();
    Plotly.newPlot(el,[{type:'bar',orientation:'h',x:values,y:labels,marker:{color:values.map((_,i)=>`hsl(${215+i*14},${68-i}%,${dark()?52:45}%)`),line:{color:'rgba(255,255,255,.25)',width:1},opacity:.9},text:values.map(String),textposition:'outside',hovertemplate:'<b>%{y}</b><br>%{x} leads<extra></extra>'}],base({xaxis:{gridcolor:t.grid,tickfont:{size:10.5},zeroline:false},yaxis:{automargin:true,tickfont:{size:10.5}},margin:{t:14,b:36,l:145,r:50}}),CFG);
  }

  function renderTrend(d){
    const el=document.getElementById('chartDailyTrend');if(!el||!d.daily_trend)return;
    const {labels,values}=d.daily_trend,t=tc();
    const col=dark()?'#4F7BFF':P.primary;
    Plotly.newPlot(el,[{type:'scatter',mode:'lines+markers',x:labels,y:values,line:{color:col,width:2.5,shape:'spline',smoothing:.8},marker:{size:6,color:col,line:{color:'#fff',width:2}},fill:'tozeroy',fillcolor:dark()?'rgba(79,123,255,.1)':'rgba(37,99,235,.07)',hovertemplate:'<b>%{x}</b><br>%{y} predictions<extra></extra>'}],base({xaxis:{gridcolor:t.grid,tickangle:-25,tickfont:{size:10},zeroline:false},yaxis:{gridcolor:t.grid,tickfont:{size:10},zeroline:false,rangemode:'nonnegative'},margin:{t:14,b:54,l:40,r:16}}),CFG);
  }

  function initCharts(){
    if(typeof chartData==='undefined')return;
    renderPriority(chartData);renderStatus(chartData);renderScore(chartData);renderBizType(chartData);renderTrend(chartData);
  }

  const tb=document.getElementById('themeToggle');if(tb)tb.addEventListener('click',()=>setTimeout(initCharts,320));
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',initCharts);else initCharts();
  window.initCharts=initCharts;
})();
