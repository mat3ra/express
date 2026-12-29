"""
Arranges the k-point blocks of a BerkeleyGW quasiparticle energies file (eqp.dat), as BerkeleyGWTXTParser reads them,
into k-points and energies by spin.

The blocks have the shape (number of k-points, 1 + number of energy rows, 4), with the header line of the k-point first.
See express.parsers.apps.berkeleygw.settings for the columns.
"""

from typing import Dict, List

import numpy as np

from express.parsers.apps.berkeleygw import settings


def get_spin_channels(blocks: np.ndarray) -> List[int]:
    """
    Returns the spin channels (1, or 1 and 2) present in the energy rows, in ascending order.
    """
    return np.unique(blocks[:, 1:, settings.SPIN_COLUMN]).astype(int).tolist()


def get_crystal_kpoints(blocks: np.ndarray) -> np.ndarray:
    """
    Returns the k-points in path order, in crystal coordinates.
    """
    return blocks[:, 0, settings.KPOINT_COLUMNS]


def get_energies_by_spin(blocks: np.ndarray, energy_column: int) -> Dict[float, np.ndarray]:
    """
    Returns the energies (eV) of each spin channel, of shape (number of k-points, number of bands) with the bands in
    ascending order, keyed by the express spin label (0.5 or -0.5).

    Args:
        blocks (ndarray): k-point blocks of the quasiparticle energies file.
        energy_column (int): column to read: mean-field or quasiparticle energy.
    """
    energy_rows = blocks[:, 1:]
    # Every k-point lists the same spins and bands in the same order, so the first one gives the order for all
    spins = energy_rows[0, :, settings.SPIN_COLUMN]
    bands = energy_rows[0, :, settings.BAND_COLUMN]
    energies_by_spin = {}
    for spin_channel in get_spin_channels(blocks):
        row_indices = np.flatnonzero(spins == spin_channel)
        row_indices = row_indices[np.argsort(bands[row_indices])]
        energies_by_spin[settings.SPIN_BY_CHANNEL[spin_channel]] = energy_rows[:, row_indices, energy_column]
    return energies_by_spin
