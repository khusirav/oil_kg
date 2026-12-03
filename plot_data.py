import matplotlib.pyplot as plt
import numpy as np

from config import PLOT_DATA_SKIP_PREFIX, PLOT_ROLLING_WINDOW


def read_single_line_csv(filename: str) -> list[float]:
    """Read a single-line CSV file and return as a list of floats."""
    with open(filename, encoding="utf-8") as file:
        line = file.readline().strip()
        return [float(x) for x in line.split(",") if x]


def calculate_rolling_correlation(
    x: list[float], y: list[float], window_size: int
) -> list[float]:
    if len(x) != len(y):
        raise ValueError("Input series must be of equal length")

    correlations: list[float] = []
    for i in range(len(x) - window_size + 1):
        window_x = x[i : i + window_size]
        window_y = y[i : i + window_size]
        correlations.append(float(np.corrcoef(window_x, window_y)[0, 1]))
    return correlations


def calculate_moving_average(data: list[float], window_size: int) -> list[float]:
    if window_size > len(data):
        raise ValueError("Window size cannot be larger than data length")

    return [
        sum(data[i : i + window_size]) / window_size
        for i in range(len(data) - window_size + 1)
    ]


def main() -> None:
    window_size = PLOT_ROLLING_WINDOW
    skip = PLOT_DATA_SKIP_PREFIX

    price_impacts = read_single_line_csv("price_impacts.csv")[skip:]
    props_sum = read_single_line_csv("deep_sums_2_bidir.csv")[skip:]

    rolling_corr = calculate_rolling_correlation(price_impacts, props_sum, window_size)
    mavg_price = calculate_moving_average(price_impacts, window_size)
    mavg_props = calculate_moving_average(props_sum, window_size)
    mavg_price_scaled = mavg_price / np.max(np.abs(mavg_price))
    mavg_props_scaled = mavg_props / np.max(np.abs(mavg_props))

    plt.figure()
    plt.plot(mavg_price_scaled, label="Price impacts (MA, scaled)")
    plt.plot(mavg_props_scaled, label="Deep sums (MA, scaled)")
    plt.legend()
    plt.title("Scaled moving averages")
    plt.show()

    price_impacts_shifted = price_impacts[14:]
    rcorr_shifted = rolling_corr[:-14]
    sum_price_impacts = 0.0
    sum_price_impacts_nocorr = 0.0
    spi: list[float] = []
    spinc: list[float] = []

    for i in range(len(rcorr_shifted)):
        if rcorr_shifted[i] > 0.0:
            sum_price_impacts += price_impacts_shifted[i]
            spi.append(sum_price_impacts)
        else:
            sum_price_impacts_nocorr += price_impacts_shifted[i]
            spinc.append(sum_price_impacts_nocorr)

    print(spi[-1] if spi else "no positive-corr buckets")
    plt.figure()
    plt.plot(spi, color="b", label="cum. delta (corr > 0)")
    plt.plot(spinc, color="r", label="cum. delta (corr <= 0)")
    plt.legend()
    plt.show()

    print(np.corrcoef(rolling_corr, mavg_price_scaled)[0, 1])
    print(np.corrcoef(rolling_corr[:-14], mavg_price_scaled[14:])[0, 1])

    plt.figure()
    plt.plot(rolling_corr[:-14], label="Rolling correlation")
    plt.plot(mavg_price_scaled[14:], label="Price MA (scaled, shifted)")
    plt.legend()
    plt.show()

    fig, axes = plt.subplots(2, 2, figsize=(8, 6))
    fig.suptitle("Price impacts vs deep graph sums", fontsize=14)

    axes[0, 0].plot(price_impacts, color="blue", alpha=0.7)
    axes[0, 0].set_title("Price impacts")
    axes[0, 0].grid(True, alpha=0.3)

    axes[0, 1].plot(props_sum, color="red", alpha=0.7)
    axes[0, 1].set_title("Deep sums")
    axes[0, 1].grid(True, alpha=0.3)

    axes[1, 0].hist(price_impacts, bins=50, color="blue", alpha=0.7, edgecolor="black")
    axes[1, 0].set_title("Price impact distribution")
    axes[1, 0].grid(True, alpha=0.3)

    axes[1, 1].hist(props_sum, bins=50, color="red", alpha=0.7, edgecolor="black")
    axes[1, 1].set_title("Deep sum distribution")
    axes[1, 1].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()

    fig2, axes2 = plt.subplots(1, 2, figsize=(8, 3))
    axes2[0].boxplot([price_impacts, props_sum], labels=["Price impacts", "Deep sums"])
    axes2[0].set_title("Box plot comparison")
    axes2[0].grid(True, alpha=0.3)

    if len(price_impacts) == len(props_sum):
        axes2[1].scatter(price_impacts, props_sum, alpha=0.6, color="green")
        correlation = float(np.corrcoef(price_impacts, props_sum)[0, 1])
        axes2[1].set_title(f"Scatter (r={correlation:.3f})")
    else:
        axes2[1].text(
            0.5,
            0.5,
            "Length mismatch",
            ha="center",
            va="center",
            transform=axes2[1].transAxes,
        )

    plt.tight_layout()
    plt.show()

    print("\n=== SUMMARY STATISTICS ===")
    for name, series in ("Price impacts", price_impacts), ("Deep sums", props_sum):
        arr = np.array(series)
        print(f"{name}: mean={arr.mean():.3f} std={arr.std():.3f} min={arr.min():.3f} max={arr.max():.3f}")

    if len(price_impacts) == len(props_sum):
        r = float(np.corrcoef(price_impacts, props_sum)[0, 1])
        print(f"\nPearson correlation: {r:.3f}")


if __name__ == "__main__":
    main()