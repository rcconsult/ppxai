# Provider Setup Guide

This guide shows how to configure ppxai with different AI providers using the hybrid configuration system (`.env` for secrets + `ppxai-config.json` for provider settings).

## Table of Contents

- [OpenAI ChatGPT](#openai-chatgpt)
- [Google Gemini](#google-gemini)
- [Perplexity AI](#perplexity-ai)
- [OpenRouter (Claude, Llama, etc.)](#openrouter)
- [Local Models (vLLM, Ollama)](#local-models)
- [Multiple Providers](#multiple-providers)

---

## OpenAI ChatGPT

### `.env`
```bash
# OpenAI API Key
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Optional: Set OpenAI as default provider
MODEL_PROVIDER=openai

# Optional: SSL verification (for corporate proxies)
SSL_VERIFY=true
```

### `ppxai-config.json`
```json
{
  "version": "1.0",
  "default_provider": "openai",
  "providers": {
    "openai": {
      "name": "OpenAI ChatGPT",
      "base_url": "https://api.openai.com/v1",
      "api_key_env": "OPENAI_API_KEY",
      "default_model": "gpt-5.6-terra",
      "coding_model": "gpt-5.6-terra",
      "models": {
        "gpt-5.6-terra": {
          "name": "GPT-5.6 Terra",
          "description": "Default OpenAI model in the shipped example config"
        },
        "gpt-6-sol": {
          "name": "GPT-6 Sol",
          "description": "GPT-6 flagship"
        },
        "gpt-6-luna": {
          "name": "GPT-6 Luna",
          "description": "Cheapest GPT-6 model"
        }
      },
      "pricing": {
        "gpt-5.6-terra": {"input": 2.00, "output": 12.00},
        "gpt-6-sol": {"input": 2.00, "output": 10.00},
        "gpt-6-luna": {"input": 0.10, "output": 0.50}
      },
      "capabilities": {
        "web_search": false,
        "realtime_info": false
      }
    }
  }
}
```

---

## Google Gemini

Google's Gemini API supports OpenAI-compatible endpoints, making it easy to use with ppxai.

### `.env`
```bash
# Google Gemini API Key
GEMINI_API_KEY=AIzaSy-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Optional: Set Gemini as default
MODEL_PROVIDER=gemini
```

### `ppxai-config.json`
```json
{
  "version": "1.0",
  "default_provider": "gemini",
  "providers": {
    "gemini": {
      "name": "Google Gemini",
      "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
      "api_key_env": "GEMINI_API_KEY",
      "default_model": "gemini-3.8-flash",
      "coding_model": "gemini-3.8-flash",
      "options": {
        "enable_grounding": true
      },
      "models": {
        "gemini-3.8-flash": {
          "name": "Gemini 3.8 Flash",
          "description": "Newest GA flash model, best price/performance (default since 2026-09-27)"
        },
        "gemini-3.6-flash": {
          "name": "Gemini 3.6 Flash",
          "description": "Previous flash model (gemini-3.5-flash now redirects here)"
        },
        "gemini-3.1-flash-lite": {
          "name": "Gemini 3.1 Flash Lite",
          "description": "Cost-efficient for high-volume tasks"
        }
      },
      "pricing": {
        "gemini-3.8-flash": {"input": 0.75, "output": 3.75},
        "gemini-3.6-flash": {"input": 0.75, "output": 3.75},
        "gemini-3.1-flash-lite": {"input": 0.25, "output": 1.5}
      },
      "capabilities": {
        "web_search": true,
        "realtime_info": true
      }
    }
  }
}
```

### Gemini Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `enable_grounding` | boolean | `true` | Enable Google Search Grounding for real-time web search with citations |
| `thinking_level` | string | model default | `"minimal"`, `"low"`, `"medium"` or `"high"`. Google's replacement for `thinking_budget`, which the upcoming Gemini models reject with 400 |

Don't set `temperature`, `top_p` or `top_k` for Gemini: they have had no effect since Gemini 3.6 Flash and the upcoming models reject them. ppxai does not send them to 3.6 and newer even if `generation_params` names them.

**Note**: The OpenAI-compatible endpoint is `https://generativelanguage.googleapis.com/v1beta/openai`. For native Google Search Grounding with citations (similar to Perplexity), install the `gemini` extra (`uv sync --extra gemini` in a checkout), which adds the native Gemini SDK.

**v1.13.3+**: When tools are enabled, both grounding AND tool prompts work together - grounding provides web search capabilities while tools provide other features like file editing, shell commands, etc.

---

## Perplexity AI

Perplexity was removed as a chat provider in v1.19.3 (ADR 0015 —
[`docs/decisions/0015-remove-perplexity-chat-provider.md`](decisions/0015-remove-perplexity-chat-provider.md));
its chat-completions API retired 2026-09-27. `PERPLEXITY_API_KEY` and a
`providers.perplexity` block are no longer used for chat — set
`PERPLEXITY_API_KEY` and configure `tools.web_search` instead to use it as
a web-search/grounding backend (ADR 0014). For chat, use another
provider, e.g. Gemini (see above).

---

## OpenRouter

OpenRouter provides access to many models (Qwen, Llama, Mistral, Claude and more) through one OpenAI-compatible API.

**Tested 2026-10-03:** ppxai's 36-test benchmark ran against the OpenRouter API with `qwen/qwen3.8-27b` (median 90.1) and `qwen/qwen3.7-flash` (median 81.2), three runs each. Native tool calling works over OpenRouter's Chat Completions endpoint with no extra configuration. Expect slower turns than a direct provider, and the occasional OpenRouter-side error (1–2 per 36-test run for `qwen3.7-flash`). Results and caveats: [model-selection-guide.md](model-selection-guide.md#same-day-run-2026-10-03-openai--openrouter).

Pick models that list `tools` in OpenRouter's supported parameters (`GET https://openrouter.ai/api/v1/models`, field `supported_parameters`). `:free` variants exist for some models but are rate-limited, which distorts benchmark scores, and OpenRouter can withdraw them: `qwen/qwen3.8-27b:free` answered "This model is unavailable for free" on 2026-10-08.

**Provider routing.** OpenRouter picks an upstream endpoint per request. To keep prompts away from endpoints that may train on or retain them, and away from endpoints that would silently ignore a parameter you send, add this to the provider block (ppxai forwards `extra_body` as-is):

```json
"extra_body": {"provider": {"data_collection": "deny", "require_parameters": true}}
```

With `require_parameters`, every parameter in `generation_params` must be supported by some endpoint: `frequency_penalty` excluded every `qwen/qwen3.7-flash` endpoint (404 "No endpoints found that can handle the requested parameters", 2026-10-08), so leave it out. A 404 under these rules is the policy working, not an outage. Both models above made native tool calls under these rules on 2026-10-08.

### `.env`
```bash
# OpenRouter API Key
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### `ppxai-config.json`

The configuration that was tested:

```json
{
  "providers": {
    "openrouter": {
      "name": "OpenRouter",
      "base_url": "https://openrouter.ai/api/v1",
      "api_key_env": "OPENROUTER_API_KEY",
      "default_model": "qwen/qwen3.8-27b",
      "coding_model": "qwen/qwen3.8-27b",
      "models": {
        "qwen/qwen3.8-27b": {
          "name": "Qwen3.8 27B",
          "description": "Qwen dense 27B via OpenRouter",
          "context_limit": 1000000,
          "facts": {
            "tool_mode": "native",
            "wire_protocol": "chat_completions",
            "max_tokens": 65536,
            "supports_reasoning": true,
            "supports_vision": false
          }
        },
        "qwen/qwen3.7-flash": {
          "name": "Qwen3.7 Flash",
          "description": "Qwen fast and cheap via OpenRouter",
          "context_limit": 1000000,
          "facts": {
            "tool_mode": "native",
            "wire_protocol": "chat_completions",
            "max_tokens": 65536,
            "supports_reasoning": true,
            "supports_vision": false
          }
        }
      },
      "pricing": {
        "qwen/qwen3.8-27b": {"input": 0.425, "output": 2.55},
        "qwen/qwen3.7-flash": {"input": 0.03, "output": 0.13}
      },
      "capabilities": {
        "native_tool_calling": true,
        "web_search": false,
        "realtime_info": false
      }
    }
  }
}
```

Prices are OpenRouter's list prices, per million tokens (27B re-checked 2026-10-08: it was 0.42 / 3.00 on 2026-10-03); check `GET /api/v1/models` for current ones. For Claude, ppxai also has an opt-in native Anthropic provider ([ANTHROPIC-PROVIDER.md](ANTHROPIC-PROVIDER.md), untested against the live API); OpenRouter is the tested route to Claude-family models over the OpenAI-compatible format.

---

## Local Models

### vLLM

For self-hosted models using vLLM.

### `.env`
```bash
# vLLM typically doesn't require a real API key
LOCAL_VLLM_API_KEY=dummy-key

MODEL_PROVIDER=local-vllm
```

### `ppxai-config.json`
```json
{
  "version": "1.0",
  "default_provider": "local-vllm",
  "providers": {
    "local-vllm": {
      "name": "Local vLLM",
      "base_url": "http://localhost:8000/v1",
      "api_key_env": "LOCAL_VLLM_API_KEY",
      "default_model": "meta-llama/Llama-3-70b",
      "coding_model": "meta-llama/Llama-3-70b",
      "models": {
        "meta-llama/Llama-3-70b": {
          "name": "Llama 3 70B",
          "description": "Self-hosted Llama model"
        }
      },
      "pricing": {
        "meta-llama/Llama-3-70b": {"input": 0.0, "output": 0.0}
      },
      "capabilities": {
        "web_search": false,
        "realtime_info": false
      }
    }
  }
}
```

### Ollama

For local models using Ollama.

### `.env`
```bash
# Ollama doesn't require an API key
OLLAMA_API_KEY=ollama

MODEL_PROVIDER=ollama
```

### `ppxai-config.json`
```json
{
  "version": "1.0",
  "default_provider": "ollama",
  "providers": {
    "ollama": {
      "name": "Ollama (Local)",
      "base_url": "http://localhost:11434/v1",
      "api_key_env": "OLLAMA_API_KEY",
      "default_model": "llama3.1",
      "coding_model": "codellama",
      "models": {
        "llama3.1": {
          "name": "Llama 3.1",
          "description": "Latest Llama model"
        },
        "llama3.1:70b": {
          "name": "Llama 3.1 70B",
          "description": "Larger Llama model"
        },
        "codellama": {
          "name": "Code Llama",
          "description": "Optimized for coding tasks"
        },
        "mistral": {
          "name": "Mistral 7B",
          "description": "Fast and capable"
        },
        "mixtral": {
          "name": "Mixtral 8x7B",
          "description": "Mixture of experts model"
        }
      },
      "pricing": {
        "llama3.1": {"input": 0.0, "output": 0.0},
        "llama3.1:70b": {"input": 0.0, "output": 0.0},
        "codellama": {"input": 0.0, "output": 0.0},
        "mistral": {"input": 0.0, "output": 0.0},
        "mixtral": {"input": 0.0, "output": 0.0}
      },
      "capabilities": {
        "web_search": false,
        "realtime_info": false
      }
    }
  }
}
```

---

## Multiple Providers

You can configure multiple providers and switch between them using the `/provider` command.

### `.env`
```bash
# Multiple API keys
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
GEMINI_API_KEY=AIzaSy-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Default to Gemini (has web search grounding)
MODEL_PROVIDER=gemini
```

### `ppxai-config.json`
```json
{
  "version": "1.0",
  "default_provider": "gemini",
  "providers": {
    "openai": {
      "name": "OpenAI ChatGPT",
      "base_url": "https://api.openai.com/v1",
      "api_key_env": "OPENAI_API_KEY",
      "default_model": "gpt-5-mini",
      "coding_model": "gpt-5.1-codex",
      "models": {
        "gpt-5-mini": {"name": "GPT-5 Mini", "description": "Balanced performance, low cost"},
        "gpt-5.2": {"name": "GPT-5.2", "description": "Flagship model for complex tasks"}
      },
      "capabilities": {"web_search": false, "realtime_info": false}
    },
    "gemini": {
      "name": "Google Gemini",
      "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
      "api_key_env": "GEMINI_API_KEY",
      "default_model": "gemini-3.8-flash",
      "coding_model": "gemini-3.8-flash",
      "models": {
        "gemini-3.8-flash": {"name": "Gemini 3.8 Flash", "description": "Fast multimodal"},
        "gemini-3.1-pro-preview": {"name": "Gemini 3.1 Pro Preview", "description": "1M context, advanced reasoning"}
      },
      "capabilities": {"web_search": true, "realtime_info": true}
    },
    "openrouter": {
      "name": "OpenRouter (Claude)",
      "base_url": "https://openrouter.ai/api/v1",
      "api_key_env": "OPENROUTER_API_KEY",
      "default_model": "anthropic/claude-sonnet-5.5",
      "coding_model": "anthropic/claude-sonnet-5.5",
      "models": {
        "anthropic/claude-sonnet-5.5": {"name": "Claude Sonnet 5.5", "description": "Balanced"},
        "anthropic/claude-opus-5.5": {"name": "Claude Opus 5.5", "description": "Most capable"}
      },
      "capabilities": {"web_search": false, "realtime_info": false}
    }
  }
}
```

### Switching Providers

In ppxai, use the `/provider` command to switch between configured providers:

```
You: /provider
Current provider: gemini

Available providers:
1. openai - OpenAI ChatGPT (configured)
2. gemini - Google Gemini (configured)
3. openrouter - OpenRouter (configured)

Select provider [1-3]:
```

---

## Configuration File Locations

ppxai searches for `ppxai-config.json` in this order:

1. `PPXAI_CONFIG_FILE` environment variable (if set)
2. `./ppxai-config.json` (current directory - project-specific)
3. `~/.ppxai/ppxai-config.json` (home directory - user-specific)
4. First run seeds `~/.ppxai/ppxai-config.json` from the bundled
   `ppxai-config.example.json`; with no config at all, no providers are
   configured (or a legacy-env `custom` provider, if the old env vars
   are set)

This allows you to:
- Share project-specific configs with your team (commit to git)
- Have personal configs in your home directory
- Override with environment variable for testing

---

## Troubleshooting

### TLS / certificate errors behind a corporate proxy

```
SSLError / CERTIFICATE_VERIFY_FAILED
```
**Solution**: point ppxai at your proxy's CA bundle. Prefer the config key
over disabling verification — `/doctor` recommends exactly this:

```json
{ "network": { "ssl": { "cert_file": "/path/to/corporate-ca.pem" } } }
```

The bundle is **added to** the system trust store, so public hosts keep
working. `SSL_CERT_FILE` / `SSL_VERIFY` still take precedence if set. Full
precedence table and the `verify: false` escape hatch (warned about at
startup and in `/doctor`) are in
[installation.md](installation.md#windows-ssl-certificate-errors-corporate-proxy).
Run `/doctor` to
see which rule actually applied.

### API Key Not Found
```
Error: OPENAI_API_KEY not found in environment variables.
```
**Solution**: Make sure your `.env` file is in `~/.ppxai/.env` (the primary location; the loader also reads one in the current directory), or set the environment variable directly.

### Invalid Model
```
Error: Invalid model 'gpt-5'. Permitted models can be found in the documentation.
```
**Solution**: Check the provider's documentation for available model names. Model names must match exactly.

### Connection Refused (Local Models)
```
Error: Connection refused at localhost:8000
```
**Solution**: Make sure your local model server (vLLM, Ollama) is running before starting ppxai.

---

## Advanced Features

### Premium Web Search for Custom Providers

When using custom providers (vLLM, Ollama, etc.) that don't have native web search, ppxai can use Perplexity or Gemini for web search tool calls:

```bash
# .env - Add one of these for premium web search
PERPLEXITY_API_KEY=pplx-xxxxx  # Uses Perplexity Sonar API
GEMINI_API_KEY=AIza-xxxxx      # Uses Gemini with Google Search Grounding
```

Priority (default auto-detect order): Gemini > Perplexity > DuckDuckGo (free fallback).
Gemini first since v1.19.3; before that the default was Perplexity > Gemini > DuckDuckGo.
Set `tools.web_search.order` to `["perplexity", "gemini", "duckduckgo"]` to keep the old chain.

### Web Search Backend Ordering (v1.19.1)

The Gemini > Perplexity > DuckDuckGo priority above is the **default**
auto-detect chain (`AUTO_ORDER` in `ppxai/engine/search/resolver.py`).
It can be overridden per-scope via `resolve_web_search_backend()`:

- `tools.web_search.preferred` (global) or
  `providers.<name>.web_search.preferred` (per-provider, takes priority when
  set) selects a preferred backend, but it is an **ordering**, not a hard
  pin — that backend is tried first, then the rest of the usable fallback
  chain follows. The full backend superset stays in the egress allowlist.
- Add `strict: true` in the **same scope** as `preferred` to make it a hard
  pin: only that backend is tried (no fallback), and the egress allowlist
  narrows to just that backend's host. A `strict` key without a
  `preferred` in the same scope is a dead key (flagged by `/doctor`).
- A preferred backend whose API key is missing is treated as no preference
  at all (fail-safe) — it never narrows egress or blocks the fallback chain.
- `tools.web_search.order` (or the same key in a provider's `web_search`
  block) sets the **whole chain**, not just its first entry:

  ```json
  "tools": {
    "web_search": {
      "order": ["gemini", "duckduckgo", "perplexity"]
    }
  }
  ```

  Backends you leave out are appended in the default order, so a short list
  means *"try these first"*, not *"only these"* — narrowing to one backend
  is `strict`'s job and stays the only way to say it. Unknown ids are
  reported by `/doctor` and skipped rather than taking search offline, and
  `preferred` folds into the order as the first choice rather than being a
  second mechanism beside it.

  The egress allowlist is **derived from this same resolved list**, so the
  chain and the hosts a run is authorized to reach cannot drift apart
  (debt Item 59's seam).

See [task-agent-guide.md](task-agent-guide.md) for how this interacts with
`/task` tier egress.

#### Searching without an API key

DuckDuckGo's own page often refuses automated searches. The `ddgs` backend is
more reliable, though it can still come back empty: it asks DuckDuckGo, Mojeek,
Startpage, Wikipedia and Yahoo. It is a separate program that ppxai runs
through `uvx`, so it is off until you name it:

1. Install [uv](https://docs.astral.sh/uv/) (it brings `uvx`) and Python 3.10
   or newer.
2. Add it to `~/.ppxai/ppxai-config.json` and restart ppxai:

   ```json
   "tools": {
     "web_search": {
       "order": ["ddgs"]
     }
   }
   ```

   Gemini or Perplexity still follow in the chain if their keys are set. Put
   `"ddgs"` after them to use it only as a fallback.

The first search downloads about 10 MB from PyPI. ppxai passes your proxy and
certificate settings to the program, but never your API keys. The version is
fixed by release date, so a package mirror must publish upload dates.

A `/task` run uses `ddgs` only when its network allowlist names every host it
contacts: `duckduckgo.com`, `html.duckduckgo.com`, `www.mojeek.com`,
`www.startpage.com`, `en.wikipedia.org`, `search.yahoo.com`, `pypi.org` and
`files.pythonhosted.org`.

### SSL Verification

For corporate environments with SSL inspection:

```bash
# .env
SSL_VERIFY=false  # Disables SSL certificate verification
```

This setting is respected by:
- All OpenAI-compatible API calls
- Premium web search (Perplexity, Gemini)
- URL fetching tools

**⚠️ Security Warning**: Only use `SSL_VERIFY=false` in trusted corporate environments where SSL inspection is required.

---

## Provider-Specific Hints (v1.14.0+)

You can provide provider-specific instructions via `AGENTS.md` bootstrap files. This is especially useful when switching between providers mid-session.

### Creating AGENTS.md

Create an `AGENTS.md` file in your project root:

```markdown
---
provider_hints:
  local:
    - "Complete tasks fully without stopping on empty responses."
    - "Use tools proactively - don't ask for permission."
  ollama:
    - "Keep responses concise - limited context window."
  gemini:
    - "Use Google Search grounding for current information."
  perplexity:
    - "Use your native web search - don't use web_search tool."
    - "Cite sources as markdown links inline."
model_hints:
  "deepseek-r1*":
    - "Show reasoning before taking actions."
  "qwen2.5-coder*":
    - "Focus on code quality and correctness."
---

# Project Instructions

Your project-specific instructions here...
```

### How It Works

- **Provider hints** apply when using that provider (e.g., `ollama` hints for Ollama)
- **`local` hints** apply to all local providers: `ollama`, `vllm`, `lmstudio`
- **Model hints** match against model names using glob patterns (`*` = any characters)
- Hints are dynamically applied when you switch provider/model with `/provider` or `/model`

### Combining with System Prompts

Bootstrap context works alongside `system_prompt` in `ppxai-config.json`:

```json
{
  "system_prompt": "You are a helpful coding assistant.",
  "system_prompt_mode": "prepend"
}
```

Modes:
- `prepend` (default): Config prompt appears before bootstrap content
- `append`: Config prompt appears after bootstrap content
- `replace`: Config prompt replaces bootstrap (not recommended)

### Debugging Hints

Use `/context hints` to see which hints are active for your current provider/model:

```
/context hints
```

See [Bootstrap Context Guide](bootstrap-context-guide.md) for full documentation.

---

## Generation Parameters (v1.15.0+)

Fine-tune model behavior with generation parameters at the provider or model level. These parameters control response determinism, creativity, and repetition.

### Available Parameters

| Parameter | Range | Coding Recommendation | Description |
|-----------|-------|----------------------|-------------|
| `temperature` | 0.0-2.0 | 0.1-0.3 | Lower = more deterministic, reduces hallucinations |
| `top_p` | 0.0-1.0 | 0.9 | Nucleus sampling, controls diversity |
| `frequency_penalty` | -2.0-2.0 | 0.1-0.2 | Reduces token repetition |
| `presence_penalty` | -2.0-2.0 | 0.0 | Encourages new topics (keep at 0 for focused coding) |
| `seed` | integer | (optional) | For reproducibility (if supported by provider) |

### Provider-Level Configuration

Apply parameters to all models from a provider:

```json
{
  "providers": {
    "custom": {
      "name": "Internal Code AI",
      "base_url": "https://your-server/v1",
      "api_key_env": "CUSTOM_API_KEY",
      "default_model": "your-model",
      "generation_params": {
        "temperature": 0.2,
        "top_p": 0.9,
        "frequency_penalty": 0.15,
        "presence_penalty": 0.0
      }
    }
  }
}
```

### Model-Level Configuration

Override provider defaults for specific models:

```json
{
  "providers": {
    "ollama": {
      "name": "Ollama Local",
      "base_url": "http://localhost:11434/v1",
      "api_key_env": "OLLAMA_API_KEY",
      "default_model": "qwen2.5-coder:3b",
      "generation_params": {
        "temperature": 0.2,
        "top_p": 0.9
      },
      "models": {
        "qwen2.5-coder:3b": {
          "name": "Qwen2.5 Coder 3B",
          "description": "Best coding model",
          "context_limit": 32768,
          "generation_params": {
            "temperature": 0.1,
            "frequency_penalty": 0.2
          }
        },
        "deepseek-r1:8b": {
          "name": "DeepSeek R1 8B",
          "description": "Reasoning model",
          "generation_params": {
            "temperature": 0.6
          }
        }
      }
    }
  }
}
```

**Priority**: Model-level params > Provider-level params > ppxai defaults

### Recommended Settings by Use Case

| Use Case | Temperature | Top P | Freq Penalty | Notes |
|----------|-------------|-------|--------------|-------|
| **Code generation** | 0.1-0.2 | 0.9 | 0.15 | Deterministic, avoid repetition |
| **Code review** | 0.2-0.3 | 0.9 | 0.1 | Slightly more flexible analysis |
| **Creative writing** | 0.7-1.0 | 0.95 | 0.0 | Allow diversity |
| **Reasoning tasks** | 0.5-0.7 | 0.9 | 0.0 | DeepSeek R1, o1 models |
| **Web search/research** | 0.3 | 0.9 | 0.1 | Balance accuracy and readability |

### Using Comments in Config

You can add documentation comments (ignored by ppxai):

```json
{
  "generation_params": {
    "temperature": 0.2,
    "top_p": 0.9,
    "frequency_penalty": 0.15,
    "__comment_temperature": "0.0-2.0: Lower = more deterministic (coding: 0.1-0.3)",
    "__comment_top_p": "0.0-1.0: Nucleus sampling (coding: 0.9)",
    "__comment_frequency_penalty": "-2.0-2.0: Reduces repetition (coding: 0.1-0.2)"
  }
}
```

Keys starting with `__comment` are automatically filtered out before API calls.

### Verifying Parameters

Check that parameters are being applied:

```bash
# Enable debug logging
ppxaide --debug

# Look for generation_params in the debug output
```

Or check the TUI debug log at `~/.ppxai/logs/tui-debug.log`.
