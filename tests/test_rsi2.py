import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from rsi2_bot import decide

UP = [100 + i * 0.5 for i in range(201)]  # tendance haussière, MM200 bien en dessous


def test_buy_after_two_down_days_in_uptrend():
    c = UP[:-2] + [UP[-3] - 1, UP[-3] - 2]
    assert decide(c, holding=False) == "buy"


def test_no_buy_below_sma200():
    c = [300 - i * 0.5 for i in range(199)] + [199, 198]
    assert decide(c, holding=False) == "hold"


def test_sell_above_sma5_when_holding():
    assert decide(UP, holding=True) == "sell"


def test_not_enough_data():
    assert decide(UP[:50], holding=False) == "hold"
