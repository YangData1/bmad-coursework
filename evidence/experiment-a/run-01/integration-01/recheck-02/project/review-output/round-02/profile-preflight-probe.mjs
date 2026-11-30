import {createAuth} from '../frontend/src/auth.js'
import {createProfile,profilesPath} from '../frontend/src/member-profile.js'
import {ApiError} from '../frontend/src/api.js'
import fs from 'node:fs'
const events=[]
const identity={account:{account_id:1},permissions:{management:true,shared:true}}
let failContext=false, failBusiness=false
const auth=createAuth(async()=>{events.push('context');if(failContext)throw new ApiError('身份核实故障','NETWORK_UNKNOWN');return structuredClone(identity)},()=>{})
await auth.check()
const member=id=>({account_id:id,login_name:'明确虚构成员'+id,email:'fictional'+id+'@example.org',verified_profile:{platform_account:'P'+id,research_group:'明确虚构组',version:1}})
const model=createProfile(auth,async(path)=>{events.push(path);if(failBusiness)throw new ApiError('资料读取故障','NETWORK_UNKNOWN');return path===profilesPath?{members:[member(2),member(3)]}:member(Number(path.split('/').at(-1)))})
await model.load();await model.select(2)
failContext=true;failBusiness=true;events.length=0
const result=await model.select(3)
const actual={result,events:[...events],auth_status:auth.state.status,list_count:model.state.members.length,target:model.state.target,feedback:model.state.error}
const report={fictional:true,kind:'round-02-original-probe-rerun-independence-reserved',expected:'select先context；context失败不发目标GET，清管理内容并显示身份核实重试',actual,contract_met:events[0]==='context'&&model.state.members.length===0}
fs.writeFileSync(new URL('./profile-preflight-probe.json',import.meta.url),JSON.stringify(report,null,2))
console.log(JSON.stringify(report))
model.dispose()
if(!report.contract_met)process.exitCode=1
