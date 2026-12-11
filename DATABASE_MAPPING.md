# V2.1 database mapping

| Existing table | Program data |
|---|---|
| `profiles` | authenticated user's email/profile row |
| `chat_messages` | recent 30 chat messages; `metadata.time` preserves display time |
| `user_memories` | nickname, preferences, shared memories, personal profile, character notes, relationship profile and small app preferences as JSON text values |
| `relationship_state` | relationship stage, intimacy score, trust score, growth flags/speed, notes |
| `relationship_events` | recorded relationship state changes |
| `task_dossiers` | the active mission dossier (the current interface has one active dossier) |
| `custom_phrases` | user-owned custom phrase copies; built-in phrases are never written here |

The app does not reference or require `user_app_state`. All table operations use the authenticated Supabase client and are expected to be constrained by the existing RLS policies.
