# Independent provider comparison: next actions

User preference on 2026-12-19: prioritize domestic vision-capable APIs and Gemini; attempt Anthropic later. No new provider is configured or measured by this editorial revision. Existing CLI labels remain requested identifiers, not verified independent API backbones.

## Gemini

Create/use an account in [Google AI Studio](https://aistudio.google.com/apikey), following its account/project setup. The user handles login, terms, credential creation and any billing action. Keep the key out of chat. The [official compatibility guide](https://aistudio.google.com/docs/openai) documents the Chat Completions-compatible base URL `https://generativelanguage.googleapis.com/v1beta/openai/`. Model names must be selected from the actual available model list and frozen before trials; do not infer availability from old examples.

The existing local credential helper supports named Chat Completions providers:

```bash
python3 scripts/configure_eval_api.py --name gemini --protocol chat_completions --base-url https://generativelanguage.googleapis.com/v1beta/openai/ --key-env GEMINI_API_KEY
```

This prompts for a hidden key and saves it only to ignored `.local/evaluation/`. This instruction has not been executed for a Gemini key. Image input, action JSON, history and exact usage semantics still require an explicit one-call compatibility calibration before a prospective batch. No automatic fallback or silent model replacement.

## Domestic provider

Start with Alibaba Cloud Model Studio's vision models, subject to the user's actual available account/region. [Official key setup](https://help.aliyun.com/zh/model-studio/get-api-key) states that keys, domains and model lists are region-specific. [Vision compatibility](https://help.aliyun.com/zh/model-studio/qwen-vl-compatible-with-openai) documents screenshot/image input. Copy the base URL from that account's region; do not combine a key and endpoint from different regions. Choose an explicitly vision-capable model and a stable version where available. Use the same hidden helper with `--name dashscope --protocol chat_completions --base-url REGION_BASE_URL --key-env DASHSCOPE_API_KEY`. No key or live call is supplied here.

## Evaluation design

First validate screenshot input, exact returned model metadata, bounded structured action output, persistent history behavior and usage accounting. Record that single-call calibration outside formal trials. Then freeze models, tasks, initializations, order, wall/request budgets, failure rules and method configurations before inference. Use a small pilot on development initializations to check grader usefulness; reserve separate frozen evaluation initializations. Distinguish a common screenshot-action harness from native computer-use agents. A shared transport API is not a claim of identical native-agent behavior.

Anthropic follows after the first two providers; native computer-use/tool adaptation must be explicit. No payment, credential, account creation, API probe or new model result is implied by this document.
