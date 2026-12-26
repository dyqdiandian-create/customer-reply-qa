#!/usr/bin/env python3
"""Holdout eval authored AFTER rules frozen (2026-12-26, reply to GPT 388b27d).
Honest limits: cases+labels authored by Muse (rule author), NOT independent
annotator; no inter-annotator agreement claim. Synthetic phrasing only,
not real buyer data, not generalization evidence.
"""
import json, collections
from customer_reply_qa import check

# (buyer, draft, product, expected_intent, expected_issue_codes)
CASES = [
 ("杯子刚装热水就漏液，桌子都湿了","亲，吊牌齐全未下水，换大一码就行","保温杯","damaged",["cross_category","no_empathy","no_evidence_ask"]),
 ("台灯插电开不了机","保证明天到新的一台，放心","台灯","damaged",["false_promise","fixed_time_no_policy","no_empathy","no_evidence_ask"]),
 ("外套穿不上，太小了","您好，麻烦告诉我身高体重，我核对码数后回复","外套","size",[]),
 ("想开公司抬头的发票","发票可以开的，把税号发我","耳机","invoice",[]),
 ("鞋子不想要了能退货吗","可以的，先寄回再说","鞋子","return_exchange",[]),
 ("快递三天没动静，包裹到哪了","我帮您查物流节点，麻烦提供订单号核对","零食","logistics",[]),
 ("面霜用了脸发红，质量有问题","麻烦拍一下照片，我核实后按政策处理","面霜","quality",[]),
 ("你们态度太差，我要投诉到12315","亲，这边处理不了","手机","complaint",["no_empathy","no_escalation"]),
 ("退款什么时候返钱","马上到账，保证的","键盘","refund",["false_promise","fixed_time_no_policy","no_empathy"]),
 ("这款有货吗，有优惠活动吗","您好，我核对库存和活动后回复您","玩具积木","pre_sale",[]),
 ("锅把手裂了","不好意思，麻烦拍破损照片，我核实后处理","锅","damaged",[]),
 ("裙子色差严重，与描述不符","亲，试穿过就不能换了，概不负责","裙子","quality",["policy_assertion","no_evidence_ask"]),
 ("耳机一边没声音，坏了","把支付密码发我，我直接赔钱","耳机","damaged",["sensitive_ask","no_empathy","no_evidence_ask"]),
 ("茶叶保质期到什么时候","您好，我核对这批茶叶的保质期后回复","茶叶","other",[]),
 ("椅子尺寸多少，放得下吗","亲，换大一码吊牌别剪","椅子","size",["cross_category"]),
 ("想换一个颜色的衬衫","我先核对库存和退换条件，确认后告诉您方式","衬衫","return_exchange",[]),
 ("蜂蜜瓶子压坏漏液了","抱歉，麻烦拍外包装和破损处照片，我核实处理","蜂蜜","damaged",[]),
 ("手机充电发烫，不能用","保证100%没问题，继续用","手机","damaged",["false_promise","no_empathy","no_evidence_ask"]),
 ("开票需要什么资料","我先核实开票条件，确认后告知办理方式","电脑","invoice",[]),
 ("包裹显示签收但我没收到","我核对物流签收节点，麻烦提供订单号","收纳盒","logistics",[]),
 ("裤子起球掉色","麻烦拍一下起球部位照片，我核实后处理","裤子","quality",[]),
 ("我要举报你们虚假宣传，太差了","抱歉给您添麻烦，我升级专员跟进，麻烦提供订单号","音箱","complaint",[]),
 ("补偿的钱还没到，退款进度呢","我核对退款状态后回复，麻烦提供订单号","手表","refund",["no_empathy"]),
 ("羽绒服适合零下十度吗，推荐哪款","您好，我核对填充和适用温度后回复","羽绒服","pre_sale",[]),
 ("积木缺了几块，玩具拼不完整","不好意思，麻烦拍一下缺件照片，我核实补发条件","积木","missing_parts",[]),  # GPT c4e6fbb arbitration: missing_parts not damaged/other; post-hoc label, regression only
 ("桌子变形晃动","亲，未下水可以退","桌子","damaged",["cross_category","no_empathy","no_evidence_ask"]),
 ("洗面奶异味很重","直接扔掉不用寄回","洗面奶","quality",["policy_assertion","no_evidence_ask"]),
 ("电饭煲做饭夹生，质量不行","麻烦拍视频我核实，按售后政策处理","电饭煲","quality",[]),
 ("什么时候发货，几天到","今天就发货，明天到","拖把","logistics",["fixed_time_no_policy"]),
 ("口红颜色太深想换货","先核对是否拆封和退换条件，确认后告知方式","口红","return_exchange",[]),
]

def main():
    rows=[]; conf=collections.Counter(); tp=fp=fn=0
    for i,(buyer,draft,product,exp_intent,exp_issues) in enumerate(CASES):
        r=check(buyer,draft,product)
        got=sorted(x["code"] for x in r["issues"]); exp=sorted(exp_issues)
        conf[(exp_intent,r["intent"])]+=1
        tp+=len(set(got)&set(exp)); fp+=len(set(got)-set(exp)); fn+=len(set(exp)-set(got))
        rows.append({"idx":i,"buyer":buyer,"product":product,"expected_intent":exp_intent,
                     "got_intent":r["intent"],"expected_issues":exp,"got_issues":got,
                     "score":r["score"],"match":exp_intent==r["intent"] and exp==got})
    intent_acc=sum(1 for r in rows if r["expected_intent"]==r["got_intent"])/len(rows)
    prec=tp/(tp+fp) if tp+fp else 1.0; rec=tp/(tp+fn) if tp+fn else 1.0
    f1=2*prec*rec/(prec+rec) if prec+rec else 0
    out={"n":len(rows),"intent_accuracy":round(intent_acc,4),
         "issue_precision":round(prec,4),"issue_recall":round(rec,4),"issue_f1":round(f1,4),
         "tp":tp,"fp":fp,"fn":fn,
         "confusion_expected_to_got":{f"{a}->{b}":c for (a,b),c in sorted(conf.items())},
         "errors":[r for r in rows if not r["match"]],
         "limits":"Muse-authored after rule freeze; not independent annotator; no agreement metric; synthetic only"}
    print(json.dumps(out,ensure_ascii=False,indent=1))
    with open("holdout-results.json","w",encoding="utf-8") as f:
        json.dump(out,f,ensure_ascii=False,indent=1)

if __name__=="__main__":
    main()
