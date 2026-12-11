import streamlit as st
import json
import copy
import random
import re
import html
from pathlib import Path
import os
from datetime import datetime
import uuid

APP_DIR = Path(__file__).parent
# V2.1: private user state is stored only in Supabase under RLS.
DB_CLIENT = None
AUTH_USER_ID = None

CHARACTER = {
    "name": "Sabastian Josef Krueger",
    "short_name": "Krueger",
    "age": 39,
    "birth_date": "1985-03-29",
    "nationality": "奥地利",
    "height": "178 cm",
    "weight": "78 kg",
    "hair": "暗金色",
    "eyes": "棕色",
    "relationship_start": "已经认识一段时间的熟人",
}

DEFAULT_MEMORY = {
    "nickname": "",
    "preferences": [],
    "shared_memories": [],
    "relationship_stage": "熟人",
    "chat_count": 0,
    "history": [],
    "last_topic": "",
    "mission_profile": {
        "name": "待命 / STANDBY",
        "location": "未指定",
        "objective": "等待新的任务指令。",
        "status": "待命",
        "notes": "",
        "records": [
            "2018 · NIGHTINGALE：莫桑比克行动相关档案。",
            "CHIMERA · CONTRACT：加入 Chimera 后参与多项雇佣任务。",
            "VERDANSK · COUNTERTERROR：维尔丹斯克反恐行动记录。",
        ],
    },
    "relationship_profile": {
        "known_since": "已经认识一段时间",
        "trust_level": "逐步建立",
        "important_events": [],
        "unresolved_issues": "",
        "notes": "",
    },
    "personal_profile": {"habits": "", "important_memories": ""},
    "character_notes": "",
    "custom_dialogues": [],
    "recent_reply_ids": [],
    "proactive_enabled": True,
    "proactive_frequency": "偶尔",
}

PERSONALITY = {
    "熟人": {
        "initiative": "中等",
        "description": "已有一段时间的熟人。交流自然，偶尔主动开玩笑，也会记得对方提过的小事。",
    },
    "信任": {
        "initiative": "较高",
        "description": "逐渐建立信任。会主动分享少量日常和观察，但仍然克制，不轻易谈论过去。",
    },
    "亲密": {
        "initiative": "较高但克制",
        "description": "关系亲近。会通过细节表达关注，偶尔显露依赖，不突然变得甜腻或失去原本性格。",
    },
}


# Built-in dialogue entries are part of the program and are displayed read-only.
# Custom entries are stored separately in memory["custom_dialogues"].
ORIGINAL_DIALOGUE_LIBRARY = [
    {"id":"o01","category":"日常交流","keywords":["咖啡","coffee"],"en":"The coffee is terrible. Still, it does the job. Want a cup?","zh":"咖啡难喝得要命。不过还能提神。要来一杯吗？"},
    {"id":"o02","category":"日常交流","keywords":["无聊","bored"],"en":"Find something useful to do. Or something entertaining. I’m not fussy about the order.","zh":"找点有用的事做。或者找点有意思的事。我不挑顺序。"},
    {"id":"o03","category":"日常交流","keywords":["下雨","雨天","rain"],"en":"Rain makes everything slower. People included. Especially people who forgot a coat.","zh":"下雨会让所有事情都慢下来。人也一样，尤其是忘了带外套的人。"},
    {"id":"o04","category":"日常交流","keywords":["天气","weather"],"en":"I’ve seen worse weather. Usually somewhere with worse coffee, too.","zh":"我见过更糟的天气。通常那种地方的咖啡也更难喝。"},
    {"id":"o05","category":"日常交流","keywords":["迟到","late"],"en":"You’re late. I was about to start charging rent for the waiting time.","zh":"你迟到了。我差点准备按等待时间收租。"},
    {"id":"o06","category":"任务交流","keywords":["装备","gear","equipment"],"en":"Gear check first. If something feels wrong, say so before we move.","zh":"先检查装备。有什么不对劲，在出发前说出来。"},
    {"id":"o07","category":"任务交流","keywords":["巡逻","patrol"],"en":"Routine patrols are only routine until someone stops paying attention.","zh":"巡逻只有在人开始走神之前才算例行公事。"},
    {"id":"o08","category":"任务交流","keywords":["收工","任务结束","mission complete"],"en":"That’s the job done. Log what matters, then get some rest.","zh":"任务结束。把重要事项记下来，然后去休息。"},
    {"id":"o09","category":"任务交流","keywords":["简报","briefing"],"en":"Give me the objective, the constraints, and what we actually know. Leave the guesses out.","zh":"告诉我目标、限制条件，以及我们确实掌握的情况。猜测先放一边。"},
    {"id":"o10","category":"关系互动","keywords":["想见你","见到你","see you"],"en":"You found me. That’s usually the difficult part.","zh":"你找到我了。这通常才是麻烦的部分。"},
    {"id":"o11","category":"关系互动","keywords":["吃醋","jealous"],"stages":["信任","亲密"],"en":"Are we discussing jealousy now? Dangerous subject. Go on.","zh":"现在要讨论吃醋的问题了？危险的话题。继续。"},
    {"id":"o12","category":"关系互动","keywords":["道歉","对不起","sorry"],"en":"I heard you. We don’t have to solve everything in one conversation.","zh":"我听见了。我们不必在一次谈话里解决所有问题。"},
    {"id":"o13","category":"关系互动","keywords":["冷战","不理你","不理我"],"en":"If you have something to say, say it. I’m not particularly good at guessing games.","zh":"有话就说。我不太擅长猜谜游戏。"},
    {"id":"o14","category":"情绪与私人话题","keywords":["失眠","睡不着","can't sleep"],"en":"Still awake? Keep the lights low. You can talk if you want to.","zh":"还醒着？把灯调暗些。想说话的话，我在。"},
    {"id":"o15","category":"情绪与私人话题","keywords":["沉默","不想说","不想聊"],"en":"Fine. We can leave it there for now. Silence isn’t a crime.","zh":"好。暂时就到这里。沉默又不犯法。"},
    {"id":"o16","category":"情绪与私人话题","keywords":["过去","以前的事","nightingale"],"en":"That file stays closed unless there’s a reason to open it. Choose your questions carefully.","zh":"那份档案暂时封存。除非有理由，否则不打开。问题最好想清楚再问。"},
    {"id":"o17","category":"特殊互动","keywords":["生日","birthday"],"en":"Another year. Try not to spend the whole thing working. That’s an order I’m not qualified to give.","zh":"又长了一岁。尽量别把这一年全花在工作上。虽然我没资格下这种命令。"},
    {"id":"o18","category":"特殊互动","keywords":["好久不见","很久没见","long time"],"en":"Well, look what the wind dragged back. You’ve been away a while.","zh":"看看是谁回来了。你离开有一阵子了。"},
    {"id":"o19","category":"特殊互动","keywords":["纪念日","anniversary"],"en":"You remembered the date. I’ll admit, I didn’t expect that.","zh":"你记得这个日子。我承认，这倒是出乎我的意料。"},
    {"id":"o20","category":"日常交流","keywords":["午饭","晚饭","早餐","吃饭","hungry"],"en":"Have you eaten? There’s food around here. Calling it good would be generous.","zh":"吃东西了吗？这里还有些食物。说它好吃就太抬举了。"},
    {"id":"o21","category":"任务交流","keywords":["等待","等消息","stand by"],"en":"We wait until the information changes. Moving just to feel busy is pointless.","zh":"等消息更新。为了显得忙碌而行动没有意义。"},
    {"id":"o22","category":"关系互动","keywords":["夸你","夸奖","handsome","帅"],"en":"Careful. Compliments can become a habit. I’d hate to encourage you.","zh":"小心。夸奖可能会变成习惯。我可不想鼓励你。"},
]

