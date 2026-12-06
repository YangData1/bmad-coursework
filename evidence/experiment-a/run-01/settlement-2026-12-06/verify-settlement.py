"""Verify settlement records and protected history; no product tests or Git writes."""
from pathlib import Path
from datetime import datetime
import csv
import hashlib
import json
import re
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
FINAL = ROOT / 'evidence/recording-preparation/2026-12-06-content-final'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def git(*args):
    return subprocess.check_output(['git', '--no-optional-locks', '-c', 'core.autocrlf=false',
                                    *args], cwd=ROOT)


def raw_records(path):
    raw = path.read_bytes()
    text = raw.decode('utf-8-sig')
    lines = text.splitlines(keepends=True)
    reader = csv.reader(lines)
    header = next(reader)
    end = reader.line_num
    result = {}
    for values in reader:
        first, end = end, reader.line_num
        row = dict(zip(header, values))
        result[row['story_id']] = (row, ''.join(lines[first:end]).encode('utf-8'))
    return raw.startswith(b'\xef\xbb\xbf'), header, result


def main():
    base = load(OUT / 'baseline.json')
    mismatch = [n for n, h in base['protected'].items() if sha(ROOT / n) != h]
    assert not mismatch, mismatch
    assert git('rev-parse', 'HEAD').decode().strip() == base['head']
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    index = index if index.is_absolute() else ROOT / index
    assert sha(index) == base['index_sha256']
    assert not git('diff', '--cached', '--name-only')
    decision = load(OUT / 'decision.json')
    result = load(OUT / 'results.json')
    audit = load(OUT / 'rework-evidence-audit.json')
    assert result['common_actual_cutoff'] == decision['actual_common_cutoff'] == '2026-12-06T17:05:02+08:00'
    assert decision['early_by_seconds'] == 96661
    assert decision['seven_days_completed'] is False
    assert all(c['post_done_rework_story_count'] is None for c in result['conditions'].values())
    assert audit['full_rework_observation_coverage'] is False
    assert len(audit['accepted_134_files_match_commit']) == 134
    assert len(audit['post_adoption_commits_checked']) == 12
    assert audit['issue_rows_checked'] == 70
    assert result['conditions']['X']['first_review_passed_numerator'] == 1
    assert result['conditions']['Y']['first_review_passed_numerator'] == 0
    assert result['conditions']['Y']['PC_event_rule_pairs_at_first_review'] == 1
    assert result['conditions']['Y']['PC_event_rule_pairs_cumulative_original_experiment'] == 2
    old_bom, old_head, old = raw_records(OUT / 'before/evidence/metrics.csv')
    new_bom, new_head, new = raw_records(ROOT / 'evidence/metrics.csv')
    assert old_bom == new_bom and old_head == new_head and len(new) == len(old) == 20
    for sid in old:
        if sid not in ['1.7', '2.1']:
            assert new[sid][1] == old[sid][1], sid
            continue
        for key in old_head:
            if key not in ['rework_observed_until', 'evidence_paths', 'notes']:
                assert new[sid][0][key] == old[sid][0][key], (sid, key)
        assert new[sid][0]['post_done_rework'] == ''
        assert new[sid][0]['rework_observed_until'] == result['common_actual_cutoff']
        assert new[sid][0]['notes'].startswith(old[sid][0]['notes'])
    old_decision = (OUT / 'before/decision-log.md').read_bytes()
    new_decision = (ROOT / 'decision-log.md').read_bytes()
    assert new_decision.startswith(old_decision)
    ids = re.findall(rb'^## D-(\d+)\b', new_decision, re.M)
    assert ids[-1] == b'224' and len(ids) == len(set(ids))
    reviewed = load(ROOT / 'evidence/reviews/course-demo/round-02/reviewed-delivery-manifest.json')
    for n, h in (reviewed['build_inputs'] | reviewed['build_files']).items():
        assert sha(ROOT / n) == h, n
    scenes = load(FINAL / 'scenes-content-final.json')
    assert scenes['experiment_settled'] and not scenes['audio_generated'] and not scenes['video_recorded']
    assert scenes['actual_duration_seconds'] is None
    assert scenes['actual_cutoff'] == result['common_actual_cutoff']
    assert len(scenes['scenes']) == 12
    srt = (FINAL / 'subtitles-content-final-TIMING-DRAFT.srt').read_text(encoding='utf-8')
    plain = ''
    for item in srt.strip().split('\n\n'):
        lines = item.splitlines()
        assert len(lines) in [3, 4]
        assert all(len(line) <= 22 for line in lines[2:])
        for stamp in lines[1].split(' --> '):
            datetime.strptime(stamp, '%H:%M:%S,%f')
        plain += ''.join(lines[2:])
    assert plain == ''.join(s['voice'] for s in scenes['scenes'])
    for s in scenes['scenes']:
        assert (FINAL / 'voice-text' / (s['id'] + '.txt')).read_text(encoding='utf-8').strip() == s['voice']
    docs = [OUT / 'report.md', OUT / 'README.md', FINAL / 'README.md',
            FINAL / 'storyboard-content-final.md']
    links_missing = []
    future = {OUT / 'verification.json', OUT / 'manifest.json'}
    for p in docs:
        text = re.sub(r'^```[^\n]*\n.*?^```\s*$', '', p.read_text(encoding='utf-8-sig'), flags=re.M | re.S)
        for link in re.findall(r'\]\(([^)]+)\)', text):
            target = link.split('#', 1)[0].strip('<>')
            if not target or '://' in target:
                continue
            path = (p.parent / target).resolve()
            if path not in future and not path.exists():
                links_missing.append({'file': p.relative_to(ROOT).as_posix(), 'link': link})
    assert not links_missing, links_missing
    summary = {'passed': True, 'scope': '同聊天文档/指标/原件核对，非新独立评审',
               'actual_common_cutoff': result['common_actual_cutoff'],
               'protected_files_checked': len(base['protected']), 'protected_changes': mismatch,
               'original_XY_deliveries_reviews_repairs_and_acceptance_unchanged': True,
               'old_429_candidate_snapshot_unchanged_but_now_historical': True,
               'metrics_other_18_raw_rows_unchanged': True, 'metrics_BOM_preserved': True,
               'metrics_XY_only_cutoff_notes_evidence_changed': True,
               'post_done_rework_not_filled_zero': True, 'decision_log_old_prefix_preserved': True,
               'build_inputs_matched': len(reviewed['build_inputs']),
               'build_files_matched': len(reviewed['build_files']),
               'voice_scene_count': 12, 'caption_count': len(srt.strip().split('\n\n')),
               'caption_text_matches_voice': True, 'caption_actual_timing_verified': False,
               'broken_links': links_missing, 'experiment_settled': True,
               'settlement_contains_missing_measurements': True,
               'product_tests_rerun': False, 'services_started': False,
               'audio_video_generated': False, 'stage_commit_push': False,
               'head_unchanged': True, 'index_unchanged': True,
               'course_complete': False, 'O26': 'open/root-cause-unknown'}
    out = OUT / 'verification.json'
    if out.exists():
        assert load(out) == summary, '验证摘要发生变化，请另出批次'
    else:
        out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    manifest_path = OUT / 'manifest.json'
    if manifest_path.exists():
        manifest = load(manifest_path)
        for e in manifest['files']:
            assert sha(ROOT / e['path']) == e['sha256'], e['path']
    else:
        files = {p for folder in [OUT, FINAL] for p in folder.rglob('*') if p.is_file()}
        files |= {ROOT / n for n in base['allowed_current_updates']}
        entries = [{'path': p.relative_to(ROOT).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)}
                   for p in sorted(files) if p != manifest_path]
        manifest = {'head': base['head'], 'scope': '本次实验结算和文稿内容定稿，非全项目Git清单',
                    'self_hash_excluded': True, 'files': entries}
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({k: summary[k] for k in ['passed', 'actual_common_cutoff', 'protected_files_checked',
          'experiment_settled', 'post_done_rework_not_filled_zero', 'caption_count', 'index_unchanged']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
