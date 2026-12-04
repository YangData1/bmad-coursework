import test from 'node:test'
import assert from 'node:assert/strict'
import { createAuth } from '../src/auth.js'
import { createAdministration, administratorsPath as path, transferPath } from '../src/administration.js'
import { ApiError } from '../src/api.js'
import { headTransferResult, reportHeadTransfer, clearHeadTransferResult } from '../src/head-transfer-result.js'

import { harness } from './helpers/head-transfer.js'

test('交接确认展示双方原账号、取消零写、六字段快照及防重复；原会话成为admin',async()=>{
  const h=harness();await h.start();assert.equal(h.model.transferable(),true)
  assert.equal(h.model.ask('transfer'),true);assert.equal(h.model.state.confirmation.actor.account_id,1)
  assert.equal(h.model.state.confirmation.target.verified_profile.platform_account,'Platform_2')
  h.model.cancel();assert.equal(h.writes().length,0)
  h.model.ask('transfer');const writing=h.model.confirm();assert.equal(await h.model.confirm(),false);assert.equal(await writing,true)
  assert.deepEqual(h.writes()[0],[transferPath,{method:'POST',body:{account_id:2,expected_head_version:1,expected_revocation_seq:0,expected_demotion_seq:0,expected_membership_status:'active',expected_management_role:'admin'}}])
  assert.equal(h.auth.state.account.role,'admin');assert.equal(h.auth.state.permissions.management,true);assert.equal(h.auth.state.identityNotice,'')
  assert.equal(h.model.state.target,null);assert.deepEqual(h.reports,[['saved',1]])
  assert.equal(h.model.ask('transfer'),false);assert.equal(h.writes().length,1);h.model.dispose()
})

for(const id of [1,4])test(`当前head本人或普通成员${id}不能打开交接确认`,async()=>{
  const h=harness();await h.start();await h.model.select(id);assert.equal(h.model.ask('transfer'),false);assert.equal(h.writes().length,0);h.model.dispose()
})

for(const code of ['HEAD_VERSION_CONFLICT','TARGET_STATE_CONFLICT','HEAD_TRANSFER_CONFLICT','DATABASE_BUSY','CSRF_INVALID','VALIDATION_ERROR'])test(`交接明确${code}准确反馈、重新核对后才可新确认`,async()=>{
  const h=harness();await h.start();h.model.ask('transfer');h.behavior((u,o)=>{if(o.method==='POST')throw new ApiError('本次未保存',code)})
  assert.equal(await h.model.confirm(),false);assert.equal(h.model.state.feedback,'error');assert.equal(h.model.state.message,'本次未保存')
  assert.equal(h.model.ask('transfer'),false);await h.model.refresh();assert.equal(h.model.ask('transfer'),true);assert.equal(h.writes().length,1);assert.equal(h.reports.length,0);h.model.dispose()
})

for(const committed of [false,true])test(`交接响应丢失，提交${committed}：先context再当前有权读取、不重放、不倒推经过`,async()=>{
  const h=harness();await h.start();h.model.ask('transfer');let readsAfterWrite=0,posted=false
  h.behavior((u,o)=>{if(o.method==='POST'){posted=true;if(committed)h.commit(2);throw new ApiError('丢响应','NETWORK_UNKNOWN')}if(posted&&u.startsWith(path))readsAfterWrite++})
  assert.equal(await h.model.confirm(),false);assert.equal(h.writes().length,1);assert.equal(readsAfterWrite,0)
  assert.ok(h.reports.every(r=>r[0]==='unknown'))
  if(committed){assert.equal(h.auth.state.permissions.head,false);await h.model.refresh();assert.equal(readsAfterWrite,0)}
  else{assert.equal(h.model.ask('transfer'),false);await h.model.refresh();assert.equal(h.model.ask('transfer'),true);assert.match(h.model.state.message,/不能据此确定/)}
  assert.equal(h.writes().length,1);h.model.dispose()
})

for(const invalid of ['version','target','previous','sequence'])test(`不接受畸形明确响应${invalid}作为成功`,async()=>{
  const h=harness();await h.start();h.model.ask('transfer');h.behavior((u,o)=>{if(o.method!=='POST')return
    const r=h.commit(2);if(invalid==='version')r.head.version=99;if(invalid==='target')r.target.role='admin';if(invalid==='previous')r.previous_head.account_id=3;if(invalid==='sequence')r.target.demotion_seq++
    return r})
  assert.equal(await h.model.confirm(),false);assert.ok(h.reports.every(r=>r[0]==='unknown'));assert.equal(h.writes().length,1);h.model.dispose()
})

test('结果提示只含本次原操作者的内存文字，可清除，不保存候选资料',()=>{
  reportHeadTransfer('saved',1);assert.equal(headTransferResult.accountId,1);assert.match(headTransferResult.message,/普通管理员/)
  reportHeadTransfer('unknown',1);assert.match(headTransferResult.message,/不能证明/);assert.deepEqual(Object.keys(headTransferResult).sort(),['accountId','kind','message'])
  clearHeadTransferResult();assert.equal(headTransferResult.message,'')
})
