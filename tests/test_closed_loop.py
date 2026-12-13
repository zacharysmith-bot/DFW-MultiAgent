import unittest,pathlib,sys,csv
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from closed_loop import run,summarize
ROOT=pathlib.Path(__file__).resolve().parents[1]
class TestClosedLoop(unittest.TestCase):
 def test_twenty_trajectories(self):
  with (ROOT/'archive/legacy/hypothetical_responses.csv').open(newline='') as f:rows=list(csv.DictReader(f))
  records=run(rows,None);s=summarize(records)
  self.assertEqual(len(records),20)
  self.assertEqual(s['students'],20)
  self.assertTrue(s['students_with_second_attempt']>0)
  self.assertTrue(s['improved_between_synthetic_attempts']>0)
 def test_no_invented_mastery(self):
  records=run([{'student_id':'S02','competency':'problem','answer':'Help patients get appointments.'}],None)
  self.assertEqual(records[0]['decision'],'provisional_evidence_met_instructor_review')
  self.assertTrue(records[0]['attempts'][-1]['evaluation']['review_required'])
 def test_no_revision_stays_pending(self):
  r=run([{'student_id':'S99','competency':'problem','answer':'Build app'}],None)[0]
  self.assertEqual(r['decision'],'awaiting_second_attempt')
if __name__=='__main__':unittest.main()