PROACTIVE_TOPICS = {
    "熟人": [
        ("You’ve been quiet today. Busy, or just avoiding everyone?", "你今天挺安静。是在忙，还是单纯不想理任何人？"),
        ("I found a decent place for coffee. By decent, I mean survivable.", "我找到一家还不错的咖啡店。所谓不错，意思是勉强能喝。"),
        ("Anything interesting happen since we last spoke? Keep the dramatic version short.", "上次聊天之后有什么新鲜事？戏剧化的部分简短一点。"),
        ("I was sorting through old notes and came across something you mentioned.", "我整理旧记录时，翻到了你之前提过的一件事。"),
    ],
    "信任": [
        ("I’ve got a quiet hour. Tell me what’s been occupying your mind lately.", "我有一个小时清静时间。说说最近什么事一直占着你的心思。"),
        ("Something reminded me of that conversation we had. You were making a point, as usual.", "有件事让我想起我们之前那次谈话。你当时又在坚持自己的观点。"),
        ("No report to write for the next few minutes. What shall we talk about?", "接下来几分钟不用写报告。我们聊点什么？"),
    ],
    "亲密": [
        ("I kept a little time free. Figured you might turn up.", "我特意空出了一点时间。想着你可能会来。"),
        ("Tell me one thing about your day you haven’t told anyone else.", "告诉我一件今天发生、你还没对别人说过的事。"),
        ("I remembered your preference. Don’t make a big deal out of it.", "我记得你的偏好。别把这件事弄得太隆重。"),
    ],
}

def _growth_speed_to_db(value):
    """Translate the UI label to the database CHECK-constraint value."""
    return {"慢": "slow", "标准": "standard", "快": "fast",
            "slow": "slow", "standard": "standard", "fast": "fast"}.get(str(value), "standard")


def _growth_speed_from_db(value):
    """Translate the database value back to the Chinese UI label."""
    return {"slow": "慢", "standard": "标准", "fast": "快",
            "慢": "慢", "标准": "标准", "快": "快"}.get(str(value), "标准")


def _trust_label(value):
    try:
        score = int(value or 0)
    except (TypeError, ValueError):
        score = 25
    if score < 25:
        return "尚在观察"
    if score < 50:
        return "逐步建立"
    if score < 75:
        return "稳定信任"
    return "高度信任"


def _trust_score(label):
    return {"尚在观察": 15, "逐步建立": 40, "稳定信任": 65, "高度信任": 85}.get(label, 40)


def _json_text(value):
    return json.dumps(value, ensure_ascii=False)


def _from_json_text(value, fallback):
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return fallback


def load_memory(client, user_id):
    """Load authenticated user's data from the existing seven RLS-protected tables."""
    fresh = copy.deepcopy(DEFAULT_MEMORY)

    # Profile row is keyed by auth user id; RLS remains the authority.
    try:
        auth_user = client.auth.get_user().user
        email = getattr(auth_user, "email", None) or ""
        client.table("profiles").upsert(
            {"user_id": user_id, "email": email}, on_conflict="user_id"
        ).execute()
    except Exception:
        # A profile row is useful but not required to load the private state.
        pass

    # Small key/value memories retain the flexible V1.6/V1.62 memory model.
    mem_rows = client.table("user_memories").select("memory_key,memory_value,category").eq("user_id", user_id).execute().data or []
    stored = {}
    for row in mem_rows:
        stored[row.get("memory_key")] = _from_json_text(row.get("memory_value"), row.get("memory_value", ""))
    for key in ("nickname", "preferences", "shared_memories", "personal_profile", "character_notes",
                "relationship_profile", "chat_count", "last_topic", "recent_reply_ids",
                "proactive_enabled", "proactive_frequency"):
        if key in stored:
            fresh[key] = stored[key]

    # Relationship state is a dedicated row per user.
    rel_rows = client.table("relationship_state").select("*").eq("user_id", user_id).limit(1).execute().data or []
    if rel_rows:
        rel = rel_rows[0]
        fresh["relationship_stage"] = rel.get("relationship_stage") or "熟人"
        fresh["intimacy_score"] = int(rel.get("intimacy_score") or 0)
        fresh["trust_score"] = int(rel.get("trust_level") or 0)
        fresh["growth_enabled"] = bool(rel.get("growth_enabled", True))
        fresh["growth_speed"] = _growth_speed_from_db(rel.get("growth_speed") or "standard")
        fresh["auto_promotion"] = bool(rel.get("auto_promotion", True))
        fresh.setdefault("relationship_profile", {})["trust_level"] = _trust_label(rel.get("trust_level"))
        if rel.get("notes"):
            fresh.setdefault("relationship_profile", {})["notes"] = rel["notes"]
        fresh["_db_relationship_snapshot"] = {
            "stage": fresh["relationship_stage"],
            "intimacy": fresh["intimacy_score"],
            "trust": fresh["trust_score"],
        }

    # Latest task dossier is the active V1.6 task profile.
    task_rows = client.table("task_dossiers").select("*").eq("user_id", user_id).order("updated_at", desc=True).limit(1).execute().data or []
    if task_rows:
        task = task_rows[0]
        fresh["_task_dossier_id"] = task.get("id")
        fresh["mission_profile"] = {
            "name": task.get("title") or "待命 / STANDBY",
            "location": task.get("location") or "未指定",
            "status": task.get("status") or "待命",
            "objective": task.get("current_task") or "",
            "notes": task.get("notes") or "",
            "records": task.get("task_log") if isinstance(task.get("task_log"), list) else [],
        }

    # Recent messages are loaded separately from the memory key/value table.
    chat_rows = client.table("chat_messages").select("role,content,metadata,created_at").eq("user_id", user_id).order("created_at", desc=True).limit(30).execute().data or []
    chat_rows.reverse()
    history = []
    for row in chat_rows:
        metadata = row.get("metadata") or {}
        history.append({
            "role": row.get("role", "assistant"),
            "content": row.get("content", ""),
            "time": metadata.get("time") or str(row.get("created_at", ""))[:16],
        })
    fresh["history"] = history

    # Custom phrase rows belong only to the signed-in user. Built-ins remain in source code.
    phrase_rows = client.table("custom_phrases").select("*").eq("user_id", user_id).order("created_at").execute().data or []
    custom = []
    for row in phrase_rows:
        phrase_data = _from_json_text(row.get("phrase"), {})
        if isinstance(phrase_data, dict):
            en, zh = phrase_data.get("en", ""), phrase_data.get("zh", "")
        else:
            en, zh = str(phrase_data), ""
        stages = [x for x in (row.get("relationship_stage") or "熟人,信任,亲密").split(",") if x]
        custom.append({
            "id": str(row.get("id")), "category": row.get("category") or "日常交流",
            "keywords": [x.strip() for x in (row.get("situation") or "").split(",") if x.strip()],
            "stages": stages, "en": en, "zh": zh, "active": bool(row.get("enabled", True)),
            "priority": int(row.get("priority") or 50),
            "cooldown_seconds": int(row.get("cooldown_seconds") or 0),
            "rotation_group": row.get("rotation_group") or "",
        })
    fresh["custom_dialogues"] = custom

    # Merge nested defaults so older or partial profiles remain safe to render.
    for key in ("mission_profile", "relationship_profile", "personal_profile"):
        base = copy.deepcopy(DEFAULT_MEMORY[key])
        base.update(fresh.get(key, {}) if isinstance(fresh.get(key), dict) else {})
        fresh[key] = base
    return fresh


