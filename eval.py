#!/usr/bin/env python3
"""合成标注评测(无真实买家数据): 意图准确率/问题检出P-R-F1/改写合规率 vs 关键词基线"""
import json
from customer_reply_qa import check, classify

# (buyer, draft, product, expected_intent, expected_issue_codes)
CASES = [
 ("耳机收到就坏了开不了机","亲保证明天到新机","耳机","damaged",{"false_promise","fixed_time_no_policy","no_empathy","no_evidence_ask"}),
 ("保温杯漏水我要投诉你们","未下水吊牌齐全换大一码","保温杯","complaint",{"cross_category","no_empathy","no_escalation"}),
 ("衣服尺码太小穿不上想换大一码","抱歉亲，麻烦提供订单号我核对换货条件","衣服","size",set()),
 ("快递到哪了三天没收到","抱歉让您久等，我查一下物流节点回复您","衣服","logistics",set()),
 ("我要退款退钱","保证立即退款到账","耳机","refund",{"false_promise","fixed_time_no_policy","no_empathy"}),
 ("台灯碎了破损严重","麻烦拍破损照片发我，抱歉给您添麻烦","台灯","damaged",set()),
 ("发票怎么开抬头写公司","麻烦提供订单号","台灯","invoice",{"over_ask_order"}),
 ("这款有货吗有优惠吗","有货的亲，活动我核对后回复您","护肤套装","pre_sale",set()),
 ("质量太差掉色严重","亲这是正常现象","衣服","quality",{"no_evidence_ask"}),
 ("我要退货不想要了","抱歉亲，麻烦提供订单号核对退货条件","鞋","return_exchange",set()),
 ("电饭煲不能用我要投诉差评","亲消消气保证处理好","电饭煲","complaint",{"false_promise","no_empathy","no_escalation"}),
 ("玩具车裂了变形了","不用寄回直接扔掉，我们补发","玩具车","damaged",{"policy_assertion","no_empathy","no_evidence_ask"}),
 ("护肤套装用了过敏质量问题","抱歉，麻烦拍照片发我核实处理","护肤套装","quality",set()),
 ("包裹还没发货催一下","抱歉，今天就发货保证明天到","衣服","logistics",{"false_promise","fixed_time_no_policy"}),
 ("裙子大小不合适码数不对","抱歉，告诉我身高体重帮您核对尺码","裙子","size",set()),
 ("赔偿我损失退钱","无条件全额赔您","耳机","refund",{"false_promise","no_empathy"}),
 ("键盘坏了几个键不能用","把验证码发我查一下","键盘","damaged",{"sensitive_ask","no_empathy","no_evidence_ask"}),
 ("零食保质期快到了质量","抱歉，麻烦拍保质期照片发我核实","零食","quality",set()),
 ("换货换一个颜色","抱歉亲提供订单号我核对","衣服","return_exchange",set()),
 ("适合送人吗推荐一下","适合的亲，我核对库存活动回复您","保温杯","pre_sale",set()),
]
# 扩到60: 三种草稿变体(原稿/合规稿/空泛稿), 标签随变体调整
expanded=[]
for buyer,draft,prod,intent,issues in CASES:
    expanded.append((buyer,draft,prod,intent,issues))
    good="您好，非常抱歉给您添麻烦了。麻烦提供订单号和相关照片，我核清后按售后政策回复您，投诉可升级专员处理。"
    expanded.append((buyer,good,prod,intent,set()))
    expanded.append((buyer,"亲好的","",intent,{"too_short"} | ({"no_empathy"} if intent in("complaint","damaged","refund") else set()) | ({"no_escalation"} if intent=="complaint" else set()) | ({"no_evidence_ask"} if intent in("damaged","quality") else set())))

def baseline_intent(text):
    for kw,name in [("退","refund"),("快递","logistics"),("坏","damaged"),("发票","invoice")]:
        if kw in text: return name
    return "other"

tp=fp=fn=0; intent_ok=base_ok=0; rewrite_clean=0
for buyer,draft,prod,intent,exp in expanded:
    r=check(buyer,draft,prod)
    got={i["code"] for i in r["issues"]}
    tp+=len(got&exp); fp+=len(got-exp); fn+=len(exp-got)
    intent_ok+= r["intent"]==intent
    base_ok+= baseline_intent(buyer)==intent
    rw=check(buyer,r["rewrite"],prod)
    bad={i["code"] for i in rw["issues"]} & {"false_promise","fixed_time_no_policy","cross_category","sensitive_ask"}
    rewrite_clean+= not bad
n=len(expanded)
prec=tp/(tp+fp) if tp+fp else 1; rec=tp/(tp+fn) if tp+fn else 1
f1=2*prec*rec/(prec+rec) if prec+rec else 0
res={"cases":n,"intent_accuracy":round(intent_ok/n,4),"baseline_intent_accuracy":round(base_ok/n,4),
 "issue_precision":round(prec,4),"issue_recall":round(rec,4),"issue_f1":round(f1,4),
 "rewrite_compliance_rate":round(rewrite_clean/n,4),"note":"合成标注评测,无真实买家数据"}
print(json.dumps(res,ensure_ascii=False,indent=2))
open("eval-results.json","w").write(json.dumps(res,ensure_ascii=False,indent=2))
