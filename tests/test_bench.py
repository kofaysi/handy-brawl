"""Guards for bench.py, the stopwatch with a behaviour digest."""
import json

import bench


def test_factor_text():
    assert bench.factor_text(1.0, 2.0) == '2.00x faster'
    assert bench.factor_text(2.0, 1.0) == '2.00x slower'
    assert bench.factor_text(1.0, 1.02) == 'same (within 3 %)'


def test_digest_is_stable_and_sensitive():
    a = [{'start': '1A6A', 'turns': 5}]
    b = [{'turns': 5, 'start': '1A6A'}]
    c = [{'start': '1A6A', 'turns': 6}]
    assert bench.digest(a) == bench.digest(b)
    assert bench.digest(a) != bench.digest(c)


def test_bench_writes_a_result_file(tmp_path):
    code = bench.main(['--label', 't', '--repeat', '1', '--only', 'simulate20', '--out-dir', str(tmp_path)])
    assert code == 0
    with open(tmp_path / 'bench-t.json', encoding='utf-8') as f:
        data = json.load(f)
    result = data['workloads']['simulate20']
    assert {'seconds', 'digest'} <= set(result)
    assert 'commit' in data
