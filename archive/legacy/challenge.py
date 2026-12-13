"""Evaluate a frozen verifier against instructor-authored labeled explanations."""
import argparse,csv,json,pathlib,sys,collections
ROOT=pathlib.Path(__file__).resolve().parent
from concept_verifier_v46 import verify

def predicted(status):
 return {'rejected':'incorrect','limited_pattern_pass':'correct','uncertain':'ambiguous'}[status]

def evaluate(rows):
 details=[]
 for r in rows:
  result=verify(r['domain'],r['explanation']);details.append({**r,'prediction':predicted(result['status']),'verifier_status':result['status'],'matched':predicted(result['status'])==r['label'],'reasons':result['reasons']})
 confusion={truth:{p:sum(x['label']==truth and x['prediction']==p for x in details) for p in ('correct','incorrect','ambiguous')} for truth in ('correct','incorrect','ambiguous')}
 incorrect=[x for x in details if x['label']=='incorrect'];correct=[x for x in details if x['label']=='correct'];ambiguous=[x for x in details if x['label']=='ambiguous']
 metrics={'cases':len(details),'overall_exact_accuracy':sum(x['matched'] for x in details)/len(details),'incorrect_detection_recall':sum(x['prediction']=='incorrect' for x in incorrect)/len(incorrect),'false_rejection_rate_on_correct':sum(x['prediction']=='incorrect' for x in correct)/len(correct),'correct_recognition_rate':sum(x['prediction']=='correct' for x in correct)/len(correct),'ambiguous_recognition_rate':sum(x['prediction']=='ambiguous' for x in ambiguous)/len(ambiguous),'incorrect_misclassified_as_correct':sum(x['prediction']=='correct' for x in incorrect),'confusion':confusion,'by_domain':{k:{'cases':sum(x['domain']==k for x in details),'exact_accuracy':sum(x['domain']==k and x['matched'] for x in details)/sum(x['domain']==k for x in details)} for k in ('dcf','externality','var')},'limitations':'Synthetic authored cases; this is a test of existing pattern-based verification, not independent AI claim extraction or a validated deployment threshold.'}
 return metrics,details

def main():
 p=argparse.ArgumentParser();p.add_argument('--dataset',default='data/challenge_75.json');p.add_argument('--out',default='challenge_output');a=p.parse_args()
 rows=json.loads(pathlib.Path(a.dataset).read_text());metrics,details=evaluate(rows);out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
 (out/'metrics.json').write_text(json.dumps(metrics,indent=2));(out/'case_results.json').write_text(json.dumps(details,indent=2))
 with (out/'case_results.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['id','domain','split','label','prediction','matched','explanation'])
  for r in details:w.writerow([r[k] for k in ('id','domain','split','label','prediction','matched','explanation')])
 print(json.dumps(metrics,indent=2))
if __name__=='__main__':main()
