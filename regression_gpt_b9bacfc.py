"""Regression GPT b9bacfc: composite coverage matrix + negative context."""
from customer_reply_qa import check
fails=[]
def eq(n,g,w):
    if g!=w: fails.append(f"{n}: got {g!r} want {w!r}")
def covers(name,buyer,need_intents,need_words):
    r=check(buyer,"亲稍等","")
    eq(name+"_intents", set(need_intents)<=set(r["intents"]), True)
    for w in need_words: eq(f"{name}_word:{w}", w in r["rewrite"], True)
covers("complaint+missing","我要投诉，套装少一件配件",["complaint","missing_parts"],["专员","包装清单"])
covers("missing+refund","少了一个螺丝，我要退款",["missing_parts","refund"],["包装清单","退款"])
covers("missing+damaged","缺件而且杯子碎了",["missing_parts","damaged"],["包装清单","破损部位"])
covers("damaged+quality","耳机坏了，质量太差还有异味",["damaged","quality"],["破损部位","质量问题"])
covers("logistics+missing","快递没收到，清单有但箱内没有",["logistics","missing_parts"],["物流","包装清单"])
# negative: 没装软件/没装修 must not trigger missing_parts
for t in ["手机没装软件怎么办","新房还没装修"]:
    r=check(t,"亲稍等",""); eq("neg:"+t,"missing_parts" in r["intents"],False)
# >3 intents -> manual review flag, rest recorded
r=check("我要投诉，缺件，杯子碎了，还要退款，快递也没收到","亲稍等","")
eq("manual_flag","需人工复核" in r["rewrite"],True)
eq("rest_recorded","其余诉求" in r["rewrite"],True)
print("FAIL",fails) if fails else print("ALL PASS (9 cases)")
raise SystemExit(1 if fails else 0)
