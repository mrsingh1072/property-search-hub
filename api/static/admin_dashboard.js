(()=>{
 const get=id=>document.getElementById(id),{api,date}=window.ApnaGharAdmin;let version=0;
 async function load(background=false){
  const request=++version;get('home-refresh').disabled=true;get('home-error').hidden=true;get('home-attention').textContent='';get('home-updated').textContent='Loading overview…';
  if(background!==true)['total','available','sold','rented','pending','approved'].forEach(key=>get('home-'+key).textContent='—');
  try{const data=await api('/admin/summary');if(request!==version)return;
   ['total','available','sold','rented'].forEach(key=>get('home-'+key).textContent=Number(data.properties[key]).toLocaleString('en-IN'));
   ['pending','approved'].forEach(key=>get('home-'+key).textContent=Number(data.brokers[key]).toLocaleString('en-IN'));
   get('home-attention').textContent=data.brokers.pending?Number(data.brokers.pending).toLocaleString('en-IN')+' broker '+(data.brokers.pending===1?'profile needs':'profiles need')+' review. Open Brokers to check the details.':'No broker profiles are pending review.';
   get('home-updated').textContent='Updated '+date(data.updated_at)+' · '+data.city;
  }catch(error){if(request!==version)return;['total','available','sold','rented','pending','approved'].forEach(key=>get('home-'+key).textContent='—');get('home-error-message').textContent=error.message;get('home-error').hidden=false;get('home-updated').textContent='';}
  finally{if(request===version)get('home-refresh').disabled=false;}
 }
 get('home-refresh').onclick=load;get('home-retry').onclick=load;
 window.ApnaGharAdmin.watchBrokerUpdates(()=>load(true),()=>!get('home-refresh').disabled);load();
})();
