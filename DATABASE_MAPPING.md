# V2.2 Database Mapping

| Existing table | V2.2 use |
|---|---|
| `profiles` | Authenticated user's email/profile row |
| `chat_messages` | Recent 30 chat messages |
| `user_memories` | Nickname, preferences, shared memories, profiles, character notes, growth daily counters and recent interaction signatures |
| `relationship_state` | Relationship stage, intimacy score, trust score, growth enabled/speed, auto promotion and notes |
| `relationship_events` | Per-user relationship score/stage change history |
| `task_dossiers` | Active mission dossier |
| `custom_phrases` | User-owned custom phrase copies; built-in phrases remain read-only in source |

No new table or SQL migration is required. All reads/writes remain scoped to the authenticated user and protected by the existing `auth.uid() = user_id` RLS policies.
