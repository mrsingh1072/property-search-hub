(()=>{
const get=id=>document.getElementById(id),form=get('property-form'),picker=get('property-photos'),button=get('publish-property');
let photos=[],propertyId=null,busy=false;
const allowed=new Set(['image/jpeg','image/png','image/webp']);
function feedback(message,error=false){get('result').textContent=message;get('result').className='form-feedback '+(error?'error':'success');}
function renderPhotos(){
  get('photo-previews').replaceChildren();
  photos.forEach((photo,index)=>{
    const card=document.createElement('div');card.className='photo-preview';
    const img=document.createElement('img');img.src=photo.preview;img.alt='Selected property photo '+(index+1);card.append(img);
    const caption=document.createElement('div');caption.className='photo-caption';
    const name=document.createElement('span');name.textContent=(index===0?'Cover · ':'')+photo.file.name;caption.append(name);
    const status=document.createElement('span');status.textContent=photo.uploaded?'Uploaded':photo.error?'Upload failed — retry below':'Ready to upload';caption.append(status);
    if(!photo.uploaded){const remove=document.createElement('button');remove.type='button';remove.textContent='Remove';remove.disabled=busy;remove.setAttribute('aria-label','Remove '+photo.file.name);remove.addEventListener('click',()=>{URL.revokeObjectURL(photo.preview);photos.splice(index,1);renderPhotos();});caption.append(remove);}
    card.append(caption);get('photo-previews').append(card);
  });
}
picker.addEventListener('change',()=>{
  const errors=[];
  for(const file of picker.files){
    if(photos.length>=10){errors.push('Choose up to 10 photos.');break;}
    if(!allowed.has(file.type)){errors.push(file.name+': use JPEG, PNG or WebP.');continue;}
    if(!file.size||file.size>5*1024*1024){errors.push(file.name+': choose a non-empty photo under 5 MB.');continue;}
    if(photos.some(photo=>photo.file.name===file.name&&photo.file.size===file.size&&photo.file.lastModified===file.lastModified))continue;
    photos.push({file,preview:URL.createObjectURL(file),uploaded:false,error:false});
  }
  picker.value='';get('photo-feedback').textContent=errors.join(' ');get('photo-feedback').className='form-feedback '+(errors.length?'error':'');renderPhotos();
});
async function jsonResponse(response){const data=await response.json();if(!response.ok)throw Error(typeof data.detail==='string'?data.detail:'The request could not be completed. Please check your details.');return data;}
form.addEventListener('submit',async event=>{
  event.preventDefault();if(busy||(!propertyId&&!form.reportValidity()))return;
  busy=true;button.disabled=true;picker.disabled=true;renderPhotos();
  try{
    if(!propertyId){
      button.textContent='Publishing…';feedback('Saving your property. This may take a few moments.');
      const value=id=>get(id).value.trim();
      const body={property_type:value('f-type'),bhk:Number(value('f-bhk'))||null,price_inr:Number(value('f-price')),area_sqft:Number(value('f-sqft'))||null,area_name:value('f-area'),address:value('f-addr'),city:'Patna',furnishing:value('f-furn'),transaction_type:value('f-txn'),amenities:value('f-amen'),description:value('f-desc')};
      const data=await jsonResponse(await fetch('/broker/property',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}));
      propertyId=data.property_id||data.id;if(!data.ok||!propertyId)throw Error('We could not confirm the listing was saved. Check My listings before trying again.');
      get('property-details').disabled=true;get('property-success-actions').hidden=false;
      get('edit-created-property').href='/broker/edit/'+encodeURIComponent(propertyId);
      get('manage-created-photos').href='/broker/images/'+encodeURIComponent(propertyId);
    }
    let failed=0;
    for(let index=0;index<photos.length;index++){
      const photo=photos[index];if(photo.uploaded)continue;
      button.textContent='Uploading photos…';feedback('Listing saved. Uploading photo '+(index+1)+' of '+photos.length+'…');
      const body=new FormData();body.append('file',photo.file);
      try{const data=await jsonResponse(await fetch('/properties/'+encodeURIComponent(propertyId)+'/images',{method:'POST',body}));if(!data.ok||!data.image_url)throw Error('Photo upload was not confirmed.');photo.uploaded=true;photo.error=false;}
      catch(error){photo.error=true;photo.message=error.message;break;}
      renderPhotos();
    }
    failed=photos.filter(photo=>!photo.uploaded).length;
    if(failed){feedback('Your listing is saved, but '+failed+' photo(s) could not upload. '+(photos.find(p=>p.error)?.message||'')+' Retry the photos below; your listing will not be created again.',true);button.textContent='Retry failed photos';}
    else{feedback(photos.length?'Property published with '+photos.length+' photo(s). Customers can now see your listing and photos.':'Property published. You can add photos anytime using Manage photos.');button.hidden=true;picker.disabled=true;}
  }catch(error){feedback(propertyId?'Your listing is saved. '+error.message:'Could not publish: '+error.message+' If the connection was interrupted, check My listings before submitting again.',true);button.textContent=propertyId?'Retry photo upload':'Publish property';}
  finally{busy=false;button.disabled=false;if(!button.hidden)picker.disabled=false;renderPhotos();}
});
})();
