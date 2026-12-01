"""Strict inventory and heuristic source/link checks; not a privacy guarantee."""

import ast
import os
from pathlib import Path
import re
import stat

FILES = set('''
.github/workflows/verify.yml .gitignore AGENTS.md LICENSE NOTICE.md README.md
docs/architecture.md docs/related-work.md
examples/columns.json examples/edges.json examples/empty.json
chunk_reuse/__init__.py chunk_reuse/__main__.py chunk_reuse/core.py
chunk_reuse/input.py chunk_reuse/report.py
scripts/check_examples.py scripts/check_release.py
tests/test_cli.py tests/test_core.py tests/test_release.py
'''.split())
PATTERNS = [r'AKIA[0-9A-Z]{16}', r'gh[pousr]_[A-Za-z0-9]{20,}',
            r'-----BEGIN [A-Z ]*PRIVATE' + r' KEY-----', r'/(?:Users|home)/[A-Za-z0-9_.-]+/',
            r'(?i)\b(?:password|api_key|client_secret)\s*=\s*[\x22\x27][^\x22\x27]{8,}']


def check(root):
    root = Path(root).resolve()
    actual = set()
    for current, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if d not in {'.git', '__pycache__'}]
        for d in dirs:
            if (Path(current) / d).is_symlink():
                raise ValueError('symlink directory in release')
        for name in files:
            actual.add((Path(current) / name).relative_to(root).as_posix())
    if actual != FILES:
        raise ValueError(f'inventory mismatch: missing={sorted(FILES - actual)} extra={sorted(actual - FILES)}')
    links = syntax = 0
    for name in sorted(FILES):
        p = root / name
        info = p.lstat()
        if not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o644:
            raise ValueError(f'unsupported file type or mode: {name}')
        if info.st_size > 65536:
            raise ValueError(f'oversized release file: {name}')
        text = p.read_text(encoding='utf-8')
        if any(re.search(pattern, text) for pattern in PATTERNS):
            raise ValueError(f'sensitive-pattern match: {name}')
        if name.endswith('.py'):
            ast.parse(text, filename=name)
            syntax += 1
        if name.endswith('.md'):
            for target in re.findall(r'\]\(([^)]+)\)', text):
                if target.startswith(('https://', 'http://', '#')):
                    continue
                local = (p.parent / target.split('#', 1)[0]).resolve()
                if not local.is_relative_to(root) or not local.is_file():
                    raise ValueError(f'broken/escaping local link: {name}')
                links += 1
    return {'files': len(FILES), 'local_links': links, 'python_syntax_files': syntax}


if __name__ == '__main__':
    print('PASS:', check(Path(__file__).resolve().parents[1]))
