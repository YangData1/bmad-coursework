"""将修正后的回归断言运行于修前原字节模型；不回滚/覆盖当前产品文件。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import shutil

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
with TemporaryDirectory(prefix='review-isolated-end-before-model-',dir=ROOT/'.analysis') as temporary:
    folder=Path(temporary)
    vue=(ROOT/'frontend/node_modules/vue/index.mjs').as_uri()
    source=(OUT/'before/frontend/src/usage-registrations.js').read_text(encoding='utf-8')
    source=source.replace("from 'vue'",f"from '{vue}'").replace("from './api.js'",f"from '{(ROOT/'frontend/src/api.js').as_uri()}'")
    (folder/'usage.mjs').write_text(source,encoding='utf-8')
    test=(ROOT/'frontend/tests/end-registrations.test.js').read_text(encoding='utf-8')
    test=test.replace("from 'vue'",f"from '{vue}'")
    for name in ['api','auth']:
        test=test.replace(f"from '../src/{name}.js'",f"from '{(ROOT/f'frontend/src/{name}.js').as_uri()}'")
    test=test.replace("from '../src/usage-registrations.js'", "from './usage.mjs'")
    (folder/'regression.mjs').write_text(test,encoding='utf-8')
    result=subprocess.run([shutil.which('node'),'--test','--test-name-pattern','R24-01',str(folder/'regression.mjs')],cwd=ROOT)
    raise SystemExit(result.returncode)
