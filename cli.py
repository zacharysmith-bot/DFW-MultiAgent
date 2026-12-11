import argparse,json,os,pathlib
from dfw_agents.core import ChatModel,Store,Workflow,ROOT,load_submission
p=argparse.ArgumentParser(description='DFW genuine multi-agent workflow')
p.add_argument('command',choices=['start','respond','cohort','history']);p.add_argument('--student',default='S01');p.add_argument('--session');p.add_argument('--answer');p.add_argument('--db',default='dfw_private.sqlite3');p.add_argument('--folder');args=p.parse_args()
w=Workflow(ChatModel(),Store(args.db))
try:
 if args.command=='start':result=w.start(args.student,load_submission(args.folder or ROOT/'submissions'/args.student),args.session)
 elif args.command=='respond':
  if not args.session or not args.answer: p.error('respond requires --session and --answer')
  result=w.respond(args.student,args.session,args.answer)
 elif args.command=='cohort':result=w.cohort()
 else:result=w.store.events(args.student,args.session)
 print(json.dumps(result,indent=2))
except Exception as e:
 p.exit(1,f'Agent workflow failed: {e}\nCheck that your LLM endpoint is running and returning structured JSON. No synthetic AI output was substituted.\n')
