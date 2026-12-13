import unittest,sys,pathlib,json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from semantic_entailment_v48 import independent_nli,decide
from run_v48 import summarize
class Fake:
 def __init__(self,values):self.values=iter(values)
 def __call__(self,a,b):return next(self.values)
E={'entailment':.95,'contradiction':.02,'neutral':.03}
C={'entailment':.02,'contradiction':.96,'neutral':.02}
N={'entailment':.12,'contradiction':.18,'neutral':.70}
class Tests(unittest.TestCase):
 def test_correct_entailment(self):self.assertEqual(independent_nli('Higher rates lower PV','dcf',Fake([E,C]))['prediction'],'correct')
 def test_incorrect_entailment(self):self.assertEqual(independent_nli('Higher rates raise PV','dcf',Fake([C,E]))['prediction'],'incorrect')
 def test_ambiguous(self):self.assertEqual(independent_nli('Rates affect value','dcf',Fake([N,N]))['prediction'],'ambiguous')
 def test_disagreement_abstains(self):
  e={'status':'structured_match','grounded':True,'prediction':'correct'}
  self.assertEqual(decide('x','dcf',e,{'prediction':'incorrect'})['prediction'],'ambiguous')
 def test_no_auto_delivery(self):
  e={'status':'structured_match','grounded':True,'prediction':'correct'}
  self.assertFalse(decide('x','dcf',e,{'prediction':'correct'})['safe_to_deliver'])
 def test_metrics(self):
  x=[{'expected':'incorrect','prediction':'correct','split':'holdout'}]
  self.assertEqual(summarize(x)['incorrect_accepted_as_correct'],1)
if __name__=='__main__':unittest.main()
