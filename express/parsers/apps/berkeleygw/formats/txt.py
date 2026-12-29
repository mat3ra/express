"""
Reads the text files of a BerkeleyGW calculation: the quasiparticle energies file (eqp.dat) that inteqp.x
writes, and the inteqp.x input. See express.parsers.apps.berkeleygw.settings for the columns of eqp.dat.
"""

import os

import numpy as np

from express.parsers.apps.berkeleygw import settings
from express.parsers.formats.txt import BaseTXTParser


class BerkeleyGWTXTParser(BaseTXTParser):
    """
    BerkeleyGW text parser class.

    Args:
        work_dir (str): path to the working directory.
    """

    def quasiparticle_energy_blocks(self) -> np.ndarray:
        """
        Returns the k-point blocks of eqp.dat in the working directory, of shape
        (number of k-points, 1 + number of energy rows, 4).

        Each block is the header line of a k-point followed by its energy rows. Both have four columns, so the file
        reads as one table.
        """
        file_path = os.path.join(self.work_dir, settings.QUASIPARTICLE_ENERGIES_FILE)
        if not os.path.exists(file_path):
            raise FileNotFoundError(
                f"{settings.QUASIPARTICLE_ENERGIES_FILE} not found in {self.work_dir}: did inteqp.x run?"
            )
        lines = np.loadtxt(file_path, ndmin=2)
        if len(lines) == 0:
            raise ValueError(f"{settings.QUASIPARTICLE_ENERGIES_FILE} is empty")
        lines_per_kpoint = 1 + int(lines[0, settings.NUMBER_OF_ROWS_COLUMN])
        headers = lines[::lines_per_kpoint]
        if len(lines) % lines_per_kpoint or np.any(headers[:, settings.NUMBER_OF_ROWS_COLUMN] != lines_per_kpoint - 1):
            raise ValueError(
                f"{settings.QUASIPARTICLE_ENERGIES_FILE} is incomplete or its k-points differ in the number of energies"
            )
        return lines.reshape(-1, lines_per_kpoint, lines.shape[1])

    def number_of_valence_bands(self, text: str) -> int:
        """
        Returns number_val_bands_fine of an inteqp.x input: the number of valence bands in eqp.dat.

        Args:
            text (str): content of the inteqp.x input.
        """
        number_of_valence_bands = self._general_output_parser(
            text, settings.NUMBER_OF_VALENCE_BANDS_REGEX, "int", occurrences=1
        )
        if number_of_valence_bands is None:
            raise ValueError(f"number_val_bands_fine not found in {settings.INTEQP_INPUT_FILE}")
        return number_of_valence_bands
