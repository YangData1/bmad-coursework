"""先验证当前候选源码的虚构完整库恢复，保留每个实际命令。"""
from batch import *

source=safe(SCRATCH/'restore-source')
python=Path(sys.executable)
worker=OUT/'system_worker.py'
run('restore-configure-01',[python,'-B','backend/manage.py','configure-local'],source)
run('restore-init-01',[python,'-B','backend/manage.py','init-db'],source)
run('restore-register-01',[python,'-B',worker,'register',source,OUT/'restore-register.json'],source)
run('restore-bootstrap-01',[python,'-B','backend/manage.py','bootstrap-head','--mode','bootstrap','--login','System_Head'],source,
    input_text='1\nSystemPlatform0\nSystemGroup0\nFictional isolated system validation\ny\n')
run('restore-lifecycle-01',[python,'-B',worker,'lifecycle',source,OUT/'restore-lifecycle.json'],source)
run('restore-full-01',[python,'-B',worker,'restore',source,OUT/'restore-full.json'],source)
before=digest(source/'instance/app.sqlite3')
run('restore-bootstrap-refused-01',[python,'-B','backend/manage.py','bootstrap-head','--mode','bootstrap','--login','System_Head'],source,expected=1)
assert digest(source/'instance/app.sqlite3')==before
print('Full backup/other-path restore and existing-head refusal passed; startup/restart next.')
