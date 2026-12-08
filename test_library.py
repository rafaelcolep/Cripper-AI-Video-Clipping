import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import api
from library import listing

class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.base=Path(self.temp.name); self.root=self.base/'output'
        self.patch=patch.object(api,'ROOT',self.base);self.patch.start(); self.client=TestClient(api.app,base_url='http://127.0.0.1:8000')
        self.a=self.make('hunter_a_1080','20261207_190000_000001',{'ai_title':'Um tema','ai_score':80,'ai_reason':'Contexto','source_url':'https://youtu.be/UrZHvpT37jo','source_title':'Podcast original','start':10,'end':45,'category':'auto'})
        self.b=self.make('hunter_b_720','20261207_190000_000002',{'source_url':'https://www.youtube.com/watch?v=UrZHvpT37jo','text':'Um trecho antigo'})
    def tearDown(self): self.patch.stop();self.temp.cleanup()
    def make(self,source,run,meta):
        folder=self.root/source/run;folder.mkdir(parents=True);p=folder/'clip_01.mp4';p.write_bytes(b'video');(folder/'clips.json').write_text(json.dumps([dict(meta,file=p.name)]));return p
    def rel(self,p): return p.relative_to(self.root).as_posix()
    def test_group_and_scores(self):
        rows=self.client.get('/api/clips').json();self.assertEqual(len(rows),2);self.assertEqual({r['source_id'] for r in rows},{'youtube:UrZHvpT37jo'});self.assertEqual({r['source_title'] for r in rows},{'Podcast original'});self.assertEqual([r['ai_score'] for r in rows],[80,None]);self.assertEqual(rows[0]['duration'],35);self.assertEqual(rows[1]['theme'],'Um trecho antigo')
    def test_delete_preserves_manifest_and_cache(self):
        cache=self.a.parent.parent/'transcript_audio_base.json';cache.write_text('{}');r=self.client.post('/api/clips/delete',json={'paths':[self.rel(self.a)]});self.assertEqual(r.status_code,200);self.assertEqual(r.json()['removed'],[self.rel(self.a)]);self.assertFalse(self.a.exists());self.assertTrue(cache.exists());self.assertTrue((self.a.parent/'clips.json').exists());self.assertTrue(self.b.exists())
    def test_reject_traversal_and_invalid_batch(self):
        r=self.client.post('/api/clips/delete',json={'paths':[self.rel(self.a),'../secret.mp4']});self.assertEqual(r.status_code,404);self.assertTrue(self.a.exists())
    def test_reject_during_job(self):
        with patch.object(api,'active','running'):
            self.assertEqual(self.client.post('/api/clips/delete',json={'paths':[self.rel(self.a)]}).status_code,409)
        self.assertTrue(self.a.exists())
    def test_source_title_persists(self):
        r=self.client.post('/api/clips/source-title',json={'source_id':'youtube:UrZHvpT37jo','title':'Novo título'});self.assertEqual(r.status_code,200);self.assertEqual({x['source_title'] for x in listing(self.root)},{'Novo título'})
    def test_corrupt_manifest(self):
        (self.a.parent/'clips.json').write_text('{');rows=listing(self.root);self.assertEqual(len(rows),2);self.assertIsNone(rows[0]['ai_score'])
    def test_foreign_origin(self):
        r=self.client.post('/api/clips/delete',headers={'Origin':'https://example.org'},json={'paths':[self.rel(self.a)]});self.assertEqual(r.status_code,403);self.assertTrue(self.a.exists())
    def test_legacy_signature(self):
        p=self.make('hunter_c_1080','20261207_190000_000003',{});(p.parent.parent/'transcript_audio_base.json').write_text(json.dumps({'signature':{'url':'https://youtu.be/UrZHvpT37jo'}}));self.assertEqual({r['source_id'] for r in listing(self.root)},{'youtube:UrZHvpT37jo'})
    def test_symlink_file(self):
        target = self.base / 'secret.mp4'
        target.write_bytes(b'secret')
        p = self.a.parent / 'clip_02.mp4'
        try:
            p.symlink_to(target)
        except OSError as e:
            if getattr(e, 'winerror', None) == 1314:
                self.skipTest('Windows sem permissao para criar symlinks')
            raise
        self.assertEqual(self.client.post('/api/clips/delete', json={'paths': [self.rel(p)]}).status_code, 404)
        self.assertTrue(target.exists())

if __name__=='__main__': unittest.main()