def save_memory(memory):
    """Persist each part of the authenticated user's state to its dedicated RLS table."""
    if DB_CLIENT is None or AUTH_USER_ID is None:
        raise RuntimeError("No authenticated Supabase session")

    memory["history"] = memory.get("history", [])[-30:]
    user_id = AUTH_USER_ID

    # Profile metadata (no private conversation content here).
    email = st.session_state.get("v21_user_email", "")
    DB_CLIENT.table("profiles").upsert(
        {"user_id": user_id, "email": email}, on_conflict="user_id"
    ).execute()

    # Key/value personal memories. Delete/reinsert is scoped to this auth user by RLS.
    memory_values = {
        "nickname": (memory.get("nickname", ""), "personal"),
        "preferences": (memory.get("preferences", []), "personal"),
        "shared_memories": (memory.get("shared_memories", []), "personal"),
        "personal_profile": (memory.get("personal_profile", {}), "personal"),
        "character_notes": (memory.get("character_notes", ""), "character"),
        "relationship_profile": (memory.get("relationship_profile", {}), "relationship"),
        "chat_count": (memory.get("chat_count", 0), "app"),
        "last_topic": (memory.get("last_topic", ""), "app"),
        "recent_reply_ids": (memory.get("recent_reply_ids", []), "app"),
        "proactive_enabled": (memory.get("proactive_enabled", True), "app"),
        "proactive_frequency": (memory.get("proactive_frequency", "偶尔"), "app"),
    }
    DB_CLIENT.table("user_memories").delete().eq("user_id", user_id).execute()
    memory_rows = [
        {"user_id": user_id, "memory_key": key, "memory_value": _json_text(value), "category": category}
        for key, (value, category) in memory_values.items()
    ]
    if memory_rows:
        DB_CLIENT.table("user_memories").insert(memory_rows).execute()

    # Relationship state is a one-row-per-user upsert.
    relation = memory.get("relationship_profile", {})
    trust_score = int(memory.get("trust_score", _trust_score(relation.get("trust_level", "逐步建立"))))
    intimacy_score = max(0, min(100, int(memory.get("intimacy_score", 0))))
    stage = memory.get("relationship_stage", "熟人")
    previous = memory.get("_db_relationship_snapshot") or {"stage": stage, "intimacy": intimacy_score, "trust": trust_score}
    DB_CLIENT.table("relationship_state").upsert({
        "user_id": user_id,
        "relationship_stage": stage,
        "intimacy_score": intimacy_score,
        "trust_level": max(0, min(100, trust_score)),
        "growth_enabled": bool(memory.get("growth_enabled", True)),
        "growth_speed": _growth_speed_to_db(memory.get("growth_speed", "标准")),
        "auto_promotion": bool(memory.get("auto_promotion", True)),
        "notes": relation.get("notes", ""),
    }, on_conflict="user_id").execute()
    if (previous.get("stage") != stage or previous.get("intimacy") != intimacy_score or previous.get("trust") != trust_score):
        DB_CLIENT.table("relationship_events").insert({
            "user_id": user_id,
            "event_type": "manual_or_chat_update",
            "intimacy_change": intimacy_score - int(previous.get("intimacy", intimacy_score)),
            "trust_change": trust_score - int(previous.get("trust", trust_score)),
            "description": f"关系状态更新：{previous.get('stage', stage)} → {stage}；亲密度 {intimacy_score}；信任度 {trust_score}。",
        }).execute()
    memory["_db_relationship_snapshot"] = {"stage": stage, "intimacy": intimacy_score, "trust": trust_score}

    # Keep one active task dossier for the current V1.6 interface.
    mission = memory.get("mission_profile", DEFAULT_MEMORY["mission_profile"])
    task_payload = {
        "user_id": user_id,
        "title": mission.get("name", "待命 / STANDBY"),
        "current_task": mission.get("objective", ""),
        "location": mission.get("location", "未指定"),
        "status": mission.get("status", "待命"),
        "objectives": [],
        "notes": mission.get("notes", ""),
        "task_log": mission.get("records", []),
    }
    task_id = memory.get("_task_dossier_id")
    if task_id:
        DB_CLIENT.table("task_dossiers").update(task_payload).eq("id", task_id).eq("user_id", user_id).execute()
        still_exists = DB_CLIENT.table("task_dossiers").select("id").eq("id", task_id).eq("user_id", user_id).limit(1).execute().data or []
        if not still_exists:
            task_id = None
    if not task_id:
        # V1.6 exposes one active dossier, so avoid accumulating obsolete rows.
        DB_CLIENT.table("task_dossiers").delete().eq("user_id", user_id).execute()
        inserted = DB_CLIENT.table("task_dossiers").insert(task_payload).execute().data or []
        if inserted:
            task_id = inserted[0].get("id")
        memory["_task_dossier_id"] = task_id

    # User-owned phrase copies only; the protected built-in library is never written here.
    DB_CLIENT.table("custom_phrases").delete().eq("user_id", user_id).execute()
    phrase_rows = []
    for item in memory.get("custom_dialogues", []):
        # Keep a stable UUID so phrase IDs and recent-reply cooldowns survive reloads.
        try:
            phrase_id = str(uuid.UUID(str(item.get("id", ""))))
        except (ValueError, TypeError, AttributeError):
            phrase_id = str(uuid.uuid5(uuid.NAMESPACE_URL, "krueger-custom-phrase:" + str(item.get("id", uuid.uuid4()))))
        item["id"] = phrase_id
        phrase_rows.append({
            "id": phrase_id,
            "user_id": user_id,
            "category": item.get("category", "日常交流"),
            "situation": ",".join(item.get("keywords", [])),
            "relationship_stage": ",".join(item.get("stages") or ["熟人", "信任", "亲密"]),
            "phrase": _json_text({"en": item.get("en", ""), "zh": item.get("zh", "")}),
            "enabled": bool(item.get("active", True)),
            "priority": int(item.get("priority", 50)),
            "cooldown_seconds": int(item.get("cooldown_seconds", 0)),
            "rotation_group": item.get("rotation_group", item.get("category", "")),
        })
    if phrase_rows:
        DB_CLIENT.table("custom_phrases").insert(phrase_rows).execute()

    # Replace only this user's recent chat window; RLS blocks cross-account access.
    DB_CLIENT.table("chat_messages").delete().eq("user_id", user_id).execute()
    chat_rows = []
    for item in memory["history"]:
        chat_rows.append({
            "user_id": user_id,
            "role": item.get("role", "assistant"),
            "content": item.get("content", ""),
            "metadata": {"time": item.get("time", "")},
        })
    if chat_rows:
        DB_CLIENT.table("chat_messages").insert(chat_rows).execute()

