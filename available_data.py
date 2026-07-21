import matplotlib.pyplot as plt
import pandas as pd
from tqdm import tqdm

from config import PATH_DATA, TZ_LOCAL, DATERANGE
from heatmap import plot_heatmap
from data_loader import load_metadata, load_meter_data


def prepare_heatmap_data():
    """Collect missing data percentages for the heatmap."""
    meter_files = list((PATH_DATA / "smart_meter_data").glob("*.csv"))
    cnt_total = len(meter_files)
    s_missing = pd.Series(data=0, index=DATERANGE, dtype=float)

    for file in tqdm(meter_files, desc="Processing meter data for heatmap"):
        meter_id = file.stem
        df = load_meter_data(meter_id)
        s_missing += df.isna().any(axis=1).astype(int)

    df_heatmap = ((cnt_total - s_missing) / cnt_total * 100).to_frame(name="values")
    return df_heatmap


def plot_available_data(df_heatmap, df_metadata):
    """Create the histogram and heatmap for data availability."""
    with plt.rc_context({"grid.alpha": 0.3}):
        fig_width = plt.rcParams["figure.figsize"][0]
        fig_height = 1.6
        fig, axs = plt.subplot_mosaic(
            [["histogram", "heatmap"]], figsize=(fig_width, fig_height)
        )
        fig.set_constrained_layout_pads(h_pad=0, hspace=0.05, w_pad=0, wspace=0.05)

        # HISTOGRAM
        ax_hist = axs["histogram"]
        bins = range(0, 101, 5)
        ax_hist.hist(df_metadata["data_availability"], color="C0", bins=bins)

        # Formatting
        ax_hist.set_yscale("log")
        ax_hist.grid(which="minor", axis="y")
        ax_hist.set_xticks(bins, minor=True)
        ax_hist.set_xlim(0, 100)
        ax_hist.set_xlabel("Data availability (%)")
        ax_hist.set_ylabel("Number of meters")

        # HEATMAP
        ax_hm = axs["heatmap"]
        fig, ax_hm, ax_cbar, cbar = plot_heatmap(
            df=df_heatmap, fig=fig, ax=ax_hm, tz=TZ_LOCAL, interval_x=6
        )

        # Labels
        ax_hm.set_xlabel("Date")
        ax_hm.set_ylabel("Hour")
        ax_cbar.set_ylabel("Smart meters with data (%)", labelpad=5)

        # Set a tick label at the minimum and maximum value
        valid_vals = df_heatmap["values"][~pd.isna(df_heatmap["values"])]
        min_val = round(valid_vals.min(), 1)
        max_val = round(valid_vals.max(), 1)
        print(f"Min: {min_val}, max: {max_val}")

        list_ticks = range(0, 101, 10)
        cbar.set_ticks(
            [min_val]
            + [t for t in list_ticks if t >= min_val and t <= max_val]
            + [max_val]
        )

        # Letter labels (a), (b)
        for i, ax_key in enumerate(["histogram", "heatmap"]):
            ax = axs[ax_key]
            label = f"({chr(97 + i)})"
            ax.text(
                1.025,
                0.99,
                label,
                transform=ax.transAxes,
                ha="left",
                va="top",
                fontweight="bold",
            )

    return fig


if __name__ == "__main__":
    df_heatmap = prepare_heatmap_data()
    df_metadata = load_metadata()
    fig = plot_available_data(df_heatmap, df_metadata)
    fig.savefig(PATH_DATA / "00_available_data.pdf")
    plt.close(fig)
