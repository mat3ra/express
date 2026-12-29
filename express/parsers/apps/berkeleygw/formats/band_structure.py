"""
Arranges the rows of a BerkeleyGW band structure file (bandstructure.dat), as BerkeleyGWTXTParser reads them, into
k-points and energies by spin.

The rows run over the k-points of the first band, then over the k-points of the next band, and so on, for each spin
channel in turn. See express.parsers.apps.berkeleygw.settings for the columns.
"""

from typing import Dict, List

import numpy as np

from express.parsers.apps.berkeleygw import settings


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
