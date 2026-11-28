(()=>{const get=id=>document.getElementById(id);const {api,text,date}=window.ApnaGharAdmin;
 let inventoryVersion=0;
 const inventoryFields={'property-total':'total','property-available':'available','property-sold':'sold','property-rented':'rented','property-for-sale':'available_for_sale','property-for-rent':'available_for_rent','property-unspecified':'available_unspecified','property-booked':'booked','property-off-market':'off_market'};
 async function loadInventory(){
  const request=++inventoryVersion;get('overview-refresh').disabled=true;get('property-error').hidden=true;get('inventory-detail').hidden=true;get('property-panels').hidden=true;get('overview-updated').textContent='Loading property overview…';
  Object.keys(inventoryFields).forEach(id=>get(id).textContent='—');get('completed-purchases').textContent='—';get('completed-rentals').textContent='—';get('area-rows').replaceChildren();
  try{
   const data=await api('/admin/overview');if(request!==inventoryVersion)return;
   Object.entries(inventoryFields).forEach(([id,key])=>get(id).textContent=Number(data.listings[key]).toLocaleString('en-IN'));
   get('completed-purchases').textContent=Number(data.completed.purchases).toLocaleString('en-IN');get('completed-rentals').textContent=Number(data.completed.rentals).toLocaleString('en-IN');
   (data.areas||[]).forEach(area=>{const row=document.createElement('tr');text(row,'td',area.area);['total','available','sold','rented'].forEach(key=>text(row,'td',Number(area[key]).toLocaleString('en-IN')));get('area-rows').appendChild(row);});
   get('areas-empty').hidden=!!data.areas.length;get('area-scroll').hidden=!data.areas.length;get('inventory-detail').hidden=false;get('property-panels').hidden=false;
   get('overview-updated').textContent='Updated '+date(data.updated_at)+' · '+data.city;
  }catch(error){if(request!==inventoryVersion)return;get('property-error-message').textContent=error.message;get('property-error').hidden=false;get('overview-updated').textContent='';}
  finally{if(request===inventoryVersion)get('overview-refresh').disabled=false;}
 }
 get('overview-refresh').onclick=loadInventory;get('property-retry').onclick=loadInventory;loadInventory();})();
