"""Exercise checked-in examples and README output/API without installations."""

import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    cases = [('columns.json', [], 0), ('columns.json', ['--json'], 0),
             ('columns.json', ['--layout', 'columns', '--metric', 'cold_bytes', '--max-bytes', '64'], 0),
             ('columns.json', ['--layout', 'square', '--metric', 'cold_bytes', '--max-bytes', '64'], 1),
             ('columns.json', ['--layout', 'square', '--metric', 'first_touch_bytes', '--max-bytes', '32'], 0),
             ('edges.json', ['--json'], 0), ('empty.json', ['--json'], 0),
             ('empty.json', ['--layout', 'one', '--metric', 'cold_bytes', '--max-bytes', '0'], 0)]
    results = []
    for name, args, status in cases:
        p = subprocess.run([sys.executable, '-B', '-m', 'chunk_reuse', f'examples/{name}', *args],
                           cwd=ROOT, capture_output=True, text=True, timeout=15)
        assert p.returncode == status and not p.stderr, (name, p.returncode, p.stderr)
        results.append(p.stdout)
    readme = (ROOT / 'README.md').read_text()
    expected = re.search(r'```text\n(.*?)\n```', readme, re.S).group(1)
    assert results[0].rstrip('\n') == expected
    columns, edges, empty = [json.loads(results[i]) for i in (1, 5, 6)]
    assert columns['lowest_candidates'] == {'cold_bytes': ['columns'], 'first_touch_bytes': ['square', 'columns']}
    assert (edges['requested_bytes'], edges['layouts'][0]['cold_bytes'],
            edges['layouts'][0]['first_touch_bytes']) == (4, 64, 32)
    assert empty['layouts'][0]['cold_bytes'] == 0
    api = re.search(r'```python\n(.*?)\n```', readme, re.S).group(1)
    subprocess.run([sys.executable, '-B', '-c', api], cwd=ROOT, check=True, timeout=15)
    print('PASS: eight CLI examples, exact README output and README API')


if __name__ == '__main__':
    main()
