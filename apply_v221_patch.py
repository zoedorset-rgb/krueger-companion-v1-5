from pathlib import Path
import py_compile
import shutil
import sys
from datetime import datetime

APP = Path("app.py")
START = "def build_reply(message, memory):"
END = "\ndef build_proactive_topic(memory):"
MARKER = "V2.2.1 CONTEXTUAL MATCHING"

REPLACEMENT = r'''# V2.2.1 CONTEXTUAL MATCHING
def _v221_clean(text):
    text = str(text or "").lower().strip()
    text = re.sub(r"[，。！？、,.!?;；:：\s]+", " ", text)
    return text.strip()


def _v221_is_negated(text, term):
    """Avoid treating '不累/不生气/not tired' as a positive emotion signal."""
    pos = text.find(term)
    if pos < 0:
        return False
    prefix = text[max(0, pos - 5):pos]
    return bool(re.search(r"(不|没|并不|不是|没有|not|no longer|never)\s*$", prefix))


def _v221_detect_intents(text):
    """Lightweight offline intent detection; deliberately conservative."""
    s = _v221_clean(text)
    groups = {
        "greeting": ["你好", "嗨", "早上好", "晚上好", "hello", "hi", "hey"],
        "thanks": ["谢谢", "感谢", "thank you", "thanks"],
        "apology": ["对不起", "抱歉", "我错了", "sorry", "apologize"],
        "affection": ["想你", "喜欢你", "爱你", "miss you", "love you", "like you"],
        "sad": ["难过", "伤心", "失落", "委屈", "sad", "upset", "lonely"],
        "tired": ["累", "疲惫", "困", "睡不着", "失眠", "tired", "exhausted", "can't sleep"],
        "angry": ["生气", "烦死了", "气死", "愤怒", "angry", "annoyed", "furious"],
        "happy": ["开心", "高兴", "成功了", "好消息", "太棒了", "happy", "great news", "excited"],
        "mission": ["任务", "行动", "作战", "巡逻", "装备", "简报", "目标", "mission", "operation", "gear", "briefing"],
        "food": ["吃饭", "吃东西", "早餐", "午饭", "晚饭", "饿", "food", "hungry", "eat", "meal"],
        "humor": ["笑话", "讲个笑话", "逗我笑", "joke", "make me laugh"],
        "mask": ["面罩", "网纱", "露脸", "摘下来", "mask", "face"],
        "memory": ["记得我", "记忆", "你记住了什么", "remember me", "what do you remember"],
        "bored": ["无聊", "没事做", "bored", "nothing to do"],
        "question": ["吗", "怎么", "为什么", "什么", "哪里", "谁", "how", "why", "what", "where", "who", "?"],
        "sharing": ["我今天", "我觉得", "我认为", "我喜欢", "我不喜欢", "我以前", "我家", "今天发生", "i feel", "i think", "i like"],
    }
    found = set()
    for intent, terms in groups.items():
        for term in terms:
            if term in s and not _v221_is_negated(s, term):
                found.add(intent)
                break
    # A bare question mark is useful, but don't label every sentence a question.
    if "?" in str(text) or "？" in str(text):
        found.add("question")
    return found


def _v221_category_intents(item):
    category = str(item.get("category", ""))
    mapping = {
        "日常交流": {"greeting", "thanks", "food", "bored", "sharing"},
        "任务交流": {"mission"},
        "关系互动": {"affection", "apology"},
        "私人话题": {"sharing", "sad", "tired"},
        "情绪反应": {"sad", "tired", "angry", "happy"},
        "主动发起话题": {"bored", "sharing"},
        "特殊互动": {"mask", "memory", "humor"},
        "情绪与私人话题": {"sad", "tired", "angry", "sharing"},
    }
    return mapping.get(category, set())


def _v221_recent_context(memory):
    history = memory.get("history", [])
    if not isinstance(history, list):
        return "", ""
    recent = history[-8:]
    user_text = " ".join(str(x.get("content", "")) for x in recent if x.get("role") == "user")
    assistant_text = " ".join(str(x.get("content", "")) for x in recent if x.get("role") == "assistant")
    return _v221_clean(user_text), _v221_clean(assistant_text)


def _v221_short_reply(message, memory, stage):
    """Answer acknowledgements in relation to the immediately preceding assistant turn."""
    s = _v221_clean(message)
    history = memory.get("history", [])
    previous_assistant = ""
    if isinstance(history, list):
        for item in reversed(history):
            # The caller appends the current user message before calling build_reply().
            # Skip that user row and locate the preceding assistant turn.
            if item.get("role") == "assistant":
                previous_assistant = str(item.get("content", ""))
                break
    pa = _v221_clean(previous_assistant)
    yes = any(x in s for x in ["嗯", "好", "行", "是", "对", "可以", "ok", "okay", "yes", "yeah", "sure"])
    no = any(x in s for x in ["不", "不要", "不行", "不是", "no", "nope"])
    if yes and any(x in pa for x in ["吗", "要不要", "愿意", "可以吗", "shall", "would you", "do you", "did you"]):
        en, zh = ('"All right. I’ll take that as a yes. Go on."', "好，我就当你答应了。继续说。")
    elif no and any(x in pa for x in ["吗", "要不要", "愿意", "可以吗", "shall", "would you", "do you", "did you"]):
        en, zh = ('"Understood. We’ll leave that one alone."', "明白。那这件事先放下。")
    elif previous_assistant:
        en, zh = ('"Right. I’m following. Tell me a little more."', "好，我跟上了。再告诉我一点。")
    else:
        pool = SHORT_INPUT_REPLIES.get(stage, SHORT_INPUT_REPLIES["熟人"])
        en, zh = random.choice(pool)
    return bilingual(en, zh)


def build_reply(message, memory):
    """V2.2.1: intent-, topic-, and recent-context-ranked offline matching."""
    raw = str(message or "").strip()
    if not raw:
        return bilingual('"You went quiet. I’m still here."', "你停下来了。我还在。")
    msg = _v221_clean(raw)
    stage = memory.get("relationship_stage", "熟人")
    compact = re.sub(r"\s+", "", msg)

    # Preserve explicit memory commands and a few direct conversational commands.
    explicit_memory = any(x in msg for x in ["我叫", "我的名字是", "叫我", "我喜欢", "我不喜欢", "你记得我什么", "你还记得我吗", "你记住了什么"])
    direct_commands = any(x in msg for x in ["你好", "嗨", "hello", "hey", "晚安", "good night", "谢谢", "thank you", "你在做什么", "在干嘛", "讲个笑话", "make me laugh"])
    if explicit_memory or direct_commands:
        return build_reply_base(raw, memory)

    if len(compact) <= 2:
        return _v221_short_reply(raw, memory, stage)

    intents = _v221_detect_intents(raw)
    recent_user, recent_assistant = _v221_recent_context(memory)
    recent_terms = set(re.findall(r"[\u4e00-\u9fff]{2,}|[a-z]{3,}", recent_user + " " + recent_assistant))
    user_terms = set(re.findall(r"[\u4e00-\u9fff]{2,}|[a-z]{3,}", msg))

    candidates = []
    # User-created phrase copies are evaluated alongside, but never overwrite, built-ins.
    for item in memory.get("custom_dialogues", []):
        if item.get("active", True):
            candidates.append((item, "custom"))
    for item in V22_DIALOGUE_LIBRARY + ORIGINAL_DIALOGUE_LIBRARY:
        candidates.append((item, "builtin"))

    scored = []
    for item, source in candidates:
        if item.get("stages") and stage not in item.get("stages", []):
            continue
        keywords = item.get("keywords") or []
        keyword_hits = []
        for keyword in keywords:
            k = _v221_clean(keyword)
            if k and (k in msg or (len(k) >= 2 and k in msg.replace(" ", ""))):
                keyword_hits.append(k)
        item_intents = _v221_category_intents(item)
        situation = _v221_clean(item.get("situation", ""))
        if situation:
            for token in re.findall(r"[\u4e00-\u9fff]{2,}|[a-z]{3,}", situation):
                if token in msg:
                    keyword_hits.append(token)
        intent_hits = intents & item_intents
        # Candidate must have direct lexical evidence or a clear category-intent match.
        if not keyword_hits and not intent_hits:
            continue
        score = 0
        score += sum(min(12, len(k)) + 4 for k in keyword_hits)
        score += 9 * len(intent_hits)
        if user_terms and recent_terms:
            score += min(6, len(user_terms & recent_terms)) * 2
        if source == "custom":
            score += int(item.get("priority", 50)) / 25
        # A direct specific phrase outranks a broad category-only match.
        if keyword_hits:
            score += 5
        if _reply_on_cooldown(memory, item.get("id", "unknown"),
                              item.get("cooldown_seconds", 120 if source == "custom" else 180)):
            score -= 8
        scored.append((score, item, source))

    if scored:
        best_score = max(x[0] for x in scored)
        # Keep only close, high-quality candidates; do not randomize across unrelated topics.
        finalists = [x for x in scored if x[0] >= max(8, best_score - 3)]
        finalists.sort(key=lambda x: x[0], reverse=True)
        chosen_pool = finalists[:12]
        score, chosen, source = random.choice(chosen_pool)
        reply_id = str(chosen.get("id", "custom" if source == "custom" else "builtin"))
        _remember_reply(memory, reply_id)
        return bilingual('"' + str(chosen.get("en", "")) + '"', str(chosen.get("zh", "")))

    # Context-aware neutral fallback: refer to the user's topic rather than a random phrase.
    if "question" in intents:
        en, zh = ('"Give me one more detail so I can answer that properly."', "再给我一点具体信息，我才能准确回答。")
    elif intents & {"sad", "tired", "angry"}:
        en, zh = ('"I’m listening. What happened just before it got like this?"', "我在听。事情变成这样之前，发生了什么？")
    elif intents & {"happy"}:
        en, zh = ('"Good. What happened? Start with the part worth telling."', "不错。发生什么了？先说最值得讲的部分。")
    elif intents & {"mission"}:
        en, zh = ('"Give me the objective and the part you need help thinking through."', "告诉我任务目标，以及你需要一起梳理的部分。")
    elif recent_user or recent_assistant:
        en, zh = ('"I’m with you. Which part should we pick up from?"', "我跟着你的话题。你想从哪一部分继续？")
    else:
        en, zh = ('"I don’t have enough context yet. What do you mean by that?"', "我现在掌握的信息还不够。你具体指什么？")
    fallback_id = "v221:fallback:" + hashlib.sha256((msg + str(len(memory.get("history", [])))).encode("utf-8")).hexdigest()[:12]
    _remember_reply(memory, fallback_id)
    return bilingual(en, zh)
'''

