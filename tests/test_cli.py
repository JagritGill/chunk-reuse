import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CommandTests(unittest.TestCase):
    def run_cli(self, path, *args):
        return subprocess.run([sys.executable, '-B', '-m', 'chunk_reuse', str(path), *args],
                              cwd=ROOT, text=True, capture_output=True, timeout=15)

    def invalid(self, path, *args):
        p = self.run_cli(path, *args)
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertEqual(p.stdout, '')
        self.assertNotIn('Traceback', p.stderr)

    def test_real_entry_and_json(self):
        p = self.run_cli('examples/columns.json', '--json')
        self.assertEqual(p.returncode, 0, p.stderr)
        r = json.loads(p.stdout)
        self.assertEqual([x['cold_bytes'] for x in r['layouts']], [128, 64])
        self.assertEqual([x['first_touch_bytes'] for x in r['layouts']], [32, 32])
        self.assertEqual(p.stderr, '')

    def test_budget_inclusive_and_named(self):
        for layout, metric, budget, code in [('square', 'cold_bytes', '127', 1),
                                             ('square', 'cold_bytes', '128', 0),
                                             ('columns', 'cold_bytes', '64', 0),
                                             ('square', 'first_touch_bytes', '32', 0),
                                             ('square', 'first_touch_bytes', '31', 1)]:
            p = self.run_cli('examples/columns.json', '--json', '--layout', layout,
                             '--metric', metric, '--max-bytes', budget)
            self.assertEqual(p.returncode, code, p.stderr)
            self.assertEqual(json.loads(p.stdout)['requested_bytes'], 32)
            self.assertEqual(p.stderr, '')

    def test_argument_failures(self):
        for args in [('--layout', 'square'), ('--max-bytes', '32'), ('--j',), ('--unknown',),
                     ('--layout', 'missing', '--metric', 'cold_bytes', '--max-bytes', '1'),
                     ('--layout', 'square', '--metric', 'wrong', '--max-bytes', '1')]:
            self.invalid('examples/columns.json', *args)
        for value in ['-1', '1.0', '1e3', '+1', '9' * 41]:
            self.invalid('examples/columns.json', '--layout', 'square',
                         '--metric', 'cold_bytes', '--max-bytes', value)

    def test_parser_rejections(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'model.json'
            for raw in [b'{', b'1' * 5000, b'[' * 2000 + b']' * 2000,
                        b'\xff', b'\xef\xbb\xbf{}', b'{"a":1,"a":2}', b'NaN',
                        b'Infinity', b'1e9999', b'[]', b'null', b'{"shape":[1,1]}']:
                p.write_bytes(raw)
                self.invalid(p)

    def test_byte_boundary(self):
        raw = (ROOT / 'examples/empty.json').read_bytes()
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'model.json'
            p.write_bytes(raw + b' ' * (65536 - len(raw)))
            self.assertEqual(self.run_cli(p).returncode, 0)
            p.write_bytes(p.read_bytes() + b' ')
            self.invalid(p)

    def test_regular_file_requirement(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            self.invalid(base)
            self.invalid(base / 'missing')
            link = base / 'link'
            link.symlink_to(ROOT / 'examples/empty.json')
            self.invalid(link)
            fifo = base / 'fifo'
            os.mkfifo(fifo)
            self.invalid(fifo)


if __name__ == '__main__':
    unittest.main()
