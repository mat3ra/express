"""
Reads the band structure file (bandstructure.dat) that BerkeleyGW's inteqp.x writes.

The rows run over the k-points of the first band, then over the k-points of the next band, and so on, for each spin
channel in turn. See express.parsers.apps.berkeleygw.settings for the columns.
"""

import re
from typing import Dict, List, Tuple

import numpy as np

from express.parsers.apps.berkeleygw import settings


def read_band_structure_rows(file_path: str) -> np.ndarray:
    """
    Returns the numeric rows of a band structure file, of shape (number of rows, 8).

    Args:
        file_path (str): path to bandstructure.dat.
    """
    return np.loadtxt(file_path, comments="#", ndmin=2)


def get_spin_channels(rows: np.ndarray) -> List[int]:
    """
    Returns the spin channels (1, or 1 and 2) present in the rows, in ascending order.
    """
    return np.unique(rows[:, settings.SPIN_COLUMN]).astype(int).tolist()


def get_cartesian_kpoints(rows: np.ndarray) -> np.ndarray:
    """
    Returns the k-points in path order, in Cartesian coordinates (1/bohr), taken from the rows of the first spin
    channel and the lowest band.
    """
    first_spin_rows = rows[rows[:, settings.SPIN_COLUMN] == rows[:, settings.SPIN_COLUMN].min()]
    first_band_rows = first_spin_rows[
        first_spin_rows[:, settings.BAND_COLUMN] == first_spin_rows[:, settings.BAND_COLUMN].min()
    ]
    return first_band_rows[:, settings.KPOINT_COLUMNS]


def get_energies_by_spin(rows: np.ndarray, number_of_kpoints: int, energy_column: int) -> Dict[float, np.ndarray]:
    """
    Returns the energies (eV) of each spin channel, of shape (number of k-points, number of bands), keyed by the
    express spin label (0.5 or -0.5).

    Args:
        rows (ndarray): rows of the band structure file.
        number_of_kpoints (int): number of k-points along the path.
        energy_column (int): column to read: mean-field or quasiparticle energy.
    """
    energies_by_spin = {}
    for spin_channel in get_spin_channels(rows):
        spin_rows = rows[rows[:, settings.SPIN_COLUMN] == spin_channel]
        # A stable sort by band keeps the k-points of each band in path order
        spin_rows = spin_rows[np.argsort(spin_rows[:, settings.BAND_COLUMN], kind="stable")]
        energies = spin_rows[:, energy_column].reshape(-1, number_of_kpoints)
        energies_by_spin[settings.SPIN_BY_CHANNEL[spin_channel]] = energies.T
    return energies_by_spin


def cartesian_to_crystal_kpoints(cartesian_kpoints: np.ndarray, lattice_vectors_in_bohr: np.ndarray) -> np.ndarray:
    """
    Converts k-points from Cartesian coordinates (1/bohr) to crystal coordinates.

    The crystal coordinate of k along reciprocal vector b_i is a_i . k / (2 pi), as a_i . b_j = 2 pi delta_ij.

    Args:
        cartesian_kpoints (ndarray): k-points of shape (number of k-points, 3), in 1/bohr.
        lattice_vectors_in_bohr (ndarray): lattice vectors a_1, a_2, a_3 as rows, in bohr.
    """
    return cartesian_kpoints @ lattice_vectors_in_bohr.T / (2 * np.pi)


def read_number_of_valence_bands(inteqp_input_content: str) -> int:
    """
    Returns number_val_bands_fine of an inteqp.x input: the number of valence bands in bandstructure.dat.
    """
    match = re.search(settings.NUMBER_OF_VALENCE_BANDS_REGEX, inteqp_input_content, re.MULTILINE)
    if match is None:
        raise ValueError(f"number_val_bands_fine not found in {settings.INTEQP_INPUT_FILE}")
    return int(match.group(1))


def get_band_edges(energies_by_spin: Dict[float, np.ndarray], number_of_valence_bands: int) -> Tuple[float, float]:
    """
    Returns the valence band maximum and the conduction band minimum (eV) over all spins and k-points.

    Args:
        energies_by_spin (dict): energies of shape (number of k-points, number of bands), keyed by spin, with the
            bands in ascending order.
        number_of_valence_bands (int): number of valence bands, the lowest bands listed.
    """
    number_of_bands = next(iter(energies_by_spin.values())).shape[1]
    if not 0 < number_of_valence_bands < number_of_bands:
        raise ValueError(
            f"{number_of_valence_bands} valence bands and at least one conduction band are needed for the band "
            f"edges; {settings.BAND_STRUCTURE_FILE} has {number_of_bands} bands"
        )
    valence_band_maximum = max(energies[:, number_of_valence_bands - 1].max() for energies in energies_by_spin.values())
    conduction_band_minimum = min(energies[:, number_of_valence_bands].min() for energies in energies_by_spin.values())
    return float(valence_band_maximum), float(conduction_band_minimum)
