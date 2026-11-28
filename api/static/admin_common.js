(()=>{
 const get=id=>document.getElementById(id);
 async function api(url,options={}){
  const response=await fetch(url,{credentials:'same-origin',cache:'no-store',...options,headers:{'Content-Type':'application/json',...(options.headers||{})}});
  if(response.status===401||response.status===403){location.replace('/admin/login');throw new Error('Please sign in as administrator.');}
  const data=await response.json();if(!response.ok)throw new Error(typeof data.detail==='string'?data.detail:'Could not complete this request.');return data;
 }
 function text(parent,tag,value,className){const el=document.createElement(tag);el.textContent=value==null||value===''?'—':String(value);if(className)el.className=className;parent.appendChild(el);return el;}
 function date(value){if(!value)return 'Not reviewed';const parsed=new Date(value);return Number.isNaN(parsed.getTime())?'Not reviewed':parsed.toLocaleString('en-IN',{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Kolkata'});}
 window.ApnaGharAdmin={api,text,date};
 get('logout').onclick=async()=>{try{await api('/admin/logout',{method:'POST'});}finally{localStorage.removeItem('btok');location.replace('/admin/login');}};
 api('/admin/me').then(staff=>{get('admin-identity').textContent=staff.name||'Administrator';get('admin-identity').title=staff.name||'Administrator';}).catch(()=>{});
})();
