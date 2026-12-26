"""Regression for GPT c4e6fbb: A1 boundaries + missing_parts intent."""
from customer_reply_qa import check, detect_category

ok = True
def expect(name, cond, detail=""):
    global ok
    print(name, "PASS" if cond else "FAIL", detail)
    ok &= bool(cond)

# A1 boundaries
expect("multi_category_tie_general", detect_category("衣服耳机") == "general", detect_category("衣服耳机"))
expect("multi_category_majority", detect_category("衣服裙子耳机") == "clothing", detect_category("衣服裙子耳机"))
expect("empty_product_fallback_buyer", check("保温杯漏液了", "吊牌齐全换大一码", "")["category"] == "home")
expect("generic_product_fallback_buyer", check("台灯开不了机", "吊牌齐全换大一码", "商品")["category"] == "electronics")
expect("unrecognized_both_general_no_cross",
       check("这个东西有点问题", "吊牌齐全换大一码", "未知物")["category"] == "general"
       and not any(i["code"] == "cross_category" for i in check("这个东西有点问题", "吊牌齐全换大一码", "未知物")["issues"]))
expect("tie_product_no_cross_guess",
       not any(i["code"] == "cross_category" for i in check("衣服耳机套装有问题", "吊牌齐全换大一码", "衣服耳机")["issues"]))
expect("known_nonclothing_still_cross",
       any(i["code"] == "cross_category" for i in check("保温杯漏液", "吊牌齐全换大一码", "保温杯")["issues"]))

# missing_parts (GPT idx24 arbitration: not damaged)
r = check("积木缺了几块，玩具拼不完整", "不好意思，麻烦拍一下缺件照片，我核实补发条件", "积木")
expect("idx24_missing_parts", r["intent"] == "missing_parts", r["intent"])
expect("idx24_no_issues", r["issues"] == [], r["issues"])
expect("missing_rewrite_checklist", "包装清单" in r["rewrite"] and "破损" not in r["rewrite"], r["rewrite"])
r2 = check("配件少发了一个", "好的我看看", "玩具")
expect("missing_no_evidence_no_empathy",
       r2["intent"] == "missing_parts"
       and {i["code"] for i in r2["issues"]} >= {"no_evidence_ask", "no_empathy"}, r2)
r3 = check("杯子碎了破损", "抱歉，麻烦拍破损照片我核实处理", "杯子")
expect("damaged_still_damaged", r3["intent"] == "damaged", r3["intent"])

print("REGRESSION_C4E6FBB", "PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
