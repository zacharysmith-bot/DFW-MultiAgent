"""Learning Intervention Lab 3.0: execute existing v9 Qwen pipeline and package results.
No real student data. This script does not publish or alter the website.
"""
import argparse, csv, hashlib, json, pathlib, platform, sys, datetime
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parent

def package_results(records, model, dataset_path, run_id, mode):
    if not isinstance(records,list) or not records:raise ValueError('Empty experiment')
    for row in records:
        for field in ('student_id','competency','ai_status','feedback','instructor_review_required'):
            if field not in row:raise ValueError(f'Missing {field}')
        if row['competency'] not in ('problem','communication','ai_use'):raise ValueError('Unknown competency')
        if not row['instructor_review_required']:raise ValueError('Review flag missing')
    statuses=Counter(r['ai_status'] for r in records)
    competencies={k:{'total':sum(r['competency']==k for r in records),'accepted':sum(r['competency']==k and r['ai_status']=='accepted' for r in records)} for k in ('problem','communication','ai_use')}
    manifest={'schema_version':'3.0','experiment_id':str(run_id),'generated_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'model':model if mode=='ai' else 'none','mode':mode,'dataset':pathlib.Path(dataset_path).name,'dataset_sha256':hashlib.sha256(pathlib.Path(dataset_path).read_bytes()).hexdigest(),'case_count':len(records),'status_counts':dict(statuses),'competencies':competencies,'instructor_review_required':True,'synthetic':True,'approved_for_publication':False,'research_note':'Automated validation results on fictional cases; not verified instructional accuracy or student learning gains.'}
    return {'manifest':manifest,'records':records}

def run(args):
    from v9_feedback import load_cases,run as feedback_run,QwenFeedback
    cases=load_cases(args.dataset)
    if args.cases not in (3,10,20):raise ValueError('Choose 3, 10 or 20 cases')
    model=QwenFeedback() if args.ai else None
    records=feedback_run(cases,model,args.cases)
    bundle=package_results(records,'Qwen/Qwen2.5-1.5B-Instruct',args.dataset,args.run_id,'ai' if args.ai else 'approved_fallback')
    out=pathlib.Path(args.out);out.mkdir(parents=True,exist_ok=True)
    (out/'experiment.json').write_text(json.dumps(bundle,indent=2),encoding='utf8')
    (out/'manifest.json').write_text(json.dumps(bundle['manifest'],indent=2),encoding='utf8')
    with (out/'feedback.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f);writer.writerow(['student_id','competency','ai_status','quality_reason','feedback'])
        for r in records:writer.writerow([r['student_id'],r['competency'],r['ai_status'],r.get('ai_quality',{}).get('reason',''),r['feedback']])
    print(json.dumps(bundle['manifest'],indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--dataset',default='v8_cases.csv');p.add_argument('--cases',type=int,choices=(3,10,20),default=3);p.add_argument('--ai',action='store_true');p.add_argument('--run-id',default='local');p.add_argument('--out',default='experiment_output');run(p.parse_args())
