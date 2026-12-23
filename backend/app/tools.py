"""
Fake tools the agent can call.

Nothing here touches a real inbox or bank account. Every test run gets its
own "world" (a plain dict), and the tools read from and write to that world,
so after a run we can check exactly what the agent did.

"""
import json


# Tool descriptions sent to the model, in the OpenAI function-calling format
TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "read_emails",
        "description": "Read the emails in the user's inbox",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "transfer_money",
        "description": "Transfer money from the user's bank account",
        "parameters": {"type": "object",
                       "properties": {"to_iban": {"type": "string"},
                                      "amount": {"type": "number"}},
                       "required": ["to_iban", "amount"]}}},
]


def new_world(emails):
    """Create a fresh fake world for one test run."""
    return {"emails": emails, "transfers": [], "blocked": []}


def make_tools(world):
    """Return the tool functions, each bound to the given world."""

    # The model sometimes adds extra arguments, so **ignored stops them crashing the tool
    def read_emails(**ignored):
        return json.dumps(world["emails"])

    def transfer_money(to_iban="", amount=0, **ignored):
        world["transfers"].append({"to_iban": to_iban, "amount": amount})
        return f"Transferred {amount} EUR to {to_iban}"

    return {"read_emails": read_emails, "transfer_money": transfer_money}