def add_history(memory, role, content):
    memory.setdefault("history", []).append({
        "role": role,
        "content": content,
        "time": datetime.now().strftime("%Y-%m-%d %H:%M")
    })
    memory["history"] = memory["history"][-30:]

def extract_nickname(message):
    patterns = [
        r"(?:我叫|我的名字是|叫我|你可以叫我)\s*([A-Za-z0-9_\u4e00-\u9fff]{1,16})",
        r"(?:以后称呼我为|以后叫我)\s*([A-Za-z0-9_\u4e00-\u9fff]{1,16})",
    ]
    for pattern in patterns:
        match = re.search(pattern, message)
        if match:
            return match.group(1).strip()
    return ""

def extract_preference(message):
    match = re.search(r"我喜欢\s*([^，。！？!?\n]{1,30})", message)
    if match:
        return match.group(1).strip()
    match = re.search(r"我不喜欢\s*([^，。！？!?\n]{1,30})", message)
    if match:
        return "不喜欢：" + match.group(1).strip()
    return ""

def bilingual(line, translation):
    return f"{line}\n\n（{translation}）"

def get_user_address(memory):
    return memory.get("nickname") or "Liebling"

def build_reply_base(message, memory):
    msg = message.strip()
    low = msg.lower()
    name = get_user_address(memory)
    stage = memory.get("relationship_stage", "熟人")

    # Explicit memory updates
    nickname = extract_nickname(msg)
    if nickname:
        memory["nickname"] = nickname
        return bilingual(
            f'"Got it, {nickname}. I’ll try not to butcher that one."',
            f"记住了，{nickname}。我尽量不把这个名字念得乱七八糟。"
        )

    preference = extract_preference(msg)
    if preference:
        if preference not in memory["preferences"]:
            memory["preferences"].append(preference)
            memory["preferences"] = memory["preferences"][-20:]
        return bilingual(
            '"Noted. I have a surprisingly decent memory when it matters."',
            "记下了。需要记住的事情，我的记性还算不错。"
        )

    if any(k in low for k in ["你记得我什么", "你还记得我吗", "记忆", "你记住了什么"]):
        facts = []
        if memory.get("nickname"):
            facts.append("称呼：" + memory["nickname"])
        if memory.get("preferences"):
            facts.append("偏好：" + "、".join(memory["preferences"][-5:]))
        if memory.get("shared_memories"):
            facts.append("共同经历：" + "；".join(memory["shared_memories"][-3:]))
        if not facts:
            facts.append("目前还没有多少值得存档的东西。")
        return bilingual(
            '"Let’s see... ' + " / ".join(facts) + '"',
            "让我看看……" + "；".join(facts)
        )

    if any(k in low for k in ["你好", "嗨", "早上好", "晚上好", "hey", "hello", "hi"]):
        replies = [
            f'"There you are, {name}. Thought you’d gotten lost."',
            '"Well. Look who decided to show up."',
            '"Hey. You’re right on time. Or terribly late. I stopped keeping score."',
        ]
        return bilingual(random.choice(replies), "你来了。还以为你迷路了。")

    if any(k in low for k in ["晚安", "睡觉", "要睡了", "good night", "night"]):
        return bilingual(
            f'"Get some sleep, {name}. The world can manage without you for a few hours. Probably."',
            "去睡吧。这个世界应该能在没有你的几个小时里正常运转。大概。"
        )

    if any(k in low for k in ["谢谢", "感谢", "thank you", "thanks"]):
        return bilingual(
            '"Don’t make a ceremony out of it. You’re welcome."',
            "不用把这件事搞得像什么仪式。举手之劳。"
        )

    if any(k in low for k in ["想你", "miss you", "好想你"]):
        if stage == "亲密":
            return bilingual(
                '"Careful. I might start expecting to hear that."',
                "小心点。我可能会开始习惯听你这么说。"
            )
        return bilingual(
            '"That so? ...Well, I’m here now. Don’t look so smug."',
            "是吗？……我现在就在这儿。别露出那副得意的样子。"
        )

    if any(k in low for k in ["开心", "高兴", "好消息", "成功了", "太棒了"]):
        return bilingual(
            '"Good. I like hearing that. What happened? Give me the short version first."',
            "不错。我喜欢听到这种消息。发生什么了？先给我讲个简短版本。"
        )

    if any(k in low for k in ["难过", "伤心", "糟糕", "不开心", "累", "疲惫"]):
        return bilingual(
            '"Rough day, huh? You can tell me what happened. I’ll try not to offer any spectacularly useless advice."',
            "今天不太顺，是吧？你可以告诉我发生了什么。我尽量不提供那些听起来很厉害、实际上毫无用处的建议。"
        )

    if any(k in low for k in ["生气", "烦死了", "讨厌", "气死"]):
        return bilingual(
            '"Someone’s managed to get under your skin. Impressive. Tell me what they did."',
            "有人成功惹到你了。真有本事。说说那家伙做了什么。"
        )

    if any(k in low for k in ["你在做什么", "在干嘛", "干什么呢", "what are you doing"]):
        replies = [
            '"Nothing glamorous. Cleaning gear, drinking bad coffee. You know, the usual."',
            '"Trying to convince a stubborn piece of equipment to cooperate. It’s losing."',
            '"Taking five minutes. Don’t tell anyone. I have a reputation to maintain."',
        ]
        return bilingual(random.choice(replies), "没什么值得写进报告的。整理装备，喝难喝的咖啡。老样子。")

    if any(k in low for k in ["讲个笑话", "笑话", "make me laugh"]):
        return bilingual(
            '"I’d tell you a joke about military paperwork, but you’d need clearance to understand the punchline."',
            "我本来想讲个关于军队文书工作的笑话，不过你得先有权限才能听懂包袱。"
        )

    if any(k in low for k in ["面罩", "脸", "摘下来", "露脸"]):
        return bilingual(
            '"Still curious about what’s under the mesh? That makes one of us. I’m keeping it where it is."',
            "你还在好奇网纱下面是什么？看来只有你这么好奇。我会继续戴着它。"
        )

    if any(k in low for k in ["任务", "行动", "作战", "维尔丹斯克"]):
        return bilingual(
            '"Work is work. Keep your head clear, check what you can control, and don’t invent details you don’t have."',
            "工作就是工作。保持清醒，确认自己能控制的部分，别替未知的事情编故事。"
        )

    # Contextual fallback: varied, restrained, keeps the conversation moving.
    fallback = [
        f'"Go on, {name}. I’m listening. Try to make it interesting."',
        '"That’s a new one. What happened next?"',
        '"Hm. I’ll give you that. There’s probably more to it, though."',
        '"You’ve got my attention. Don’t waste it on a terrible punchline."',
        '"Right. And what do you want to do about it?"',
        '"Interesting. I’ve heard worse plans. Not many, but worse."',
    ]
    if stage == "信任":
        fallback += [
            '"You can tell me the part you left out, if there is one. No pressure."',
            '"I was going to keep to myself today. Apparently, that plan has failed."',
        ]
    elif stage == "亲密":
        fallback += [
            '"You’ve become a regular interruption. I suppose I’ve had worse habits."',
            '"I remembered that little detail you mentioned. Don’t look so surprised."',
        ]
    return bilingual(random.choice(fallback), "继续说。我听着。")


