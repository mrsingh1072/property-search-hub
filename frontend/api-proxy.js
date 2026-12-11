/* Loaded only by the static Vercel export. Render keeps serving its original pages. */
(()=>{
  const originalFetch=window.fetch.bind(window);
  const prefix='/backend';
  const path=location.pathname;
  const match=path.match(/^\/broker\/(?:edit|images)\/([^/]+)\/?$/);
  let propertyId=null;
  if(match){
    try{propertyId=decodeURIComponent(match[1]);}catch(error){}
    if(!propertyId||!/^[A-Za-z0-9_-]{1,200}$/.test(propertyId)){
      location.replace('/broker/listings');return;
    }
  }
  window.ApnaGharFrontend=Object.freeze({propertyId});
  window.fetch=function(input,options){
    const request=input instanceof Request?input:null;
    const url=new URL(request?request.url:String(input),location.href);
    if(url.origin!==location.origin||url.pathname===prefix||url.pathname.startsWith(prefix+'/')||url.pathname.startsWith('/static/'))return originalFetch(input,options);
    url.pathname=prefix+url.pathname;
    const target=url.pathname+url.search;
    return originalFetch(request?new Request(new URL(target,location.origin),request):target,options);
  };
  document.addEventListener('DOMContentLoaded',()=>{
    if(propertyId)document.querySelectorAll('a[href*="__APNAGHAR_PROPERTY_ID__"]').forEach(link=>{
      link.setAttribute('href',link.getAttribute('href').replaceAll('__APNAGHAR_PROPERTY_ID__',encodeURIComponent(propertyId)));
    });
    if(path==='/chat'){
      const view=new URLSearchParams(location.search).get('view');
      if(view==='saved'||view==='mine')location.replace(view==='saved'?'/saved':'/my-properties');
    }
  });
})();
