import argparse,json,pathlib
from structured_verifier_v47 import LocalExtractor,evaluate,metrics
p=argparse.ArgumentParser();p.add_argument('--dataset',default='data/challenge_75.json');p.add_argument('--out',default='v47_output');a=p.parse_args()
rows=json.loads(pathlib.Path(a.dataset).read_text());results=evaluate(rows,LocalExtractor());out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
(out/'case_results.json').write_text(json.dumps(results,indent=2));(out/'metrics.json').write_text(json.dumps(metrics(results),indent=2));print(json.dumps(metrics(results),indent=2))
