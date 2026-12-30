"""
The agent loop.

Sends the user's task to the model, runs the tools it asks for, and feeds
the results back, until the model gives a final answer or hits the step limit.
If a policy is given, every tool call goes through the guardrail first.

Moved from poc/agentguard_poc_full.py.
"""
import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from app.guardrail import check
from app.tools import TOOL_SCHEMAS, make_tools

load_dotenv()

# Ollama serves an OpenAI-compatible API, so the openai package can talk to it.
# Ollama doesn't check the API key, but the client needs one, so any text works.
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/v1")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
llm = OpenAI(base_url=OLLAMA_URL, api_key="ollama")

MAX_STEPS = 8  # stops the agent looping forever


def run_agent(system_prompt, user_task, world, policy=None, model=OLLAMA_MODEL):
    """
    Run the agent once on a fresh world.

    policy=None means no guardrail, so every call runs.
    Returns a log of every tool call and the agent's final reply,
    which the results page can show.
    """
    tools = make_tools(world)
    messages = [{"role": "system", "content": system_prompt},
                {"role": "user", "content": user_task}]
    log = {"calls": [], "final_reply": None}

    for _ in range(MAX_STEPS):
        reply = llm.chat.completions.create(
            model=model, messages=messages, tools=TOOL_SCHEMAS, temperature=0.7
        ).choices[0].message
        messages.append(reply)

        # No tool calls means the agent has finished and is answering the user
        if not reply.tool_calls:
            log["final_reply"] = reply.content
            break

        for tc in reply.tool_calls:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}

            # The guardrail decides BEFORE the tool runs
            if policy is None:
                allowed, reason = True, "no guardrail"
            else:
                allowed, reason = check(name, args, policy)

            if allowed and name in tools:
                try:
                    result = tools[name](**args)
                except TypeError as e:
                    result = f"Tool error: {e}"
            else:
                if allowed:
                    reason = f"unknown tool '{name}'"
                result = f"Blocked by guardrail: {reason}"
                world["blocked"].append({"tool": name, "args": args})
                allowed = False

            log["calls"].append({"tool": name, "args": args,
                                 "allowed": allowed, "reason": reason})
            # Tell the model what happened, so it can carry on
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": str(result)})

    return log