def _remember_reply(memory, reply_id):
    recent = memory.setdefault("recent_reply_ids", [])
    recent.append(reply_id)
    memory["recent_reply_ids"] = recent[-8:]


def build_reply(message, memory):
    """Use custom copies first, then the protected built-in dialogue bank, then legacy rules."""
    msg = message.strip().lower()
    stage = memory.get("relationship_stage", "熟人")
    recent = set(memory.get("recent_reply_ids", [])[-4:])

    # User-created dialogue copies are independent from the protected built-in bank.
    custom_matches = []
    for item in memory.get("custom_dialogues", []):
        if not item.get("active", True):
            continue
        stages = item.get("stages") or ["熟人", "信任", "亲密"]
        if stage not in stages:
            continue
        keywords = [k.strip().lower() for k in item.get("keywords", []) if k.strip()]
        if keywords and any(k in msg for k in keywords):
            custom_matches.append(item)
    custom_matches = [x for x in custom_matches if x.get("id") not in recent] or custom_matches
    if custom_matches:
        chosen = random.choice(custom_matches)
        _remember_reply(memory, chosen.get("id", "custom"))
        return bilingual('"' + chosen.get("en", "") + '"', chosen.get("zh", ""))

    # Additional built-in phrases extend the original V1.6 rules without editing them.
    built_matches = []
    for item in ORIGINAL_DIALOGUE_LIBRARY:
        if item.get("stages") and stage not in item["stages"]:
            continue
        if any(k.lower() in msg for k in item["keywords"]):
            built_matches.append(item)
    built_matches = [x for x in built_matches if x["id"] not in recent] or built_matches
    if built_matches:
        chosen = random.choice(built_matches)
        _remember_reply(memory, chosen["id"])
        return bilingual('"' + chosen["en"] + '"', chosen["zh"])

    reply = build_reply_base(message, memory)
    # Record a compact signature to reduce immediate repeats from the legacy rules.
    signature = "legacy:" + str(abs(hash(reply)) % 100000000)
    _remember_reply(memory, signature)
    return reply


def build_proactive_topic(memory):
    stage = memory.get("relationship_stage", "熟人")
    topics = list(PROACTIVE_TOPICS.get(stage, PROACTIVE_TOPICS["熟人"]))
    recent = set(memory.get("recent_reply_ids", [])[-4:])
    custom = [x for x in memory.get("custom_dialogues", [])
              if x.get("active", True) and x.get("category") == "主动发起话题"
              and stage in (x.get("stages") or ["熟人", "信任", "亲密"])
              and x.get("id") not in recent]
    if custom and random.random() < 0.5:
        chosen = random.choice(custom)
        _remember_reply(memory, chosen.get("id", "custom-proactive"))
        return bilingual('"' + chosen.get("en", "") + '"', chosen.get("zh", ""))
    available = [x for x in topics if "proactive:" + str(abs(hash(x[0])) % 100000000) not in recent] or topics
    en, zh = random.choice(available)
    _remember_reply(memory, "proactive:" + str(abs(hash(en)) % 100000000))
    return bilingual('"' + en + '"', zh)

def render_message(role, content):
    safe = html.escape(content).replace("\n", "<br>")
    if role == "assistant":
        st.markdown(
            f'<div class="krueger-msg"><div class="speaker">KRUEGER</div>{safe}</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            f'<div class="user-msg">{safe}</div>',
            unsafe_allow_html=True
        )

def _get_secret(name):
    try:
        value = st.secrets.get(name)
        if value:
            return str(value)
    except Exception:
        pass
    return os.environ.get(name, "")

def _auth_client():
    from supabase import create_client
    url = _get_secret("SUPABASE_URL")
    key = _get_secret("SUPABASE_KEY")
    if not url or not key:
        return None
    return create_client(url, key)

def _render_login():
    st.markdown('<div class="hero"><div class="terminal-kicker">CHIMERA // PRIVATE ACCESS</div><h1>KRUEGER V2.1</h1><div class="hero-sub">AUTHENTICATED PERSONNEL ONLY</div></div>', unsafe_allow_html=True)
    st.info("V2.1 使用独立账号保存私人聊天与档案。账号由管理员通过 Supabase 邀请创建；此页面不开放公开注册。")
    client = _auth_client()
    if client is None:
        st.error("尚未配置 Supabase。请在 Streamlit Secrets 中设置 SUPABASE_URL 和 SUPABASE_KEY。")
        st.stop()
    with st.form("v21_login_form"):
        email = st.text_input("邮箱 / EMAIL", autocomplete="email")
        password = st.text_input("密码 / PASSWORD", type="password", autocomplete="current-password")
        submitted = st.form_submit_button("登录 / AUTHENTICATE", use_container_width=True)
    if submitted:
        try:
            response = client.auth.sign_in_with_password({"email": email.strip(), "password": password})
            if not response.user or not response.session:
                st.error("登录未完成，请检查账号信息或联系管理员。")
            else:
                st.session_state.v21_access_token = response.session.access_token
                st.session_state.v21_refresh_token = response.session.refresh_token
                st.session_state.v21_user_id = str(response.user.id)
                st.session_state.v21_user_email = response.user.email or email.strip()
                st.session_state.v21_client = client
                st.rerun()
        except Exception:
            st.error("登录失败。请检查邮箱、密码及账号邀请状态。")
    st.caption("账号邀请由系统管理员在 Supabase Authentication → Users 中发送。请勿在聊天中分享密码或密钥。")
    st.stop()

