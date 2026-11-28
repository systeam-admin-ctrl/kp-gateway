# kp-gateway

统一入口，把多家免费 LLM key 池包成一个 OpenAI 兼容端点。

- `GET /v1/models`
- `POST /v1/chat/completions`（model 用 `nvidia` / `groq` / `qwen` / `sarvam` / `jev` / `cohere-chat`）
- `POST /v1/embeddings`（Cohere embed-v4）

鉴权：`Authorization: Bearer $SERVICE_KEY`。上游 key 在 `keys.json`，按 provider 轮换，遇 401/402/429 冷却并换下一把。
