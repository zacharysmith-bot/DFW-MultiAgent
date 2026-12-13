"""Publish explicitly approved synthetic experiment results only. No model inference."""
import argparse,json,pathlib,re

def publish(source,destination):
    source=pathlib.Path(source);data=json.loads(source.read_text(encoding='utf8'))
    m=data.get('manifest',{});rows=data.get('records',[])
    if m.get('schema_version')!='3.0' or m.get('synthetic') is not True or not m.get('instructor_review_required'):
        raise ValueError('Invalid or non-synthetic experiment manifest')
    if m.get('case_count')!=len(rows) or not rows or len(rows)>20:raise ValueError('Invalid case count')
    if m.get('mode') not in ('ai','approved_fallback'):raise ValueError('Unknown experiment mode')
    if not re.fullmatch(r'[0-9A-Za-z_-]{1,80}',str(m.get('experiment_id',''))):raise ValueError('Unsafe run identifier')
    for r in rows:
        if r.get('instructor_review_required') is not True or r.get('competency') not in ('problem','communication','ai_use'):
            raise ValueError('Invalid review or competency record')
        if any(k in r for k in ('email','student_email','real_name','student_name','ssn')):raise ValueError('Potentially identifying field')
    # Approval is a separate GitHub workflow dispatch by a repository maintainer.
    m['approved_for_publication']=True
    m['publication_note']='Manually approved for publication as synthetic experimental output; not instructor-rated feedback.'
    destination=pathlib.Path(destination);destination.mkdir(parents=True,exist_ok=True)
    (destination/'current_experiment.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    history=destination/'experiments';history.mkdir(exist_ok=True)
    (history/(m['experiment_id']+'.json')).write_text(json.dumps(data,indent=2),encoding='utf8')
    index_path=destination/'experiment_history.json'
    index=json.loads(index_path.read_text()) if index_path.exists() else []
    index=[m]+[x for x in index if x.get('experiment_id')!=m['experiment_id']]
    index_path.write_text(json.dumps(index[:25],indent=2),encoding='utf8')
    return m
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--destination',default='docs/data');args=p.parse_args();print(json.dumps(publish(args.source,args.destination),indent=2))
