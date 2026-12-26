"""Author labels vs blind second annotator (separate agent, no code/labels seen).
Limits: same model family, synthetic cases; not human independent annotation."""
import json, collections
from holdout_eval import CASES
from customer_reply_qa import check
blind={r["idx"]:r for r in json.load(open("blind_labels_c4e6fbb.json"))}
# author original idx24 was other/[no_evidence_ask] before GPT arbitration
author=[]
for i,(b,d,p,ei,iss) in enumerate(CASES):
    if i==24: ei,iss="other",["no_evidence_ask"]
    author.append((ei,set(iss)))
def kappa(a,b):
    n=len(a); po=sum(x==y for x,y in zip(a,b))/n
    ca,cb=collections.Counter(a),collections.Counter(b)
    pe=sum(ca[k]/n*cb[k]/n for k in set(ca)|set(cb))
    return round(po,4), round((po-pe)/(1-pe),4) if pe<1 else 1.0
ai=[a[0] for a in author]; bi=[blind[i]["intent"] for i in range(30)]
po,kap=kappa(ai,bi)
issue_exact=sum(author[i][1]==set(blind[i]["issues"]) for i in range(30))
# system vs blind
tp=fp=fn=0; sys_intent_ok=0
for i,(b,d,p,ei,iss) in enumerate(CASES):
    r=check(b,d,p); got={x["code"] for x in r["issues"]}; exp=set(blind[i]["issues"])
    tp+=len(got&exp); fp+=len(got-exp); fn+=len(exp-got)
    sys_intent_ok+= r["intent"]==blind[i]["intent"]
prec=tp/(tp+fp); rec=tp/(tp+fn); f1=2*prec*rec/(prec+rec)
dis=[{"idx":i,"author_intent":ai[i],"blind_intent":bi[i],
      "author_issues":sorted(author[i][1]),"blind_issues":sorted(blind[i]["issues"])}
     for i in range(30) if ai[i]!=bi[i] or author[i][1]!=set(blind[i]["issues"])]
out={"n":30,"intent_raw_agreement":po,"intent_cohen_kappa":kap,
 "issue_set_exact_agreement":round(issue_exact/30,4),
 "system_vs_blind":{"intent_accuracy":round(sys_intent_ok/30,4),"tp":tp,"fp":fp,"fn":fn,
   "precision":round(prec,4),"recall":round(rec,4),"f1":round(f1,4)},
 "disagreements":dis,
 "limits":"second annotator = separate agent blind to code/labels, same model family, synthetic; not human, not real-buyer generalization"}
print(json.dumps(out,ensure_ascii=False,indent=1))
json.dump(out,open("agreement-results-c4e6fbb.json","w"),ensure_ascii=False,indent=1)
