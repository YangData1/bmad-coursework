"""2.5影响回归：顺序复用原创建/共享/结束Edge脚本，每项新虚构库，不复制历史证据。"""
import argparse
import json
from pathlib import Path
from verify_usage_registration_runtime import verify as create_verify
from verify_shared_server_plans_runtime import verify as shared_verify
from verify_end_registration_runtime import verify as end_verify


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--output', type=Path, required=True)
    output = p.parse_args().output.resolve(); output.mkdir(parents=True, exist_ok=False)
    results = []
    for label, verify in [('create', create_verify), ('shared', shared_verify), ('end', end_verify)]:
        verify(output/label)
        results.append(dict(scope=label, passed=True, evidence=f'{label}/results.json'))
        (output/'results.json').write_text(json.dumps(dict(completed=results, human_acceptance=None,
            independent_review=False, real_mail_attempts=0, autodl_operations=0), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('2.5受影响创建/共享/结束：原Edge脚本两模式及各自重启全部通过。')


if __name__ == '__main__': main()
