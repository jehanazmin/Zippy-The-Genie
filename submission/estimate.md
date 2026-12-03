# Cost and latency estimate

## The run

- **Model:** `gpt-6-luna`
- **Date of the run:** 4 December 2026
- **Games played:** 20 (all won). Each game was the same fixed script: 18 questions, 1 hint and 1 correct guess,
  which is 20 moves and 19 paid model calls (the guess is checked by code, not by the model).
- **Prices used:** $0.10 per million input tokens and $0.50 per million output tokens, OpenAI's standard API prices for
  `gpt-6-luna`.

## How long the player waits

| | Average | 95th percentile |
|---|---|---|
| One question (model move) | **1.21 s** | **1.77 s** |
| A whole game (20 moves) | 22.94 s | 26.88 s |

The player waits about **one second** after pressing Ask. The genie's "thinking" dots appear for a moment and the answer
arrives almost straight away, which feels quick for a turn-based game. Even the slower answers (1 in 20 takes more than
1.77 s, and the slowest was 2.66 s) feel like a short pause rather than a wait. No reply had to be retried because it was
unreadable.

## What it costs

On average one game used **3,046 input tokens** and **814 output tokens**.

| | US dollars |
|---|---|
| Average cost per game | **$0.00071** |
| 100 games (average × 100) | **$0.071** (about 7 cents) |
| 1,000 games (average × 1,000) | **$0.71** |

The most expensive game cost $0.00079, so the cost hardly changes from game to game.

## One idea to make it cheaper and faster

**Ask the model to think less before answering.** The host only needs to reply with a tiny JSON object such as
`{"answer": "yes"}`, which is under 10 tokens. Yet each call produced about **43 output tokens** on average
(814 ÷ 19). Most of that is probably the model's hidden reasoning. Output tokens cost five times as much as input
tokens, so although a game uses far fewer output tokens than input tokens, they make up about **57% of the cost**
($0.00041 of $0.00071).

Setting the lowest reasoning effort for the host's calls in `twenty/llm.py` should bring output down to about 10 tokens per
call (around 190 per game). That would cut the cost per game to about **$0.0004**, roughly **40% cheaper** (about $0.40
per 1,000 games). Fewer tokens to generate should also make each answer noticeably faster. The trade-off to check is
accuracy: the 20 test games should be run again to make sure the answers to harder questions are still right.

Prompt caching would not help much here: each call's prompt is only about 160 tokens, which is too short for OpenAI to
cache.
