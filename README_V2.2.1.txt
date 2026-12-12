Krueger V2.2.1 · Contextual Dialogue Matching

用途
- 将 app.py 中的 build_reply() 替换为离线语境匹配版本。
- 不修改 Supabase 表结构、认证、RLS、关系成长、界面或700条预设。
- 保留原始话术库、V2.2话术库和用户自定义话术。

安装（GitHub Codespaces 项目根目录）
1. 确认 app.py 和 apply_v221_patch.py 位于同一目录。
2. 运行：python -m py_compile apply_v221_patch.py
3. 运行：python apply_v221_patch.py
4. 确认出现“V2.2.1 补丁已应用”及备份文件名。
5. 再运行：python -m py_compile app.py
6. 本地测试通过后再提交 GitHub。

安全
- 脚本在修改前自动备份 app.py。
- 若找不到预期函数边界、缺少预设库或已检测到补丁标记，会停止而不修改。
- 不需要 Supabase secret/service_role key，不要把任何密钥贴到聊天或代码库。
- 此补丁不更改数据库或云端数据；但安装后提交 app.py 会触发线上部署，需先完成测试。
