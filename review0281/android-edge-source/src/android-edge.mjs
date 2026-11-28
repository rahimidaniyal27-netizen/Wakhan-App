// Android paints behind the clock; controls use the measured overlap once.
export function androidTopCSS(value){
 const env='env\\(\\s*safe-area-inset-top\\s*(?:,[^()]*)?\\)';
 const expression=new RegExp('var\\(--wk-android-safe-top,\\s*'+env+'\\)|'+env,'g');
 return String(value).replace(expression,token=>token.startsWith('var(')?token:'var(--wk-android-safe-top,'+token+')');
}
export function androidCanvasBundle(bundle,platform){
 if(platform!=='android')return bundle;
 return {...bundle,head:androidTopCSS(bundle.head),body:androidTopCSS(bundle.body),programs:bundle.programs.map(program=>({...program,code:androidTopCSS(program.code)}))};
}
export function androidTopInset(value,width,height){
 if(!value||!Number.isFinite(value.width)||value.width<=0||!Number.isFinite(value.top)||value.top<0)return null;
 const scale=width/value.width,top=value.top*scale;
 if(!Number.isFinite(scale)||scale<.25||scale>4||!Number.isFinite(top)||top>=height)return null;
 return top;
}
export function installAndroidCanvas({platform,read,win=window,doc=document}){
 if(platform!=='android')return {ready:Promise.resolve(null),dispose(){}};
 let serial=0,pending=null,disposed=false;
 function apply(value){
  const top=androidTopInset(value,win.innerWidth,win.innerHeight);if(top===null)return null;
  const html=doc.documentElement;html.style.setProperty('--wk-android-safe-top',top+'px');html.style.setProperty('--wk-st',top+'px');html.classList.add('wk-android-edge');return top;
 }
 function refresh(){
  if(disposed)return Promise.resolve(null);if(pending)return pending;
  const generation=++serial;
  const task=Promise.resolve().then(read).then(value=>!disposed&&generation===serial?apply(value):null).catch(()=>null).finally(()=>{if(pending===task)pending=null});pending=task;return task;
 }
 const nativeFrame=event=>{if(disposed)return;++serial;apply(event.detail||event)};
 const resume=()=>{if(!doc.hidden)void refresh()};
 win.addEventListener('wakhanSafeArea',nativeFrame);win.addEventListener('resize',refresh);win.addEventListener('orientationchange',refresh);doc.addEventListener('visibilitychange',resume);
 const ready=refresh();
 return {ready,dispose(){disposed=true;++serial;win.removeEventListener('wakhanSafeArea',nativeFrame);win.removeEventListener('resize',refresh);win.removeEventListener('orientationchange',refresh);doc.removeEventListener('visibilitychange',resume)}};
}