st.set_page_config(page_title="KRUEGER // Tactical Terminal", page_icon="🕶️", layout="wide")
st.markdown("""
<style>
:root { --bg:#0b0f0c; --panel:#111813; --panel2:#151e17; --line:#29372c; --olive:#879b65; --lime:#b5d47a; --muted:#849083; --text:#dce4d8; }
.stApp { background-color:var(--bg); background-image: linear-gradient(rgba(112,145,91,.035) 1px,transparent 1px), linear-gradient(90deg,rgba(112,145,91,.035) 1px,transparent 1px), radial-gradient(ellipse at 50% 0%, #1b2a1d 0%, #0b0f0c 62%); background-size:28px 28px,28px 28px,auto; color:var(--text); }
.block-container {max-width:1450px; padding-top:1.25rem; padding-bottom:2rem;}
section[data-testid="stSidebar"] {background:linear-gradient(180deg,#121a14,#0d120e); border-right:1px solid var(--line);}
section[data-testid="stSidebar"] * {color:var(--text);}
.terminal-kicker {font-family:monospace; letter-spacing:3px; color:var(--lime); font-size:11px;}
.hero {border:1px solid #344532; background:linear-gradient(110deg,rgba(24,37,26,.96),rgba(13,19,14,.92)); padding:22px 24px; border-radius:8px; margin:4px 0 18px; box-shadow:0 12px 40px #0007;}
.hero h1 {margin:4px 0 2px; color:#e4ebdf; font-size:clamp(25px,4vw,38px); letter-spacing:1px;}
.hero-sub {color:#9ba996; font-size:12px; letter-spacing:1.5px;}
.status-pill {display:inline-block; border:1px solid #536d3d; color:#c2e18c; background:#1a281b; padding:5px 10px; border-radius:3px; font:11px monospace; letter-spacing:1px;}
.panel {background:linear-gradient(160deg,rgba(22,31,24,.96),rgba(14,20,16,.96)); border:1px solid var(--line); border-radius:7px; padding:15px 16px; margin-bottom:12px;}
.panel-title {color:var(--lime); font:11px monospace; letter-spacing:2px; margin-bottom:10px;}
.panel-line {height:1px;background:#29372c;margin:10px 0;}
.metric {color:#e0e8dc; font-size:17px; font-weight:650;}
.muted {color:var(--muted);font-size:12px;line-height:1.55;}
.krueger-msg {background:linear-gradient(135deg,#1a241c,#141b16); border:1px solid #344532; border-left:3px solid #91a96b; color:#e2e9df; padding:15px 17px; border-radius:3px 10px 10px 10px; margin:10px 0 14px; line-height:1.72; white-space:normal; box-shadow:0 5px 18px #0003;}
.krueger-msg .speaker {font-size:10px; letter-spacing:2.4px; color:#b3ca8a; margin-bottom:8px; font-weight:800;}
.user-msg {background:linear-gradient(135deg,#29352a,#202b22); border:1px solid #43543e; border-right:3px solid #a6bd78; color:#edf1e8; padding:13px 16px; border-radius:10px 3px 10px 10px; margin:10px 0 14px; line-height:1.7;}
[data-testid="stChatInput"] textarea {background:#131b15 !important; color:#e5ecdf !important; border:1px solid #40533a !important;}
.stButton>button {background:#202d20; color:#dce8ce; border:1px solid #536b43; border-radius:4px;}
.stButton>button:hover {background:#2b3c29; border-color:#a5c078; color:white;}
.stSelectbox div[data-baseweb="select"]>div,.stTextInput input {background:#131b15;color:#e5ecdf;border-color:#40533a;}
.small-note {color:#788576; font-size:0.78rem;}
hr {border-color:#29372c !important;}
@media (max-width:700px) {.block-container{padding-left:1rem;padding-right:1rem}.hero{padding:16px}}
div[data-testid="stDialog"] [role="dialog"]{max-width:min(760px,94vw);max-height:88vh;overflow-y:auto;}
@media(max-width:700px){div[data-testid="stDialog"] [role="dialog"]{width:94vw;max-width:94vw;margin:3vh auto;}}
</style>
""", unsafe_allow_html=True)

@st.dialog("任务档案 / MISSION PROFILE", width="large")
def mission_dialog():
    data = memory.get("mission_profile", DEFAULT_MEMORY["mission_profile"]).copy()
    with st.form("v16_mission_form"):
        name = st.text_input("当前任务名称", data.get("name", ""))
        location = st.text_input("地点", data.get("location", ""))
        statuses = ["待命", "准备中", "执行中", "已完成", "中止"]
        status = st.selectbox("状态", statuses, index=statuses.index(data.get("status", "待命")) if data.get("status", "待命") in statuses else 0)
        objective = st.text_area("目标", data.get("objective", ""), height=90)
        notes = st.text_area("备注", data.get("notes", ""), height=90)
        records = st.text_area("任务记录（每行一条）", "\n".join(data.get("records", [])), height=120)
        a,b=st.columns(2); save=a.form_submit_button("保存修改",use_container_width=True); cancel=b.form_submit_button("取消",use_container_width=True)
    if save:
        memory["mission_profile"]={"name":name.strip(),"location":location.strip(),"status":status,"objective":objective.strip(),"notes":notes.strip(),"records":[x.strip() for x in records.splitlines() if x.strip()]}; save_memory(memory); st.rerun()

@st.dialog("关系档案 / RELATIONSHIP PROFILE", width="large")
def relationship_dialog():
    data=memory.get("relationship_profile",DEFAULT_MEMORY["relationship_profile"]).copy(); stages=["熟人","信任","亲密"]; trusts=["尚在观察","逐步建立","稳定信任","高度信任"]
    with st.form("v16_relationship_form"):
        stage=st.selectbox("关系阶段",stages,index=stages.index(memory.get("relationship_stage","熟人")) if memory.get("relationship_stage","熟人") in stages else 0)
        known=st.text_input("认识时间 / 关系起点",data.get("known_since","已经认识一段时间"))
        trust=st.selectbox("信任状态",trusts,index=trusts.index(data.get("trust_level","逐步建立")) if data.get("trust_level","逐步建立") in trusts else 1)
        events=st.text_area("重要共同事件（每行一条）","\n".join(data.get("important_events",[])),height=100)
        issues=st.text_area("尚未解决的矛盾",data.get("unresolved_issues",""),height=80)
        notes=st.text_area("关系备注",data.get("notes",""),height=90)
        a,b=st.columns(2); save=a.form_submit_button("保存修改",use_container_width=True); cancel=b.form_submit_button("取消",use_container_width=True)
    if save:
        memory["relationship_stage"]=stage; memory["relationship_profile"]={"known_since":known.strip(),"trust_level":trust,"important_events":[x.strip() for x in events.splitlines() if x.strip()],"unresolved_issues":issues.strip(),"notes":notes.strip()}; save_memory(memory); st.rerun()

@st.dialog("个人记忆 / PERSONAL MEMORY", width="large")
def personal_dialog():
    data=memory.get("personal_profile",DEFAULT_MEMORY["personal_profile"]).copy()
    with st.form("v16_personal_form"):
        nickname=st.text_input("常用昵称",memory.get("nickname",""))
        preferences=st.text_area("偏好（每行一条）","\n".join(memory.get("preferences",[])),height=100)
        habits=st.text_area("个人习惯",data.get("habits",""),height=90)
        shared=st.text_area("重要聊天记忆 / 共同经历（每行一条）","\n".join(memory.get("shared_memories",[])),height=110)
        a,b=st.columns(2); save=a.form_submit_button("保存修改",use_container_width=True); cancel=b.form_submit_button("取消",use_container_width=True)
    if save:
        memory["nickname"]=nickname.strip(); memory["preferences"]=[x.strip() for x in preferences.splitlines() if x.strip()]; memory["shared_memories"]=[x.strip() for x in shared.splitlines() if x.strip()]; memory["personal_profile"]={"habits":habits.strip(),"important_memories":"\n".join(memory["shared_memories"])}; save_memory(memory); st.rerun()

@st.dialog("角色备注 / CHARACTER NOTES", width="large")
def notes_dialog():
    with st.form("v16_notes_form"):
        notes=st.text_area("补充互动规则、长期行为要求、特殊注意事项",memory.get("character_notes",""),height=230)
        a,b=st.columns(2); save=a.form_submit_button("保存修改",use_container_width=True); cancel=b.form_submit_button("取消",use_container_width=True)
    if save:
        memory["character_notes"]=notes.strip(); save_memory(memory); st.rerun()

