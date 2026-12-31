import io, tempfile, unittest, zipfile
import urllib.request as net
from pathlib import Path
from unittest.mock import patch
import portly as app

class Checks(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root=Path(temp.name).resolve()/'projects'
        root.mkdir()
        mock=patch.object(app,'ROOT',root)
        mock.start()
        self.addCleanup(mock.stop)

    def zip(self,path):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:
            z.writestr('repo/'+path,'Portly')
        return b.getvalue()

    def test_download(self):
        with patch.object(app,'github',return_value=self.zip('index.html')):
            app.install(dict(op='download',url='https://github.com/user/project.git'))
        p=app.ROOT/'project'
        self.assertEqual(app.read(p/'index.html'),'Portly')
        app.launch(p,dict(mode='static'))
        try:
            with net.urlopen(app.logs[p][0]) as r:
                self.assertEqual(r.read(),b'Portly')
        finally:
            app.stop(p)
        self.assertFalse(app.running(p))

    def test_traversal(self):
        for path in ['../../escape','/outside','.git/config','..\\escape']:
            with self.assertRaises(ValueError):
                app.unpack(self.zip(path),app.ROOT)

    def test_host(self):
        with self.assertRaises(ValueError):
            app.repo('https://github.com.evil.net/user/name')

    def test_editor(self):
        p=app.ROOT/'demo'
        p.mkdir()
        (p/'demo.txt').write_text('abc')
        app.api(dict(op='save',path='demo.txt',name='demo',text='xyz'))
        self.assertEqual(app.api(dict(op='read',path='demo.txt',name='demo')),'xyz')
        with self.assertRaises(ValueError):
            app.api(dict(op='read',path='../test',name='demo'))

    def test_auto_npm(self):
        p=app.ROOT/'demo'
        p.mkdir()
        (p/'package.json').write_text('{"scripts":{"dev":"vite"}}')
        with patch.object(app.sp,'Popen') as proc, patch.object(app.threading,'Thread'):
            app.launch(p,dict(mode='script',cmd='dev',auto=True))
            self.assertEqual(proc.call_args.args[0],'npm install && npm run dev')
        app.jobs.pop(p)