def main():
    if not APP.exists():
        raise SystemExit("找不到 app.py。请在 GitHub Codespaces 项目根目录运行此脚本。")
    source = APP.read_text(encoding="utf-8")
    if MARKER in source:
        raise SystemExit("检测到 V2.2.1 标记，补丁似乎已经应用；为避免重复修改，已停止。")
    if START not in source or END not in source:
        raise SystemExit("找不到预期的 build_reply 函数边界；app.py 版本可能不匹配，未作修改。")

    start = source.index(START)
    end = source.index(END, start)
    old_block = source[start:end]
    if "def _reply_on_cooldown" not in source or "def _remember_reply" not in source:
        raise SystemExit("缺少原有冷却/轮换辅助函数，未作修改。")
    if "V22_DIALOGUE_LIBRARY" not in source or "ORIGINAL_DIALOGUE_LIBRARY" not in source:
        raise SystemExit("未找到 V2.2 预设库，未作修改。")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = APP.with_name(f"app.py.v22.1_backup_{stamp}")
    shutil.copy2(APP, backup)
    updated = source[:start] + REPLACEMENT + source[end:]
    temp = APP.with_name("app.py.v221.tmp")
    temp.write_text(updated, encoding="utf-8")
    try:
        py_compile.compile(str(temp), doraise=True)
    except Exception:
        temp.unlink(missing_ok=True)
        backup.unlink(missing_ok=True)
        raise
    temp.replace(APP)
    print("V2.2.1 补丁已应用。")
    print(f"原始备份：{backup.name}")
    print("已保留 V22_DIALOGUE_LIBRARY、ORIGINAL_DIALOGUE_LIBRARY 和数据库代码。")
    print("请先运行测试，再提交 GitHub。")


if __name__ == "__main__":
    main()
