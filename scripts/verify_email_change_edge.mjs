// 复用已验证的原生CDP工具；本次独立稳定Edge配置，仅连接虚构隔离副本。
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { pathToFileURL } from 'node:url'
const [base, output, workspace] = process.argv.slice(2)
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base) || !process.env.REVIEW_TEST_PASSWORD ||
  !path.resolve(workspace).startsWith(path.join(process.cwd(), '.analysis', 'review-isolated-'))) throw new Error('仅允许虚构隔离前置')
const source = await readFile('scripts/verify_auth_edge.mjs', 'utf8')
const helper = 'const emailChangePassword=globalThis.process.env.REVIEW_TEST_PASSWORD;\n' + source.split(/let a,b\r?\n/)[0]
  .replaceAll('edge-auth-', 'edge-email-change-').replace("text:'FictionalAuth_甲'", 'text:emailChangePassword')
const generated = path.resolve('.analysis', `email-change-edge-${Date.now()}.mjs`)
await writeFile(generated, helper + '\n' + await readFile('scripts/email-change-edge-probe.mjs', 'utf8'), 'utf8')
await import(pathToFileURL(generated).href)
