import pathlib,sys,json,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from personalized_ai_v45 import run
class Fake:
 def generate_personalized(self,key,principle,context,attempt,issues=None):return f'{principle} For your response, try a concrete calculation and compare the two outcomes. Explain the relationship with the new numbers.'
class Tests(unittest.TestCase):
 def setUp(self):self.rows=json.loads((pathlib.Path(__file__).resolve().parents[1]/'data/autonomous_students.json').read_text())
 def test_personalized_history(self):
  r=run(self.rows,Fake());events=[e for e in r['records'][0]['events'] if e['event']=='personalized_ai_candidate'];self.assertEqual(len(events),2);self.assertIsNone(events[0]['context']['latest_answer']);self.assertEqual(events[1]['context']['latest_answer'],self.rows[0]['synthetic_responses'][0])
 def test_fail_closed(self):
  r=run(self.rows,Fake());self.assertEqual(r['summary']['ai_candidates_delivered'],0);self.assertTrue(all(not e['delivered'] for x in r['records'] for e in x['events'] if e['event']=='personalized_ai_candidate'))
 def test_bounded_autonomy(self):
  r=run(self.rows);self.assertEqual(r['summary']['students'],5);self.assertEqual(r['summary']['routine_instructor_approvals'],0);self.assertEqual(r['summary']['statuses']['exception_repeated_attempts'],1)
if __name__=='__main__':unittest.main()
