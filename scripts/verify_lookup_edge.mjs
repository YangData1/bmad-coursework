// 复用已交付的原生CDP/稳定Edge工具，无新依赖；实际工作仅连接隔离副本。
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { pathToFileURL } from 'node:url'
const [base, output, workspace, python] = process.argv.slice(2)
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base) || !process.env.REVIEW_TEST_PASSWORD || !python || !path.resolve(workspace).startsWith(path.join(process.cwd(),'.analysis','review-isolated-'))) throw new Error('仅允许隔离前置')
const source = await readFile('scripts/verify_auth_edge.mjs','utf8')
const helper = 'const lookupPassword=globalThis.process.env.REVIEW_TEST_PASSWORD;\n' + source.split(/let a,b\r?\n/)[0].replaceAll('edge-auth-','edge-lookup-').replace("text:'FictionalAuth_甲'",'text:lookupPassword')
const generated=path.resolve('.analysis',`lookup-edge-${Date.now()}.mjs`)
await writeFile(generated,helper+'\n'+await readFile('scripts/lookup-edge-probe.mjs','utf8'),'utf8')
await import(pathToFileURL(generated).href)
