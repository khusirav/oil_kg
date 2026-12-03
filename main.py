import pandas as pd

from config import DATA_DIR
from utils import get_articles_by_date, get_delta_for_date


def main() -> None:
    news_df = pd.read_csv(
        f"{DATA_DIR}/newsdata_oilpricecom_full.csv",
        sep="____",
        parse_dates=["pubdate"],
    )
    deltas_df = pd.read_csv(
        f"{DATA_DIR}/deltas_2018_2022_4art.csv",
        sep=",",
        parse_dates=["date"],
        index_col=["date"],
    )
    date_interval = pd.date_range("2018-01-01", "2020-01-01")

    for date in date_interval:
        articles = get_articles_by_date(
            date, news_df, max_articles=3, max_articles_criterion="views"
        )
        for article in articles:
            pubdate = article["pubdate"]
            delta = get_delta_for_date(deltas_df, pubdate)
            print(pubdate)
            if delta is None:
                print("(no delta14 for this date)")
            else:
                print(delta)
            print("-" * 40)


if __name__ == "__main__":
    main()