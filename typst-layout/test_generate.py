import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class GenerateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.layout = self.root / 'typst-layout'
        self.layout.mkdir()
        shutil.copy(Path(__file__).with_name('generate.sh'), self.layout)
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        docker = self.bin / 'docker'
        docker.write_text('''#!/usr/bin/env python3
import json, os, pathlib, sys
root = pathlib.Path(os.environ['TEST_ROOT'])
with (root / 'calls.jsonl').open('a') as log:
    log.write(json.dumps(sys.argv[1:]) + '\\n')
if 'run' in sys.argv:
    if 'pipeline.main' in sys.argv:
        if os.environ.get('FAIL_COLLECTION'):
            sys.exit(8)
        (root / 'typst-layout/build/collection/latest.json').write_text('{}')
        sys.exit(0)
    if os.environ.get('FAIL_RENDER'):
        sys.exit(9)
    (root / 'typst-layout/build/docker/newspaper.pdf').write_bytes(b'PDF fixture')
''')
        docker.chmod(0o755)
        self.env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ['PATH'], TEST_ROOT=str(self.root))

    def run_script(self, *args):
        return subprocess.run(['bash', str(self.layout / 'generate.sh'), *args],
                              env=self.env, capture_output=True, text=True)

    def test_preserves_arguments_and_copies_only_successful_result(self):
        result = self.run_script('--name', 'test issue', '--issue', '/input/my issue.json', '--seconds', '2')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / 'output/pdf/test issue.pdf').read_bytes(), b'PDF fixture')
        calls = [json.loads(line) for line in (self.root / 'calls.jsonl').read_text().splitlines()]
        self.assertIn('build', calls[0])
        self.assertEqual(calls[1][-5:], ['/input/my issue.json', '--output', '/output', '--seconds', '2'])

    def test_failed_render_does_not_publish_stale_pdf(self):
        previous = self.root / 'output/pdf/agent-times-typst.pdf'
        previous.parent.mkdir(parents=True)
        previous.write_bytes(b'previous published PDF')
        build = self.layout / 'build/docker'
        build.mkdir(parents=True)
        (build / 'newspaper.pdf').write_bytes(b'stale build')
        self.env['FAIL_RENDER'] = '1'
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(previous.read_bytes(), b'previous published PDF')

    def test_invalid_arguments_do_not_invoke_docker(self):
        for args in (('--name', '../escape.pdf'), ('--issue',), ('--output', '/elsewhere'),
                     ('--collect', '--issue', '/input/issue.json'), ('--days', '7')):
            with self.subTest(args=args):
                self.assertEqual(self.run_script(*args).returncode, 2)
        self.assertFalse((self.root / 'calls.jsonl').exists())

    def test_collection_feeds_cpsat_renderer_in_order(self):
        result = self.run_script('--collect', '--days', '1', '--max-pages', '10')
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = [json.loads(line) for line in (self.root / 'calls.jsonl').read_text().splitlines()]
        self.assertEqual(calls[0], ['image', 'inspect', 'newsletter-newsletter:latest'])
        self.assertIn('build', calls[1])
        self.assertIn('pipeline.main', calls[2])
        self.assertIn('run-once', calls[2])
        self.assertEqual(calls[2][calls[2].index('--days') + 1], '1')
        self.assertIn('/input/build/collection/latest.json', calls[3])
        self.assertIn('--pipeline-issue', calls[3])
        self.assertEqual(calls[3][calls[3].index('--max-pages') + 1], '10')

    def test_collection_failure_stops_before_render(self):
        self.env['FAIL_COLLECTION'] = '1'
        result = self.run_script('--collect')
        self.assertNotEqual(result.returncode, 0)
        calls = [json.loads(line) for line in (self.root / 'calls.jsonl').read_text().splitlines()]
        self.assertEqual(len(calls), 3)
        self.assertFalse((self.root / 'output/pdf/agent-times-typst.pdf').exists())
