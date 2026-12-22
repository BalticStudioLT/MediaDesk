"""Offline tests using generated data, without opening any user's catalog."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree
import library
import studio
import preserve
import worker

class StudioTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        with patch.object(library, 'DB', self.root / 'index.sqlite'):
            self.c = library.db()
        self.addCleanup(self.c.close)
        studio.setup(self.c)
        self.path = str(self.root / 'clip one.mov')
        self.c.execute("insert into files(path,seconds,done,info) values(?,?,?,?)",
            (self.path, 180, 90, json.dumps({'format':{},'streams':[
                {'codec_type':'video','width':1920,'height':1080,'r_frame_rate':'50/1',
                 'tags':{'timecode':'01:00:00:00'}}]})))
        self.c.execute("insert into words values (1,1.0,5.0,'Šventė mieste')")
        self.c.commit()

    def test_speech(self):
        self.assertEqual(studio.search(self.c, 'svente', 'Speech')[0][1], 1)
        self.assertFalse(Path(self.path).exists())

    def test_retention(self):
        self.assertEqual(studio.review_date('2024-02-29',12),'2025-02-28')
        self.assertEqual(studio.review_date('2026-08-31',6),'2027-02-28')
        self.assertEqual(studio.review_date('',0),'Keep')

    def test_captions(self):
        folder = studio.export_text(self.c,self.path,self.root)
        self.assertIn('Šventė',next(folder.glob('*.srt')).read_text(encoding='utf8'))
        data=json.loads(next(folder.glob('*.transcript.json')).read_text(encoding='utf8'))
        self.assertTrue(data['partial'])
        self.assertEqual(data['indexed_seconds'],90)
        with self.assertRaises(FileExistsError):
            studio.export_text(self.c,self.path,self.root)

    def test_timeline(self):
        path=self.root/'test.fcpxml'
        studio.timeline(self.c,path,[(self.path,3,7,'one & two')])
        doc=ElementTree.parse(path)
        self.assertEqual(doc.find('.//sequence').get('duration'),'4s')
        self.assertEqual(doc.find('.//asset-clip').get('start'),'3603s')
        self.assertEqual(doc.find('.//marker').get('value'),'one & two')
        with self.assertRaises(ValueError):
            studio.timeline(self.c,self.root/'bad.fcpxml',[(self.path,3,155,'beyond range')])

    def test_gyro(self):
        data=bytes.fromhex('e43b000e0000000100000006000100020003')
        self.assertEqual(preserve.gyro(data),1)
        self.assertEqual(preserve.gyro(data[:-1]),0)

    def test_sample_lock(self):
        (self.root/'sample-only').touch()
        with patch.object(worker,'BASE',self.root):
            with self.assertRaises(ValueError):
                worker.enqueue(self.c,[self.path])
        self.assertEqual(self.c.execute('select count(*) from queue').fetchone()[0],0)

if __name__ == '__main__':
    unittest.main()
