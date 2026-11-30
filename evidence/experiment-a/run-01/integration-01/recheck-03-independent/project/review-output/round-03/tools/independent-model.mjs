import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import { pathToFileURL } from 'node:url'
const root=process.cwd(), code=path.join(root,'runtime/round03/project'), out=path.join(root,'review-output/round-03')
const {createAuth}=await import(pathToFileURL(path.join(code,'frontend/src/auth.js')))
const {createProfile,profilesPath}=await import(pathToFileURL(path.join(code,'frontend/src/member-profile.js')))
const {ApiError}=await import(pathToFileURL(path.join(code,'frontend/src/api.js')))
const identity=(id=1)=>({account:{account_id:id},permissions:{management:true,shared:true}})
const member=id=>({account_id:id,login_name:'Fictional'+id,email:'fictional'+id+'@example.org',verified_profile:{platform_account:'FictionalPlatform'+id,research_group:'FictionalGroup'+id,version:id+1}})
const gate=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}}
const report={started_at:new Date().toISOString(),kind:'round-03 independent read-only model probes',cases:[],human_acceptance:null}
for(const phase of ['context','list','target'])for(const late of ['success','failure'])for(const change of ['suspend','logout','account','demoted','revoked','dispose']){
 const events=[],held=gate(),reached=gate();let armed=false,nextIdentity=identity()
 const auth=createAuth(async route=>{events.push(route);if(route!='/api/auth/context')return {};if(armed&&phase==='context'){reached.resolve();return held.promise}return structuredClone(nextIdentity)},()=>{})
 await auth.check()
 const model=createProfile(auth,async route=>{events.push(route);if(armed&&((phase==='list'&&route===profilesPath)||(phase==='target'&&route===profilesPath+'/3'))){reached.resolve();return held.promise}return route===profilesPath?{members:[member(2),member(3)]}:member(Number(route.split('/').at(-1)))})
 await model.load();await model.select(2);model.state.draft.research_group='unsubmitted confidential fictional draft';events.length=0;armed=true
 const reading=model.select(3);await reached.promise;armed=false
 if(change==='suspend')auth.suspend()
 else if(change==='logout')await auth.logout()
 else if(change==='dispose')model.dispose()
 else {nextIdentity=identity(change==='account'?9:1);if(change==='demoted')nextIdentity.permissions.management=false;if(change==='revoked'){nextIdentity.permissions={management:false,shared:false};nextIdentity.identity_notice='membership_revoked'}await auth.check()}
 assert.equal(model.state.target,null);assert.equal(model.state.binding,null);assert.equal(model.state.members.length,0);assert.equal(model.state.draft.research_group,'')
 const before=[...events]
 if(late==='failure')held.reject(new ApiError('fictional delayed response failure','NETWORK_UNKNOWN'))
 else held.resolve(phase==='context'?identity():phase==='list'?{members:[member(2),member(3)]}:member(3))
 assert.equal(await reading,false);assert.equal(model.state.target,null);assert.equal(model.state.binding,null);assert.equal(model.state.members.length,0);assert.equal(model.state.draft.research_group,'');assert.equal(model.state.error,'');assert.deepEqual(events,before);assert.equal(model.state.busy,false)
 report.cases.push({phase,late,change,passed:true,events,late_response_added_requests:false,target:null,binding:null,members:0,draft_empty:true});model.dispose()
}
report.result='passed';report.finished_at=new Date().toISOString();fs.writeFileSync(path.join(out,'independent-model-result.json'),JSON.stringify(report,null,2));console.log(JSON.stringify({result:report.result,read_only_probe_cases:report.cases.length,not_added_to_product_test_counts:true}))
