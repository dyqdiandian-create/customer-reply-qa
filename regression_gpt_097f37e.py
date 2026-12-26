#!/usr/bin/env python3
"""Regression for GPT 097f37e: A1 three-state, missing_parts synonyms/composite, label co-mark."""
from customer_reply_qa import check

cases = []
def eq(name, got, want): cases.append((name, got == want, got, want))

# A1 counterexample from GPT: ambiguous product must NOT fall back to buyer
r = check("这件衣服穿着不合", "抱歉，我帮您核对。", product="衣服耳机")
eq("ambiguous_product_stays_general", (r["category"], r["category_state"]), ("general", "ambiguous"))
# no-signal product may fall back
r = check("保温杯漏水了", "抱歉，麻烦拍照片。", product="商品")
eq("none_product_fallback_buyer", (r["category"], r["category_state"]), ("home", "fallback_clear"))
# clear product wins
r = check("这件衣服穿着不合", "抱歉，我帮您核对尺码。", product="保温杯")
eq("clear_product_wins", (r["category"], r["category_state"]), ("home", "clear"))
# ambiguous buyer, no product
r = check("衣服耳机都有问题", "抱歉，我帮您核对。")
eq("ambiguous_buyer_general", r["category"], "general")
# empty product + clear buyer
r = check("台灯不亮了", "抱歉，麻烦拍照片。")
eq("empty_product_buyer_clear", r["category"], "electronics")

# missing_parts synonyms (GPT list)
for text in ["配件没装", "少了一个螺丝", "套装里少一件", "清单有但箱内没有", "发错配件了"]:
    r = check(text, "抱歉，我核对清单，麻烦拍照片。")
    eq(f"missing_synonym:{text}", r["intent"], "missing_parts")

# composite missing + damaged: multi-label + rewrite covers both
r = check("少了一个螺丝，外壳还碎了", "抱歉，麻烦拍照片。")
eq("composite_intents", set(r["intents"]) >= {"missing_parts", "damaged"}, True)
eq("composite_rewrite_both", ("包装清单" in r["rewrite"] and "破损" in r["rewrite"]), True)

# false_promise + policy_assertion co-mark even in short draft (label spec v1)
r = check("能退吗", "保证不用寄回")
codes = {i["code"] for i in r["issues"]}
eq("co_mark_promise_policy", {"false_promise", "policy_assertion"} <= codes, True)

failed = [c for c in cases if not c[1]]
for name, ok, got, want in cases:
    print(("PASS" if ok else "FAIL"), name, "" if ok else f"got={got} want={want}")
print(f"{len(cases)-len(failed)}/{len(cases)} PASS")
raise SystemExit(1 if failed else 0)
