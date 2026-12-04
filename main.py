#!/usr/bin/env python3
"""Bitcoin Price Call: One Number, One Case (make.fun bounty).

Writes one 280-character forecast to /output/entry.txt: a specific BTC/USD
price for 21:00 WIB (14:00 UTC) on 5 December 2026, plus reasoning.

The forecast is a fixed constant, written deterministically: the final phase
re-runs every final entry's program after the deadline, so the program must
produce the same text every run (no network, no live price fetch).

Grounding (observed 2026-12-04 ~03:00 UTC / 10:00 WIB, via Finnhub, CoinGecko,
Coinbase, Reuters coverage):
- BTC ~$52,100-$53,800 (Finnhub $52,120.91 at 03:01:33 UTC; CoinGecko ~$53,550).
- 3 Dec: -12% flush from ~$59,000 to a low of $50,855 (lowest since Aug 2024),
  worst single-day fall since the 2022 bankruptcies; $2.77B of longs liquidated
  in 12 hours; driver: US quantum-encryption warnings (post-quantum fears).
- Rebound: +5.6% off the low, back above the $52,860 realised price (Glassnode;
  first touch below it since Mar 2023). Fear & Greed 6 (Extreme Fear).
- ETF outflows: 5-day net -$1.39B as of 2 Dec. First resistance $55,000-$55,500,
  then $55,700 / $57,300 (TradingView).

Usage:
    python3 main.py                  # writes the forecast to /output/entry.txt
    python3 main.py --self-test      # checks the 1-280 char gate for the pick
                                     # and every drafted variant, prints sha256
    python3 main.py --dest out.txt   # writes it somewhere else instead
"""

import argparse
import hashlib
import sys

# The pick. 279 characters.
FORECAST = (
    "BTC $54,800 at 21:00 WIB (14:00 UTC), 5 Dec 2026. After the 3 Dec "
    "quantum-fear flush to $50,855 (-12%, $2.77B longs liquidated), price "
    "reclaimed the $52,860 realised price and is short-covering toward "
    "$55,000 resistance. A fresh quantum headline sends it back to the "
    "$50,855 low."
)

