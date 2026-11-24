// 复用现有原生CDP工具；独立稳定Edge配置，仅连接本故事隔离副本。
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { pathToFileURL } from 'node:url'
const [base, output, workspace, python] = process.argv.slice(2)
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base) || !process.env.REVIEW_TEST_PASSWORD || !python ||
  !path.resolve(workspace).startsWith(path.join(process.cwd(),'.analysis','review-isolated-'))) throw new Error('仅允许虚构隔离前置')
const source=await readFile('scripts/verify_auth_edge.mjs','utf8')
const helper='const revocationPassword=globalThis.process.env.REVIEW_TEST_PASSWORD;\n'+source.split(/let a,b\r?\n/)[0]
  .replaceAll('edge-auth-','edge-revocation-').replace("text:'FictionalAuth_甲'",'text:revocationPassword')
const generated=path.resolve('.analysis',`revocation-edge-${Date.now()}.mjs`)
await writeFile(generated,helper+'\n'+await readFile('scripts/revocation-edge-probe.mjs','utf8'),'utf8')
await import(pathToFileURL(generated).href)
