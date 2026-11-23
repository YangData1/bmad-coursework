// 从已交付Edge CDP工具复用连接/键盘函数；派生文件只在.analysis，证据不复制历史源码。
import { readFile, writeFile, mkdir } from 'node:fs/promises'
import path from 'node:path'
import { pathToFileURL } from 'node:url'
const [base, output, workspace, python] = process.argv.slice(2)
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base) || !process.env.REVIEW_TEST_PASSWORD || !workspace || !python) throw new Error('仅支持隔离前置')
const root = process.cwd()
if (!path.resolve(workspace).startsWith(path.join(root, '.analysis', 'review-isolated-'))) throw new Error('隔离目录不符')
await mkdir(path.join(root,'.analysis'), {recursive:true})
const source = await readFile('scripts/verify_auth_edge.mjs','utf8')
const helper = 'const reviewPassword=globalThis.process.env.REVIEW_TEST_PASSWORD;\n' + source.split(/let a,b\r?\n/)[0].replaceAll('edge-auth-','edge-review-').replace("text:'FictionalAuth_甲'",'text:reviewPassword')
const generated = path.join(root,'.analysis',`review-edge-${Date.now()}.mjs`)
await writeFile(generated, helper + '\n' + await readFile('scripts/review-edge-probe.mjs','utf8'),'utf8')
await import(pathToFileURL(generated).href)
