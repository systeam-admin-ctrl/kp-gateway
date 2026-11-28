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

`GET /v1/models` 返回 **69 个真实模型 id**（NVIDIA 30 个、Cohere chat 17 个、ModelScope 20 个）+ 两个别名。

- 别名：`nvidia` `groq` `qwen` `sarvam` `jev`（chat）、`cohere-embed`（embeddings）
- 真实 id 直接写在 `model` 里即可，例如 `nvidia/nemotron-3-ultra-550b-a55b`、`minimaxai/minimax-m3.1-flash`、`Qwen/Qwen3.8-Flash-Next`、`command-a-03-2025`、`mistralai/mistral-large-4-1t-a52b`

部分 id 是上游列出但账号无 provider（如 `deepseek-ai/*` 会回 `has no provider supported`）；`kimi-k3.1-pro` 会因容量挂住。

key 池：624 条，按 provider 轮换，401/402/429 自动冷却换下一把，单 provider 有限速间隔。
