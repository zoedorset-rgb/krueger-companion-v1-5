# KRUEGER // Tactical Terminal V2.1 — Existing-Schema Private Build

本构建是 V2.1 多用户底层改造阶段包。它以 V1.62 的真实源码为基础，保留现有聊天规则、角色资料、档案浮窗和自定义话术管理，并改为使用用户已经建立的 Supabase 七张表。

## 本阶段范围
- Supabase 邮箱登录；应用界面不提供公开注册。
- 私人数据分别写入 `profiles`、`chat_messages`、`user_memories`、`relationship_state`、`relationship_events`、`task_dossiers`、`custom_phrases`。
- 不再读写本地共享 JSON，也不再依赖 `user_app_state`。
- 使用 Publishable key 与当前登录用户的 Auth JWT；数据库 RLS 是最终访问控制。
- 原始内置话术保留在程序代码中，只读；用户自定义话术保存在 `custom_phrases`。
- 旧版聊天和记忆不迁移；每个账号首次登录时建立空白个人数据。

## 数据库
**不需要运行新的建表 SQL。** 本程序对应你此前已经创建的七张表及其字段。不要删除这些表，也不要执行旧 Phase 1 包中的 `supabase_v21_setup.sql`（该文件属于先前错误采用 `user_app_state` 的构建）。

请确认七张表都已启用 RLS，并且策略限制 `auth.uid() = user_id`。程序本身不使用 service_role / Secret key 绕过 RLS。

## Streamlit Secrets
在 Streamlit Cloud 应用设置的 Secrets 中配置：

```toml
SUPABASE_URL = "https://YOUR-PROJECT.supabase.co"
SUPABASE_KEY = "sb_publishable_..."
```

只使用 Publishable key；绝不要把 Secret / service_role key 放入应用或 GitHub。

## 邀请用户
在 Supabase → Authentication → Users 中由管理员邀请用户。正式部署前关闭公开注册入口，并配置可靠 SMTP 与邮件验证。登录页没有注册表单，但关闭 Supabase 的公开注册开关仍然必要。

## 本地运行
```bash
pip install -r requirements.txt
streamlit run app.py
```

## 必须完成的安全测试
1. 邀请并登录测试账号 A，写入聊天和档案。
2. 退出，登录测试账号 B，确认 A 的数据不可见。
3. B 写入自己的记录，退出后重新登录 A，确认 A 只能看到 A 自己的数据。
4. 使用 A 的 JWT 查询或尝试写入 B 的 `user_id`，应分别返回空结果或被 RLS 拒绝。

只有完成双账号实测后，才应把应用分享给其他用户。Supabase 项目所有者仍拥有数据库管理权限，RLS 不代表阻止项目所有者访问数据库。

## 尚未完成的后续版本工作
本包不包含承诺中的 700 条新增预设话术，也不包含完整动态亲密度成长界面；这些属于后续阶段。当前对话仍是规则匹配程序，不是真正的生成式 AI。
