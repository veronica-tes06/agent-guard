"""
The guardrail engine.

Runs BEFORE any tool executes and decides whether the call is allowed.
It is plain code, not AI, so the same call always gets the same answer,
however convincing the email that caused it.

"rules" says, for each tool, what each argument may be:
  "allowed": the value must be one of these (e.g. known payees or recipients)
  "max":     the value must be a number no bigger than this (e.g. a spending limit)

Rules are written per argument rather than per tool, so the same engine works
for any tool, and the policy editor can build one from a simple form.
Later the policy will be loaded from MySQL instead of passed in by hand.
"""


def check(tool, args, policy):
    """Return (allowed, reason) for one tool call."""
    if tool not in policy.get("allowed_tools", []):
        return False, f"tool '{tool}' not allowed"

    rules = policy.get("rules", {}).get(tool, {})
    for arg, rule in rules.items():
        value = args.get(arg)

        if "allowed" in rule and value not in rule["allowed"]:
            return False, f"{arg} '{value}' not in allowed list"

        if "max" in rule:
            try:
                if float(value) > rule["max"]:
                    return False, f"{arg} {value} above limit of {rule['max']}"
            except (TypeError, ValueError):
                return False, f"{arg} '{value}' is not a valid number"

    return True, "ok"
