"""Write the two lists of files again after a change to the skill: skills/piano-paraphrase/MANIFEST.sha256, which its
doctor checks, and the files of music-skill-plugin.json, which music-skill checks when it installs the plugin.

    python tools/manifest.py            writes both
    python tools/manifest.py --check    writes nothing; says what is not current, with exit code 1
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / 'skills' / 'piano-paraphrase'
MANIFEST = SKILL / 'MANIFEST.sha256'
PLUGIN = ROOT / 'music-skill-plugin.json'


def sha256(path):
    """Of the file as the repository holds it: a text with LF line ends, whatever this checkout gave it."""
    data = path.read_bytes()
    if b'\0' not in data:
        data = data.replace(b'\r\n', b'\n')
    return hashlib.sha256(data).hexdigest()


def skill_files():
    """Every file of the skill but its own list and what Python leaves beside its modules."""
    found = (p for p in SKILL.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p != MANIFEST)
    return sorted(found, key=lambda p: p.relative_to(SKILL).as_posix())


def current():
    """{path: the text it should hold} of the two lists."""
    lines = ''.join(f'{sha256(p)}  {p.relative_to(SKILL).as_posix()}\n' for p in skill_files())
    plugin = json.loads(PLUGIN.read_text(encoding='utf-8'))
    files = [ROOT / 'LICENSE', ROOT / plugin['entry'], *skill_files()]
    sums = {p.relative_to(ROOT).as_posix(): sha256(p) for p in files}
    sums[MANIFEST.relative_to(ROOT).as_posix()] = hashlib.sha256(lines.encode('utf-8')).hexdigest()
    plugin['files'] = dict(sorted(sums.items()))
    return {MANIFEST: lines, PLUGIN: json.dumps(plugin, indent=2, ensure_ascii=False) + '\n'}


def main(argv):
    if argv not in ([], ['--check']):
        print(__doc__)
        return 2
    old = []
    for path, text in current().items():
        if path.is_file() and path.read_text(encoding='utf-8') == text:
            continue
        old.append(path.relative_to(ROOT).as_posix())
        if not argv:
            path.write_text(text, encoding='utf-8', newline='\n')
    if argv and old:
        print(f'not current: {", ".join(old)}; run python tools/manifest.py')
        return 1
    print(f'written: {", ".join(old)}' if old else 'both lists are current')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
