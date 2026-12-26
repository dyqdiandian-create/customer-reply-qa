from customer_reply_qa import check, detect_category
cases=[
 ("保温杯尺寸不合想换大一码","未下水吊牌齐全可以换大一码","保温杯","home",True),
 ("台灯尺寸不合","吊牌齐全换大一码","台灯","electronics",True),
 ("衣服尺码不合","吊牌齐全可以换大一码","衣服","clothing",False),
]
ok=True
for buyer,draft,prod,exp,cross in cases:
 r=check(buyer,draft,prod); has=any(i["code"]=="cross_category" for i in r["issues"])
 print(prod,r["category"],"cross",has); ok &= (r["category"]==exp and has==cross)
inv=check("能开发票吗","好的","保温杯")["rewrite"]; ret=check("我要退货","好的","保温杯")["rewrite"]
print("invoice_rewrite",inv); print("return_rewrite",ret)
ok &= "发票可以开的" not in inv and "先核实" in inv
ok &= not ret.split("。")[1].strip().startswith("可以的") and "先帮您核对" in ret
print("REGRESSION", "PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
