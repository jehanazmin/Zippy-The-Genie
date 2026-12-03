# Twenty Questions: cost and speed report

Model: gpt-6-luna. Games played: 20 (20 won). Each game is a fixed script: 18 questions, 1 hint and a final correct guess (20 moves).

## Latency (seconds)

| What | Average | Median | 95th percentile | Slowest |
|---|---|---|---|---|
| Game (20 moves) | 22.94 | 22.73 | 26.88 | 27.62 |
| Model move | 1.21 | 1.13 | 1.77 | 2.66 |
| Model call | 1.20 | 1.12 | 1.76 | 2.66 |

## Tokens and calls (average per game)

- Model calls: 19.0
- Input tokens: 3046
- Output tokens: 814
- Retries after an unreadable reply (all games): 0

## Cost (USD)

Prices used: $0.1 per million input tokens, $0.5 per million output tokens.

| What | Average | Median | 95th percentile | Most expensive |
|---|---|---|---|---|
| One game | $0.00071 | $0.00070 | $0.00078 | $0.00079 |

Total for 20 games: $0.01423
