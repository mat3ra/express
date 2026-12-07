import os

import numpy as np

from express.parsers import BaseParser
from express.parsers.apps.berkeleygw import settings
from express.parsers.apps.berkeleygw.formats import band_structure_file
from express.parsers.apps.espresso import settings as espresso_settings
from express.parsers.apps.espresso.formats.xml.xml_factory import find_xml_file
from express.parsers.apps.espresso.formats.xml.xml_post64 import EspressoXMLParserPostV6_4
from express.parsers.mixins.electronic import ElectronicDataMixin
from express.parsers.settings import Constant


class BerkeleyGWParser(BaseParser, ElectronicDataMixin):
    """
    BerkeleyGW parser class.

    Reads the quasiparticle (GW) band structure that inteqp.x writes to bandstructure.dat. BerkeleyGW does not write
    the lattice, which the k-points need to be converted to crystal coordinates; it is read from the Quantum ESPRESSO
    XML of the mean-field calculation in the same job, whose last pw.x run computed the same k-points.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.work_dir = self.kwargs["work_dir"]
        self.stdout_file = self.kwargs.get("stdout_file")

    def _read_band_structure_rows(self) -> np.ndarray:
        """
        Returns the rows of bandstructure.dat in the working directory.
        """
        file_path = os.path.join(self.work_dir, settings.BAND_STRUCTURE_FILE)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"{settings.BAND_STRUCTURE_FILE} not found in {self.work_dir}: did inteqp.x run?")
        return band_structure_file.read_band_structure_rows(file_path)

    def _lattice_vectors_in_bohr(self) -> np.ndarray:
        """
        Returns the lattice vectors as rows, in bohr, from the mean-field Quantum ESPRESSO XML.
        """
        xml_file_path = find_xml_file(self.work_dir, espresso_settings.XML_DATA_FILE, is_sternheimer_gw=False)
        if xml_file_path is None:
            raise FileNotFoundError(
                f"{espresso_settings.XML_DATA_FILE} not found in {self.work_dir}: the lattice is read from the "
                "mean-field Quantum ESPRESSO calculation"
            )
        lattice = EspressoXMLParserPostV6_4(xml_file_path).final_lattice_vectors()
        vectors = lattice["vectors"]
        return np.array([vectors["a"], vectors["b"], vectors["c"]]) / Constant.BOHR

    def _read_number_of_valence_bands(self) -> int:
        """
        Returns the number of valence bands from the inteqp.x input in the working directory.
        """
        file_path = os.path.join(self.work_dir, settings.INTEQP_INPUT_FILE)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"{settings.INTEQP_INPUT_FILE} not found in {self.work_dir}")
        return band_structure_file.read_number_of_valence_bands(self._get_file_content(file_path))

    def fermi_energy(self) -> float:
        """
        Returns the quasiparticle (GW) valence band maximum along the k-path, which takes the place of the Fermi
        energy for a semiconductor or insulator, as the highest occupied level does in Quantum ESPRESSO.

        Raises ValueError for a metal (no band gap along the k-path): the GW Fermi level needs occupations, which
        bandstructure.dat does not have.

        Reference:
            func: express.parsers.mixins.electronic.ElectronicDataMixin.fermi_energy
        """
        rows = self._read_band_structure_rows()
        number_of_kpoints = len(band_structure_file.get_cartesian_kpoints(rows))
        energies_by_spin = band_structure_file.get_energies_by_spin(
            rows, number_of_kpoints, settings.QUASIPARTICLE_ENERGY_COLUMN
        )
        valence_band_maximum, conduction_band_minimum = band_structure_file.get_band_edges(
            energies_by_spin, self._read_number_of_valence_bands()
        )
        if conduction_band_minimum <= valence_band_maximum:
            raise ValueError("No band gap along the k-path (metal): the GW Fermi energy is not determined")
        return valence_band_maximum

    def nspins(self) -> int:
        """
        Returns the number of spins.

        Reference:
            func: express.parsers.mixins.electronic.ElectronicDataMixin.nspins
        """
        return len(band_structure_file.get_spin_channels(self._read_band_structure_rows()))

    def eigenvalues_at_kpoints(self) -> list:
        """
        Returns the quasiparticle (GW) energies at the k-points of the band structure path, with the k-points in
        crystal coordinates.

        Reference:
            func: express.parsers.mixins.electronic.ElectronicDataMixin.eigenvalues_at_kpoints
        """
        rows = self._read_band_structure_rows()
        cartesian_kpoints = band_structure_file.get_cartesian_kpoints(rows)
        crystal_kpoints = band_structure_file.cartesian_to_crystal_kpoints(
            cartesian_kpoints, self._lattice_vectors_in_bohr()
        )
        energies_by_spin = band_structure_file.get_energies_by_spin(
            rows, len(cartesian_kpoints), settings.QUASIPARTICLE_ENERGY_COLUMN
        )
        weight = 1.0 / len(crystal_kpoints)
        return [
            {
                "kpoint": kpoint.tolist(),
                "weight": weight,
                "eigenvalues": [
                    {"energies": energies[kpoint_index].tolist(), "spin": spin}
                    for spin, energies in energies_by_spin.items()
                ],
            }
            for kpoint_index, kpoint in enumerate(crystal_kpoints)
        ]
