# Dataset on residential electricity load profiles in Switzerland

**Authors:**
- Katharina Kaiser, Power Systems Laboratory, ETH Zurich: <kkaiser@ethz.ch>
- Markus Kreft, Chair of Information Management, ETH Zurich: <mkreft@ethz.ch>


This repository contains the Python code for the paper:

> *K. Kaiser, M. Kreft, M. González Vayá, and G. Hug, “Dataset on residential electricity load profiles in Switzerland,” 2026.*

It is accessible as a preprint on arXiv: https://arxiv.org/abs/2607.19294

If you make use of code in this repository, please reference the following citation:
```bibtex
@misc{kaiser2026dataset,
      title={Dataset on residential electricity load profiles in Switzerland}, 
      author={Katharina Kaiser and Markus Kreft and Marina González Vayá and Gabriela Hug},
      year={2026},
      eprint={2607.19294},
      archivePrefix={arXiv},
      primaryClass={eess.SY},
      url={https://arxiv.org/abs/2607.19294}, 
}
```

---
## Data

The dataset itself is available on Zenodo: https://doi.org/10.5281/zenodo.21398768

For a detailed description of the dataset, please refer to the data description paper: https://arxiv.org/abs/2607.19294

To combine the smart meter data with weather data, as performed in `daily_energy_and_weather.py`, you will additionally need to download weather data from MeteoSwiss.
Details are provided in the function description of `load_weather_data` in `data_loader.py`.

---
## Usage

This repository contains the code to load the data and create the plots that are included in the data description paper.
To use it, download the dataset from Zenodo, extract the .zip file to a desired directory, and specify the corresponding path as `PATH_DATA` in the `config.py` file.

The code has been tested with Python 3.10.14. You can use the provided `environment.yml` file to create an Anaconda environment via:
```sh
conda env create -n smart_meter_data -f environment.yml
```
If the `environment.yml` is in a different directory than the current one, specify the path to the file accordingly.

The plotting scripts are:
- Figure 1: `characteristic_profiles.py`
- Figure 2: Created in LaTex.
- Figure 3: `available_data.py`
- Figure 4: `annual_consumption.py`
- Figure 5: `daily_energy_and_weather.py`

Each figure is saved as a .pdf file in the directory specified by `PATH_DATA`.

---