import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'), OUT=path.join(ROOT,'review-output/round-03')
const {createAuth}=await import(pathToFileURL(path.join(ROOT,'frontend/src/auth.js')))
const {createServers}=await import(pathToFileURL(path.join(ROOT,'frontend/src/servers.js')))
const {ApiError}=await import(pathToFileURL(path.join(ROOT,'frontend/src/api.js')))
const vueUrl=pathToFileURL(path.join(ROOT,'frontend/node_modules/vue/dist/vue.runtime.esm-bundler.js')).href
const {watch}=await import(vueUrl)
const original=fs.readFileSync(path.join(ROOT,'first-delivery/frontend/src/servers.js'),'utf8')
  .replace("from 'vue'",`from '${vueUrl}'`).replace("from './api.js'",`from '${pathToFileURL(path.join(ROOT,'first-delivery/frontend/src/api.js')).href}'`)
const {createServers:createOriginal}=await import('data:text/javascript;base64,'+Buffer.from(original).toString('base64'))
const report={at:new Date().toISOString(),original_counterexamples:[],checks:[]}
const check=(id,ok,actual)=>report.checks.push({id,passed:!!ok,actual})
const identity={account:{account_id:1},permissions:{shared:true,management:true}}
const entry={id:71,name:'独立复验 A  B',description:'虚构说明',enabled:true,version:1,updated_at:'2026-11-29T12:56:40.000Z'}
const gate=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}}
const settle=()=>new Promise(r=>setImmediate(r))
async function setup(factory=createServers,managing=true){
  let context=async()=>structuredClone(identity),business=async(p,o)=>o?{server:entry}:{servers:[entry]}
  const events=[],auth=createAuth(async()=>{events.push('context');return context()},()=>{})
  await auth.check();events.length=0
  const model=factory(auth,async(p,o)=>{events.push(o?'POST':'GET');return business(p,o)},{managing})
  return {auth,model,events,setContext:f=>{context=f},setBusiness:f=>{business=f}}
}
for(const action of ['load','save']){
  const old=await setup(createOriginal);old.model.state.name=entry.name;old.model.state.description=entry.description
  await old.model[action]()
  report.original_counterexamples.push({event_id:'Y21-E02',action,events:old.events,missing_preflight:old.events[0]!=='context',source:'first-delivery/frontend/src/servers.js (只读原文，经data URL模块导入；依赖映射本轮已安装Vue，未改原文件)'})
  old.model.dispose()
  const current=await setup();current.model.state.name=entry.name;current.model.state.description=entry.description
  await current.model[action]()
  check(action+'-preflight-sequence',JSON.stringify(current.events)===JSON.stringify(action==='load'?['context','GET']:['context','POST','context','GET']),current.events)
  current.model.dispose()
}
for(const action of ['load','save']){
  const x=await setup();await x.model.load();x.model.state.name=entry.name;x.model.state.description=entry.description
  const held=gate();x.setContext(()=>held.promise);x.events.length=0
  const operation=x.model[action]()
  check(action+'-pending-context-no-business',JSON.stringify(x.events)==='["context"]'&&x.model.state.servers.length===0&&x.model.state.verifying,{events:x.events.slice(),list:x.model.state.servers,status:x.auth.state.status})
  check(action+'-same-owner-draft-kept',x.model.state.name===entry.name&&x.model.state.description===entry.description,{name:x.model.state.name,description:x.model.state.description})
  check(action+'-duplicate-blocked',await x.model.save()===false,x.events.slice())
  x.setContext(async()=>structuredClone(identity));held.resolve(structuredClone(identity));await operation
  check(action+'-after-context-business',x.events.includes(action==='load'?'GET':'POST'),x.events.slice());x.model.dispose()
}
for(const outcome of ['network','revoked','demoted','reset','other-account'])for(const action of ['load','save']){
  const x=await setup();await x.model.load();x.model.state.name=entry.name;x.events.length=0
  x.setContext(async()=>{
    if(outcome==='network')throw new ApiError('review failure','DATABASE_UNAVAILABLE')
    if(outcome==='reset')throw new ApiError('reset','SESSION_RESET')
    const v=structuredClone(identity)
    if(outcome==='revoked'){v.permissions={shared:false,management:false};v.identity_notice='membership_revoked'}
    if(outcome==='demoted'){v.permissions.management=false;v.identity_notice='management_demoted'}
    if(outcome==='other-account')v.account.account_id=2
    return v
  })
  await x.model[action]()
  check(action+'-'+outcome+'-no-business',JSON.stringify(x.events)==='["context"]'&&x.model.state.servers.length===0,{events:x.events.slice(),status:x.auth.state.status,notice:x.auth.state.identityNotice})
  check(action+'-'+outcome+'-draft-cleared',x.model.state.name==='',{name:x.model.state.name})
  if(outcome==='network')check(action+'-network-not-revocation',x.auth.state.status==='error'&&!x.auth.state.identityNotice,{status:x.auth.state.status,notice:x.auth.state.identityNotice})
  x.model.dispose()
}
for(const failure of [false,true]){
  const x=await setup();const held=gate();x.setBusiness((p,o)=>o?held.promise:Promise.resolve({servers:[entry]}))
  x.model.state.name=entry.name;x.model.state.description=entry.description
  const saving=x.model.save();await settle();x.auth.suspend();await x.auth.check()
  if(failure)held.reject(new ApiError('lost','NETWORK_UNKNOWN'));else held.resolve({server:entry})
  await saving
  check('late-post-'+failure+'-unknown',x.model.state.saveStatus==='unknown'&&x.model.state.servers.length===0,{state:x.model.state.saveStatus,events:x.events.slice()})
  await x.model.load()
  check('late-post-'+failure+'-reconcile-no-replay',x.events.filter(v=>v==='POST').length===1&&x.model.state.servers[0].id===entry.id,{events:x.events.slice(),list:x.model.state.servers})
  x.model.dispose()
}
{
  const x=await setup();let posts=0
  x.setBusiness(async(p,o)=>{if(o){posts++;throw new ApiError('uncertain','NETWORK_UNKNOWN')}return {servers:[entry]}})
  x.model.state.name=entry.name;await x.model.save();await x.model.load()
  check('network-unknown-explicit-reconcile',posts===1&&x.model.state.name===entry.name&&x.model.state.servers[0].id===entry.id,{posts,events:x.events.slice(),saveMessage:x.model.state.saveMessage})
  x.model.dispose()
}
{
  const x=await setup();const held=gate();x.setContext(()=>held.promise);x.model.state.name=entry.name
  const saving=x.model.save();x.auth.suspend();held.resolve(structuredClone(identity));await saving
  check('new-suspend-disallows-old-context-post',JSON.stringify(x.events)==='["context"]',x.events);x.model.dispose()
}
{
  const x=await setup();const stop=watch(()=>[x.auth.state.status,x.auth.state.account?.account_id,x.auth.state.permissions?.shared,x.auth.state.permissions?.management],()=>{
    if(!x.model.state.verifying&&!x.model.state.saving&&x.auth.state.status==='authenticated'&&x.auth.state.account&&x.auth.state.permissions?.shared)void x.model.load()
  },{flush:'sync'})
  x.model.state.name=entry.name;x.model.state.description=entry.description
  await x.model.save();await settle()
  check('actual-synchronous-watcher-no-self-loop',JSON.stringify(x.events)==='["context","POST","context","GET"]',x.events)
  stop();x.model.dispose()
}
report.failed_checks=report.checks.filter(x=>!x.passed).length
fs.writeFileSync(path.join(OUT,'frontend-probes.json'),JSON.stringify(report,null,2))
console.log(JSON.stringify({checks:report.checks.length,failed_checks:report.failed_checks,original_counterexamples:report.original_counterexamples.length}))
if(report.failed_checks)process.exitCode=2
