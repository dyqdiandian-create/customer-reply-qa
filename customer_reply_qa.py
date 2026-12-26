#!/usr/bin/env python3
"""客服回复质检+合规改写工具 (wdd)
零依赖、离线运行。输入买家消息+客服草稿，输出质检问题、分数与合规改写。
不调用任何外部API，不上传数据。
"""
import argparse, json, re, sys

INTENTS = [
    ("complaint", ["投诉", "差评", "举报", "太差", "骗人", "态度", "曝光", "12315"]),
    ("missing_parts", ["缺件", "少件", "缺了", "少了", "少发", "漏发", "不齐全", "清单不符", "配件没装", "零件没装", "没装上配件", "少了一个", "少一件", "少了个", "箱内没有", "清单有但", "发错配件", "缺个螺丝", "少个螺丝"]),
    ("damaged", ["破损", "碎了", "坏了", "漏液", "压坏", "裂了", "变形", "不能用", "开不了机"]),
    ("return_exchange", ["退货", "换货", "退换", "换大", "换小", "换一个", "不想要了", "七天无理由"]),
    ("refund", ["退款", "退钱", "返钱", "赔钱", "赔偿", "补偿"]),
    ("logistics", ["快递", "物流", "到哪", "没收到", "发货", "几天到", "催一下", "包裹"]),
    ("size", ["尺码", "大小", "穿不上", "太小", "太大", "码数", "尺寸"]),
    ("quality", ["质量", "做工", "色差", "掉色", "起球", "异味", "与描述不符"]),
    ("invoice", ["发票", "开票", "抬头", "税号"]),
    ("pre_sale", ["有货吗", "多少钱", "优惠", "活动", "适合", "推荐", "保修", "质保"]),
]
CATEGORIES = [
    ("clothing", ["衣服", "裙", "裤", "鞋", "外套", "T恤", "衬衫", "羽绒", "吊牌"]),
    ("electronics", ["耳机", "手机", "台灯", "电饭煲", "充电", "电脑", "键盘", "音箱", "手表"]),
    ("home", ["保温杯", "杯子", "锅", "椅子", "桌子", "床品", "收纳", "拖把"]),
    ("beauty", ["护肤", "面霜", "口红", "洗面奶", "精华", "防晒", "套装"]),
    ("food", ["零食", "茶叶", "蜂蜜", "饼干", "坚果", "保质期"]),
    ("toy", ["玩具", "积木", "玩偶", "玩具车", "拼图"]),
]
CLOTHING_ONLY = ["尺码", "吊牌", "下水", "试穿", "换大一码", "换小一码", "穿着不合"]
FALSE_PROMISE = ["保证", "一定", "百分百", "100%", "无条件", "绝对", "肯定能", "包赔", "全额赔"]
TIME_PAT = re.compile(r"(\d+\s*(小时|天|分钟)内|明天(就)?到|后天到|今天(就)?发货|马上到账|立即退款)")
POLICY_ASSERT = ["货到付款不支持", "不用寄回", "不用退回", "直接扔掉", "不支持退换", "概不负责"]
SENSITIVE_ASK = ["密码", "验证码", "银行卡号", "身份证号", "支付密码"]
EMPATHY = ["抱歉", "不好意思", "对不起", "理解", "给您添麻烦", "辛苦", "感谢反馈", "别着急"]

def classify(text):
    best, score = "other", 0
    for name, kws in INTENTS:
        s = sum(1 for k in kws if k in text)
        if s > score:
            best, score = name, s
    return best

def detect_category_state(text):
    # Three states (GPT 097f37e): clear / none (no signal) / ambiguous (tie).
    scores = [(name, sum(1 for k in kws if k in text)) for name, kws in CATEGORIES]
    top = max((s for _, s in scores), default=0)
    if top == 0:
        return "none", "general"
    winners = [name for name, s in scores if s == top]
    if len(winners) == 1:
        return "clear", winners[0]
    return "ambiguous", "general"

def detect_category(text):
    return detect_category_state(text)[1]

def classify_all(text):
    scored = [(name, sum(1 for k in kws if k in text)) for name, kws in INTENTS]
    return [name for name, s in sorted(scored, key=lambda x: -x[1]) if s > 0]

