"""V4.8 independent verification experiment: extraction is never its own proof.
A separately prompted NLI classifier evaluates the original passage against
canonical hypotheses. Conservative fail-closed agreement policy.
"""
import json, re
CONTRACTS={
'dcf':('For unchanged positive future cash flows, a higher discount rate decreases present value.','For unchanged positive future cash flows, a higher discount rate increases present value.'),
'externality':('With a negative production externality, unregulated market quantity exceeds socially efficient quantity.','With a negative production externality, unregulated market quantity is below socially efficient quantity.'),
'var':('Value at Risk is a threshold that losses can exceed.','Value at Risk is a maximum loss that cannot be exceeded.')}

def independent_nli(passage, domain, classifier, threshold=.80, margin=.20):
    """NLI labels from an independent sequence classifier, not the extractor.
    Require entailment of one hypothesis AND contradiction of the opposite.
    """
    if domain not in CONTRACTS:raise ValueError('unknown domain')
    findings=[]
    for hypothesis in CONTRACTS[domain]:
        scores=classifier(passage,hypothesis)
        if not isinstance(scores,dict) or not all(k in scores for k in ('entailment','contradiction','neutral')):
            return {'prediction':'ambiguous','reason':'invalid_nli_output','scores':findings}
        if any(not isinstance(scores[k],(int,float)) or not 0<=scores[k]<=1 for k in scores):
            return {'prediction':'ambiguous','reason':'invalid_nli_scores','scores':findings}
        findings.append(scores)
    a,b=findings
    if a['entailment']>=threshold and b['contradiction']>=threshold and a['entailment']-a['contradiction']>=margin:
        pred='correct'
    elif b['entailment']>=threshold and a['contradiction']>=threshold and b['entailment']-b['contradiction']>=margin:
        pred='incorrect'
    else:pred='ambiguous'
    return {'prediction':pred,'reason':'independent_nli_consensus' if pred!='ambiguous' else 'nli_uncertain','scores':findings}

def decide(passage,domain,extraction,nli):
    """Fail closed when extraction and independent NLI disagree or NLI abstains."""
    # Extractor must have a grounded quote and recognized relationship.
    if not extraction.get('grounded') or extraction.get('status')!='structured_match':
        return {'prediction':'ambiguous','reason':'extraction_unverified','safe_to_deliver':False}
    if nli['prediction']=='ambiguous' or nli['prediction']!=extraction['prediction']:
        return {'prediction':'ambiguous','reason':'verifier_disagreement_or_uncertainty','safe_to_deliver':False}
    # This is a benchmark decision, NOT certification of all material claims in a longer explanation.
    return {'prediction':nli['prediction'],'reason':'dual_check_agreement','safe_to_deliver':False}

class NLIModel:
    def __init__(self,model_id='cross-encoder/nli-deberta-v3-small'):
        from transformers import AutoTokenizer,AutoModelForSequenceClassification
        import torch
        torch.set_num_threads(4)
        self.tokenizer=AutoTokenizer.from_pretrained(model_id)
        self.model=AutoModelForSequenceClassification.from_pretrained(model_id).eval()
        self.labels={str(v).lower():int(k) for k,v in self.model.config.id2label.items()}
        if not all(any(x in name for name in self.labels) for x in ('entail','contradict','neutral')):
            raise ValueError('NLI model labels unavailable')
    def __call__(self,premise,hypothesis):
        import torch
        inputs=self.tokenizer(premise,hypothesis,return_tensors='pt',truncation=True,max_length=384)
        with torch.no_grad():probs=torch.softmax(self.model(**inputs).logits[0],dim=-1).tolist()
        return {key:next(probs[idx] for name,idx in self.labels.items() if key in name) for key in ('entailment','contradiction','neutral')}
