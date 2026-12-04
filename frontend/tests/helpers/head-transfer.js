import { createAuth } from '../../src/auth.js'
import { createAdministration, administratorsPath as path, transferPath } from '../../src/administration.js'
export const deferred = () => { let resolve, reject; const promise = new Promise((a,b) => { resolve=a; reject=b }); return {promise,resolve,reject} }
export const tick = () => new Promise(r => setImmediate(r))
export function harness() {
  let headId = 1, version = 1, behavior, contextBehavior, accountId = 1
  const rows = new Map([1,2,3,4].map(id => [id, {account_id:id,login_name:`虚构交接${id}`,membership_status:'active',management_role:id===4?'member':'admin',revocation_seq:0,demotion_seq:0,verified_profile:{platform_account:`Platform_${id}`,research_group:'虚构组'}}]))
  const target = id => ({...rows.get(id),role:headId===id?'head':rows.get(id).management_role})
  const calls=[],reports=[],context = () => ({account:target(accountId),permissions:{head:headId===accountId,management:rows.get(accountId).management_role==='admin',shared:true}})
  const auth = createAuth(async(url,o={}) => {calls.push([url,o]);return contextBehavior ? contextBehavior(url,o,context) : context()}, () => {})
  const result = id => ({target:target(id),head:{account_id:headId,version}})
  const commit = id => {const old = headId;headId=id;version++;return {...result(id),previous_head:target(old)}}
  const send = async(url,o={}) => {
    calls.push([url,o]);if(behavior) {const value=behavior(url,o);if(value!==undefined)return value}
    if(url===path)return {members:[...rows.keys()].map(target),head:{account_id:headId,version}}
    if(url===transferPath)return commit(o.body.account_id)
    return result(Number(url.split('/')[4]))
  }
  const model=createAdministration(auth,send,(...r)=>reports.push(r))
  return {auth,model,rows,calls,reports,commit,target,result,context,setHead(id,v=version+1){headId=id;version=v},setAccount(id){accountId=id},behavior(f){behavior=f},contextBehavior(f){contextBehavior=f},writes:()=>calls.filter(([,o])=>o.method==='POST'),async start(){await auth.check();await model.select(2)}}
}

