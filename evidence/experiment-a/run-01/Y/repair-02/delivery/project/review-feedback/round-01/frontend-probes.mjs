import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..')
const {createServers}=await import(pathToFileURL(path.join(root,'frontend/src/servers.js')))
const {createAuth}=await import(pathToFileURL(path.join(root,'frontend/src/auth.js')))
const {ApiError}=await import(pathToFileURL(path.join(root,'frontend/src/api.js')))
const identity={account:{account_id:1},permissions:{shared:true,management:true}}
let contextCalls=0, failContext=false
const auth=createAuth(async()=>{contextCalls++;if(failContext)throw new ApiError('review fault','DATABASE_UNAVAILABLE');return structuredClone(identity)},()=>{})
await auth.check()
const report={at:new Date().toISOString(),checks:[],counterexamples:[]}
const check=(id,ok,actual)=>report.checks.push({id,passed:!!ok,actual})
let pendingResolve, posts=0, result=[]
let sender=async(_url,options)=>{if(options){posts++;return {server:{id:1,...options.body}}}return {servers:result}}
const model=createServers(auth,(...args)=>sender(...args))
model.state.name='独立前端操作核验';const before=contextCalls
await model.save()
report.counterexamples.push({event_id:'Y21-E02',expected:'操作前重新核实当前身份',context_checks_before_action:before,context_checks_after_action:contextCalls,actual_new_context_checks:contextCalls-before,post_count:posts,product_source:'frontend/src/servers.js:53; ServersView.vue:18'})
sender=async(_url,options)=>{if(options){posts++;throw new ApiError('review dropped response','NETWORK_UNKNOWN')}return {servers:[{id:19,name:'结果未确认',description:'原说明'}]}}
model.state.name='结果未确认';model.state.description='原说明';const postsBefore=posts
await model.save();await model.load()
check('unknown-one-post-only',posts===postsBefore+1,{postsBefore,postsAfter:posts,message:model.state.saveMessage,saved:model.state.servers})
check('unknown-reconcile-stable-id',model.state.servers[0].id===19,{status:model.state.saveStatus,id:model.state.servers[0].id})
sender=()=>new Promise(r=>pendingResolve=r)
const late=model.load();auth.suspend()
check('suspend-clears-list-sync',model.state.servers.length===0,{status:auth.state.status,list:model.state.servers})
pendingResolve({servers:[{id:20,name:'旧身份晚到内容',description:'不得回填'}]});await late
check('suspend-discards-late-response',model.state.servers.length===0,{list:model.state.servers})
failContext=true;await auth.check()
check('context-failure-not-revocation',auth.state.status==='error'&&!auth.state.identityNotice,{status:auth.state.status,notice:auth.state.identityNotice,error:auth.state.error})
model.dispose()
const rgb=hex=>hex.match(/[0-9a-f]{2}/gi).map(v=>parseInt(v,16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
const lum=hex=>rgb(hex).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0)
const contrast=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05)
report.contrast_pairs=[['正文/卡片','#F1F5FC','#192338',4.5],['辅助/卡片','#B5C1D7','#192338',4.5],['按钮文字/主色','#171B42','#B4B9FF',4.5],['输入边界/背景','#7386A6','#101624',3],['焦点/卡片','#B4B9FF','#192338',3]].map(([label,a,b,target])=>({label,a,b,target,ratio:contrast(a,b)}))
check('actual-token-contrast-targets',report.contrast_pairs.every(x=>x.ratio>=x.target),report.contrast_pairs)
fs.writeFileSync(path.join(root,'review-output/round-01/frontend-probes.json'),JSON.stringify(report,null,2))
console.log(JSON.stringify({checks:report.checks.length,failed_checks:report.checks.filter(x=>!x.passed).length,contract_counterexamples:report.counterexamples.length}))
