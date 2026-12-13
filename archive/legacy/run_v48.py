"""Run independent NLI challenge. Uses existing frozen data/challenge_75.json."""
import argparse,json,pathlib,collections
from semantic_entailment_v48 import NLIModel,independent_nli
ROOT=pathlib.Path(__file__).resolve().parent

def evaluate(rows,classifier):
    results=[]
    for r in rows:
        verdict=independent_nli(r['explanation'],r['domain'],classifier)
        results.append({'id':r['id'],'domain':r['domain'],'split':r['split'],'expected':r['label'],'prediction':verdict['prediction'],'reason':verdict['reason'],'scores':verdict['scores'],'instructor_oversight':True})
    return results

def summarize(rows):
    classes=('correct','incorrect','ambiguous')
    matrix={a:{b:sum(r['expected']==a and r['prediction']==b for r in rows) for b in classes} for a in classes}
    ratio=lambda a,b:round(a/b,4) if b else None
    return {'cases':len(rows),'accuracy':ratio(sum(r['expected']==r['prediction'] for r in rows),len(rows)),
      'incorrect_detection_recall':ratio(matrix['incorrect']['incorrect'],sum(matrix['incorrect'].values())),
      'incorrect_accepted_as_correct':matrix['incorrect']['correct'],
      'false_rejection_rate':ratio(matrix['correct']['incorrect'],sum(matrix['correct'].values())),
      'ambiguous_recognition':ratio(matrix['ambiguous']['ambiguous'],sum(matrix['ambiguous'].values())),
      'confusion':matrix,'by_split':{s:{'cases':sum(r['split']==s for r in rows),'accuracy':ratio(sum(r['split']==s and r['expected']==r['prediction'] for r in rows),sum(r['split']==s for r in rows))} for s in ('development','holdout')},
      'synthetic':True,'automatic_ai_delivery_enabled':False,'note':'NLI hypothesis testing is independent of concept extraction but is not full semantic proof.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--dataset',default='data/challenge_75.json');p.add_argument('--out',default='v48_output');args=p.parse_args()
    data=json.loads(pathlib.Path(args.dataset).read_text())
    if len(data)!=75:raise ValueError('Expected frozen 75-case benchmark')
    results=evaluate(data,NLIModel());out=pathlib.Path(args.out);out.mkdir(parents=True,exist_ok=True)
    (out/'case_results.json').write_text(json.dumps(results,indent=2))
    (out/'metrics.json').write_text(json.dumps(summarize(results),indent=2))
    print(json.dumps(summarize(results),indent=2))
if __name__=='__main__':main()