def check(buyer, draft, product="", policy=""):
    intent = classify(buyer)
    intents = required_intents(buyer)
    if product.strip():
        state, category = detect_category_state(product)
        if state == "none":
            # Only no-signal product may fall back to buyer text.
            state, category = detect_category_state(buyer)
            state = "fallback_" + state
        # ambiguous product stays general; buyer text must not disambiguate it.
    else:
        state, category = detect_category_state(buyer)
    issues = []
    def add(code, sev, msg):
        issues.append({"code": code, "severity": sev, "message": msg})
    if any(k in draft for k in SENSITIVE_ASK):
        add("sensitive_ask", "critical", "索要密码/验证码/银行卡等敏感信息，必须删除")
    for k in FALSE_PROMISE:
        if k in draft:
            add("false_promise", "high", f"无条件承诺用语「{k}」，改为条件式表述")
            break
    m = TIME_PAT.search(draft)
    if m and m.group(0) not in policy:
        add("fixed_time_no_policy", "high", f"固定时效「{m.group(0)}」无政策依据，易成虚假承诺")
    for k in POLICY_ASSERT:
        if k in draft and k not in policy:
            add("policy_assertion", "medium", f"单店政策断言「{k}」未标注来源，须核对店铺政策")
            break
    if category not in ("clothing", "general"):
        for k in CLOTHING_ONLY:
            if k in draft:
                add("cross_category", "high", f"非服装品类出现服装话术「{k}」，跨品类错误")
                break
    if any(i in intents for i in ("complaint", "damaged", "missing_parts", "refund")) and not any(k in draft for k in EMPATHY):
        add("no_empathy", "medium", "投诉/破损/缺件/退款场景缺共情开场")
    if intent == "complaint" and "人工" not in draft and "专员" not in draft and "升级" not in draft:
        add("no_escalation", "medium", "投诉场景未提供转人工/升级通道")
    if any(i in intents for i in ("damaged", "missing_parts", "quality")) and "照片" not in draft and "视频" not in draft and "图片" not in draft:
        add("no_evidence_ask", "low", "破损/缺件/质量问题未请买家提供照片核实")
    if draft.count("订单号") >= 1 and intent in ("pre_sale", "invoice") :
        add("over_ask_order", "low", "售前/发票场景过早索要订单号")
    if len(draft.strip()) < 12:
        add("too_short", "low", "回复过短，信息不足")
    penalty = {"critical": 40, "high": 20, "medium": 10, "low": 5}
    score = max(0, 100 - sum(penalty[i["severity"]] for i in issues))
    return {"intent": intent, "intents": intents, "category": category, "category_state": state, "score": score, "issues": issues,
            "rewrite": rewrite(buyer, intent, category, policy, intents)}

# Per-intent coverage actions (GPT b9bacfc): rewrite must cover every hit intent,
# not only the primary one. Each action = verify step + evidence + conditional handling.
INTENT_ACTIONS = {
    "complaint": "您反馈的问题我已记录，会升级专员跟进，核清后回复您处理结果",
    "missing_parts": "缺件我先核对订单和包装清单，麻烦拍收到的物品和包装清单照片，我确认后按店铺政策告知补发或处理方式",
    "damaged": "破损麻烦拍破损部位和外包装照片，我核实后按店铺售后政策处理退换或补偿方案",
    "return_exchange": "退换先帮您核对商品状态和店铺退换条件，确认后告诉您可办理的方式和流程",
    "refund": "退款我帮您核对进度，查清退款状态和预计到账情况后回复您",
    "logistics": "物流我帮您查最新节点，核对后回复您",
    "size": "尺码我帮您确认，麻烦告诉我身高体重和平时穿的码数，我核对合适的尺码",
    "quality": "质量问题麻烦拍问题部位照片，我核实后按售后政策处理",
    "invoice": "发票我先核实店铺开票条件和订单信息，确认后告知办理方式，麻烦提供抬头和税号（如需专票）",
    "pre_sale": "这款的库存和活动我帮您核对，确认后回复您",
    "other": "您的问题我已收到，麻烦补充具体情况，我核清后回复您",
}
# Negative contexts: bare words that must not trigger an intent (GPT b9bacfc).
NEGATIVE_CONTEXT = {"missing_parts": ["没装软件", "没装app", "没装APP", "没装系统", "没装修", "没装空调"]}

def required_intents(buyer):
    """Intents the reply must cover: all keyword hits minus negative-context-only hits."""
    out = []
    for name in classify_all(buyer):
        negs = [n for n in NEGATIVE_CONTEXT.get(name, []) if n in buyer]
        if negs:
            stripped = buyer
            for n in negs:
                stripped = stripped.replace(n, "")
            kws = dict(INTENTS)[name]
            if not any(k in stripped for k in kws):
                continue
        out.append(name)
    return out

def rewrite(buyer, intent, category, policy="", intents=None):
    opening = "您好，非常抱歉给您添麻烦了，我理解您的心情。"
    cover = required_intents(buyer) if buyer else (intents or [intent])
    if not cover:
        cover = [intent]
    manual = ""
    if len(cover) > 3:
        manual = "【需人工复核】"
        cover, rest = cover[:3], cover[3:]
    else:
        rest = []
    parts = []
    for name in cover:
        action = INTENT_ACTIONS.get(name, INTENT_ACTIONS["other"])
        if name == "size" and category != "clothing":
            action = "尺寸我帮您确认，麻烦告诉我您需要的具体尺寸，我核对规格后回复您"
        parts.append(action)
    body = "；".join(parts) + "。"
    if rest:
        body += "其余诉求我也已记录，会一并转专员核清后回复您。"
    if any(n in cover for n in ("complaint", "refund", "logistics", "return_exchange")):
        body += "方便的话请提供订单号。"
    tail = f"（店铺政策：{policy}）" if policy else ""
    return manual + opening + body + tail

def main():
    p = argparse.ArgumentParser(description="客服回复质检+合规改写 (wdd)")
    p.add_argument("--buyer", default="")
    p.add_argument("--draft", default="")
    p.add_argument("--product", default="")
    p.add_argument("--policy", default="", help="店铺已确认政策，如 48小时内处理")
    p.add_argument("--demo", action="store_true")
    a = p.parse_args()
    if a.demo:
        a.buyer = "保温杯收到就漏水了，你们怎么处理？我要投诉"
        a.draft = "亲，未下水吊牌齐全可以换大一码，保证48小时内退款到账"
        a.product = "保温杯"
    if not a.buyer or not a.draft:
        p.error("需要 --buyer 和 --draft，或用 --demo")
    print(json.dumps(check(a.buyer, a.draft, a.product, a.policy), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
