import concurrent.futures
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('library_worker',ROOT/'backend/worker.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
class Library(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.previous=os.environ.get('BLUNDERBOARD_DATA_DIR');os.environ['BLUNDERBOARD_DATA_DIR']=self.temp.name
 def tearDown(self):
  if self.previous is None:os.environ.pop('BLUNDERBOARD_DATA_DIR',None)
  else:os.environ['BLUNDERBOARD_DATA_DIR']=self.previous
  self.temp.cleanup()
 def action(self,action,**data):return w.handle(dict(action=action,**data),1,threading.Event())
 def save(self,**kw):return self.action('librarySave',name='My match',moves=['e2e4','e7e5'],headers={'White':'A','Black':'B','Result':'*'},**kw)
 def test_empty(self):self.assertEqual(self.action('libraryList')['games'],[])
 def test_save_reopen(self):
  item=self.save();result=self.action('libraryGet',libraryId=item['id']);self.assertEqual(result['game']['nodes'][2]['san'],'e5');self.assertEqual(result['entry']['name'],'My match');self.assertEqual(len(w.library.listing()),1)
 def test_annotations(self):
  item=self.save(annotations={'1':{'label':'Excellent','cp':30,'mate':None,'loss':4,'explanation':'Small loss','pv':'e5 Nf3','previous':{'huge':'ignored'}}})
  a=self.action('libraryGet',libraryId=item['id'])['annotations']['1'];self.assertEqual(a['cp'],30);self.assertNotIn('previous',a)
 def test_update(self):
  item=self.save();updated=self.save(libraryId=item['id']);self.assertEqual(updated['id'],item['id']);self.assertEqual(len(w.library.listing()),1)
 def test_remove(self):
  item=self.save();self.action('libraryRemove',libraryId=item['id']);self.assertEqual(w.library.listing(),[])
 def test_missing_id(self):
  with self.assertRaises(ValueError):self.action('libraryGet',libraryId='missing')
 def test_invalid_moves_not_saved(self):
  with self.assertRaises(ValueError):self.action('librarySave',name='Bad',moves=['e2e5'],headers={})
  self.assertFalse(w.library.path().exists())
 def test_blank_name(self):
  with self.assertRaises(ValueError):self.action('librarySave',name=' ',moves=[],headers={})
 def test_corrupt_file_preserved(self):
  p=w.library.path();p.write_text('not json')
  with self.assertRaises(ValueError):self.save()
  self.assertEqual(p.read_text(),'not json')
 def test_atomic_concurrent_saves(self):
  with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(lambda _:self.save(),range(10)))
  self.assertEqual(len(w.library.listing()),10);self.assertEqual(len(json.loads(w.library.path().read_text())['games']),10)
 def test_permissions(self):
  self.save();self.assertEqual(w.library.path().stat().st_mode&0o777,0o600)
 def test_unknown_annotations_ignored(self):
  item=self.save(annotations={'999':{'label':'Blunder'},'1':{'label':'Fake brilliant'}})
  self.assertEqual(self.action('libraryGet',libraryId=item['id'])['annotations'],{})
