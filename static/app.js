"use strict";
const $=id=>document.getElementById(id);
const money=x=>new Intl.NumberFormat("en-IE",{style:"currency",currency:"EUR"}).format(x);
const rateMoney=x=>new Intl.NumberFormat("en-IE",{style:"currency",currency:"EUR",minimumFractionDigits:2,maximumFractionDigits:6}).format(x);
const num=x=>new Intl.NumberFormat("en-IE",{maximumFractionDigits:2}).format(x);
const cats=["Heating & cooling","Kitchen","Lighting","Electronics","Other"];
let snapshot=null,editId=null,busy=false;
const dialog=$("device-dialog"),deviceForm=$("device-form"),settingsForm=$("settings-form");
function showError(message, target=$("error")){target.hidden=!message;target.textContent=message||"";}
function say(message){$("status").textContent=message;}
function set(id,value){$(id).textContent=value;}
function element(tag,cls,text){const el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el;}
function bar(label,value,max){
  const row=element("div","bar-row");row.append(element("span","bar-label",label));
  const track=element("div","bar-track"),svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("class","bar-svg");svg.setAttribute("viewBox","0 0 100 10");svg.setAttribute("preserveAspectRatio","none");svg.setAttribute("aria-hidden","true");
  const rect=document.createElementNS(svg.namespaceURI,"rect");rect.setAttribute("width",max>0?Math.max(0,Math.min(100,value/max*100)).toFixed(4):"0");rect.setAttribute("height","10");rect.setAttribute("fill","currentColor");svg.append(rect);track.append(svg);row.append(track,element("strong","",num(value)));return row;
}
function render(){
  const s=snapshot.settings,v=snapshot.summary;
  set("month-cost",money(v.monthly_cost));set("hero-note",num(v.monthly_kwh)+" kWh × "+rateMoney(s.rate)+" / kWh, plus "+money(s.fixed_fee)+" fixed fee");
  set("billing-period",s.days+"-day billing period");
  set("month-kwh",num(v.monthly_kwh)+" kWh");set("year-cost",money(v.yearly_cost));set("year-save",money(v.scenario_yearly_saving));
  const totals=cats.map(c=>[c,v.devices.filter(d=>d.category===c).reduce((a,d)=>a+d.monthly_kwh,0)]);
  const chart=$("category-chart");chart.replaceChildren(...totals.map(([c,x])=>bar(c,x,Math.max(...totals.map(i=>i[1]),0))));
  const largest=[...v.devices].sort((a,b)=>b.monthly_kwh-a.monthly_kwh)[0];
  set("top-device",largest?largest.name:"No appliances");set("top-cost",largest?money(largest.monthly_cost):money(0));
  set("top-note",largest?num(largest.monthly_kwh)+" kWh/month · "+(v.monthly_kwh>0?num(largest.monthly_kwh/v.monthly_kwh*100):"0")+"% of household energy use":"Add appliances to see your breakdown.");
  const body=$("device-rows");body.replaceChildren();
  if(!v.devices.length){const tr=element("tr");const td=element("td","no-data","No appliances yet. Add one to start.");td.colSpan=8;tr.append(td);body.append(tr);}
  for(const d of v.devices){
    const tr=element("tr"),name=element("td");name.append(element("strong","",d.name),element("small","",d.category));tr.append(name);
    [num(d.watts)+" W",num(d.hours),d.quantity,num(d.monthly_kwh),money(d.monthly_cost),num(d.reduction)+"%"].forEach(x=>tr.append(element("td","",String(x))));
    const td=element("td"),actions=element("div","table-actions");
    const edit=element("button","icon","Edit");edit.type="button";edit.setAttribute("aria-label","Edit "+d.name);edit.addEventListener("click",()=>openDevice(d));
    const remove=element("button","icon delete","×");remove.type="button";remove.setAttribute("aria-label","Remove "+d.name);remove.addEventListener("click",()=>removeDevice(d));
    actions.append(edit,remove);td.append(actions);tr.append(td);body.append(tr);
  }
  for(const k of Object.keys(s)) settingsForm.elements[k].value=s[k];
  set("compare-current",money(v.monthly_cost));set("compare-alt",money(v.alternative_monthly_cost));
  const diff=v.alternative_monthly_saving,t=$("tariff-result");
  t.classList.toggle("worse",diff<-.005);
  t.textContent=Math.abs(diff)<.005?"Plans cost the same over this billing period.":diff>0?"Alternative saves "+money(diff)+" / month · "+money(v.alternative_yearly_saving)+" / year (annual estimate).":"Alternative costs "+money(-diff)+" more / month · Annual difference: "+money(-v.alternative_yearly_saving)+".";
  // A monthly comparison can disagree with annual due to fixed fee and month length.
  if(diff*v.alternative_yearly_saving<0)t.textContent="Monthly difference: "+money(diff)+" saving; annual difference: "+money(v.alternative_yearly_saving)+" saving. The billing period affects the comparison.";
  set("base-energy",num(v.monthly_kwh)+" kWh");set("scenario-energy",num(v.scenario_monthly_kwh)+" kWh");
  $("saving-graphic").replaceChildren(bar("Current usage",v.monthly_kwh,v.monthly_kwh),bar("With reduction",v.scenario_monthly_kwh,v.monthly_kwh));
  set("month-save",money(v.scenario_monthly_saving));set("scenario-percent",num(v.monthly_kwh>0?(v.monthly_kwh-v.scenario_monthly_kwh)/v.monthly_kwh*100:0)+"% less energy under this scenario");
}
async function request(path,method="GET",data){
  const opts={method,headers:{"Accept":"application/json"}};
  if(method!=="GET"){opts.headers["Content-Type"]="application/json";opts.body=JSON.stringify(data||{});}
  const response=await fetch(path,opts);
  const out=await response.json();
  if(!response.ok)throw Error(out.error||"Request failed.");
  return out;
}
async function mutate(path,method,data,errorTarget=$("error")){
  if(busy)return false;
  busy=true;showError("",errorTarget);
  document.querySelectorAll("button").forEach(b=>b.disabled=true);
  try{snapshot=await request(path,method,data);render();say("Saved.");return true;}
  catch(e){showError(e.message,errorTarget);return false;}
  finally{busy=false;document.querySelectorAll("button").forEach(b=>b.disabled=false);}
}
function openDevice(d=null){if(!snapshot)return;editId=d?d.id:null;set("modal-title",d?"Edit appliance":"Add appliance");deviceForm.reset();showError("",$("form-error"));if(d)for(const k of ["name","category","watts","hours","quantity","reduction"])deviceForm.elements[k].value=d[k];dialog.showModal();deviceForm.elements.name.focus();}
async function removeDevice(d){if(!confirm("Remove "+d.name+" from your household?"))return;await mutate("/api/devices/"+d.id,"DELETE",{});}
$("add-device").addEventListener("click",()=>openDevice());
$("close-dialog").addEventListener("click",()=>dialog.close());
$("cancel-dialog").addEventListener("click",()=>dialog.close());
deviceForm.addEventListener("submit",async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(deviceForm));if(await mutate(editId===null?"/api/devices":"/api/devices/"+editId,editId===null?"POST":"PUT",d,$("form-error")))dialog.close();});
settingsForm.addEventListener("submit",async e=>{e.preventDefault();await mutate("/api/settings","PUT",Object.fromEntries(new FormData(settingsForm)));});
$("reset-demo").addEventListener("click",async()=>{if(confirm("Replace all appliances and tariffs with the sample dataset?"))await mutate("/api/reset","POST",{});});
document.querySelectorAll("nav a").forEach(a=>a.addEventListener("click",()=>{document.querySelectorAll("nav a").forEach(x=>x.classList.toggle("selected",x===a));}));
request("/api/state").then(s=>{snapshot=s;render();}).catch(e=>showError("Unable to load the local database: "+e.message));
