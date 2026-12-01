from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.check_release import FILES, check

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def fixture(self, destination):
        for name in FILES:
            p = destination / name
            p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, p)
            p.chmod(0o644)

    def test_real_inventory(self):
        self.assertEqual(check(ROOT)['files'], len(FILES))

    def test_missing_extra_link_and_mode(self):
        changes = [lambda p: (p / 'README.md').unlink(),
                   lambda p: (p / 'surprise.txt').write_text('extra'),
                   lambda p: (p / 'README.md').write_text('[broken](missing.md)'),
                   lambda p: (p / 'README.md').chmod(0o755)]
        for change in changes:
            with tempfile.TemporaryDirectory() as temp:
                p = Path(temp)
                self.fixture(p)
                change(p)
                with self.assertRaises(ValueError):
                    check(p)

    def test_sensitive_patterns_and_symlinks(self):
        samples = ['AK' + 'IA' + 'A' * 16, 'gh' + 'p_' + 'a' * 30,
                   '/' + 'Users' + '/synthetic/data',
                   '-----BEGIN ' + 'PRIVATE KEY-----']
        for text in samples:
            with tempfile.TemporaryDirectory() as temp:
                p = Path(temp)
                self.fixture(p)
                (p / 'README.md').write_text(text)
                with self.assertRaises(ValueError):
                    check(p)
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)
            self.fixture(p)
            (p / 'README.md').unlink()
            (p / 'README.md').symlink_to(p / 'NOTICE.md')
            with self.assertRaises(ValueError):
                check(p)


if __name__ == '__main__':
    unittest.main()
