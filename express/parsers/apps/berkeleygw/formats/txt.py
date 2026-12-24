"""
Reads the text files of a BerkeleyGW calculation: the band structure file (bandstructure.dat) that inteqp.x writes,
and the inteqp.x input. See express.parsers.apps.berkeleygw.settings for the columns of bandstructure.dat.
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

    def band_structure_rows(self) -> np.ndarray:
        """
        Returns the numeric rows of bandstructure.dat in the working directory, of shape (number of rows, 8).

        The rows run over the k-points of the first band, then over the k-points of the next band, and so on, for
        each spin channel in turn.
        """
        file_path = os.path.join(self.work_dir, settings.BAND_STRUCTURE_FILE)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"{settings.BAND_STRUCTURE_FILE} not found in {self.work_dir}: did inteqp.x run?")
        return np.loadtxt(file_path, comments="#", ndmin=2)

    def number_of_valence_bands(self, text: str) -> int:
        """
        Returns number_val_bands_fine of an inteqp.x input: the number of valence bands in bandstructure.dat.

        Args:
            text (str): content of the inteqp.x input.
        """
        number_of_valence_bands = self._general_output_parser(
            text, settings.NUMBER_OF_VALENCE_BANDS_REGEX, "int", occurrences=1
        )
        if number_of_valence_bands is None:
            raise ValueError(f"number_val_bands_fine not found in {settings.INTEQP_INPUT_FILE}")
        return number_of_valence_bands
