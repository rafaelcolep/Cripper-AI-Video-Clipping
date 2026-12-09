import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import api

class APITest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(api.app, base_url='http://127.0.0.1:8000')
        self.payload = {'url':'https://youtu.be/UrZHvpT37jo', 'authorized':True}
    def test_health(self):
        self.assertEqual(self.client.get('/api/health').json()['status'], 'online')
    def test_authorization(self):
        self.assertEqual(self.client.post('/api/jobs', json={**self.payload,'authorized':False}).status_code,400)
    def test_invalid_url(self):
        self.assertEqual(self.client.post('/api/jobs', json={**self.payload,'url':'https://localhost/test'}).status_code,400)
    def test_invalid_min_score(self):
        self.assertEqual(self.client.post('/api/jobs', json={**self.payload,'min_score':101}).status_code,422)
    def test_framing_modes(self):
        for mode in ('crop','fit','track','left','right','split'):
            data = api.ClipRequest(**self.payload, framing=mode)
            cmd = api.command(data)
            self.assertEqual(cmd[cmd.index('--framing')+1], mode)
        self.assertEqual(self.client.post('/api/jobs', json={**self.payload,'framing':'invalid'}).status_code,422)
    def test_transcription_options(self):
        data = api.ClipRequest(
            **self.payload,
            transcription_device='cuda',
            transcription_quality='quality'
        )
        cmd = api.command(data)
        self.assertEqual(cmd[cmd.index('--model')+1], 'small')
        self.assertEqual(cmd[cmd.index('--beam-size')+1], '5')
        self.assertEqual(cmd[cmd.index('--transcription-device')+1], 'cuda')

        for field in ('transcription_device', 'transcription_quality'):
            response = self.client.post(
                '/api/jobs', json={**self.payload, field: 'invalid'}
            )
            self.assertEqual(response.status_code, 422)

    def test_editor_metadata(self):
        import json

        with tempfile.TemporaryDirectory() as d:
            video = Path(d) / 'clip_01.mp4'
            video.touch()

            editor = {
                'version': 1,
                'segments': [],
                'start': 10,
                'end': 45,
                'settings': {'captions': 'viral'}
            }

            manifest = video.parent / 'clips.json'
            manifest.write_text(json.dumps([
                {'file': video.name, 'editor': editor}
            ]), encoding='utf-8')

            with patch('library.available', return_value={'clip_01.mp4': video}):
                response = self.client.get(
                    '/api/clips/editor',
                    params={'path': 'clip_01.mp4'}
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), editor)

                missing = self.client.get(
                    '/api/clips/editor',
                    params={'path': '../unknown.mp4'}
                )
                self.assertEqual(missing.status_code, 404)

                manifest.write_text('[]', encoding='utf-8')

                old = self.client.get(
                    '/api/clips/editor',
                    params={'path': 'clip_01.mp4'}
                )
                self.assertEqual(old.status_code, 409)

    def test_editor_draft(self):
        import json

        with tempfile.TemporaryDirectory() as d:
            video = Path(d) / 'clip_01.mp4'
            video.touch()
            manifest = video.parent / 'clips.json'

            records = [{
                'file': video.name,
                'editor': {
                    'version': 1,
                    'segments': [{
                        'words': [{
                            'word': 'nere',
                            'start': 1,
                            'end': 2
                        }]
                    }]
                }
            }]

            manifest.write_text(json.dumps(records), encoding='utf-8')

            with patch('library.available', return_value={video.name: video}):
                response = self.client.post('/api/clips/editor', json={
                    'path': video.name,
                    'edits': {'0:0': 'nele'}
                })
                self.assertEqual(response.status_code, 200)

                response = self.client.get('/api/clips/editor', params={
                    'path': video.name
                })
                editor = response.json()
                self.assertEqual(editor['draft'], {'0:0': 'nele'})
                self.assertEqual(editor['segments'][0]['words'][0], {
                    'word': 'nere', 'start': 1, 'end': 2
                })

                response = self.client.post('/api/clips/editor', json={
                    'path': video.name,
                    'edits': {'99:99': 'teste'}
                })
                self.assertEqual(response.status_code, 400)

    def test_refinement_option(self):
        enabled = api.command(api.ClipRequest(
            **self.payload, refine_captions=True
        ))
        disabled = api.command(api.ClipRequest(**self.payload))
        self.assertIn('--refine-captions', enabled)
        self.assertNotIn('--refine-captions', disabled)

    def test_origin(self):
        self.assertEqual(self.client.get('/api/health',headers={'Origin':'https://example.com'}).status_code,403)
    def test_job(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'cliphunter.py').touch()
            (root/'longmode.py').write_text("import time\nassert input() == 's'\nprint('Transcricao em cache reutilizada.',flush=True)\ntime.sleep(.5)\nprint('Clipes em: output/test',flush=True)\n")
            with patch.object(api,'ROOT',root), patch.object(api.shutil,'which',return_value='yes'):
                response=self.client.post('/api/jobs',json=self.payload)
                self.assertEqual(response.status_code,202)
                job_id=response.json()['id']
                self.assertEqual(self.client.post('/api/jobs',json=self.payload).status_code,409)
                for _ in range(100):
                    job=self.client.get('/api/jobs/'+job_id).json()
                    if job['status']!='running': break
                    time.sleep(.03)
                self.assertEqual(job['status'],'completed')
                self.assertEqual(job['transcript_progress'],100)
                self.assertEqual(job['exit_code'],0)

if __name__=='__main__': unittest.main()
