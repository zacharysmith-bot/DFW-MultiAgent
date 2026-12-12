import argparse,json,pathlib
from dfw_agents.core import LocalModel,Store,Workflow,ROOT,load_submission
p=argparse.ArgumentParser();p.add_argument('command',choices=['start','respond','cohort','history']);p.add_argument('--student',default='S01');p.add_argument('--session');p.add_argument('--answer');p.add_argument('--model',default='Qwen/Qwen2.5-0.5B-Instruct');p.add_argument('--db',default='dfw_private.sqlite3');a=p.parse_args()
store=Store(a.db)
if a.command=='history':out=store.events(a.student,a.session)
else:
    w=Workflow(LocalModel(a.model),store)
    if a.command=='start':out=w.start(a.student,load_submission(ROOT/'submissions'/a.student))
    elif a.command=='cohort':out=w.cohort()
    else:
        if not a.session or not a.answer:p.error('respond requires --session and --answer')
        out=w.respond(a.student,a.session,a.answer)
print(json.dumps(out,indent=2))
