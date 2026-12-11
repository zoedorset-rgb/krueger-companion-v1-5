import streamlit as st
import json
import random
import re
import html
from pathlib import Path
from datetime import datetime

APP_DIR = Path(__file__).parent
DATA_DIR = APP_DIR / "data"
MEMORY_FILE = DATA_DIR / "krueger_memory.json"
DATA_DIR.mkdir(exist_ok=True)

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

def load_memory():
    if MEMORY_FILE.exists():
        try:
            data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
            merged = DEFAULT_MEMORY.copy()
            merged.update(data)
            return merged
        except Exception:
            pass
    return DEFAULT_MEMORY.copy()

def save_memory(memory):
    # Keep only a compact, recent conversation history.
    memory["history"] = memory.get("history", [])[-30:]
    MEMORY_FILE.write_text(
        json.dumps(memory, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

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

def build_reply(message, memory):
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
</style>
""", unsafe_allow_html=True)

if "memory" not in st.session_state:
    st.session_state.memory = load_memory()
if "chat" not in st.session_state:
    st.session_state.chat = st.session_state.memory.get("history", [])

memory = st.session_state.memory

with st.sidebar:
    st.markdown('<div class="terminal-kicker">CHIMERA // FIELD INTERFACE</div>', unsafe_allow_html=True)
    st.title("🕶️ KRUEGER")
    st.caption("SABASTIAN JOSEF KRUEGER · OFFLINE BUILD")
    st.markdown("---")
    st.markdown("**IDENTITY / 个人称呼**")
    nickname_input = st.text_input("称呼", value=memory.get("nickname", ""), placeholder="输入你希望他使用的称呼")
    if st.button("保存称呼 / SAVE", use_container_width=True):
        memory["nickname"] = nickname_input.strip()
        save_memory(memory)
        st.success("称呼已保存。")

    st.markdown("**RELATIONSHIP / 关系阶段**")
    stages = ["熟人", "信任", "亲密"]
    current_stage = memory.get("relationship_stage", "熟人")
    stage_index = stages.index(current_stage) if current_stage in stages else 0
    selected_stage = st.selectbox("关系阶段", stages, index=stage_index)
    if selected_stage != memory.get("relationship_stage"):
        memory["relationship_stage"] = selected_stage
        save_memory(memory)
    st.caption("主动程度：" + PERSONALITY[selected_stage]["initiative"])
    st.caption(PERSONALITY[selected_stage]["description"])

    st.markdown("**RETAINED DATA / 已记录偏好**")
    if memory.get("preferences"):
        for item in memory["preferences"][-10:]:
            st.write("· " + item)
    else:
        st.caption("暂无记录。可以告诉他“我喜欢……”")
    st.markdown("---")
    st.markdown("**DATA CONTROL / 数据管理**")
    if st.button("清空当前聊天记录", use_container_width=True):
        st.session_state.chat = []
        memory["history"] = []
        save_memory(memory)
        st.rerun()
    if st.button("清除全部记忆", use_container_width=True):
        st.session_state.chat = []
        st.session_state.memory = DEFAULT_MEMORY.copy()
        save_memory(st.session_state.memory)
        st.rerun()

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
    user_input = st.chat_input("输入消息 / TRANSMIT MESSAGE...")
    if user_input:
        add_history(memory, "user", user_input)
        memory["chat_count"] = memory.get("chat_count", 0) + 1
        reply = build_reply(user_input, memory)
        add_history(memory, "assistant", reply)
        save_memory(memory)
        st.session_state.chat = memory["history"]
        st.rerun()

with info_col:
    st.markdown('<div class="terminal-kicker">02 // PERSONNEL & FIELD LOG</div>', unsafe_allow_html=True)
    st.markdown('<div class="panel"><div class="panel-title">PERSONNEL DOSSIER / 人物档案</div><div class="metric">S. J. KRUEGER</div><div class="muted">身份：Chimera 雇佣兵<br>国籍：奥地利<br>年龄：39<br>身高：178 cm<br>体重：78 kg<br>发色：暗金色 · 瞳色：棕色</div><div class="panel-line"></div><div class="muted">面部常由网纱与内层面罩遮挡。胸前有俄罗斯双头鹰纹身。</div></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="panel"><div class="panel-title">LIVE STATUS / 当前状态</div><div><span class="status-pill">● AVAILABLE</span></div><div class="panel-line"></div><div class="muted">RELATIONSHIP</div><div class="metric">{html.escape(memory.get("relationship_stage", "熟人"))}</div><div class="muted">INITIATIVE：{html.escape(PERSONALITY.get(memory.get("relationship_stage", "熟人"), PERSONALITY["熟人"])["initiative"])}</div><div class="panel-line"></div><div class="muted">CHAT RECORDS</div><div class="metric">{memory.get("chat_count", 0)}</div></div>', unsafe_allow_html=True)
    st.markdown('<div class="panel"><div class="panel-title">FIELD RECORDS / 任务档案</div><div class="muted"><b style="color:#c5d4ad">2018 · NIGHTINGALE</b><br>莫桑比克行动相关档案。曾因此遭到拘捕，之后脱离 KSK。</div><div class="panel-line"></div><div class="muted"><b style="color:#c5d4ad">CHIMERA · CONTRACT</b><br>加入 Chimera 后参与多项雇佣任务。</div><div class="panel-line"></div><div class="muted"><b style="color:#c5d4ad">VERDANSK · COUNTERTERROR</b><br>维尔丹斯克反恐行动记录。</div><div class="panel-line"></div><div class="muted">档案仅展示既有人设背景，不代表当前正在执行任务。</div></div>', unsafe_allow_html=True)

st.markdown("---")
st.markdown('<div class="small-note">KRUEGER // TACTICAL TERMINAL V1.5 &nbsp; · &nbsp; RULE-BASED OFFLINE PROTOTYPE &nbsp; · &nbsp; 不连接 API。当前记忆保存在 data/krueger_memory.json；Streamlit Cloud 重启后可能丢失。</div>', unsafe_allow_html=True)
