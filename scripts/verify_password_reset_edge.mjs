// 复用原生CDP的稳定Edge工具；只连接新建虚构隔离副本。
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { pathToFileURL } from 'node:url'
const [base, output, workspace] = process.argv.slice(2)
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base) || !process.env.REVIEW_TEST_PASSWORD || !process.env.PASSWORD_RESET_TEST_NEW_PASSWORD ||
    !path.resolve(workspace).startsWith(path.join(process.cwd(), '.analysis', 'review-isolated-'))) throw new Error('仅允许虚构隔离前置')
const source = await readFile('scripts/verify_auth_edge.mjs', 'utf8')
const helper = 'const originalPassword=globalThis.process.env.REVIEW_TEST_PASSWORD;const newPassword=globalThis.process.env.PASSWORD_RESET_TEST_NEW_PASSWORD;\n' + source.split(/let a,b\r?\n/)[0]
  .replaceAll('edge-auth-', 'edge-password-reset-').replace("text:'FictionalAuth_甲'", 'text:originalPassword')
const generated = path.resolve('.analysis', `password-reset-edge-${Date.now()}.mjs`)
await writeFile(generated, helper + '\n' + await readFile('scripts/password-reset-edge-probe.mjs', 'utf8'), 'utf8')
await import(pathToFileURL(generated).href)
