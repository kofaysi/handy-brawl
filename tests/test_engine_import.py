"""
The engine must be importable from anywhere (REPL, python -c, another script) and must not need
colorama, which only the terminal display uses.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _run_isolated(code):
    # -I: no user site, no PYTHONPATH, no script directory on sys.path
    return subprocess.run([sys.executable, '-I', '-c', f'import sys; sys.path.insert(0, {ROOT!r}); {code}'],
                          capture_output=True, text=True, cwd=ROOT, timeout=60)


def test_engine_imports_in_isolation():
    proc = _run_isolated('import handybrawl')
    assert proc.returncode == 0, proc.stderr


def test_engine_does_not_need_colorama():
    proc = _run_isolated("import handybrawl; print('colorama' in sys.modules)")
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == 'False'
