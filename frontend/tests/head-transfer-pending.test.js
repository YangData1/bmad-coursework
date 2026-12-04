import test from 'node:test'
import assert from 'node:assert/strict'
import { ApiError } from '../src/api.js'
import { administratorsPath as path, transferPath } from '../src/administration.js'
import { harness, deferred, tick } from './helpers/head-transfer.js'

for(const error of [false,true])test(`悬挂交接晚${error?'失败':'成功'}不覆盖新目标、不解除新读取busy`,async()=>{
  const h=harness(),hold=deferred(),fresh=deferred();await h.start();h.model.ask('transfer')
  h.behavior((u,o)=>o.method==='POST'?hold.promise:undefined);const writing=h.model.confirm();await tick()
  await h.model.refresh();await h.model.select(3)
  h.behavior(u=>u===path?fresh.promise:undefined);const reading=h.model.refresh();await tick()
  if(error)hold.reject(new ApiError('晚失败','NETWORK_UNKNOWN'));else hold.resolve({target:h.target(2),head:{account_id:2,version:2},previous_head:h.target(1)})
  assert.equal(await writing,false);assert.equal(h.model.state.busy,true);assert.equal(h.model.state.targetId,3);assert.equal(h.reports.length,0)
  fresh.resolve({members:[1,2,3,4].map(h.target),head:{account_id:1,version:1}});await reading
  assert.equal(h.model.state.target.account_id,3);assert.equal(h.model.state.busy,false);assert.equal(h.writes().length,1);h.model.dispose()
})

for(const error of [false,true])test(`已提交交接仍悬挂，独立核实失head后清P12，旧响应${error?'失败':'成功'}不可恢复`,async()=>{
  const h=harness(),hold=deferred();await h.start();h.model.ask('transfer');let result
  h.behavior((u,o)=>{if(o.method==='POST'){result=h.commit(2);return hold.promise}})
  const writing=h.model.confirm();await tick();await h.auth.check()
  assert.equal(h.model.state.target,null);assert.equal(h.model.state.members.length,0);assert.equal(h.auth.state.account.role,'admin')
  if(error)hold.reject(new ApiError('晚失败','NETWORK_UNKNOWN'));else hold.resolve(result)
  assert.equal(await writing,false);assert.ok(h.reports.every(r=>r[0]==='unknown'));assert.equal(h.model.state.head,null);h.model.dispose()
})

for(const code of ['NETWORK_UNKNOWN','SESSION_RESET'])test(`确认前核实${code}拒绝写入，网络失败可恢复且不假报撤销`,async()=>{
  const h=harness();await h.start();h.model.ask('transfer');h.contextBehavior(()=>{throw new ApiError('核实失败',code)})
  assert.equal(await h.model.confirm(),false);assert.equal(h.writes().length,0);assert.equal(h.model.state.target,null)
  assert.equal(h.auth.state.status,code==='SESSION_RESET'?'anonymous':'error');h.contextBehavior(null)
  await h.model.refresh();assert.equal(h.model.state.targetId,code==='SESSION_RESET'?null:2);h.model.dispose()
})

test('旧候选归属版本不能覆盖新的已核实版本',async()=>{
  const h=harness();await h.start();h.setHead(1,3);await h.model.refresh();assert.equal(h.model.state.head.version,3)
  h.behavior(u=>u.startsWith(path)?(u===path?{members:[1,2,3,4].map(h.target),head:{account_id:1,version:1}}:null):undefined)
  assert.equal(await h.model.refresh(),false);assert.equal(h.model.state.head,null);assert.equal(h.model.ask('transfer'),false);h.model.dispose()
})

for(const outcome of ['success','error'])test(`旧提醒ack悬挂跨新head核实及交接，晚${outcome}不恢复提醒或head`,async()=>{
  const h=harness(),hold=deferred();let notice=true
  h.contextBehavior((url,o,current)=>{
    if(url==='/api/auth/notices/ack')return hold.promise
    const c=current();return notice?{...c,identity_notice:'management_demoted',identity_notice_snapshot:'fictional-old-seq1'}:c
  })
  await h.auth.check();const ack=h.auth.acknowledge();await tick();notice=false
  await h.model.select(2);h.model.ask('transfer');assert.equal(await h.model.confirm(),true)
  if(outcome==='success')hold.resolve({});else hold.reject(new ApiError('晚ack失败','NETWORK_UNKNOWN'))
  assert.equal(await ack,false);assert.equal(h.auth.state.account.role,'admin');assert.equal(h.auth.state.identityNotice,'');assert.equal(h.model.state.head,null)
  assert.equal(h.writes().filter(([u])=>u===transferPath).length,1);h.model.dispose()
})

test('卸载或换账号后晚交接结果不生成他人结果提示',async()=>{
  for(const change of ['dispose','account']){
    const h=harness(),hold=deferred();await h.start();h.model.ask('transfer');let result
    h.behavior((u,o)=>{if(o.method==='POST'){result=h.commit(2);return hold.promise}})
    const writing=h.model.confirm();await tick();if(change==='dispose')h.model.dispose();else{h.setAccount(3);await h.auth.check()}
    hold.resolve(result);assert.equal(await writing,false);assert.equal(h.reports.length,0);h.model.dispose()
  }
})
