# The framework, applied to a country

The questions this project asks come from ten principles in chapter 9 of Josh
Kaufman's *The Personal MBA* ("Understanding Systems"), as summarised in our own
words in a framework written for another project. Each principle below is a
question to ask of the data, not a conclusion. Conclusions get written only when the
data behind them is on the page.

What flows is sorted into four kinds: **people, money, information, work**. That
grouping is ours, not Kaufman's.

| # | Principle | Plain meaning | Question for the country |
|---|---|---|---|
| 1 | Gall's Law | Working systems start small and grow one tested step at a time | Is this the smallest version that shows something true, and does it work before we add to it? |
| 2 | Flow | Resources move in and out; follow the movement | What moves between provinces, how much, and in which direction? |
| 3 | Stock and slack | Where flows pile up, and how much should sit there | Where do people, money and work collect? A province's population is a stock fed by births and in-migration and drained by deaths and out-migration. |
| 4 | Constraint | The one step everything else waits on | What limits a flow: housing, jobs, transport, age? |
| 5 | Feedback loops | Results that steer the next round; balancing or reinforcing | Does a province losing young people lose the things that would bring them back? |
| 6 | Autocatalysis | Growth that feeds itself | Do regions that attract people attract more because they did? |
| 7 | Environment | Outside changes reshape the system | What outside the country changes these flows: trade, policy, technology? |
| 8 | Selection test | Conditions a system must meet to keep going | What must a region sustain to stay viable? |
| 9 | Entropy | Left alone, everything decays | Which data series have stopped, changed definition, or gone stale? Which places are declining without notice? |
| 10 | Second-order effects | Consequences have consequences | What did a policy or shift set off, and what did that set off? |

## Two maps in one

1. **The data system.** Who publishes what, how it is reached, on what terms,
   and how fresh it is (`data/catalog/publishers.json`). Principle 9 applies to the
   catalogue itself.
2. **The real system.** The flows the data describes, drawn on the map, one kind at a
   time, starting with people.

## Layer plan

| Layer | Kind | First dataset | State |
|---|---|---|---|
| 1 | People | Internal migration between provinces (KOSIS) | One month of real data (2026.10) |
| 2 | People | Births and deaths by province, to make population a stock | Not started |
| 3 | Money | To be chosen from the Bank of Korea's ECOS | Not started |
| 4 | Work | To be chosen | Not started |
| 5 | Information | To be chosen | Not started |
