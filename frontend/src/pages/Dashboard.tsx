import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getDashboard,getLeads,getWorkflows,createLead,createWorkflow,toggleWorkflow,Lead } from '../services/api/platform';
import { safeGet } from '../services/storage';
const TOKEN_KEY='proppilot_access_token';
export default function DashboardPage(){
 const [data,setData]=useState<any>(); const [leads,setLeads]=useState<Lead[]>([]); const [workflows,setWorkflows]=useState<any[]>([]); const [error,setError]=useState('');
 const load=()=>Promise.all([getDashboard(),getLeads(),getWorkflows()]).then(([d,l,w])=>{setData(d);setLeads(l.items);setWorkflows(w.items)}).catch(e=>setError(e instanceof Error?e.message:'Unable to load workspace'));
 useEffect(()=>{load()},[]); const authenticated=Boolean(safeGet(TOKEN_KEY));
 async function addDemoLead(){try{await createLead({name:'New Website Enquiry',email:'lead@example.com',phone:'9999999999',property_type:'3 BHK',budget:'₹1.2 Cr',location:'Kokapet',score:82,status:'HOT',source:'Website'});load()}catch(e){setError(String(e))}}
 async function addWorkflow(){try{await createWorkflow({name:'AI Lead Qualification',trigger_name:'new_lead',active:true});load()}catch(e){setError(String(e))}}
 return <section className="pt-40 pb-24"><div className="container max-w-7xl">
  <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-5"><div><div className="eyebrow">Client workspace</div><h1 className="display mt-4">Real-estate automation control center.</h1><p className="muted mt-4">Capture, qualify, follow up and book site visits from one workspace.</p></div><div className="flex gap-3"><Link className="btn btn-secondary" to="/onboarding">Client onboarding</Link><Link className="btn btn-primary" to="/">Marketing site</Link></div></div>
  {!authenticated&&<div className="card p-5 mt-8 text-sm text-white/60">Sign in to use the live tenant workspace. <Link className="text-[var(--accent)]" to="/login">Sign in</Link></div>}
  {error&&<div role="alert" className="card p-5 mt-6 text-red-300">{error}</div>}
  {data&&<><div className="grid md:grid-cols-5 gap-3 mt-10">{Object.entries(data.metrics).map(([k,v])=><div className="card p-5" key={k}><div className="text-xs uppercase tracking-widest text-white/40">{k.replace('_',' ')}</div><div className="text-3xl font-semibold mt-3">{String(v)}</div></div>)}</div>
  <div className="grid lg:grid-cols-3 gap-5 mt-6"><div className="card p-6 lg:col-span-2"><div className="flex justify-between items-center"><div><div className="font-semibold">Lead pipeline</div><div className="text-sm text-white/40 mt-1">Tenant-isolated leads</div></div><button className="btn btn-secondary" onClick={addDemoLead}>Add test lead</button></div><div className="overflow-auto mt-5"><table className="w-full text-sm"><thead><tr className="text-left text-white/35"><th className="py-2">Lead</th><th>Requirement</th><th>Score</th><th>Status</th></tr></thead><tbody>{leads.map(l=><tr key={l.id} className="border-t border-white/5"><td className="py-3">{l.name}<div className="text-xs text-white/35">{l.source}</div></td><td>{l.property_type} · {l.location}</td><td>{l.score}</td><td>{l.status}</td></tr>)}</tbody></table></div></div>
  <div className="card p-6"><div className="flex justify-between items-center"><div className="font-semibold">Automation engine</div><button className="text-[var(--accent)] text-sm" onClick={addWorkflow}>+ Add</button></div><div className="space-y-3 mt-5">{workflows.map(w=><div key={w.id} className="flex items-center justify-between rounded-xl border border-white/5 p-3"><div><div className="text-sm">{w.name}</div><div className="text-xs text-white/35">{w.trigger_name}</div></div><button className="text-xs text-white/60" onClick={async()=>{await toggleWorkflow(w.id,!Boolean(w.active));load()}}>{w.active?'ON':'OFF'}</button></div>)}</div></div></div></>}
 </div></section>
}