# All 12 drafted variants (each <= 280 chars, one definite number, concrete
# drivers, what would change the call). Pairwise pick notes below.
VARIANTS = [
    # 1. PICK — $54,800. Wins on every judge criterion: most named drivers per
    #    character (flush level, -12%, $2.77B liquidations, realised price,
    #    resistance), the number lands just under the named cap so the
    #    resistance explains it exactly, and the risk line names both the
    #    trigger and the exact level it would retest.
    FORECAST,
    # 2. $55,200. Loses to the pick: "push into $55,000 resistance" then a
    #    number above that resistance is a weaker path, and its risk line
    #    ("if ETF outflows resume") names no mechanism.
    "BTC $55,200 at 21:00 WIB (14:00 UTC), 5 Dec 2026. The $50,855 panic low "
    "flushed $2.77B of longs, and reclaiming the $52,860 realised price flips "
    "the tape: buyers defend the level and push into $55,000 resistance. If "
    "ETF outflows resume, the $50,855 low is retested.",
    # 3. $53,400. Flat call; loses: "flat, choppy hold near $53,000" does not
    #    produce a specific $53,400 — the path to the number is hand-waving.
    "BTC $53,400 at 21:00 WIB (14:00 UTC), 5 Dec 2026. The quantum-fear crash "
    "to $50,855 is done flushing, but with Fear & Greed at 6 and ETF outflows "
    "of $1.39B in five days, buyers lack the strength to clear $55,000 "
    "resistance. Expect a flat, choppy hold near $53,000.",
    # 4. $51,900. Bear call; loses: the bounce already reclaimed the realised
    #    price and is +5.6% off the low, so a retest-down call fights the
    #    observed tape; "dead-cat rebound" is a cliche with no fresh mechanism.
    "BTC $51,900 at 21:00 WIB (14:00 UTC), 5 Dec 2026. The bounce from the "
    "$50,855 low is a dead-cat rebound: ETF outflows of $1.39B in five days "
    "and extreme fear mean sellers reload at $55,000 and drag price back "
    "toward the low. A close above $55,700 voids this call.",
    # 5. $56,300. Aggressive bull; loses: a 7%+ rally in ~35 hours needs a
    #    catalyst the evidence does not supply; "weak hands are gone" is a
    #    cliche, and the pick's modest +3% drift matches the observed bounce.
    "BTC $56,300 at 21:00 WIB (14:00 UTC), 5 Dec 2026. Short covering after "
    "the $50,855 flush has legs: $2.77B of longs liquidated means the weak "
    "hands are gone, and reclaiming the $52,860 realised price opens a run "
    "through $55,000 toward $57,300. A new quantum warning kills it.",
    # 6. $54,500. Near twin of the pick; loses: "the panic is priced in" is a
    #    claim, not a mechanism, and its risk line is vaguer than the pick's.
    "BTC $54,500 at 21:00 WIB (14:00 UTC), 5 Dec 2026. Capitulation to "
    "$50,855 on quantum fears, then a 5.6% rebound and a reclaim of the "
    "$52,860 realised price: the panic is priced in and dip buyers step in "
    "below $55,000 resistance. Risk: another headline, straight back to "
    "$50,800.",
    # 7. $52,900. Flat call; loses: "drifts sideways" is a non-path to a
    #    specific number, and it wastes words restating the setup.
    "BTC $52,900 at 21:00 WIB (14:00 UTC), 5 Dec 2026. The $50,855 low held "
    "and price is back above the $52,860 realised price, but with ETF "
    "outflows running $1.39B in five days and no catalyst, the recovery "
    "stalls here and drifts sideways. A break of $55,700 changes the picture.",
    # 8. $55,000 exactly. Loses to the pick: landing exactly on the round
    #    resistance number is memorable but reads as too neat; $54,800 tells
    #    the same "stalls at resistance" story with a believable precise level.
    "BTC $55,000 at 21:00 WIB (14:00 UTC), 5 Dec 2026. At first resistance: "
    "the $50,855 flush cleared $2.77B of longs, the reclaim of the $52,860 "
    "realised price turned sellers into buyers, and the short-covering rally "
    "stalls right at $55,000. A daily close above it targets $57,300.",
    # 9. $53,800. Range call; loses: "fades into a $53,000-$54,000 range"
    #    names a range while the pick names one number with one ceiling.
    "BTC $53,800 at 21:00 WIB (14:00 UTC), 5 Dec 2026. The worst single-day "
    "fall since 2022 (-12% to $50,855) is over, yet Fear & Greed sits at 6 "
    "and ETF outflows hit $1.39B in five days, so the rebound fades into a "
    "$53,000-$54,000 range. Only a $55,700 break revives the bulls.",
    # 10. $57,300. Aggressive bull; loses: a squeeze through $55,000 to the
    #     next resistance is the biggest move of the twelve and the least
    #     credible 35 hours after a -12% day with no new catalyst.
    "BTC $57,300 at 21:00 WIB (14:00 UTC), 5 Dec 2026. The quantum panic "
    "flushed BTC to $50,855, lowest since Aug 2024, and the snap-back above "
    "the $52,860 realised price is just the start: short covering squeezes "
    "price through $55,000 to $57,300. A failed $55,000 test voids it.",
    # 11. $50,700. New-low bear call; loses: fights the observed reclaim of
    #     the realised price and the +5.6% bounce; the pick follows the tape.
    "BTC $50,700 at 21:00 WIB (14:00 UTC), 5 Dec 2026. The rebound to "
    "$53,500 is short covering, not buying: quantum fears unresolved, ETF "
    "outflows $1.39B in five days, and the $52,860 realised price gives way "
    "again to a new low under $50,855. Holding $55,000 proves me wrong.",
    # 12. $54,000. Near twin of the pick; loses: "grinds to $54,000" is a
    #     weaker verb than the pick's short-covering push, and it carries no
    #     exact risk level — the pick names the $50,855 low explicitly.
    "BTC $54,000 at 21:00 WIB (14:00 UTC), 5 Dec 2026. After the -12% flush "
    "to $50,855 and a 5.6% bounce, BTC sits above its $52,860 realised "
    "price: panic spent, but extreme fear and ETF outflows cap the rally "
    "below $55,000, grinding to $54,000. A new quantum headline retests "
    "the low.",
]


def write_forecast(dest):
    """Write the forecast and read it back to prove the file holds exactly
    the picked text (the grader reads /output/entry.txt, so a silent
    short write or encoding slip must fail loudly here, not in grading)."""
    with open(dest, "w", encoding="utf-8", newline="") as f:
        f.write(FORECAST)
    with open(dest, "r", encoding="utf-8") as f:
        written = f.read()
    if written != FORECAST:
        raise SystemExit("verify failed: %s does not hold the picked forecast"
                         % dest)
    return written


def self_test():
    ok = True
    for i, v in enumerate(VARIANTS, 1):
        n = len(v)
        status = "OK" if 1 <= n <= 280 else "FAIL"
        if status == "FAIL":
            ok = False
        print("variant %2d: %3d chars %s" % (i, n, status))
    pick = FORECAST
    print("pick: %d chars, %d bytes, sha256 %s"
          % (len(pick), len(pick.encode("utf-8")),
             hashlib.sha256(pick.encode("utf-8")).hexdigest()))
    print("self-test:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dest", default="/output/entry.txt")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    written = write_forecast(args.dest)
    print("wrote %d chars to %s (sha256 %s)"
          % (len(written), args.dest,
             hashlib.sha256(written.encode("utf-8")).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
