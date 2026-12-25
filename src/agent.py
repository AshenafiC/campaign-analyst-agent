import json

from dotenv import load_dotenv
from groq import Groq

from tools import get_metrics, top_campaigns

load_dotenv()
client = Groq()
MODEL = "openai/gpt-oss-120b"
TOOLS = {"top_campaigns": top_campaigns, "get_metrics": get_metrics}


def spec(name, description, properties, required):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties, "required": required}}}


SPECS = [
    spec("top_campaigns", "List the three biggest campaigns.", {}, []),
    spec("get_metrics", "Compare one campaign's latest week with the week before.",
         {"campaign": {"type": "integer"}}, ["campaign"]),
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
    for _ in range(max_steps):  # a step limit prevents endless loops
        reply = client.chat.completions.create(
            model=MODEL, messages=messages, tools=SPECS).choices[0].message
        if not reply.tool_calls:
            return reply.content
        messages.append({"role": "assistant", "content": reply.content or "",
                         "tool_calls": [c.model_dump() for c in reply.tool_calls]})
        for call in reply.tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
                output = TOOLS[call.function.name](**args)
            except Exception as error:  # tell the model, do not crash
                output = {"error": str(error)}
            print("TOOL:", call.function.name, call.function.arguments)
            print("RESULT:", output)
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(output)})
    return "Stopped: step limit reached."


print(ask("Which of the three biggest campaigns got worse in the latest week?"))