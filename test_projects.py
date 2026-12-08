import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import api


class ProjectsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / 'output'
        self.root.mkdir()
        self.project = self.root / 'hunter_0123456789abcdef0123_1080'
        self.run = self.project / '20261207_190000_000001'
        self.run.mkdir(parents=True)
        (self.run / 'clip_01.mp4').write_bytes(b'video')
        (self.run / 'clips.json').write_text('[]')
        (self.project / 'source.json').write_text(json.dumps({'title':'Debate'}))
        (self.project / 'transcript_audio_base.json').write_text('{}')
        self.other = self.root / 'hunter_1123456789abcdef0123_720'
        self.other.mkdir()
        (self.other / 'partial_base.json').write_text('{}')
        self.input = self.base / 'input'
        self.input.mkdir()
        (self.input / 'video.mp4').write_bytes(b'original')
        self.patcher = patch.object(api, 'ROOT', self.base)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.client = TestClient(api.app, base_url='http://127.0.0.1:8000')

    def delete(self, project_id, confirmed=True):
        return self.client.post('/api/projects/delete', json={'project_id':project_id,'confirmed':confirmed})

    def test_inventory_counts_cache_only_projects(self):
        rows = {r['id']:r for r in self.client.get('/api/projects').json()}
        row = rows[self.project.name]
        self.assertEqual(row['title'], 'Debate')
        self.assertEqual(row['clip_count'], 1)
        self.assertEqual(row['file_count'], 4)
        self.assertEqual(row['size_bytes'], sum(p.stat().st_size for p in self.project.rglob('*') if p.is_file()))
        self.assertEqual(rows[self.other.name]['clip_count'], 0)

    def test_processed_sources(self):
        url = 'https://youtu.be/UrZHvpT37jo'
        (self.project / 'source.json').write_text(json.dumps({'title':'Debate','url':url}))
        (self.other / 'transcript_audio_tiny.json').write_text(json.dumps({'signature':{'url':url}}))
        (self.root / 'source_titles.json').write_text(json.dumps({'youtube:UrZHvpT37jo':'Meu debate'}))
        rows = self.client.get('/api/sources').json()
        self.assertEqual({r['profile'] for r in rows}, {'eco','balanced'})
        self.assertTrue(all(r['url']==url and r['title']=='Meu debate' for r in rows))
        self.assertEqual(self.delete(self.project.name).status_code, 200)
        self.assertEqual([r['id'] for r in self.client.get('/api/sources').json()], [self.other.name])

    def test_processed_sources_legacy_and_invalid(self):
        url = 'https://youtu.be/UrZHvpT37jo'
        (self.run / 'clips.json').write_text(json.dumps([{'source_url':url,'source_title':'Antigo'}]))
        (self.run / 'clip_01.mp4').unlink()
        (self.other / 'source.json').write_text(json.dumps({'url':'https://example.org/video'}))
        rows = self.client.get('/api/sources').json()
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['url'],url)

    def test_processed_sources_busy(self):
        with patch.object(api, 'active', 'running'):
            self.assertEqual(self.client.get('/api/sources').status_code,409)

    def test_delete_only_target(self):
        self.assertEqual(self.delete(self.project.name).status_code, 200)
        self.assertFalse(self.project.exists())
        self.assertTrue(self.other.exists())
        self.assertEqual((self.input / 'video.mp4').read_bytes(), b'original')

    def test_delete_cache_only(self):
        self.assertEqual(self.delete(self.other.name).status_code, 200)
        self.assertFalse(self.other.exists())
        self.assertTrue(self.project.exists())

    def test_clip_only_then_project(self):
        clip = self.run / 'clip_01.mp4'
        self.assertEqual(self.client.post('/api/clips/delete', json={'paths':[clip.relative_to(self.root).as_posix()]}).status_code, 200)
        rows = {r['id']:r for r in self.client.get('/api/projects').json()}
        self.assertEqual(rows[self.project.name]['clip_count'], 0)
        self.assertTrue((self.project / 'transcript_audio_base.json').exists())
        self.assertEqual(self.delete(self.project.name).status_code, 200)
        self.assertFalse(self.project.exists())

    def test_reject_invalid_paths_and_unrecognized_folder(self):
        (self.root / 'unrelated').mkdir()
        for name in ('../input', '.', str(self.input), 'unrelated'):
            self.assertEqual(self.delete(name).status_code, 404)
        self.assertTrue(self.input.exists())
        self.assertTrue((self.root / 'unrelated').exists())

    def test_requires_confirmation(self):
        self.assertEqual(self.delete(self.project.name, False).status_code, 422)
        self.assertTrue(self.project.exists())

    def test_busy(self):
        with patch.object(api, 'active', 'running'):
            self.assertEqual(self.delete(self.project.name).status_code, 409)
            self.assertEqual(self.client.get('/api/projects').status_code, 409)
        self.assertTrue(self.project.exists())

    def test_foreign_origin(self):
        response = self.client.post('/api/projects/delete', headers={'Origin':'https://example.org'}, json={'project_id':self.project.name,'confirmed':True})
        self.assertEqual(response.status_code, 403)
        self.assertTrue(self.project.exists())

    def test_reject_nested_link(self):
        try:
            (self.project / 'external').symlink_to(self.input, target_is_directory=True)
        except OSError as e:
            if getattr(e, 'winerror', None) == 1314:
                self.skipTest('Windows sem permissao para criar symlinks')
            raise
        self.assertEqual(self.delete(self.project.name).status_code, 409)
        self.assertTrue(self.project.exists())
        self.assertTrue((self.input / 'video.mp4').exists())


if __name__ == '__main__':
    unittest.main()
