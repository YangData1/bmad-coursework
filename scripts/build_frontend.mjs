// 构建前后核对输入，只有成功且输入未变化才生成来源/产物关联记录。
import { createHash } from 'node:crypto'
import { lstat, readdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const marker = 'frontend/dist/course-build.json'
async function files(folder, optional = false) {
  let entries
  try { entries = await readdir(path.join(root, folder), { withFileTypes: true }) }
  catch (e) { if (optional && e.code === 'ENOENT') return []; throw e }
  const result = []
  for (const entry of entries.sort((a, b) => a.name < b.name ? -1 : a.name > b.name ? 1 : 0)) {
    const name = folder + '/' + entry.name
    if (entry.isSymbolicLink()) throw new Error('构建输入/产物不能为符号链接或联接')
    if (entry.isDirectory()) result.push(...await files(name))
    else if (entry.isFile() && name !== marker) result.push(name)
  }
  return result
}
async function hashes(names) {
  const result = {}
  for (const name of names.sort()) {
    if ((await lstat(path.join(root, name))).isSymbolicLink()) throw new Error('拒绝链接构建输入')
    result[name] = createHash('sha256').update(await readFile(path.join(root, name))).digest('hex')
  }
  return result
}
async function inputs() {
  return hashes(['frontend/index.html', 'frontend/package.json', 'frontend/package-lock.json',
    'frontend/vite.config.js', 'scripts/build_frontend.mjs', ...await files('frontend/src'), ...await files('frontend/public', true)])
}
try {
  const before = await inputs()
  const result = spawnSync(process.execPath, [path.join(root, 'frontend/node_modules/vite/bin/vite.js'), 'build'],
    { cwd: path.join(root, 'frontend'), stdio: 'inherit', windowsHide: true })
  if (result.error || result.status !== 0) throw new Error('Vite构建未成功；请检查上方错误后重新构建')
  const after = await inputs()
  if (JSON.stringify(before) !== JSON.stringify(after)) throw new Error('构建期间源码发生变化；请停止修改后重新构建')
  const outputs = await hashes(await files('frontend/dist'))
  if (!outputs['frontend/dist/index.html']) throw new Error('缺少构建入口')
  await writeFile(path.join(root, marker), JSON.stringify({ kind: 'course-frontend-build', version: 1,
    inputs: after, outputs }, null, 2) + '\n', 'utf8')
  process.stdout.write('前端构建输入与产物指纹已关联。\n')
} catch (error) {
  process.stderr.write('前端构建失败：' + error.message + '\n请修正后执行 npm.cmd --prefix frontend run build。\n')
  process.exitCode = 1
}
