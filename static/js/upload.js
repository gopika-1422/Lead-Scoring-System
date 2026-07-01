// upload.js
(function(){
  'use strict';
  const dropZone=document.getElementById('dropZone'),fileInput=document.getElementById('fileInput'),dzDefault=document.getElementById('dzDefault'),dzPreview=document.getElementById('dzPreview'),dzFileName=document.getElementById('dzFileName'),dzFileSize=document.getElementById('dzFileSize'),clearBtn=document.getElementById('clearFile'),predictBtn=document.getElementById('predictBtn'),form=document.getElementById('uploadForm'),progWrap=document.getElementById('uploadProgress'),progBar=document.getElementById('uploadBar'),progStage=document.getElementById('uploadStage'),progPct=document.getElementById('uploadPct');
  if(!dropZone||!fileInput)return;

  function fmt(b){return b<1024?b+' B':b<1048576?(b/1024).toFixed(1)+' KB':(b/1048576).toFixed(1)+' MB'}

  function showErr(msg){
    document.querySelectorAll('.upload-err-msg').forEach(e=>e.remove());
    const d=document.createElement('div');d.className='flash-item flash-danger upload-err-msg mt-3';
    d.innerHTML=`<i class="bi bi-x-circle-fill"></i><span>${msg}</span><button class="flash-close" onclick="this.parentElement.remove()"><i class="bi bi-x"></i></button>`;
    dropZone.insertAdjacentElement('afterend',d);setTimeout(()=>d.remove(),5000);
  }

  function accept(file){
    if(!file)return;
    const ext=file.name.split('.').pop().toLowerCase();
    if(!['csv','xlsx','xls'].includes(ext)){showErr('Invalid file. Upload CSV or Excel (.xlsx) only.');reset();return;}
    if(file.size>16*1024*1024){showErr('File too large. Max 16 MB.');reset();return;}
    const dt=new DataTransfer();dt.items.add(file);fileInput.files=dt.files;
    if(dzDefault)dzDefault.classList.add('d-none');
    if(dzPreview)dzPreview.classList.remove('d-none');
    if(dzFileName)dzFileName.textContent=file.name;
    if(dzFileSize)dzFileSize.textContent=fmt(file.size);
    if(predictBtn)predictBtn.disabled=false;
    dropZone.style.borderColor='var(--success)';dropZone.style.background='var(--success-bg)';
  }

  function reset(){
    fileInput.value='';
    if(dzDefault)dzDefault.classList.remove('d-none');
    if(dzPreview)dzPreview.classList.add('d-none');
    if(predictBtn)predictBtn.disabled=true;
    if(progWrap)progWrap.classList.add('d-none');
    dropZone.style.borderColor='';dropZone.style.background='';
  }

  ['dragenter','dragover'].forEach(ev=>dropZone.addEventListener(ev,e=>{e.preventDefault();dropZone.classList.add('dz-over');}));
  ['dragleave','dragend','drop'].forEach(ev=>dropZone.addEventListener(ev,e=>{e.preventDefault();dropZone.classList.remove('dz-over');}));
  dropZone.addEventListener('drop',e=>{e.preventDefault();accept(e.dataTransfer.files[0]);});
  fileInput.addEventListener('change',()=>{if(fileInput.files&&fileInput.files[0])accept(fileInput.files[0]);});
  if(clearBtn)clearBtn.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();reset();});

  if(form)form.addEventListener('submit',e=>{
    if(!fileInput.files||!fileInput.files.length){e.preventDefault();showErr('Please select a CSV or Excel file first.');return;}
    if(progWrap)progWrap.classList.remove('d-none');
    if(predictBtn){predictBtn.disabled=true;predictBtn.innerHTML='<span class="spinner-border spinner-border-sm me-2"></span>Processing…';}
    const stages=[[10,'Uploading file…'],[22,'Validating columns…'],[38,'Checking duplicates…'],[52,'Preprocessing data…'],[68,'Running Random Forest…'],[82,'Scoring 0–100%…'],[93,'Saving to database…'],[100,'Generating reports…']];
    let i=0;const t=setInterval(()=>{if(i>=stages.length){clearInterval(t);return;}const[pct,msg]=stages[i++];if(progBar)progBar.style.width=pct+'%';if(progPct)progPct.textContent=pct+'%';if(progStage)progStage.textContent=msg;},650);
  });
})();
