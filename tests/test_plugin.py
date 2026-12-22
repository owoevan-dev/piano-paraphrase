"""The plugin of music-skill: the job it is given, what it leaves, and that the files it lists are all it needs."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers
from helpers import GREENSLEEVES, OUTPUTS, ROOT

MANIFEST = json.loads((ROOT / 'music-skill-plugin.json').read_text(encoding='utf-8'))


class Jobs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Installed as music-skill installs it: the files the manifest lists, and no other."""
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        cls.installed = cls.folder / 'installed'
        for name in MANIFEST['files']:
            (cls.installed / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, cls.installed / name)
        cls.song = cls.folder / 'a song.json'
        cls.song.write_text(json.dumps(helpers.band_project(times=1)), encoding='utf-8')

    def job(self, name, command, values=(), project=None, **more):
        out = self.folder / name
        out.mkdir()
        job = {
            'job': 1,
            'plugin': f'{MANIFEST["name"]}@{MANIFEST["version"]}',
            'command': command,
            'args': [str(x) for pair in values for x in pair],
            'values': [list(v) for v in values],
            'project': project and str(project),
            'render': None,
            'output': str(out),
            'ffmpeg': None,
            'python': sys.executable,
        }
        (out / 'job.json').write_text(json.dumps(job), encoding='utf-8')
        words = [sys.executable, '-B', MANIFEST['entry'], str(out / 'job.json')]
        env = {**os.environ, **more}
        done = subprocess.run(words, cwd=self.installed, capture_output=True, text=True, encoding='utf-8', env=env)
        result = json.loads((out / 'result.json').read_text(encoding='utf-8'))
        self.assertEqual(result['result'], 1)
        self.assertEqual(done.returncode == 0, result['status'] == 'ok', done.stderr[-800:])
        self.assertNotIn('Traceback', done.stderr)
        return out, result

    def test_arrange_then_build(self):
        out, result = self.job('one', 'arrange', [('--setting', 2.0), ('--seed', 3.0)], self.song)
        self.assertEqual(result['status'], 'ok', result)
        self.assertEqual(sorted(result['files']), sorted(f'version/{n}' for n in OUTPUTS))
        plan = json.loads((out / 'version' / 'plan.json').read_text(encoding='utf-8'))
        self.assertEqual((plan['seed'], plan['settings']['difficulty']), (3, 2.0))
        plan['rows'][-1]['tune'] = {'set': 'single'}
        mine = self.folder / 'mine.json'
        mine.write_text(json.dumps(plan), encoding='utf-8')
        out, result = self.job('two', 'build', [('--plan', str(mine))], self.song)
        self.assertEqual(result['status'], 'ok', result)
        built = json.loads((out / 'version' / 'plan.json').read_text(encoding='utf-8'))
        self.assertEqual(built['rows'][-1]['tune']['set'], 'single')

    def test_a_file_without_a_project(self):
        _, result = self.job('three', 'arrange', [('--song', str(GREENSLEEVES)), ('--setting', 1.0)])
        self.assertEqual(result['status'], 'ok', result)

    def test_what_it_cannot_do_is_said(self):
        for k, (command, values, project, says) in enumerate(
            (
                ('arrange', [], None, 'give the song'),
                ('arrange', [('--song', 'song.txt')], None, 'needs the full path'),
                ('arrange', [('--wishes', str(self.folder / 'none.json'))], self.song, 'no such file'),
                ('arrange', [('--setting', 9.0)], self.song, 'no version was written'),
                ('build', [], self.song, 'build needs the plan'),
            )
        ):
            _, result = self.job(f'fails-{k}', command, values, project)
            self.assertEqual(result['status'], 'failed')
            self.assertIn(says, result['message'])

    def test_a_console_that_cannot_show_a_name(self):
        """It still has its answer, and its exit code."""
        missing = [('--wishes', str(self.folder / '\u5c71\u8c37.json'))]
        _, result = self.job('ascii', 'arrange', missing, self.song, PYTHONIOENCODING='ascii')
        self.assertIn('no such file', result['message'])

    def test_its_options_are_the_commands_own(self):
        commands = helpers.commands()
        for name, own in (('arrange', 'auto'), ('build', 'build')):
            args = MANIFEST['provides']['commands'][name]['args']
            declared = {a['name'] for a in args}
            numbers = {'--setting', '--preset', '--difficulty', '--floridness', '--freedom', '--arc', '--seed'}
            for a in args:  # each takes a value, as the command line it becomes does
                self.assertEqual(a['type'], 'number' if a['name'] in numbers else 'text', a['name'])
            extra = {'--song', '--setting'} if name == 'arrange' else {'--song', '--plan'}
            known = {f'--{o}' for o in commands.OPTIONS[own]}
            self.assertEqual(declared - extra, known - extra, name)  # each option of the command, and no other


if __name__ == '__main__':
    unittest.main()
