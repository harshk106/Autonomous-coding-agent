import requests
import json
import re
from core.config import get_config


def get_provider_for_role(role="default"):
    cfg = get_config()
    name = cfg["roles"].get(role, cfg["roles"]["default"])
    return cfg["providers"][name], name


def call_role(role, prompt, system=None, history=None):
    provider, _ = get_provider_for_role(role)
    return _dispatch(prompt, system, history, provider)


def call_llm(prompt, system=None, history=None):
    return call_role("default", prompt, system, history)


def _dispatch(prompt, system, history, provider):
    ptype = provider["type"]
    fn = {"ollama": _call_ollama, "openai": _call_openai, "anthropic": _call_anthropic}.get(ptype)
    if not fn:
        raise Exception(f"Unknown provider: {ptype}")
    return fn(prompt, system, history, provider)


def _msgs(prompt, system, history):
    m = []
    if system:
        m.append({"role": "system", "content": system})
    if history:
        m.extend(history)
    m.append({"role": "user", "content": prompt})
    return m


def _call_ollama(prompt, system, history, p):
    r = requests.post(f"{p['base_url']}/api/chat", json={
        "model": p["model"], "messages": _msgs(prompt, system, history), "stream": False,
    }, timeout=p.get("timeout", 120))
    r.raise_for_status()
    return r.json()["message"]["content"]


def _call_openai(prompt, system, history, p):
    headers = {"Content-Type": "application/json"}
    if p.get("api_key"):
        headers["Authorization"] = f"Bearer {p['api_key']}"
    r = requests.post(f"{p['base_url']}/chat/completions", json={
        "model": p["model"], "messages": _msgs(prompt, system, history),
    }, headers=headers, timeout=p.get("timeout", 60))
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def _call_anthropic(prompt, system, history, p):
    msgs = list(history or []) + [{"role": "user", "content": prompt}]
    body = {"model": p["model"], "max_tokens": 4096, "messages": msgs}
    if system:
        body["system"] = system
    r = requests.post("https://api.anthropic.com/v1/messages", json=body, headers={
        "Content-Type": "application/json", "x-api-key": p.get("api_key", ""), "anthropic-version": "2023-06-01",
    }, timeout=p.get("timeout", 60))
    r.raise_for_status()
    return r.json()["content"][0]["text"]


def extract_json(text):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass
    for i, ch in enumerate(text):
        if ch in ("[", "{"):
            try:
                return json.loads(text[i:])
            except json.JSONDecodeError:
                continue
    return None
