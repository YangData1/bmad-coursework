"""仅接续记录器在唯一会话行定位失败后尚未执行的部分。"""
import ast
from pathlib import Path

path=Path(__file__).with_name('record_recheck.py')
source=path.read_text(encoding='utf-8')
module=ast.parse(source)
context={'__file__':str(path),'__name__':'__review_record_continuation__'}
names={'ROOT','OUT','PREFIX','audit','delpath','delivery','now','env','allowed','spec_path'}
for node in module.body:
    if isinstance(node,(ast.Import,ast.ImportFrom,ast.FunctionDef)) or isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in names for t in node.targets):
        exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),context)
continuation=source[source.index('# 终检：'):]
exec(compile(continuation,str(path),'exec'),context)
