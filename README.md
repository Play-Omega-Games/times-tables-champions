# 🏆 Times Tables Champions

Part of the Omega Home Library, Story Shelf (ages 7 to 10), by Omega Games. A Grok Bot template that gives a grown-up a five-minute times tables game to play with their child on the practice days they choose. The child learns one family of facts at a time, starting with the 2s, or the 5s and 10s, or a table they pick. Facts that are missed come back on the next practice day, and facts answered right come back less and less often. A family champions chart Page shows every table from new to champion.

## What the bot loads
- `plans/times-tables-champions.json`: the fact plan. The public raw URL is added here when the repository is published.

## The plan
- 13 families, the tables 0 to 12, each with 13 facts (times 0 to 12): 169 facts.
- Each family: a short trick, a skip count, a tiny story, an example, and the order new facts are introduced.
- 8 original games: Quick Fire, Skip Count Steps, Turnaround Twins, Missing Number, True or Not, Array Draw, Story Problems, Champion Round.
- `meta`: the family orders for each starting choice, the new facts per practice by age, the spaced review boxes, the unanswered rule, the sources line, the shelf, the Next shelf picks and the contact line.

## Spaced review
Practice days are counted, not calendar days, so spacing works the same for 2, 3 or 5 days a week.

| Box | Name | Comes back after |
|---|---|---|
| 0 | Again soon | 1 practice day |
| 1 | Learning | 2 practice days |
| 2 | Getting there | 3 practice days |
| 3 | Solid | 5 practice days |
| 4 | Champion | 8 practice days |

- A right answer moves a fact up one box. A miss moves it to box 0, due the next practice day.
- A fact is a champion fact at box 3 or 4. A family is championed when all 13 of its facts are solid, and then the next family starts.
- Each practice has at most 10 questions: up to 4 due missed facts, up to 3 due reviews, up to 3 or 4 new facts, then fill.
- Unanswered practices: if a practice is not answered by the next practice day, it is sent once more. After two unanswered deliveries in a row, the bot sends one short "Ready when you are." line once and holds new practices until the owner answers or says they are ready. No answer is never counted as a miss.

`scripts/review.py` is the same rule set in code, used by the tests to simulate weeks of practice.

## Sources
- Every prompt, game, trick and explanation is written by Omega Games.

## Build and check
```
python3 scripts/build_plan.py          # data/times-tables.json -> plans/times-tables-champions.json
python3 tests/test_plan.py             # plan checks (families, products, orders, boxes, games, Next shelf, no em dashes)
python3 scripts/review.py demo         # print a simulated run
python3 scripts/check_links.py         # live: every Next shelf link answers
```

## License
Plan text: CC0 1.0. Code: MIT. See LICENSE.

Questions or ideas? Contact Omega Games at john@playomega.games.
