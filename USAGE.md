# 用法

4 个国内可直连的入口（同一把服务 key，任选其一，挂了换下一个）：

| # | base |
|---|---|
| 1 | `https://rnndqlirckttbgpdjlah.supabase.co/functions/v1/kp` |
| 2 | `https://nzfdxahwbftzpueekgjs.supabase.co/functions/v1/kp` |
| 3 | `https://acqeocatqynwxfvrebib.supabase.co/functions/v1/kp` |
| 4 | `https://trimcuslqfjowlvkjpel.supabase.co/functions/v1/kp` |

```bash
curl "$BASE/v1/chat/completions" \
  -H "authorization: Bearer $SERVICE_KEY" \
  -H 'content-type: application/json' \
  -d '{"model":"groq","messages":[{"role":"user","content":"hi"}],"max_tokens":32}'
```

model 可选：`nvidia` `groq` `qwen` `sarvam` `jev`（chat）、`cohere-embed`（/v1/embeddings）。
也接受真实模型 id（含 `/`），例如 `openai/gpt-oss-20b`。

key 池：624 条，按 provider 轮换，401/402/429 自动冷却换下一把，单 provider 有限速间隔。
