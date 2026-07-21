import matplotlib.pyplot as plt
import pandas as pd

from config import PATH_DATA, TZ_LOCAL
from heatmap import plot_heatmap
from data_loader import load_meter_data, calculate_net_consumption


def plot_characteristic_profiles(meter_ids):
    """Plot heatmaps for a set of characteristic smart meter profiles."""
    fig_width = plt.rcParams["figure.figsize"][0]
    fig_height = 2.8
    fig, axs = plt.subplot_mosaic(
        [["a", "b"], ["c", "d"]], figsize=(fig_width, fig_height), sharex=True
    )
    fig.set_constrained_layout_pads(h_pad=0, hspace=0.05, w_pad=0, wspace=0.05)

    for i, (meter_id, ax) in enumerate(zip(meter_ids, axs.values())):
        df = load_meter_data(meter_id)
        df = calculate_net_consumption(df)
        df = df * 4  # convert from kWh per 15min to kW

        # Heat map
        df["values"] = df["net_consumption_active"]
        valid_vals = df["values"][~pd.isna(df["values"])]
        min_val = valid_vals.min()
        max_val = valid_vals.max()
        print(f"Meter {meter_id} - Min: {min_val}, max: {max_val}")

        assert min_val < 0.2
        vmin = 0 if min_val > 0 else None

        fig, ax, ax_cbar, cbar = plot_heatmap(
            df=df, fig=fig, ax=ax, tz=TZ_LOCAL, interval_x=6, vmin=vmin
        )

        # Formatting
        if i > 1:
            ax.set_xlabel("Date")
        if i % 2 == 0:
            ax.set_ylabel("Hour")
        if i % 2 == 1:
            ax_cbar.set_ylabel("Power (kW)")
            cbar.ax.yaxis.set_label_coords(4, 0.5)

    # Letter labels (a), (b), (c), (d)
    for label, ax in axs.items():
        ax.text(
            1.025,
            0.99,
            f"({label})",
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontweight="bold",
        )

    fig.align_ylabels([axs["a"], axs["c"]])
    return fig


if __name__ == "__main__":
    # Characteristic meter IDs
    METER_IDS = [111428, 168845, 192221, 121100]
    fig = plot_characteristic_profiles(METER_IDS)
    fig.savefig(PATH_DATA / "00_example_profiles.pdf")
    plt.close(fig)
