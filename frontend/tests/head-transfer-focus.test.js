import test from 'node:test'
import assert from 'node:assert/strict'
import { beginHeadTransferFocus, focusHeadTransferResult, reportHeadTransfer, clearHeadTransferResult } from '../src/head-transfer-result.js'

function page() {
  const doc=new EventTarget(),win=new EventTarget(),origin={id:'confirm-appointment'},body={},target={isConnected:true,focus(){doc.activeElement=target}}
  Object.assign(doc,{activeElement:origin,body,documentElement:{},getElementById:()=>target})
  return {doc,win,origin,target,leave(){doc.activeElement=body}}
}
test('当前确认关闭后焦点移交许可P09结果控件，消费一次',()=>{
  clearHeadTransferResult();const p=page();beginHeadTransferFocus(p.doc,p.win,1);reportHeadTransfer('saved',1);p.leave()
  assert.equal(focusHeadTransferResult(1),true);assert.equal(p.doc.activeElement,p.target);assert.equal(focusHeadTransferResult(1),false);clearHeadTransferResult()
})
for(const [owner,name] of [['doc','keydown'],['doc','pointerdown'],['doc','visibilitychange'],['win','focus'],['win','pagehide'],['win','pageshow']])test(`确认等待期间${name}取消目的页自动焦点`,()=>{
  clearHeadTransferResult();const p=page();beginHeadTransferFocus(p.doc,p.win,1);p[owner].dispatchEvent(new Event(name));reportHeadTransfer('unknown',1);p.leave()
  assert.equal(focusHeadTransferResult(1),false);assert.notEqual(p.doc.activeElement,p.target);clearHeadTransferResult()
})
test('用户已经显式聚焦其他新控件时不移动焦点',()=>{
  clearHeadTransferResult();const p=page();beginHeadTransferFocus(p.doc,p.win,1);reportHeadTransfer('saved',1);const other={id:'new-action'};p.doc.activeElement=other
  assert.equal(focusHeadTransferResult(1),false);assert.equal(p.doc.activeElement,other);clearHeadTransferResult()
})
test('旧确认finally不能取消新确认的目的页焦点',()=>{
  clearHeadTransferResult();const p=page(),old=beginHeadTransferFocus(p.doc,p.win,1);beginHeadTransferFocus(p.doc,p.win,1);old.cancel();reportHeadTransfer('saved',1);p.leave()
  assert.equal(focusHeadTransferResult(1),true);clearHeadTransferResult()
})
test('换账号、目标已卸载或清除结果均不聚焦',()=>{
  for(const kind of ['owner','unmounted','cleared']){
    clearHeadTransferResult();const p=page();beginHeadTransferFocus(p.doc,p.win,1);reportHeadTransfer('saved',1);p.leave()
    if(kind==='unmounted')p.target.isConnected=false;if(kind==='cleared')clearHeadTransferResult()
    assert.equal(focusHeadTransferResult(kind==='owner'?2:1),false)
  }
  clearHeadTransferResult()
})
