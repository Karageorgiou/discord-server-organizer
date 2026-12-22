"""Standard-library tests. All data is synthetic."""
import copy
import http.client
import json
from pathlib import Path
import re
import tempfile
import threading
import unittest
from unittest.mock import patch

import organizer as app


class Plans(unittest.TestCase):
    def test_merge(self):
        old = app.demo()
        before = old['servers'][0]
        rows = [dict(id=before['id'], name='Renamed'), dict(id='99', name='Python Club')]
        plan = app.merge(rows, old)
        a, b = plan['servers']
        for field in ('folder', 'alerts', 'done'):
            self.assertEqual(a[field], before[field])
        self.assertFalse(a['new'])
        self.assertTrue(b['new'])
        self.assertEqual(b['suggest'], '3')
        self.assertFalse(b['folder'])
        self.assertFalse(app.merge(rows, plan)['servers'][1]['new'])

    def test_encrypted_save(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            target = root / 'organizer.dpapi'
            with patch.object(app, 'ROOT', root), patch.object(app, 'PLAN', target):
                with patch.object(app, 'seal', return_value=b'sealed'):
                    app.save(app.demo())
                self.assertEqual(target.read_bytes(), b'sealed')
                with patch.object(app, 'seal', side_effect=RuntimeError), self.assertRaises(RuntimeError):
                    app.save(app.demo())
                self.assertEqual(target.read_bytes(), b'sealed')
                self.assertEqual(list(root.iterdir()), [target])

    def test_suggestions(self):
        names = ['University of Crete', 'Witcher Mods', 'Blender', 'Minecraft', '???']
        rows = [dict(id=str(i), name=n) for i, n in enumerate(names)]
        result = app.merge(rows)
        app.validate(result, result)
        self.assertEqual([s['suggest'] for s in result['servers']], ['1','4','6','2',''])
        self.assertFalse(any(s['new'] for s in result['servers']))

    def test_choices(self):
        plan = app.demo()
        new = copy.deepcopy(plan)
        new['servers'][0].update(folder='1', alerts='all', done=False)
        app.validate(new, plan)
        for key, value in [('id','123'), ('name','changed'), ('done',2), ('alerts','other'), ('folder','missing')]:
            invalid = copy.deepcopy(plan)
            invalid['servers'][0][key] = value
            with self.assertRaises(ValueError):
                app.validate(invalid, plan)

    @unittest.skipUnless(app.sys.platform == 'win32', 'requires Windows DPAPI')
    def test_real_dpapi(self):
        payload = json.dumps(app.demo()).encode()
        self.assertEqual(app.dpapi(app.seal(payload), True), payload)

    def test_preview_session(self):
        with app.Server(('127.0.0.1', 0), app.BaseHTTPRequestHandler) as server:
            port = server.server_port
            server.RequestHandlerClass = app.handler(port, True)
            server.plan, server.revision = app.demo(), 0
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(server.shutdown)
            conn = http.client.HTTPConnection('127.0.0.1', port, timeout=3)
            conn.request('GET', '/')
            response = conn.getresponse()
            self.assertEqual(response.status, 200)
            html = response.read().decode()
            token = re.search(r'<script nonce="([^"]+)"', html)[1]
            self.assertNotIn('__SESSION__', html)
            self.assertNotIn('Late Night Lobby', html)

            def post(path, body):
                conn.request('POST', path, json.dumps(body), {
                    'Origin': f'http://127.0.0.1:{port}', 'Content-Type': 'application/json',
                    'Sec-Fetch-Site': 'same-origin', 'X-Session': token})
                r = conn.getresponse()
                return r.status, r.read()

            status, body = post('/load', {})
            self.assertEqual(status, 200)
            payload = json.loads(body)
            self.assertTrue(payload['demo'])
            payload['plan']['servers'][0]['folder'] = '4'
            with patch.object(app, 'save') as write:
                self.assertEqual(post('/save', payload)[0], 200)
                self.assertEqual(post('/save', payload)[0], 409)
                write.assert_not_called()
            self.assertEqual(json.loads(post('/load', {})[1])['plan'], payload['plan'])
            conn.close()
            server.shutdown()


if __name__ == '__main__':
    unittest.main()
