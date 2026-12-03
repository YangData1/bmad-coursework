"""将项目现有公共隔离插件用于评审目录内的补充测试。"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / 'backend'), str(ROOT / 'backend/tests')]
import conftest
import pytest

raise SystemExit(pytest.main([str(Path(__file__).with_name('test_lock_wait.py')), '-v', '-s'], plugins=[conftest]))
