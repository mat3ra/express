import os
import re
from typing import Dict, List, Optional, Tuple
from pathlib import Path

import numpy as np


def find_file(name: str, path: str) -> Optional[str]:
    """
    Finds file with the specified name in the given path.

    Args:
        name (str): file name or absolute path
        path (str): starting path for search.

    Returns:
        str: absolute file path (if found)
    """
    basename = os.path.basename(name)
    for root, _, files in os.walk(path, followlinks=True):
        for file in files:
            if basename in file:
                return os.path.join(root, file)


def find_files_by_name_substring(name: str, path: str) -> List[str]:
    matches = []
    for root, _, files in os.walk(path, followlinks=True):
        for file_ in files:
            if name in file_:
                matches.append(os.path.join(root, file_))
    return matches


def find_files_by_regex(regex: str, path: Path) -> List[Path]:
    """Find files using a regular expression for the filename.

    This function walks through subdirectories and matches filenames (not absolute path)
    against a regular expression.

    Returns:
        A list of Path objects with filenames matching the provided regular expression.
    """
    pattern = re.compile(regex)
    matches = []
    for p in path.rglob("*"):
        if p.is_file() and pattern.match(p.name):
            matches.append(p.resolve())
    return matches


def get_element_counts(basis: dict) -> List[dict]:
    """
    Returns chemical elements with their count wrt their original order in the basis.
    Note: entries for the same element separated by another element are considered separately.
    [{"count":1, "value":"Zr"}, {"count":23, "value":"H"}, {"count":11, "value":"Zr"}, {"count":1, "value":"H"}]
    """
    element_counts = []
    previous_element = None
    for index, element in enumerate(basis["elements"]):
        if previous_element and previous_element["value"] == element["value"]:
            element_counts[-1]["count"] += 1
        else:
            element_counts.append({"count": 1, "value": element["value"]})
        previous_element = basis["elements"][index]
    return element_counts


def lattice_basis_to_poscar(lattice: dict, basis: dict, basis_units: str = "cartesian") -> str:
    element_counts = get_element_counts(basis)
    return "\n".join(
        [
            "material",
            "1.0",
            "\t".join(["{0:14.9f}".format(x) for x in lattice["vectors"]["a"]]),
            "\t".join(["{0:14.9f}".format(x) for x in lattice["vectors"]["b"]]),
            "\t".join(["{0:14.9f}".format(x) for x in lattice["vectors"]["c"]]),
            " ".join((e["value"] for e in element_counts)),
            " ".join((str(e["count"]) for e in element_counts)),
            basis_units,
            "\n".join([" ".join(["{0:14.9f}".format(v) for v in x["value"]]) for x in basis["coordinates"]]),
        ]
    )



def _fortran_float(value):
    """
    Converts a Fortran-formatted float string (e.g. "-1.234D+01", double-precision
    "D" exponent notation) to a Python float.

    Args:
        value (str): Fortran-formatted number, e.g. "-1.234D+01".

    Returns:
        float
    """
    return float(value.replace("D", "E").replace("d", "e"))


def cartesian_to_crystal_kpoints(cartesian_kpoints: np.ndarray, lattice_vectors_in_bohr: np.ndarray) -> np.ndarray:
    """
    Converts k-points from Cartesian coordinates (1/bohr) to crystal coordinates.

    The crystal coordinate of k along reciprocal vector b_i is a_i . k / (2 pi), as a_i . b_j = 2 pi delta_ij.

    Args:
        cartesian_kpoints (ndarray): k-points of shape (number of k-points, 3), in 1/bohr.
        lattice_vectors_in_bohr (ndarray): lattice vectors a_1, a_2, a_3 as rows, in bohr.
    """
    return cartesian_kpoints @ lattice_vectors_in_bohr.T / (2 * np.pi)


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
            f"edges; the band structure has {number_of_bands} bands"
        )
    valence_band_maximum = max(energies[:, number_of_valence_bands - 1].max() for energies in energies_by_spin.values())
    conduction_band_minimum = min(energies[:, number_of_valence_bands].min() for energies in energies_by_spin.values())
    return float(valence_band_maximum), float(conduction_band_minimum)
