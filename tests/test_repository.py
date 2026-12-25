"""The repository as a package: the skill's format, the manifests, the links and languages of its documents, and what its
files may hold."""

import ast
import collections
import io
import json
import re
import subprocess
import sys
import tokenize
import unicodedata
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers import PIANO, ROOT, SKILL, run

LANGUAGES = ('', '.zh-TW', '.zh-CN', '.ja', '.ko', '.de', '.es', '.fr', '.pt-BR')
TEXT = ('.py', '.md', '.json', '.txt', '.yaml', '.yml', '.toml', '.svg', '.musicxml', '.sha256', '')
MADE_BY_TOOLS = {'.git', '__pycache__', '.pytest_cache', '.ruff_cache', '.venv'}
PERSONAL = [
    re.compile(p)
    for p in (
        r'(?<![A-Za-z])[A-Za-z]:[\\/](?!/)',
        r'[\\/]Users[\\/]',
        r'[\\/]home[\\/]\w',
        r'\bsk-[A-Za-z0-9_-]{16,}',
        r'\bgh[pos]_[A-Za-z0-9]{20,}',
        r'[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b',
        r'(?i)api[_-]?key\s*[:=]\s*[\'"]?\w{12,}',
    )
]


def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def repository_files():
    """The repository's own files: git's list in a checkout; every file in an unpacked archive, but those in a folder a
    tool made."""
    try:
        words = ['git', 'ls-files', '-z']
        listed = subprocess.run(words, cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8')
        files = [ROOT / f for f in listed.split('\0') if f]
    except (OSError, subprocess.CalledProcessError):
        files = []
    files = files or [p for p in ROOT.rglob('*') if not MADE_BY_TOOLS & set(p.relative_to(ROOT).parts)]
    return [p for p in files if p.is_file()]


def texts():
    for path in repository_files():
        if path.suffix in TEXT:
            yield path, path.read_text(encoding='utf-8')


def readme(language):
    return ROOT / f'README{language}.md'


def frontmatter():
    """SKILL.md's text and fields. Every value is a quoted string, which every YAML reader takes the same way."""
    text = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
    head = re.match(r'---\n(.*?)\n---\n', text, re.S).group(1)
    fields = {}
    for line in head.split('\n'):
        name, _, value = line.strip().partition(':')
        value = value.strip()
        fields[name] = json.loads(value) if value.startswith('"') else value
    return text, fields


class SkillFormat(unittest.TestCase):
    """The limits of the Agent Skills format and of the plugin directories."""

    def test_frontmatter(self):
        text, fields = frontmatter()
        self.assertEqual(fields['name'], SKILL.name)
        self.assertTrue(re.fullmatch(r'[a-z0-9-]{1,64}', fields['name']))
        self.assertTrue(0 < len(fields['description']) <= 1024, len(fields['description']))
        self.assertFalse(set('<>') & set(fields['description']))
        self.assertLessEqual(len(fields['compatibility']), 500)
        self.assertLess(len(text.splitlines()), 500)

    def test_the_skill_folder_stands_alone(self):
        """It is often copied without the repository round it: its licence, credits and icons go with it."""
        self.assertEqual((SKILL / 'LICENSE').read_bytes(), (ROOT / 'LICENSE').read_bytes())
        self.assertTrue((SKILL / 'CREDITS.md').is_file())
        agents = (SKILL / 'agents' / 'openai.yaml').read_text(encoding='utf-8')
        for name in re.findall(r'icon_\w+: "\./(.*)"', agents):
            brand = ROOT / 'assets' / 'brand' / Path(name).name
            self.assertEqual((SKILL / name).read_bytes(), brand.read_bytes(), name)

    def test_files_fit_the_plugin_directory(self):
        sizes = {str(p.relative_to(ROOT)): p.stat().st_size for p in repository_files()}
        self.assertEqual({p: n for p, n in sizes.items() if n >= 5 << 20}, {})
        self.assertLess(len(sizes), 1000)


class Manifests(unittest.TestCase):
    def test_every_manifest_gives_one_version_and_one_description(self):
        _, fields = frontmatter()
        claude, codex = load('.claude-plugin/plugin.json'), load('.codex-plugin/plugin.json')
        plugin = load('music-skill-plugin.json')
        changelog = re.search(r'(?m)^## \[(.*?)\]', (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8')).group(1)
        versions = {fields['version'], claude['version'], codex['version'], plugin['version'], changelog}
        self.assertEqual(len(versions), 1, versions)
        for key in ('name', 'description', 'author', 'homepage', 'repository', 'license', 'keywords'):
            self.assertEqual(claude[key], codex[key], key)
        self.assertEqual(plugin['description'], claude['description'])
        for market in (load('.claude-plugin/marketplace.json'), load('.agents/plugins/marketplace.json')):
            self.assertEqual(market['name'], claude['name'])
            self.assertEqual([p['name'] for p in market['plugins']], [claude['name']])

    def test_what_the_manifests_name_exists(self):
        claude, codex = load('.claude-plugin/plugin.json'), load('.codex-plugin/plugin.json')
        for path in claude['skills']:
            self.assertTrue((ROOT / path / 'SKILL.md').is_file())
        face = codex['interface']
        for path in (claude['icon'], face['composerIcon'], face['logo'], *face['screenshots'], codex['skills']):
            self.assertTrue((ROOT / path).exists(), path)
        self.assertLessEqual(len(face['displayName']), 30)
        self.assertLessEqual(len(face['shortDescription']), 30)
        self.assertLessEqual(len(face['longDescription']), 4000)
        self.assertLessEqual(len(face['defaultPrompt']), 3)
        self.assertTrue(all(len(p) <= 128 for p in face['defaultPrompt']))

    def test_icons_are_square_and_large_enough(self):
        data = (ROOT / 'assets/brand/icon-512.png').read_bytes()[:24]
        self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
        width, height = int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')
        self.assertEqual((width, height), (512, 512))
        svg = (ROOT / 'assets/brand/icon.svg').read_text(encoding='utf-8')
        self.assertIn('viewBox="0 0 512 512"', svg)

    def test_the_lists_of_files_are_current(self):
        """`python tools/manifest.py` writes both again after a change."""
        code, out, _ = run('--check', script=ROOT / 'tools' / 'manifest.py')
        self.assertEqual(code, 0, out)

    def test_the_plugins_files_are_named_as_music_skill_allows(self):
        for path in load('music-skill-plugin.json')['files']:
            for name in path.split('/'):
                self.assertTrue(re.fullmatch(r'(?:[A-Za-z0-9_][A-Za-z0-9._-]*)', name), path)


def anchor(heading):
    """GitHub's anchor for a heading."""
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', heading.strip().replace('`', '')).lower()
    return re.sub(r'[^\w\- ]', '', text).replace(' ', '-')


class Documents(unittest.TestCase):
    def test_links_resolve(self):
        bad = []
        for path, text in texts():
            if path.suffix != '.md':
                continue
            targets = re.findall(r'\]\(([^)\s]+)\)', text) + re.findall(r'(?:src|srcset|href)="([^"]+)"', text)
            for target in targets:
                if re.match(r'[a-z]+:', target):
                    continue
                name, _, section = target.partition('#')
                to = path.parent / name if name else path
                if not to.exists():
                    bad.append(f'{path.relative_to(ROOT)} -> {target}')
                elif section:
                    page = to.read_text(encoding='utf-8')
                    named = re.findall(r'<a id="([^"]+)"></a>', page)  # above a folded part, which has no heading
                    if section not in {*named, *(anchor(h) for h in re.findall(r'(?m)^#{1,6} (.*)$', page))}:
                        bad.append(f'{path.relative_to(ROOT)} -> {target}')
        self.assertEqual(bad, [])

    def test_links_to_this_repository_name_files_it_has(self):
        own = 'https://github.com/owoevan-dev/piano-paraphrase/blob/main/'
        for path, text in texts():
            for target in re.findall(re.escape(own) + r'([\w./-]+\w)', text):
                self.assertTrue((ROOT / target).is_file(), (path.name, target))

    def test_every_readme_offers_every_language(self):
        self.assertEqual({p.name for p in ROOT.glob('README*.md')}, {readme(x).name for x in LANGUAGES})
        for language in LANGUAGES:
            text = readme(language).read_text(encoding='utf-8')
            linked = {n for n in re.findall(r'href="(README[^"]*\.md)"', text)}
            self.assertEqual(linked, {readme(x).name for x in LANGUAGES if x != language}, language)

    def test_every_readme_gives_the_same_commands_links_and_examples(self):
        def facts(text):
            blocks = re.findall(r'(?ms)^ *```\w*\n(.*?)^ *```', text)
            commands = [
                line.split('piano.py')[1].split()[0] for b in blocks for line in b.split('\n') if 'piano.py ' in line
            ]
            installs = re.findall(r'(?:/plugin|codex plugin|npx skills|studio\.py (?:plugin|run)) [^`\n]*', text)
            # an address in a tag or alone on its line counts too
            links = sorted(re.findall(r'(?m)(?:\]\(|"|^)(https?://[^)"\s]+)', text))
            options = sorted(re.findall(r'--[a-z]+(?:=[a-z0-9][\w:.,|-]*\w)?', text))  # each with its value
            code = {x for x in re.findall(r'`([^`\n]+)`', text) if x.isascii() and '<' not in x}
            return (
                commands,
                sorted(installs),
                links,
                options,
                code,
                len(re.findall(r'(?m)^## ', text)),
                text.count('\n|'),
            )

        want = facts(readme('').read_text(encoding='utf-8'))
        for language in LANGUAGES[1:]:
            got = facts(readme(language).read_text(encoding='utf-8'))
            for mine, theirs in zip(got, want):
                self.assertEqual(mine, theirs, language)

    def test_no_readme_loses_a_number(self):
        """A limit that only some of the languages state; they may write a number where English has a word."""

        def numbers(language):
            text = readme(language).read_text(encoding='utf-8')
            for code in (r'(?ms)^```.*?^```', r'`[^`]*`', r'\]\([^)]*\)', r'<[^>]+>'):
                text = re.sub(code, ' ', text)
            return collections.Counter(re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d),(?=\d)', '.', text)))

        want = numbers('')
        self.assertGreater(len(want), 20)
        for language in LANGUAGES[1:]:
            self.assertEqual(want - numbers(language), {}, language)

    def test_every_option_shown_is_one_the_command_takes(self):
        commands = {}
        tree = ast.parse(PIANO.read_text(encoding='utf-8'))
        for node in tree.body:
            if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == 'OPTIONS':
                commands = ast.literal_eval(node.value)
        self.assertEqual(sorted(commands), ['auto', 'bars', 'build', 'check', 'doctor', 'render'])
        shown = 0
        for path, text in texts():
            if path.suffix != '.md':
                continue
            for line in re.findall(r'piano\.py +(\w+)([^`\n]*)', text):
                command, rest = line
                if command in commands:
                    for option in re.findall(r'--([a-z]+)', rest):
                        self.assertIn(option, commands[command], (path.name, command))
                        shown += 1
        self.assertGreater(shown, 50)

    def test_the_contributors_map_names_files_that_exist(self):
        table = (ROOT / 'CONTRIBUTING.md').read_text(encoding='utf-8').split('## Where things are')[1].split('\n## ')[0]
        named = re.findall(r'`([\w./]+\.(?:py|json))`', table)
        self.assertGreater(len(named), 30)
        places = (SKILL / 'piano_paraphrase', SKILL, ROOT, ROOT / 'tests')
        self.assertEqual([n for n in named if not any((p / n).is_file() for p in places)], [])
        modules = {p.name for p in (SKILL / 'piano_paraphrase').glob('*.py')} - {'__init__.py'}
        self.assertEqual(modules - set(named), set())  # and no module is left out

    def test_the_pages_give_the_linter_ci_runs(self):
        workflow = (ROOT / '.github/workflows/tests.yml').read_text(encoding='utf-8')
        version = re.search(r'ruff==[\d.]+', workflow).group(0)
        for name in ('CONTRIBUTING.md', 'AGENTS.md'):
            text = (ROOT / name).read_text(encoding='utf-8')
            for line in (f'python -m pip install {version}', 'ruff check --no-cache .', 'ruff format --no-cache .'):
                self.assertIn(line, text, name)
        for line in ('ruff check --no-cache .', 'ruff format --check --no-cache .'):
            self.assertIn(line, workflow)


class Files(unittest.TestCase):
    def test_no_personal_data(self):
        """No path on anyone's machine, no key and no address."""
        hits = []
        for path, text in texts():
            if path.resolve() == Path(__file__).resolve():
                continue
            for k, line in enumerate(text.split('\n'), 1):
                if any(p.search(line) for p in PERSONAL):
                    hits.append(f'{path.relative_to(ROOT)}:{k}: {line.strip()[:100]}')
        self.assertEqual(hits, [])

    def test_no_hidden_characters(self):
        """No character that does not show: a reader cannot see it, and a viewer may reorder the text around it."""
        hits = []
        for path, text in texts():
            for k, line in enumerate(text.split('\n'), 1):
                bad = {c for c in line if unicodedata.category(c) in ('Cc', 'Cf', 'Zl', 'Zp', 'Co', 'Cs') and c != '\t'}
                if bad:
                    hits.append(f'{path.relative_to(ROOT)}:{k}: {sorted(hex(ord(c)) for c in bad)}')
        self.assertEqual(hits, [])

    def test_only_the_standard_library(self):
        own = {'piano', 'piano_paraphrase', 'helpers'} | {p.stem for p in (SKILL / 'piano_paraphrase').glob('*.py')}
        for path in repository_files():
            if path.suffix != '.py':
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and not node.level:
                    names = [node.module]
                for name in names:
                    top = name.split('.')[0]
                    self.assertTrue(top in sys.stdlib_module_names or top in own, (path.name, name))

    def test_the_skill_has_no_network_code(self):
        away = {'socket', 'ssl', 'urllib', 'http', 'ftplib', 'smtplib', 'asyncio', 'webbrowser', 'xmlrpc', 'ctypes'}
        starts = set()
        for path in [*SKILL.rglob('*.py'), ROOT / 'plugin_entry.py']:
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                names = [a.name for a in node.names] if isinstance(node, (ast.Import, ast.ImportFrom)) else []
                names += [node.module or ''] if isinstance(node, ast.ImportFrom) else []
                self.assertFalse({n.split('.')[0] for n in names} & away, path.name)
                if 'subprocess' in names:
                    starts.add(path.name)
                called = getattr(node, 'func', None)
                self.assertNotIn(getattr(called, 'id', ''), ('eval', 'exec', '__import__'), path.name)
        self.assertEqual(starts, {'piano.py'})  # `render` alone, as PRIVACY.md and SECURITY.md say

    def test_comments_carry_no_review_number(self):
        """A comment says why the code is as it is, and names no ticket and no review."""
        number = re.compile(r'(?i)\b(?:review|finding|ticket|phase|round)\s+[a-z]?\d|\bdesign [\d.]+')
        found = []
        for path in repository_files():
            if path.suffix == '.py' and path.resolve() != Path(__file__).resolve():
                text = path.read_text(encoding='utf-8')
                for t in tokenize.generate_tokens(io.StringIO(text).readline):
                    if t.type == tokenize.COMMENT and number.search(t.string):
                        found.append(f'{path.name}:{t.start[0]}: {t.string[:80]}')
        self.assertEqual(found, [])


if __name__ == '__main__':
    unittest.main()
