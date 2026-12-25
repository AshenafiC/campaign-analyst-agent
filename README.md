# Campaign Analyst Agent

An AI agent that checks ad campaign performance and proposes budget changes that a person must approve.
A personal project using a sample of the public Criteo attribution dataset (not included).

## How it works
- Model: openai/gpt-oss-120b on Groq, with four tools: top_campaigns, get_metrics, find_changes, propose_change.
- Code, not the model, calculates the metrics and a two-proportion z-test.
- Weeks are compared fairly: only sales within 3 days of a click are counted.

## Safety
- Changes are limited to 20% and simulated.
- Each change needs a person's approval, and a campaign cannot be changed twice.
- A step limit stops loops, and code records every proposed action.

## Evaluation
10 fixed questions: first run 7/10, final run 10/10.
- Two failures were a real bug: an unfinished database result broke the next query.
- One was a correct answer that my text check was too strict to accept.

## Limits
- Only 10 questions, with simple text checks.
- Testing 30 campaigns at once can flag some changes by chance.
- The test treats clicks as independent, and there is no profit data.
- No document retrieval yet.

## Run it
Put `sample.parquet` in `data/` and `GROQ_API_KEY` in `.env`, then:
`pip install -r requirements.txt` and `python src/agent.py "Which big campaigns got worse?"`