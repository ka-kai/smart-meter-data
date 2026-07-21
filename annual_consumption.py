import matplotlib.pyplot as plt
import pandas as pd
from tqdm import tqdm

from config import PATH_DATA
from data_loader import load_metadata, load_meter_data, calculate_net_consumption

LIST_INSTALLATION_TYPES = ["Single-family house", "Apartment"]
AVG_PERSONS_PER_HOUSEHOLD = 2.2
APARTMENT_TWO_PERSONS = 2190
APARTMENT_ADD_PERSON = 458.5
SFH_FOUR_PERSONS = 4048
SFH_ADD_PERSON = 593.5
TYPICAL_CONSUMPTION = {
    "Apartment": APARTMENT_TWO_PERSONS + (AVG_PERSONS_PER_HOUSEHOLD - 2) * APARTMENT_ADD_PERSON,
    "Single-family house": SFH_FOUR_PERSONS + (AVG_PERSONS_PER_HOUSEHOLD - 4) * SFH_ADD_PERSON,
}


def prepare_data():
    """Load and process data for annual consumption."""
    # Load the metadata and filter for smart meters with at least 95 % data availability
    # Only keep those without PV
    # Only keep those with the relevant installation types
    df_metadata = load_metadata(min_availability=95, no_pv=True, installation_types=LIST_INSTALLATION_TYPES)

    # Iterate through all csv files and collect the annual consumption values
    dict_all = {}
    for meter_id in tqdm(df_metadata["0_meter_id"], desc="Loading meter data"):
        df = load_meter_data(meter_id)
        df = calculate_net_consumption(df)
        dict_all[meter_id] = df["net_consumption_active"]

    # Get the annual consumption value per case
    # Differentiate between installation types and (any of the devices present or not)
    dict_cases = {}
    for installation in LIST_INSTALLATION_TYPES:
        df_inst = df_metadata[df_metadata["0_installation_type"] == installation].copy()
        # Features columns: all columns starting with "1_" except "1_change"
        feature_cols = [col for col in df_inst.columns if ("1_" in col and col != "1_change")]
        df_with = df_inst[df_inst[feature_cols].any(axis=1)]
        df_wo = df_inst[~df_inst[feature_cols].any(axis=1)]

        assert (len(df_with) + len(df_wo)) == len(df_inst)

        for meter_ids, case in zip([df_with["0_meter_id"].values, df_wo["0_meter_id"].values], ["with", "without"]):
            df_case = pd.DataFrame({k: v for k, v in dict_all.items() if k in meter_ids})
            # Divide by 2 because we have 2 years of data
            dict_cases[f"{installation}, {case} ({len(meter_ids)})"] = df_case.sum() / 2

    return dict_cases


def plot_annual_consumption(dict_cases):
    """Create the box plot for annual consumption."""
    fig_width = plt.rcParams["figure.figsize"][0]
    fig_height = 1.5
    fig, ax = plt.subplots(figsize=(fig_width, fig_height))

    bp = ax.boxplot(
        x=dict_cases.values(),
        showfliers=True,
        notch=False,
        widths=0.3,
        boxprops=dict(facecolor="C0", color="C0"),
        capprops=dict(color="C0"),
        whiskerprops=dict(color="C0"),
        flierprops=dict(color="C0", markeredgecolor="C0", markersize=2),
        medianprops=dict(color="C1", linewidth=1, markersize=2),
        patch_artist=True,
        showmeans=True,
        meanprops=dict(markerfacecolor="C2", markeredgecolor="C2", marker="x", linewidth=3, markersize=4),
        vert=False,
    )

    # Add a marker for the typical consumption values in the without cases
    for i, (case, consumption) in enumerate(dict_cases.items()):
        if "without" in case:
            installation = case.split(",")[0]
            typical_consumption = TYPICAL_CONSUMPTION[installation]
            ax.scatter(typical_consumption, i + 1.3, color="green", marker="1", s=14, linewidth=1)

    # y-axis labels and padding
    ax.set_yticks(range(1, len(dict_cases) + 1))
    ax.set_yticklabels(dict_cases.keys(), ha="left")
    fig.canvas.draw()
    ticklabels = ax.get_yticklabels()
    label_widths = []
    for label in ticklabels:
        bbox = label.get_window_extent(renderer=fig.canvas.get_renderer())
        label_widths.append(bbox.width)
    ax.tick_params(axis="y", pad=max(label_widths) * 0.76)
    fig.canvas.draw()

    # x-axis label, limits and ticks
    ax.set_xlabel("Annual consumption (kWh)")
    xlim_max = 50000
    assert max([consumption.max() for consumption in dict_cases.values()]) < xlim_max
    ax.set_xlim(0, xlim_max)
    ax.set_xticks(range(0, 50001, 5000), minor=True)
    ax.grid(which="minor", axis="x")

    # Legend
    handles = [
        plt.Line2D([0], [0], color="C1", marker="|", linestyle="None", markersize=5, markeredgewidth=1),
        bp["means"][0],
        plt.Line2D([0], [0], color="green", marker="1", linestyle="None", markersize=5),
    ]
    labels = ["Median", "Mean", f"Typical {AVG_PERSONS_PER_HOUSEHOLD:.1f}-person household"]
    ax.legend(
        handles=handles,
        labels=labels,
        loc="lower right",
        bbox_to_anchor=(1, 1.02),
        frameon=False,
        ncols=3,
    )

    return fig


if __name__ == "__main__":
    dict_cases = prepare_data()
    fig = plot_annual_consumption(dict_cases)
    fig.savefig(PATH_DATA / "00_annual_consumption_boxplot_with_without.pdf")
    plt.close(fig)
