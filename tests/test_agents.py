import tempfile,unittest,pathlib
from dfw_agents.core import Workflow,Store,ROOT,load_submission,check_files
class FakeModel:
    def complete(self,role,payload,fields):
        outputs={
          'assessment_agent':{'evidence_by_criterion':{'problem':'too broad'},'summary':'gap'},
          'diagnostic_agent':{'priority_competency':'problem','observed_gap':'no limit','hypothesis':'may misunderstand constraints','uncertainty':'could be omission'},
          'instruction_agent':{'strategy':'contrast','explanation':'specificity','worked_example':'new example','practice_prompt':'try one'},
          'reassessment_author_agent':{'question':'Identify an audience and limit in a new scenario','scoring_guide':'specific and measurable','expected_evidence':'both'},
          'reassessment_evaluator_agent':{'score':2,'evidence':'partial','feedback':'add a limit','next_step':'practice'},
          'cohort_intelligence_agent':{'patterns':['constraint omission'],'instructional_changes':['add example'],'limitations':'synthetic'}}
        return outputs[role]
class TestWorkflow(unittest.TestCase):
    def test_full_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=Workflow(FakeModel(),Store(pathlib.Path(tmp)/'events.db'))
            start=w.start('S01',load_submission(ROOT/'submissions/S01'))
            self.assertEqual(start['status'],'awaiting_response')
            self.assertNotIn('scoring_guide',start['reassessment'])
            result=w.respond('S01',start['session'],'I would help commuters with $25 weekly travel budgets')
            self.assertEqual(result['status'],'instructor_review')
            self.assertEqual(len(w.store.events('S01',start['session'])),9)
            self.assertEqual(w.cohort()['patterns'],['constraint omission'])
    def test_twenty_folders(self):
        self.assertEqual(len(list((ROOT/'submissions').glob('S[0-9][0-9]'))),20)
        self.assertEqual(check_files(load_submission(ROOT/'submissions/S01'))['ai_log_entries'],3)
if __name__=='__main__':unittest.main()
