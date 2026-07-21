import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd
from tqdm import tqdm

from config import PATH_DATA, TZ_LOCAL, START_DATE, END_DATE, DATERANGE
from data_loader import (
    load_metadata,
    load_meter_data,
    calculate_net_consumption,
    load_weather_data,
)


def prepare_data():
    """Load and process weather and smart meter data for daily aggregation."""
    # WEATHER DATA
    df_weather = load_weather_data()

    # SMART METER DATA
    # Load the metadata and filter for smart meters with at least 95 % data availability
    df_metadata = load_metadata(min_availability=95)

    # Feed-in systems
    df_metadata_feedin = df_metadata[df_metadata["0_installation_type"] == "Feed-in system"].copy()
    # Compute the average feed-in curve
    df_feedin = pd.DataFrame(
        index=DATERANGE,
        columns=["feedin_sum",
                 "num_data_points"],
        data=0,
        dtype=float,
    )
    for meter_id in tqdm(df_metadata_feedin["0_meter_id"], desc="Loading feed-in data"):
        df_ = load_meter_data(meter_id)
        df_["num_data_points"] = df_["kWh_to_grid"].notna().astype(int)
        df_feedin["feedin_sum"] += df_["kWh_to_grid"].astype(float).fillna(0)
        df_feedin["num_data_points"] += df_["num_data_points"]
    df_feedin["feedin_avg"] = df_feedin["feedin_sum"] / df_feedin["num_data_points"]

    df_result = df_feedin[["feedin_avg"]].copy()

    # All other meters without PV
    df_metadata_other = df_metadata[df_metadata["0_max_net_injection"].isna()].copy()
    assert (df_metadata_other["0_installation_type"] != "Feed-in system").all()

    # Compute the average consumption curve
    df_consumption = pd.DataFrame(
        index=DATERANGE,
        columns=[
            "net_consumption_active_sum",
            "net_consumption_reactive_sum",
            "num_data_points",
        ],
        data=0,
        dtype=float,
    )

    for meter_id in tqdm(df_metadata_other["0_meter_id"], desc="Loading consumption data"):
        df_ = load_meter_data(meter_id)
        df_ = calculate_net_consumption(df_)

        # Only consider time steps without any missing data
        idx_nan = df_.isna().any(axis=1)
        df_.loc[idx_nan] = np.nan

        df_["num_data_points"] = df_["net_consumption_active"].notna().astype(int)
        df_consumption["net_consumption_active_sum"] += df_["net_consumption_active"].astype(float).fillna(0)
        df_consumption["net_consumption_reactive_sum"] += df_["net_consumption_reactive"].astype(float).fillna(0)
        df_consumption["num_data_points"] += df_["num_data_points"]

    df_result["net_consumption_active_avg"] = (
        df_consumption["net_consumption_active_sum"] / df_consumption["num_data_points"]
    )
    df_result["net_consumption_reactive_avg"] = (
        df_consumption["net_consumption_reactive_sum"] / df_consumption["num_data_points"]
    )

    # Resample to daily values
    df_daily = (
        df_result[["net_consumption_active_avg", "net_consumption_reactive_avg", "feedin_avg"]].resample("D").sum()
    )
    assert df_daily.index.equals(df_weather.index)
    assert str(df_daily.index.tz) == TZ_LOCAL

    return df_daily, df_weather


def plot_daily_energy_and_weather(df_daily, df_weather):
    """Plot the daily energy consumption/feed-in along with weather data."""
    with plt.rc_context(
        {
            "xtick.direction": "in",
            "ytick.direction": "in",
        }
    ):
        fig, axs = plt.subplots(nrows=4, sharex=True)
        fig.set_constrained_layout_pads(h_pad=0, hspace=0.05)

        # (a) Temperature
        axs[0].plot(df_daily.index, df_weather["tre200h0"], color="C1")
        axs[0].set_ylabel("Mean\ntemperature\n(°C)")

        # (b) Consumption
        axs[1].fill_between(
            df_daily.index,
            df_daily["net_consumption_active_avg"],
            facecolor="C0",
            edgecolor="C0",
            alpha=0.9,
        )
        axs[1].fill_between(
            df_daily.index,
            df_daily["net_consumption_reactive_avg"],
            facecolor="C1",
            edgecolor="C1",
            alpha=0.9,
        )
        axs[1].set_ylabel("Consumption\n(kWh/day or\nkvarh/day)")

        # (c) Radiation
        axs[2].plot(df_daily.index, df_weather["gre000h0"], color="C1")
        axs[2].set_ylabel("Mean\nglobal rad.\n(W/m²)")

        # (d) Feed-in
        axs[3].fill_between(
            df_daily.index,
            df_daily["feedin_avg"],
            facecolor="C0",
            edgecolor="C0",
            alpha=0.9,
        )
        axs[3].set_ylabel("Feed-in\n(kWh/day)")

        # Format the y-axis
        for ax in axs[2:]:
            ax.set_ylim(bottom=0)
            # Move the 0 tick label up
            yticklabels = ax.get_yticklabels()
            if len(yticklabels) > 0:
                yticklabels[0].set_va("baseline")

        # Align axis labels
        fig.align_ylabels(axs)

        # Format the x-axis
        axs[-1].set_xlim(pd.Timestamp(START_DATE, tz=TZ_LOCAL), pd.Timestamp(END_DATE, tz=TZ_LOCAL))
        axs[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b'%y", tz=TZ_LOCAL))
        axs[-1].xaxis.set_major_locator(mdates.MonthLocator(interval=3, tz=TZ_LOCAL))
        axs[-1].xaxis.set_minor_locator(mdates.MonthLocator(interval=1, tz=TZ_LOCAL))
        axs[-1].tick_params(axis="x", pad=4)
        axs[-1].set_xlabel("Date")

        # Legend
        handles = [
            plt.Line2D([0], [0], color="C1", label="Temperature and global radiation"),
            plt.Line2D([0], [0], color="C0", alpha=0.9, lw=4.5, label="Active energy"),
            plt.Line2D([0], [0], color="C1", alpha=0.9, lw=4.5, label="Reactive energy"),
        ]
        axs[0].legend(
            handles=handles,
            loc="lower right",
            bbox_to_anchor=(1, 1.02),
            frameon=False,
            ncols=3,
        )

        # Add a text box in the right upper corner with the letter
        for i, ax in enumerate(axs):
            label = f"({chr(97 + i)})"
            ax.text(
                1.005,
                0.99,
                label,
                transform=ax.transAxes,
                ha="left",
                va="top",
                fontweight="bold",
            )

    return fig


if __name__ == "__main__":
    df_daily, df_weather = prepare_data()
    fig = plot_daily_energy_and_weather(df_daily, df_weather)
    fig.savefig(PATH_DATA / "00_daily_energy_and_weather.pdf")
    plt.close(fig)
