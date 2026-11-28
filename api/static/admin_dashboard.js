(()=>{
 const get=id=>document.getElementById(id),list=get('list'),message=get('message'),status=get('status'),search=get('search'),dialog=get('review-dialog');
 const labels={pending:'Pending',approved:'Approved',rejected:'Rejected',suspended:'Suspended'};
 let brokers=[],selected=null,busy=false,loading=false,version=0;
 async function api(url,options={}){
  const response=await fetch(url,{credentials:'same-origin',cache:'no-store',...options,headers:{'Content-Type':'application/json',...(options.headers||{})}});
  if(response.status===401||response.status===403){location.replace('/admin/login');throw new Error('Please sign in as administrator.');}
  const data=await response.json();if(!response.ok)throw new Error(typeof data.detail==='string'?data.detail:'Could not complete this request.');return data;
 }
 function text(parent,tag,value,className){const el=document.createElement(tag);el.textContent=value==null||value===''?'—':String(value);if(className)el.className=className;parent.appendChild(el);return el;}
 function date(value){if(!value)return 'Not reviewed';const parsed=new Date(value);return Number.isNaN(parsed.getTime())?'Not reviewed':parsed.toLocaleString('en-IN',{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Kolkata'});}
 function field(parent,label,value){const el=document.createElement('div');el.className='field';text(el,'span',label,'field-label');text(el,'span',value);parent.appendChild(el);}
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
 function summary(){get('count-total').textContent=brokers.length;Object.keys(labels).forEach(key=>get('count-'+key).textContent=brokers.filter(b=>b.approval_status===key).length);}
 async function showHistory(broker,button,container){
  if(!container.hidden){container.hidden=true;button.setAttribute('aria-expanded','false');return;}
  container.hidden=false;button.setAttribute('aria-expanded','true');container.replaceChildren();text(container,'p','Loading review history…','account-note');button.disabled=true;
  try{const data=await api('/admin/brokers/'+encodeURIComponent(broker.id)+'/reviews');container.replaceChildren();
   if(!data.reviews.length)text(container,'p','No reviews recorded yet.','account-note');
   else data.reviews.forEach(review=>{const row=document.createElement('div');row.className='history-item';text(row,'strong',(labels[review.action]||review.action)+' · '+(review.reviewer||'Administrator'));text(row,'div',date(review.created_at),'account-note');if(review.note)text(row,'p',review.note,'history-note');container.appendChild(row);});
  }catch(error){container.replaceChildren();text(container,'p',error.message,'account-note');}
  finally{button.disabled=false;}
 }
 function card(broker){
  const card=document.createElement('section');card.className='broker-card';const heading=document.createElement('div');heading.className='card-heading';const name=document.createElement('div');text(name,'h3',broker.name||'Broker application');text(name,'p',broker.agency||'Independent broker','agency');heading.appendChild(name);text(heading,'span',broker.has_account?(labels[broker.approval_status]||'Unknown status'):'Needs account','badge '+(broker.has_account?broker.approval_status:''));card.appendChild(heading);
  const fields=document.createElement('div');fields.className='fields';field(fields,'Email',broker.email);field(fields,'Phone',broker.phone);field(fields,'Verification reference',broker.verification_reference);field(fields,'Localities',(broker.areas||[]).join(', '));field(fields,'Last reviewed',date(broker.reviewed_at));field(fields,'Reviewed by',broker.reviewed_by);card.appendChild(fields);
  const actions=document.createElement('div');actions.className='actions';
  if(broker.has_account){const choices=broker.approval_status==='approved'?[['suspended','Suspend broker']]:[['approved',broker.approval_status==='suspended'?'Reactivate broker':'Approve broker']];if(broker.approval_status==='pending')choices.push(['rejected','Reject application']);choices.forEach(([action,label])=>{const button=text(actions,'button',label,'button '+(action==='approved'?'primary':'danger'));button.type='button';button.onclick=()=>openReview(broker,action);});}
  else text(actions,'p','This profile has no sign-in account. The broker needs to submit an application before access can be approved.','account-note');
  const history=document.createElement('div');history.className='history';history.hidden=true;const toggle=text(actions,'button','Review history','history-toggle');toggle.type='button';toggle.setAttribute('aria-expanded','false');toggle.onclick=()=>showHistory(broker,toggle,history);card.appendChild(actions);card.appendChild(history);return card;
 }
 function render(){
  if(loading||!get('load-error').hidden)return;list.replaceChildren();const query=search.value.trim().toLowerCase();const visible=brokers.filter(b=>(!status.value||b.approval_status===status.value)&&[b.name,b.email,b.phone,b.agency,b.verification_reference,(b.areas||[]).join(' ')].join(' ').toLowerCase().includes(query));
  document.querySelectorAll('.summary-card').forEach(button=>{const active=button.dataset.status===status.value;button.classList.toggle('active',active);button.setAttribute('aria-pressed',String(active));});
  message.textContent=visible.length+' '+(visible.length===1?'broker':'brokers')+(status.value?' · '+labels[status.value]:' · All statuses');
  if(!visible.length){const empty=document.createElement('div');empty.className='empty';text(empty,'h3',query?'No matching brokers':status.value==='pending'?'No pending applications':'No brokers with this status');text(empty,'p',query?'Try a different name, email or phone number, or select another account status.':status.value==='pending'?'New broker applications will appear here for verification. Use the status cards above to review existing accounts.':'Change the status filter to review other broker accounts.');list.appendChild(empty);return;}
  visible.forEach(broker=>list.appendChild(card(broker)));
 }
 async function load(){
  const request=++version;loading=true;brokers=[];list.replaceChildren();get('refresh').disabled=true;get('load-error').hidden=true;get('limit-notice').hidden=true;message.textContent='Loading broker accounts…';['total',...Object.keys(labels)].forEach(key=>get('count-'+key).textContent='—');
  try{const data=await api('/admin/brokers');if(request!==version)return;brokers=data.brokers||[];get('limit-notice').hidden=!data.has_more;summary();loading=false;render();}
  catch(error){if(request!==version)return;message.textContent='';get('load-error-message').textContent=error.message;get('load-error').hidden=false;}
  finally{if(request===version){loading=false;get('refresh').disabled=false;}}
 }
 function openReview(broker,action){
  if(busy)return;selected={broker,action};get('review-form').reset();get('review-error').textContent='';const approving=action==='approved';get('verify-row').hidden=!approving;get('verify-identity').required=approving;
  const titles={approved:broker.approval_status==='suspended'?'Reactivate broker':'Approve broker',rejected:'Reject application',suspended:'Suspend broker'};
  get('review-title').textContent=titles[action];get('review-submit').textContent=titles[action];get('review-submit').className='button '+(approving?'primary':'danger');
  get('review-description').textContent=(broker.name||'This broker')+' · '+(broker.email||'No email')+'. '+(approving?'Confirm verification before granting access.':action==='suspended'?'This blocks broker sign-in and existing dashboard sessions.':'This application will not receive broker access.');
  dialog.showModal();
 }
 get('review-form').onsubmit=async event=>{
  event.preventDefault();if(!selected||busy||!get('review-form').reportValidity())return;busy=true;get('review-submit').disabled=true;get('review-cancel').disabled=true;get('review-error').textContent='';
  const {broker,action}=selected;
  try{await api('/admin/brokers/'+encodeURIComponent(broker.id)+'/review',{method:'POST',body:JSON.stringify({action,note:get('review-note').value.trim()})});dialog.close();await load();}
  catch(error){get('review-error').textContent=error.message;}
  finally{busy=false;get('review-submit').disabled=false;get('review-cancel').disabled=false;}
 };
 get('overview-refresh').onclick=()=>{loadInventory();load();};get('property-retry').onclick=loadInventory;
 get('review-cancel').onclick=()=>{if(!busy)dialog.close();};dialog.addEventListener('cancel',event=>{if(busy)event.preventDefault();});
 status.onchange=render;search.oninput=render;get('refresh').onclick=load;get('retry').onclick=load;
 document.querySelectorAll('.summary-card').forEach(button=>{button.onclick=()=>{status.value=button.dataset.status;render();};});
 get('logout').onclick=async()=>{try{await api('/admin/logout',{method:'POST'});}finally{localStorage.removeItem('btok');location.replace('/admin/login');}};
 api('/admin/me').then(staff=>get('admin-identity').textContent=staff.name||'Administrator').catch(()=>{});
 loadInventory();load();
})();
