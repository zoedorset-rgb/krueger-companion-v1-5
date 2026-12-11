# Krueger Tactical Terminal V1.5

一个独立的、无 API 的 Streamlit 虚拟伙伴实验版。

## 角色设定
- Sabastian Josef Krueger，年龄固定为 39 岁（按用户确认值）
- 初始关系：已经认识一段时间的熟人
- 主动程度：随关系阶段变化
- 对话格式：中文叙述，英文/少量德语对白，并附中文翻译
- 角色不代替用户行动、说话或决定

## 当前功能
- Krueger 独立聊天界面
- 熟人 / 信任 / 亲密三个关系阶段，可手动调整
- 保存用户称呼和简单偏好
- 保存最近 30 条聊天记录
- 清空聊天与清除记忆
- 不需要 API Key，不产生模型调用费用

## 重要说明
这是规则匹配式离线原型，不是真正的生成式 AI。它只能识别部分常见表达，并从预设回复中选择内容；对于复杂、开放式话题，理解能力有限。
本地运行时，记忆保存在 `data/krueger_memory.json`。部署到 Streamlit Cloud 后，实例重启、重新部署或更换运行实例时，本地文件可能丢失，因此当前版本适合个人体验，不适合多人长期使用。

## 本地运行
```bash
pip install -r requirements.txt
streamlit run app.py
```

## GitHub + Streamlit Cloud 部署
1. 新建独立 GitHub 仓库，例如 `krueger-companion-offline`。
2. 上传 `app.py`、`requirements.txt`、`README.md`。
3. 在 Streamlit Community Cloud 创建新应用。
4. 选择仓库、`main` 分支，主文件填写 `app.py`。
5. 点击 Deploy。

## 后续升级建议
如果要让 Krueger 更自然地理解任意话题，需要后续接入语言模型 API；如果要可靠保存长期记忆，需要数据库和用户身份隔离。


## V1.5 界面升级
- 战术终端纹理背景、军绿配色
- 聊天气泡、资料侧栏、人物档案、状态指示灯与任务档案面板
- 保留 V1.0 的规则回复、昵称、偏好、关系阶段和记忆管理功能
- 不接入 API；仍为单用户原型，不具备多用户数据隔离
