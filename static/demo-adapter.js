/* Browser-only simulation for the portfolio demo. The full app uses Python/SQLite. */
(function(root){
  "use strict";
  function summarize(devices,s){
    const rows=devices.map(d=>{
      const daily=d.watts/1000*d.hours*d.quantity,monthly=daily*s.days;
      return {...d,daily_kwh:daily,monthly_kwh:monthly,yearly_kwh:daily*365,
        monthly_cost:monthly*s.rate,yearly_cost:daily*365*s.rate,
        saved_monthly_kwh:monthly*d.reduction/100,saved_yearly_kwh:daily*365*d.reduction/100};
    });
    const sum=k=>rows.reduce((n,x)=>n+x[k],0),m=sum("monthly_kwh"),y=sum("yearly_kwh"),sm=sum("saved_monthly_kwh"),sy=sum("saved_yearly_kwh");
    const current=m*s.rate+s.fixed_fee,alt=m*s.alternate_rate+s.alternate_fee;
    return {devices:rows,monthly_kwh:m,yearly_kwh:y,monthly_cost:current,yearly_cost:y*s.rate+12*s.fixed_fee,
      monthly_variable:m*s.rate,alternative_monthly_cost:alt,alternative_yearly_cost:y*s.alternate_rate+12*s.alternate_fee,
      alternative_monthly_saving:current-alt,alternative_yearly_saving:y*(s.rate-s.alternate_rate)+12*(s.fixed_fee-s.alternate_fee),
      scenario_monthly_cost:(m-sm)*s.rate+s.fixed_fee,scenario_monthly_saving:sm*s.rate,scenario_yearly_saving:sy*s.rate,
      scenario_monthly_kwh:m-sm,scenario_yearly_kwh:y-sy};
  }
  if(typeof module!=="undefined"&&module.exports){module.exports={summarize};return;}
  const categories=["Heating & cooling","Kitchen","Lighting","Electronics","Other"];
  const initial=()=>({settings:{...root.ENERGYLAB_CONFIG.settings},devices:root.ENERGYLAB_CONFIG.devices.map((d,i)=>({...d,id:i+1})),nextId:root.ENERGYLAB_CONFIG.devices.length+1});
  let state=initial(),key="energylab-portfolio-demo-v1";
  try{const saved=JSON.parse(localStorage.getItem(key));if(saved&&Array.isArray(saved.devices)&&saved.settings&&Number.isInteger(saved.nextId))state=saved;}catch(_){}
  function save(){try{localStorage.setItem(key,JSON.stringify(state));}catch(_){}}
  function number(raw,field,min,max,integer=false){const n=Number(raw);if(raw===null||raw===""||typeof raw==="boolean"||!Number.isFinite(n)||n<min||n>max||(integer&&!Number.isInteger(n)))throw Error(field+" must be between "+min+" and "+max+".");return n;}
  function device(raw){const name=typeof raw.name==="string"?raw.name.trim():"";if(!name||name.length>70||/[\u0000-\u001f]/.test(name))throw Error("Enter a valid device name.");if(!categories.includes(raw.category))throw Error("Choose a valid category.");return {name,category:raw.category,watts:number(raw.watts,"Power",0,100000),hours:number(raw.hours,"Hours",0,24),quantity:number(raw.quantity,"Quantity",1,1000,true),reduction:number(raw.reduction,"Reduction",0,100)};}
  function settings(raw){return {rate:number(raw.rate,"Current rate",0,10),alternate_rate:number(raw.alternate_rate,"Alternate rate",0,10),fixed_fee:number(raw.fixed_fee,"Current fee",0,10000),alternate_fee:number(raw.alternate_fee,"Alternate fee",0,10000),days:number(raw.days,"Days",28,31,true)};}
  function reply(body,status=200){return Promise.resolve({ok:status<400,status,json:async()=>body});}
  const nativeFetch=root.fetch.bind(root);
  root.fetch=function(path,options={}){
    if(typeof path!=="string"||!path.startsWith("/api/"))return nativeFetch(path,options);
    const method=options.method||"GET";
    try{
      const data=options.body?JSON.parse(options.body):{};
      if(path==="/api/state"&&method==="GET"){}
      else if(path==="/api/devices"&&method==="POST"){if(state.devices.length>=100)throw Error("Maximum 100 appliances.");const d=device(data);state.devices.push({...d,id:state.nextId++});}
      else if(path==="/api/settings"&&method==="PUT"){state.settings=settings(data);}
      else if(path==="/api/reset"&&method==="POST"){state=initial();}
      else if(path.startsWith("/api/devices/")){
        const id=Number(path.split("/").pop()),i=state.devices.findIndex(d=>d.id===id);
        if(i<0)return reply({error:"Device not found."},404);
        if(method==="DELETE")state.devices.splice(i,1);
        else if(method==="PUT")state.devices[i]={...device(data),id};
        else return reply({error:"Method not allowed."},405);
      }else return reply({error:"Not found."},404);
      if(method!=="GET")save();
      return reply({settings:state.settings,summary:summarize(state.devices,state.settings)});
    }catch(error){return reply({error:error.message},400);}
  };
  document.addEventListener("DOMContentLoaded",()=>{
    const link=document.querySelector('a[href="/api/export.csv"]');
    link.addEventListener("click",event=>{
      event.preventDefault();
      const quote=x=>'"'+String(x).replaceAll('"','""')+'"';
      const safe=x=>/^[\s]*[=+@-]/.test(x)?"'"+x:x;
      const v=summarize(state.devices,state.settings);
      const rows=[["Device","Category","Power (W)","Hours/day","Quantity","Reduction (%)","Monthly kWh","Monthly energy cost (EUR)","Annual kWh","Annual energy cost (EUR)"],
        ...v.devices.map(d=>[safe(d.name),d.category,d.watts,d.hours,d.quantity,d.reduction,d.monthly_kwh.toFixed(6),d.monthly_cost.toFixed(6),d.yearly_kwh.toFixed(6),d.yearly_cost.toFixed(6)]),
        [],["Billing days",state.settings.days],["Current rate",state.settings.rate],["Current fixed fee",state.settings.fixed_fee],["Alternative rate",state.settings.alternate_rate],["Alternative fixed fee",state.settings.alternate_fee],["Total monthly cost",v.monthly_cost.toFixed(6)],["Total annual cost",v.yearly_cost.toFixed(6)],["Alternative monthly cost",v.alternative_monthly_cost.toFixed(6)],["Scenario monthly saving",v.scenario_monthly_saving.toFixed(6)],["Scenario annual saving",v.scenario_yearly_saving.toFixed(6)]];
      const url=URL.createObjectURL(new Blob([rows.map(r=>r.map(quote).join(",")).join("\r\n")],{type:"text/csv;charset=utf-8"}));
      const a=document.createElement("a");a.href=url;a.download="energylab-demo-report.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
    });
  });
})(typeof window==="undefined"?globalThis:window);
