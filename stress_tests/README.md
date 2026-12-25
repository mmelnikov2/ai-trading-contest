# Stress tests of the contest strategies

Independent checks added in this fork. The original strategies and `judge.py` are unchanged.
**Backtests only. Not financial advice.**

## Run it (from the main folder of the repository)

```
pip install -r stress_tests/requirements.txt
python stress_tests/1_build_fx_data.py      # downloads about 350 MB, once
python stress_tests/2_stress_claude.py      # costs, timing, size, each trade alone
python stress_tests/3_edge_by_trade.py      # raw edge per trade, and other start hours
python stress_tests/4_gemini_gold.py        # the gold part of Gemini's strategy
```

Price data: [Rogendo/forex-dukas-copy](https://huggingface.co/datasets/Rogendo/forex-dukas-copy), a public copy of
Dukascopy 1-minute bars. It ends on 12 August 2026, so "unseen" here is January 2021 to August 2026, shorter than the
contest. The prices are not stored in this repository.

## Results for Claude's strategy, unseen years

| Test | Return a year | Max drawdown | Calmar |
| --- | --- | --- | --- |
| Baseline (contest: 34.7%, 22.7%, 1.53, to November) | 33.0% | 22.7% | 1.45 |
| Commission x2 | 24.3% | 23.7% | 1.03 |
| 0.5 pip extra cost per round trip | 22.3% | 25.5% | 0.87 |
| 1.0 pip extra | 14.1% | 34.0% | 0.42 |
| 1.5 pips extra | 5.7% | 38.9% | 0.15 |
| Entry 5 minutes late | 17.4% | 31.4% | 0.55 |
| Only yen_buy | -4.1% | 24.9% | -0.17 |
| Only yen_short | 12.0% | 6.4% | 1.88 |
| Only euro_short | 23.9% | 20.5% | 1.16 |

- The baseline on the training years gives 59.2%, 34.0%, 1.74 (contest: 58.8%, 34.0%, 1.73).
- yen_short alone made 6.8% a year on the training years, and lost money there with 1.5 pips of extra cost.

## Limits

- Choosing yen_short after seeing the unseen years is hindsight. Expect worse in real trading.
- Fixed spreads, and stops filled at their price. Real fills are worse at some moments.
- The full Gemini strategy is not tested here: the S&P 500 and Nikkei CFD prices are missing.