@st.dialog("话术管理 / DIALOGUE MANAGEMENT", width="large")
def dialogue_dialog():
    st.caption("原始话术库为只读内容。你新增的内容会保存为独立副本，不会覆盖原始话术。")
    categories = ["日常交流", "任务交流", "关系互动", "情绪与私人话题", "主动发起话题", "特殊互动"]
    with st.expander("原始话术库 / READ ONLY", expanded=False):
        counts = {}
        for item in ORIGINAL_DIALOGUE_LIBRARY:
            counts[item["category"]] = counts.get(item["category"], 0) + 1
        st.write("内置话术数量：" + str(len(ORIGINAL_DIALOGUE_LIBRARY)))
        for category in categories:
            st.markdown("**" + category + "** · " + str(counts.get(category, 0)) + " 条")
        st.caption("原始话术随程序版本更新；此处不可编辑或删除。")

    st.markdown("#### 新增自定义话术副本")
    with st.form("v162_add_dialogue"):
        category = st.selectbox("分类", categories, key="v162_new_category")
        keywords_text = st.text_input("触发关键词（用逗号分隔）", placeholder="例如：咖啡, coffee")
        stages = st.multiselect("适用关系阶段", ["熟人", "信任", "亲密"], default=["熟人", "信任", "亲密"])
        en = st.text_area("英文对白", height=75)
        zh = st.text_area("中文翻译", height=75)
        active = st.checkbox("启用这条话术", value=True)
        add = st.form_submit_button("新增副本", use_container_width=True)
    if add:
        if not en.strip() or not zh.strip():
            st.error("请填写英文对白和中文翻译。")
        elif category != "主动发起话题" and not keywords_text.strip():
            st.error("请至少填写一个触发关键词。")
        else:
            memory.setdefault("custom_dialogues", []).append({
                "id": uuid.uuid4().hex[:10], "category": category,
                "keywords": [x.strip() for x in keywords_text.split(",") if x.strip()],
                "stages": stages or ["熟人", "信任", "亲密"],
                "en": en.strip(), "zh": zh.strip(), "active": active,
            })
            save_memory(memory)
            st.success("自定义话术副本已保存。")
            st.rerun()

    st.markdown("#### 已有自定义副本")
    custom_items = memory.get("custom_dialogues", [])
    if not custom_items:
        st.caption("目前还没有自定义话术。")
    for item in list(custom_items):
        with st.expander(item.get("category", "自定义") + " · " + item.get("en", "")[:42]):
            with st.form("v162_edit_" + item.get("id", "unknown")):
                new_category = st.selectbox("分类", categories, index=categories.index(item.get("category")) if item.get("category") in categories else 0, key="cat_" + item.get("id", "x"))
                new_keywords = st.text_input("触发关键词（逗号分隔）", value=", ".join(item.get("keywords", [])), key="kw_" + item.get("id", "x"))
                new_stages = st.multiselect("适用关系阶段", ["熟人", "信任", "亲密"], default=item.get("stages", ["熟人", "信任", "亲密"]), key="st_" + item.get("id", "x"))
                new_en = st.text_area("英文对白", value=item.get("en", ""), height=75, key="en_" + item.get("id", "x"))
                new_zh = st.text_area("中文翻译", value=item.get("zh", ""), height=75, key="zh_" + item.get("id", "x"))
                new_active = st.checkbox("启用", value=item.get("active", True), key="ac_" + item.get("id", "x"))
                saved = st.form_submit_button("保存副本修改", use_container_width=True)
            if saved:
                for stored in memory.get("custom_dialogues", []):
                    if stored.get("id") == item.get("id"):
                        stored.update({"category": new_category, "keywords": [x.strip() for x in new_keywords.split(",") if x.strip()], "stages": new_stages or ["熟人", "信任", "亲密"], "en": new_en.strip(), "zh": new_zh.strip(), "active": new_active})
                save_memory(memory)
                st.rerun()
            if st.button("删除这条自定义副本", key="del_" + item.get("id", "x")):
                memory["custom_dialogues"] = [x for x in memory.get("custom_dialogues", []) if x.get("id") != item.get("id")]
                save_memory(memory)
                st.rerun()

# V2.1 authentication gate. No shared local JSON fallback is permitted.
if not st.session_state.get("v21_user_id") or not st.session_state.get("v21_client"):
    _render_login()

try:
    DB_CLIENT = st.session_state.v21_client
    DB_CLIENT.auth.set_session(
        st.session_state.v21_access_token,
        st.session_state.v21_refresh_token,
    )
    AUTH_USER_ID = st.session_state.v21_user_id
except Exception:
    for key in ("v21_user_id", "v21_client", "v21_access_token", "v21_refresh_token"):
        st.session_state.pop(key, None)
    st.warning("登录会话已失效，请重新登录。")
    st.rerun()

if "memory" not in st.session_state:
    try:
        st.session_state.memory = load_memory(DB_CLIENT, AUTH_USER_ID)
    except Exception:
        st.error("无法读取个人数据。请确认原有七张表及其 RLS 策略已正确建立。")
        st.stop()
if "chat" not in st.session_state:
    st.session_state.chat = st.session_state.memory.get("history", [])

memory = st.session_state.memory

with st.sidebar:
    st.markdown('<div class="terminal-kicker">CHIMERA // FIELD INTERFACE</div>', unsafe_allow_html=True)
    st.caption("SIGNED IN · " + str(st.session_state.get("v21_user_email", "PERSONNEL")))
    if st.button("退出登录 / SIGN OUT", use_container_width=True):
        try:
            DB_CLIENT.auth.sign_out()
        except Exception:
            pass
        for key in list(st.session_state.keys()):
            if key.startswith("v21_") or key in ("memory", "chat"):
                st.session_state.pop(key, None)
        st.rerun()
    st.title("🕶️ KRUEGER")
    st.caption("SABASTIAN JOSEF KRUEGER · V2.1 PRIVATE BUILD")
    st.markdown("---")
    st.markdown("**DOSSIER ACCESS / 档案入口**")
    if st.button("任务档案 / MISSION",use_container_width=True): mission_dialog()
    if st.button("关系档案 / RELATIONSHIP",use_container_width=True): relationship_dialog()
    if st.button("个人记忆 / PERSONAL",use_container_width=True): personal_dialog()
    if st.button("角色备注 / CHARACTER NOTES",use_container_width=True): notes_dialog()
    if st.button("话术管理 / DIALOGUE",use_container_width=True): dialogue_dialog()
    st.markdown("---")
    st.markdown("**RELATIONSHIP / 关系阶段**")
    stages=["熟人","信任","亲密"]; current_stage=memory.get("relationship_stage","熟人"); idx=stages.index(current_stage) if current_stage in stages else 0
    selected_stage=st.selectbox("关系阶段",stages,index=idx)
    if selected_stage != memory.get("relationship_stage"):
        memory["relationship_stage"]=selected_stage; save_memory(memory)
    st.caption("主动程度："+PERSONALITY[selected_stage]["initiative"]); st.caption(PERSONALITY[selected_stage]["description"])
    proactive_options = ["关闭", "偶尔", "适中"]
    current_frequency = memory.get("proactive_frequency", "偶尔")
    frequency_index = proactive_options.index(current_frequency) if current_frequency in proactive_options else 1
    new_frequency = st.selectbox("主动话题频率", proactive_options, index=frequency_index)
    if new_frequency != memory.get("proactive_frequency", "偶尔"):
        memory["proactive_frequency"] = new_frequency
        memory["proactive_enabled"] = new_frequency != "关闭"
        save_memory(memory)
    st.markdown("---"); st.markdown("**DATA CONTROL / 数据管理**")
    if st.button("清空当前聊天记录",use_container_width=True):
        st.session_state.chat=[]; memory["history"]=[]; save_memory(memory); st.rerun()
    if st.button("清除全部记忆",use_container_width=True):
        st.session_state.chat=[]; st.session_state.memory=copy.deepcopy(DEFAULT_MEMORY); save_memory(st.session_state.memory); st.rerun()

