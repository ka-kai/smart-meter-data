from matplotlib import dates as mdates
import pandas as pd


def plot_heatmap(df, fig, ax, tz, interval_x, vmin=None, vmax=None):
    """
    Plot a heatmap with the given data and formatting.

    :param pd.DataFrame df: DataFrame with a datetime index and a column "values" with the values to plot.
    :param plt.Figure fig: Figure to plot on.
    :param plt.Axes ax: Axes to plot on.
    :param str tz: Timezone to use for the x-axis and y-axis formatting.
    :param int interval_x: Interval in months for the major ticks on the x-axis.
    :param float vmin: Minimum value for the colorbar. If None, the minimum value in the data will be used.
    :param float vmax: Maximum value for the colorbar. If None, the maximum value in the data will be used.
    :return: figure, axes, colorbar axes, colorbar
    :rtype: tuple[plt.Figure, plt.Axes, plt.Axes, plt.colorbar.Colorbar]
    """
    # Data processing
    df["d"] = df.index.date
    df["t"] = df.index.time
    data = df.pivot_table(
        index="t", columns="d", values="values", dropna=False
    ).to_numpy()
    daterange = pd.date_range(
        start=df.index[0],
        end=df.index[-1] + pd.Timedelta(hours=0.25),
        freq=pd.Timedelta(days=1),
        tz=tz,
    )
    timerange = pd.date_range(
        start="1970-01-01T00:00:00",
        end="1970-01-02T00:00:00",
        freq=pd.Timedelta(hours=0.25),
        tz=tz,
    )

    # Heatmap
    mesh = ax.pcolormesh(
        daterange, timerange, data, rasterized=True, vmin=vmin, vmax=vmax
    )
    ax.invert_yaxis()

    # Ticks
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b'%y", tz=tz))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=interval_x, tz=tz))
    ax.xaxis.set_minor_locator(mdates.MonthLocator(interval=1, tz=tz))
    ax.tick_params(axis="x", pad=4)
    ax.yaxis.set_major_formatter(mdates.DateFormatter("%H", tz=tz))
    ax.yaxis.set_major_locator(mdates.HourLocator(tz=tz, interval=6))
    ax.yaxis.set_minor_locator(mdates.HourLocator(tz=tz))
    ax.set_yticks(ax.get_yticks())
    ax.set_yticklabels(
        [label for label in ax.get_yticklabels()[:-1]] + [24]
    )  # Turn the last one into 24

    # Color bar
    ax_cbar = ax.inset_axes([1.025, 0, 0.03, 0.8])
    cbar = fig.colorbar(mesh, ax=ax, cax=ax_cbar)
    cbar.outline.set_linewidth(0)

    return fig, ax, ax_cbar, cbar
