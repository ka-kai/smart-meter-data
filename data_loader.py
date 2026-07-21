import pandas as pd
from config import PATH_DATA, TZ_LOCAL, DATERANGE, FREQ


def get_data_availability(
    s,
    max_num=(365 + 366) * 96,  # 2 years of data with 15min resolution; 2024 was a leap year
):
    """
    Get the data availability in percentage, i.e., the percentage of time steps with data available.

    :param pd.Series s: Series with the number of data points available per meter ID.
    :param int max_num: Maximum number of data points, i.e., the number of time steps in the dataset.
    :return: Series with the data availability per meter in percentage.
    :rtype: pd.Series
    """
    s = s.fillna(0).astype(int)
    return s / max_num * 100


def load_metadata(min_availability=None, no_pv=False, installation_types=None):
    """
    Load the metadata and optionally filter it.
    """
    file_path = PATH_DATA / "metadata.csv"
    df_metadata = pd.read_csv(file_path, sep=";", encoding="utf-8-sig")
    df_metadata["data_availability"] = get_data_availability(df_metadata["0_num_data_points"])

    if min_availability is not None:
        df_metadata = df_metadata[df_metadata["data_availability"] >= min_availability]

    if no_pv:
        df_metadata = df_metadata[df_metadata["0_max_net_injection"].isna()]

    if installation_types is not None:
        df_metadata = df_metadata[df_metadata["0_installation_type"].isin(installation_types)]

    return df_metadata


def load_meter_data(meter_id, path_folder="smart_meter_data"):
    """
    Load smart meter data for a given meter_id.
    """
    file = PATH_DATA / path_folder / f"{meter_id}.csv"
    df = pd.read_csv(file, index_col=0, sep=";")
    df.index = pd.to_datetime(df.index)
    # Ensure freq is set if possible
    try:
        df.index.freq = FREQ
    except (ValueError, AttributeError):
        pass
    df.index = df.index.tz_convert(TZ_LOCAL)
    return df


def calculate_net_consumption(df):
    """
    Calculate net active (and reactive) consumption.
    """
    df["net_consumption_active"] = df["kWh_to_installation"] - df["kWh_to_grid"]
    if "kvarh_to_installation" in df.columns and "kvarh_to_grid" in df.columns:
        df["net_consumption_reactive"] = df["kvarh_to_installation"] - df["kvarh_to_grid"]
    return df


def load_weather_data(file_name="ogd-smn_klo_h_historical_2020-2029.csv"):
    """
    Load and preprocess weather data.

    From https://opendatadocs.meteoswiss.ch/general/download:
    - All reference time stamps at MeteoSwiss are in UTC! --> Daily values are not in local time, resample hourly data instead
    - for granularity t and h the time stamp defines the end of the measurement interval --> Shift the time stamps by one hour

    The data file was downloaded from:
    https://www.meteoswiss.admin.ch/services-and-publications/applications/ext/download-data-without-coding-skills.html#lang=en&mdt=normal&sid=KLO&col=ch.meteoschweiz.ogd-smn&di=hourly&pgid=&tr=historical&hdr=2020-2029
    Direct link:
    https://data.geo.admin.ch/ch.meteoschweiz.ogd-smn/klo/ogd-smn_klo_h_historical_2020-2029.csv
    The file must be placed in the directory specified by PATH_DATA in config.py.
    """
    file_path = PATH_DATA / file_name
    df_weather = pd.read_csv(file_path, sep=";")

    # Only keep the relevant columns
    # - tre200h0: Air temperature 2 m above ground; hourly mean; unit: °C
    # - gre000h0: Global radiation; hourly mean; unit: W/m²
    df_weather = df_weather[["reference_timestamp", "tre200h0", "gre000h0"]]

    # Shift such that timestamp corresponds to the beginning of the time interval
    df_weather["reference_timestamp"] = pd.to_datetime(
        df_weather["reference_timestamp"], format="%d.%m.%Y %H:%M", utc=True
    )
    df_weather["reference_timestamp"] = df_weather["reference_timestamp"] - pd.Timedelta(hours=1)

    # Set the index
    df_weather.set_index("reference_timestamp", inplace=True)

    # Convert to local time
    df_weather.index = df_weather.index.tz_convert(TZ_LOCAL)

    # Only keep the relevant time window
    df_weather = df_weather[df_weather.index.isin(DATERANGE)]

    # Resample to the daily mean values
    return df_weather.resample("D").mean()
