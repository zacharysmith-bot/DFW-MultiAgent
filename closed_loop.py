"""DFW closed-loop pilot: initial evidence -> intervention -> new answer -> feedback -> second attempt.
Synthetic data only. Optional local Qwen review, never silently substituted for rule checks.
"""
import argparse,csv,json,pathlib,collections
from reassessment import evaluate,QUESTIONS
ROOT=pathlib.Path(__file__).resolve().parent

# Deliberately synthetic *second* responses to test transition logic, not causal learning.
REVISIONS={
'S02':'Clinic receptionists need to schedule 18 patient appointments per day.',
'S03':'Clinic nurses need a better appointment app.',
'S05':'Clinic receptionists need to handle 25 patient appointments per day.',
'S07':'Clinic schedulers need to book 30 patient visits per day.',
'S09':'Open shifts.xlsx in Excel. First select the Schedule sheet and enter the date.',
'S10':'Open shifts.xlsx in Excel. First choose the Schedule tab and enter a date.',
'S12':'Open shifts.xlsx.',
'S14':'Open shifts.xlsx in Excel. First select the Schedule sheet and enter a date.',
'S16':'Asked AI to create a budget chart; checked the figures against spreadsheet totals and corrected the labels.',
'S17':'Asked AI for a budget graph.',
'S19':'AI suggested a budget chart; I kept it after checking its axis labels against spreadsheet data.'}

def read_initial(student_id, competency, submission_root):
    """Read actual synthetic submission files and audit when available; otherwise mark unavailable."""
    folder=pathlib.Path(submission_root)/student_id if submission_root else None
    if not folder or not folder.is_dir():return {'available':False,'gap_detected':None,'evidence':None}
    try:
        from dfw_agents.core import audit
        files={name:(folder/name).read_text() if (folder/name).exists() else '' for name in ('spec.json','README.md','ai_log.jsonl')}
        result=audit(files)
        return {'available':True,'gap_detected':bool(result['gaps'][competency]),'evidence':result['evidence'][competency],'gaps':result['gaps'][competency]}
    except (ImportError,ValueError,KeyError,OSError) as exc:
        return {'available':False,'gap_detected':None,'error':type(exc).__name__}

def intervention(competency,missing):
    hints={
      'problem':'Identify the exact user, add a numerical time/budget/capacity constraint, and connect both in one sentence.',
      'communication':'Name the precise file, identify the application, and specify the first action another reader can take.',
      'ai_use':'Describe the actual AI task and what you independently checked, corrected, rejected, or kept, with evidence.'}
    return {'competency':competency,'strategy':'targeted worked-example and guided revision','feedback':missing,'instruction':hints[competency], 'new_assessment':QUESTIONS[competency]['question']}

def run(rows,submission_root=None,model=None):
    records=[]
    for row in rows:
        sid=row['student_id'];key=row['competency'];answer=row['answer']
        initial=read_initial(sid,key,submission_root)
        first=evaluate(key,answer)
        record={'student_id':sid,'competency':key,'initial_submission_audit':initial,'question':QUESTIONS[key]['question'],'attempts':[{'attempt':1,'answer':answer,'evaluation':first}], 'synthetic':True}
        if first['score']==4:
            record['decision']='provisional_evidence_met_instructor_review'
        else:
            support=intervention(key,first['feedback']);record['intervention']=support
            revision=REVISIONS.get(sid)
            if revision:
                second=evaluate(key,revision)
                record['attempts'].append({'attempt':2,'answer':revision,'evaluation':second})
                record['decision']='provisional_evidence_met_instructor_review' if second['score']==4 else 'further_instruction_required'
            else:record['decision']='awaiting_second_attempt'
        if model is not None:
            try:
                latest=record['attempts'][-1]
                ai=model.complete('reassessment_evaluator_agent',{'competency':key,'approved_scoring_guide':QUESTIONS[key]['guide'],'student_answer':latest['answer'],'rule_based_signals':latest['evaluation']['signals'],'task':'Provide evidence-based feedback, and identify uncertainty. Do not claim mastery.'},{'feedback':'string','evidence':'string','uncertainty':'string'})
                record['optional_ai_review']={'status':'generated','content':ai}
            except (ValueError,KeyError,TypeError,RuntimeError) as exc:
                record['optional_ai_review']={'status':'failed','error_type':type(exc).__name__}
        records.append(record)
    return records

def summarize(records):
    first=collections.Counter(str(r['attempts'][0]['evaluation']['score']) for r in records)
    latest=collections.Counter(str(r['attempts'][-1]['evaluation']['score']) for r in records)
    improved=sum(len(r['attempts'])>1 and r['attempts'][-1]['evaluation']['score']>r['attempts'][0]['evaluation']['score'] for r in records)
    return {'synthetic':True,'students':len(records),'first_attempt_scores':dict(first),'latest_attempt_scores':dict(latest),'students_with_second_attempt':sum(len(r['attempts'])>1 for r in records),'improved_between_synthetic_attempts':improved,'provisional_evidence_met':sum(r['decision']=='provisional_evidence_met_instructor_review' for r in records),'instructor_review_required_for_all':True,'interpretation':'Demonstrates system transitions with fabricated answers; does not measure causal learning gains.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',default='hypothetical_responses.csv');p.add_argument('--submission-root',default='submissions');p.add_argument('--out',default='closed_loop_output');p.add_argument('--ai-review',action='store_true');args=p.parse_args()
    with open(args.input,encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    model=None
    if args.ai_review:
        from dfw_agents.core import LocalModel
        model=LocalModel()
    records=run(rows,args.submission_root,model);summary=summarize(records)
    out=pathlib.Path(args.out);out.mkdir(parents=True,exist_ok=True)
    (out/'learning_records.json').write_text(json.dumps(records,indent=2))
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    with (out/'learning_records.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['student_id','competency','initial_gap_detected','attempt_1_score','attempt_2_score','decision','ai_review_status'])
        for r in records:
            scores=[x['evaluation']['score'] for x in r['attempts']]
            writer.writerow([r['student_id'],r['competency'],r['initial_submission_audit']['gap_detected'],scores[0],scores[1] if len(scores)>1 else '',r['decision'],r.get('optional_ai_review',{}).get('status','not_requested')])
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
