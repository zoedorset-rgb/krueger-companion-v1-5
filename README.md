# KRUEGER // Tactical Terminal V1.6

Krueger 是一个基于 Streamlit 的离线规则匹配虚拟伙伴原型，不连接外部 AI API。

## V1.6 更新
- 保留 V1.5 战术终端聊天界面与角色设定。
- 新增四个独立档案入口：任务档案、关系档案、个人记忆、角色备注。
- 每个档案在中央弹窗中查看和编辑，分别保存，避免不同档案互相覆盖。
- 右侧信息区改为精简摘要，并提供对应档案入口。
- 弹窗和布局针对手机屏幕做了宽度适配。
- 兼容 V1.5 的任务、关系、昵称、偏好及聊天记录数据结构。

## 运行
```bash
pip install -r requirements.txt
streamlit run app.py
```

## 数据说明
记忆保存在 `data/krueger_memory.json`。Streamlit Cloud 的本地文件可能在应用重启或重新部署后丢失；当前版本未接入数据库。

## 版本限制
当前聊天仍为规则匹配原型，不是真正的生成式 AI；不连接 API，也不包含多用户系统。
