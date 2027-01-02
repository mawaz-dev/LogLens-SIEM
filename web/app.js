const statusNode=document.querySelector("#status"), body=document.querySelector("#events");
async function loadEvents(){
  statusNode.textContent="Loading…";
  const params=new URLSearchParams({limit:"50"});
  for(const key of ["actor","host"]){const value=document.querySelector("#"+key).value.trim();if(value)params.set(key,value);}
  try{
    const response=await fetch("http://127.0.0.1:8770/events?"+params,{headers:{Accept:"application/json"}});
    if(!response.ok)throw new Error("API returned HTTP "+response.status);
    const data=await response.json();body.replaceChildren();
    if(!Array.isArray(data.events))throw new Error("Unexpected API response");
    for(const event of data.events){const row=document.createElement("tr");
      for(const value of [event.timestamp,event.kind,event.actor,event.host,event.source_ip]){const cell=document.createElement("td");cell.textContent=String(value??"");row.append(cell);}body.append(row);}
    if(!data.events.length){const row=document.createElement("tr"),cell=document.createElement("td");cell.colSpan=5;cell.textContent="No matching events.";row.append(cell);body.append(row);}
    statusNode.textContent=data.count+" event(s) loaded.";
  }catch(error){statusNode.textContent="Unable to load events: "+error.message;}
}
document.querySelector("#load").addEventListener("click",loadEvents);
