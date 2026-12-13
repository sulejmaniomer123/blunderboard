import importlib.util
import io
import json
import subprocess
import sys
import threading
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('worker',ROOT/'backend/worker.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
class Backend(unittest.TestCase):
 def run_action(self,action,**kw):return w.handle(dict(action=action,**kw),1,threading.Event())
 def test_start(self):
  g=self.run_action('new');self.assertEqual(len(g['nodes'][0]['legal']),20);self.assertEqual(len(g['nodes'][0]['pieces']),32)
 def test_move(self):
  result=self.run_action('move',moves=['e2e4','e7e5'],move='g1f3');self.assertEqual(result['san'],'Nf3');self.assertEqual(result['turn'],'black')
 def test_illegal(self):
  with self.assertRaises(ValueError):self.run_action('move',move='e2e5')
 def test_checkmate(self):
  r=self.run_action('move',moves=['f2f3','e7e5','g2g4'],move='d8h4');self.assertEqual(r['result'],'0-1');self.assertEqual(r['termination'],'Checkmate')
 def test_castling(self):
  r=self.run_action('move',startFen='r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1',move='e1g1');self.assertIn({'square':'f1','symbol':'R'},r['pieces'])
 def test_en_passant(self):
  r=self.run_action('move',moves=['e2e4','a7a6','e4e5','d7d5'],move='e5d6');self.assertNotIn({'square':'d5','symbol':'p'},r['pieces'])
 def test_underpromotion(self):
  r=self.run_action('move',startFen='7k/P7/8/8/8/8/8/7K w - - 0 1',move='a7a8n');self.assertIn({'square':'a8','symbol':'N'},r['pieces'])
 def test_pgn_collection(self):
  g=self.run_action('import',text='[White "A"]\n[Black "B"]\n\n1. e4 {Hi} e5 *\n\n[White "C"]\n\n1. d4 d5 *')['games'];self.assertEqual(len(g),2);self.assertEqual(g[0]['nodes'][1]['comment'],'Hi')
 def test_fen_pgn(self):
  text='[SetUp "1"]\n[FEN "7k/8/8/8/8/8/8/K7 b - - 0 30"]\n\n30... Kg7 *'
  g=self.run_action('import',text=text)['games'][0];self.assertTrue(g['startFen'].endswith('30'));self.assertEqual(g['nodes'][1]['san'],'Kg7')
 def test_export(self):
  r=self.run_action('export',moves=['e2e4','e7e5'],headers={'White':'Test'},annotations={'1':{'label':'Blunder','cp':-150}});self.assertIn('Test',r['text']);self.assertIn('Blunder',r['text']);self.assertEqual(len(self.run_action('import',text=r['text'])['games'][0]['nodes']),3)
 def test_grade_white(self):
  g=w.grade({'cp':100,'best':'d2d4'},{'cp':-200},'e2e4',True,20);self.assertEqual(g['label'],'Blunder');self.assertEqual(g['loss'],300)
 def test_grade_black(self):
  g=w.grade({'cp':0,'best':'d7d5'},{'cp':180},'e7e5',False,20);self.assertEqual(g['label'],'Mistake')
 def test_grade_best_forced(self):
  self.assertEqual(w.grade({'cp':0,'best':'e2e4'},{'cp':10},'e2e4',True,20)['label'],'Best');self.assertEqual(w.grade({'cp':0,'best':None},{'cp':10},'e2e4',True,1)['label'],'Forced')
 def test_stockfish_handshake(self):
  r=self.run_action('inspect',engine='stockfish');self.assertIn('Stockfish',r['name'])
 def test_stockfish_legal(self):
  r=self.run_action('bot',engine='stockfish',moves=['e2e4'],seconds=.05);self.assertIn(r['move'],[m.uci() for m in w.board_for({'moves':['e2e4']}).legal_moves])
 def test_blunder_legal(self):
  r=self.run_action('bot',engine='blunder',seconds=.06);self.assertIn(r['move'],[m.uci() for m in w.chess.Board().legal_moves])
 def test_analysis(self):
  r=self.run_action('analyse',seconds=.05);self.assertIsInstance(r['cp'],int);self.assertTrue(r['pv']);self.assertGreater(r['depth'],0)
 def test_live_classification(self):
  r=self.run_action('analyse',moves=['f2f3','e7e5','g2g4'],classifyLast=True,seconds=.08)
  self.assertEqual(r['grade']['label'],'Blunder');self.assertIn('forced mate',r['grade']['explanation'])
 def test_review(self):
  old=w.emit;events=[];w.emit=events.append
  try:r=self.run_action('review',moves=['e2e4','e7e5'],seconds=.05)
  finally:w.emit=old
  self.assertEqual(r['reviewed'],2);self.assertEqual(len(events),3);self.assertIn(events[-1]['grade']['label'],['Best','Excellent','Good','Inaccuracy','Mistake','Blunder','Forced'])
 def test_cancel(self):
  event=threading.Event();event.set();self.assertTrue(w.handle({'action':'review'},1,event)['cancelled'])
 def test_mate_explanation(self):
  g=w.grade({'cp':-70,'best':'b1c3'},{'cp':-99999,'mate':-1},'g2g4',True,20)
  self.assertEqual(g['label'],'Blunder');self.assertEqual(g['explanation'],'Allows a forced mate in 1.')
 def test_bad_engine(self):
  with self.assertRaises(ValueError):self.run_action('inspect',engine='/this/path/does/not/exist')
 def test_new_custom_position(self):
  r=self.run_action('new',startFen='7k/8/5KQ1/8/8/8/8/8 w - - 0 1')
  self.assertEqual(len(r['nodes'][0]['pieces']),3);self.assertIn('g6g7',r['nodes'][0]['legal'])
 def test_restore_mated_game(self):
  r=self.run_action('restore',moves=['f2f3','e7e5','g2g4','d8h4'],headers={'Result':'0-1'})
  self.assertEqual(r['nodes'][-1]['result'],'0-1');self.assertEqual(r['nodes'][-1]['termination'],'Checkmate')
 def test_stalemate(self):
  r=self.run_action('restore',startFen='7k/5Q2/6K1/8/8/8/8/8 b - - 0 1',headers={'Result':'1/2-1/2'})
  self.assertEqual(r['nodes'][0]['termination'],'Stalemate');self.assertEqual(r['nodes'][0]['result'],'1/2-1/2')
 def test_terminal_bot(self):
  r=self.run_action('bot',moves=['f2f3','e7e5','g2g4','d8h4'],engine='blunder')
  self.assertIsNone(r['move'])
 def test_invalid_recovery(self):
  with self.assertRaises(ValueError):self.run_action('restore',moves=['e2e5'])
 def test_json_transport(self):
  p=subprocess.run([sys.executable,str(ROOT/'backend/worker.py')],input=json.dumps({'id':88,'action':'new'})+'\n',text=True,capture_output=True,timeout=15)
  # EOF triggers graceful shutdown; the already started request must still return JSON.
  messages=[json.loads(s) for s in p.stdout.splitlines()];self.assertTrue(any(m['id']==88 for m in messages))
if __name__=='__main__':unittest.main()
