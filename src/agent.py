import json
import sys

from dotenv import load_dotenv
from groq import Groq

from tools import approve, find_changes, get_metrics, propose_change, top_campaigns

load_dotenv()
client = Groq()
MODEL = "openai/gpt-oss-120b"
TOOLS = {"top_campaigns": top_campaigns, "get_metrics": get_metrics,
         "find_changes": find_changes, "propose_change": propose_change}


def spec(name, description, properties, required):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties, "required": required}}}


SPECS = [
    spec("top_campaigns", "List the three biggest campaigns.", {}, []),
    spec("get_metrics", "Compare one campaign's latest week with the week before.",
         {"campaign": {"type": "integer"}}, ["campaign"]),
    spec("find_changes", "Find big campaigns that clearly got better or worse.", {}, []),
    spec("propose_change", "Propose a budget change in percent. Negative means a cut.",
         {"campaign": {"type": "integer"}, "percent": {"type": "integer"},
          "reason": {"type": "string"}}, ["campaign", "percent", "reason"]),
]


def ask(question, max_steps=6):
    messages = [
        {"role": "system", "content": "You are a campaign analyst. Use only numbers "
         "returned by tools. For every campaign you checked, show clicks, sales and "
         "sales per 100 clicks for both weeks. Then say which got worse and by how much. "
         "Do not guess the cause. If the data cannot answer, say so. "
         "Say a campaign got better or worse only if the tool's verdict says so."},
        {"role": "user", "content": question},
    ]
    actions = []
    for _ in range(max_steps):  # a step limit prevents endless loops
        reply = client.chat.completions.create(
            model=MODEL, messages=messages, tools=SPECS).choices[0].message
        if not reply.tool_calls:
            log = "\n".join(actions) or "none"
            return f"{reply.content}\n\nACTIONS (recorded by code):\n{log}"
        messages.append({"role": "assistant", "content": reply.content or "",
                         "tool_calls": [c.model_dump() for c in reply.tool_calls]})
        for call in reply.tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
                args = {key: value for key, value in args.items() if key and value is not None}
                output = TOOLS[call.function.name](**args)
            except Exception as error:  # tell the model, do not crash
                output = {"error": str(error)}
            if call.function.name == "propose_change" and output.get("status") == "needs approval":
                output = approve(output)
            print("TOOL:", call.function.name, call.function.arguments)
            print("RESULT:", output)
            if call.function.name == "propose_change":
                actions.append(f"{call.function.arguments} -> {output}")
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(output)})
    return "Stopped: step limit reached."


if __name__ == "__main__":
    print(ask(sys.argv[1]))