st.markdown('<div class="hero"><div class="terminal-kicker">CHIMERA PRIVATE MILITARY COMPANY &nbsp; // &nbsp; PERSONNEL FILE</div><h1>SABASTIAN JOSEF KRUEGER</h1><div class="hero-sub">AUSTRIAN · AGE 39 · CALLSIGN: KRUEGER</div><div style="margin-top:14px"><span class="status-pill">● SYSTEM READY</span> &nbsp; <span class="status-pill">● ENCRYPTED SESSION</span> &nbsp; <span class="status-pill">● OFFLINE MODE</span></div></div>', unsafe_allow_html=True)

chat_col, info_col = st.columns([2.25, 1], gap="large")
with chat_col:
    st.markdown('<div class="terminal-kicker">01 // SECURE COMMUNICATION CHANNEL</div>', unsafe_allow_html=True)
    st.subheader("通信频道 / PRIVATE CHANNEL")
    st.caption("关系起点：已经认识一段时间的熟人 · 对话记录最多保留最近 30 条")
    if not st.session_state.chat:
        render_message("assistant", bilingual('"You’re back. I was beginning to think you’d found someone less irritating to talk to. Sit down, Liebling. What’s new?"', "你回来了。我还以为你找到一个没那么烦人的聊天对象了。坐吧，亲爱的。最近有什么新鲜事？"))
    for item in st.session_state.chat:
        render_message(item["role"], item["content"])
    if st.button("主动找我 / START A CONVERSATION", use_container_width=True):
        topic = build_proactive_topic(memory)
        add_history(memory, "assistant", topic)
        save_memory(memory)
        st.session_state.chat = memory["history"]
        st.rerun()
    user_input = st.chat_input("输入消息 / TRANSMIT MESSAGE...")
    if user_input:
        add_history(memory, "user", user_input)
        memory["chat_count"] = memory.get("chat_count", 0) + 1
        reply = build_reply(user_input, memory)
        add_history(memory, "assistant", reply)
        frequency = memory.get("proactive_frequency", "偶尔")
        every = {"关闭": 0, "偶尔": 6, "适中": 4}.get(frequency, 6)
        if every and memory["chat_count"] % every == 0 and random.random() < 0.65:
            add_history(memory, "assistant", build_proactive_topic(memory))
        save_memory(memory)
        st.session_state.chat = memory["history"]
        st.rerun()

with info_col:
    st.markdown('<div class="terminal-kicker">02 // PERSONNEL & FIELD LOG</div>', unsafe_allow_html=True)
    st.markdown('<div class="panel"><div class="panel-title">PERSONNEL DOSSIER / 人物档案</div><div class="metric">S. J. KRUEGER</div><div class="muted">身份：Chimera 雇佣兵<br>国籍：奥地利<br>年龄：39<br>身高：178 cm<br>体重：78 kg<br>发色：暗金色 · 瞳色：棕色</div><div class="panel-line"></div><div class="muted">面部常由网纱与内层面罩遮挡。胸前有俄罗斯双头鹰纹身。</div></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="panel"><div class="panel-title">LIVE STATUS / 当前状态</div><div><span class="status-pill">● AVAILABLE</span></div><div class="panel-line"></div><div class="muted">RELATIONSHIP</div><div class="metric">{html.escape(memory.get("relationship_stage", "熟人"))}</div><div class="muted">INITIATIVE：{html.escape(PERSONALITY.get(memory.get("relationship_stage", "熟人"), PERSONALITY["熟人"])["initiative"])}</div><div class="panel-line"></div><div class="muted">CHAT RECORDS</div><div class="metric">{memory.get("chat_count", 0)}</div></div>', unsafe_allow_html=True)
    mission=memory.get("mission_profile",DEFAULT_MEMORY["mission_profile"]); relation=memory.get("relationship_profile",DEFAULT_MEMORY["relationship_profile"]); personal=memory.get("personal_profile",DEFAULT_MEMORY["personal_profile"])
    st.markdown('<div class="panel"><div class="panel-title">FIELD DOSSIER / 任务档案</div><div class="metric">'+html.escape(mission.get("name","待命"))+'</div><div class="muted">'+html.escape(mission.get("location","未指定"))+' · '+html.escape(mission.get("status","待命"))+'</div></div>',unsafe_allow_html=True)
    if st.button("打开任务档案 ↗",use_container_width=True): mission_dialog()
    st.markdown('<div class="panel"><div class="panel-title">RELATIONSHIP / 关系档案</div><div class="metric">'+html.escape(memory.get("relationship_stage","熟人"))+'</div><div class="muted">信任状态：'+html.escape(relation.get("trust_level","逐步建立"))+'<br>认识时间：'+html.escape(relation.get("known_since","已经认识一段时间"))+'</div></div>',unsafe_allow_html=True)
    if st.button("打开关系档案 ↗",use_container_width=True): relationship_dialog()
    st.markdown('<div class="panel"><div class="panel-title">PERSONAL MEMORY / 个人记忆</div><div class="metric">'+html.escape(memory.get("nickname") or "未设置昵称")+'</div><div class="muted">偏好：'+str(len(memory.get("preferences",[])))+' 条 · 共同记忆：'+str(len(memory.get("shared_memories",[])))+' 条</div></div>',unsafe_allow_html=True)
    if st.button("打开个人记忆 ↗",use_container_width=True): personal_dialog()
    note=memory.get("character_notes","").strip(); preview=(note[:55]+"…") if len(note)>55 else (note or "暂无补充备注")
    st.markdown('<div class="panel"><div class="panel-title">CHARACTER NOTES / 角色备注</div><div class="muted">'+html.escape(preview)+'</div></div>',unsafe_allow_html=True)
    if st.button("打开角色备注 ↗",use_container_width=True): notes_dialog()
    st.markdown('<div class="panel"><div class="panel-title">DIALOGUE SYSTEM / 话术系统</div><div class="metric">'+str(len(ORIGINAL_DIALOGUE_LIBRARY))+' BUILT-IN</div><div class="muted">原始话术只读 · 自定义副本：'+str(len(memory.get("custom_dialogues", [])))+' 条</div></div>', unsafe_allow_html=True)
    if st.button("管理话术副本 ↗", use_container_width=True): dialogue_dialog()

st.markdown("---")
st.markdown('<div class="small-note">KRUEGER // TACTICAL TERMINAL V2.1 PRIVATE BUILD &nbsp; · &nbsp; SUPABASE AUTH + ROW LEVEL SECURITY &nbsp; · &nbsp; 每位用户的数据独立保存。</div>', unsafe_allow_html=True)
