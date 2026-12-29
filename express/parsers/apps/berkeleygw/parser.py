import os

from express.parsers import BaseParser
from express.parsers.apps.berkeleygw import settings
from express.parsers.apps.berkeleygw.formats import band_structure
from express.parsers.apps.berkeleygw.formats.txt import BerkeleyGWTXTParser
from express.parsers.mixins.electronic import ElectronicDataMixin
from express.parsers.utils import get_band_edges


class BerkeleyGWParser(BaseParser, ElectronicDataMixin):
    """
    BerkeleyGW parser class.

    Reads the quasiparticle (GW) band structure that inteqp.x writes to eqp.dat, with the k-points in crystal
    coordinates. Only files of BerkeleyGW are read, so the parser does not depend on the mean-field code.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.work_dir = self.kwargs["work_dir"]
        self.stdout_file = self.kwargs.get("stdout_file")
        self.txt_parser = BerkeleyGWTXTParser(self.work_dir)

    def _read_number_of_valence_bands(self) -> int:
        """
        Returns the number of valence bands from the inteqp.x input in the working directory.
        """
        file_path = os.path.join(self.work_dir, settings.INTEQP_INPUT_FILE)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"{settings.INTEQP_INPUT_FILE} not found in {self.work_dir}")
        return self.txt_parser.number_of_valence_bands(self._get_file_content(file_path))

    def fermi_energy(self) -> float:
        """
        Returns the quasiparticle (GW) valence band maximum along the k-path, which takes the place of the Fermi
        energy for a semiconductor or insulator, as the highest occupied level does in Quantum ESPRESSO.

        Raises ValueError for a metal (no band gap along the k-path): the GW Fermi level needs occupations, which
        eqp.dat does not have.

        Reference:
            func: express.parsers.mixins.electronic.ElectronicDataMixin.fermi_energy
        """
        blocks = self.txt_parser.quasiparticle_energy_blocks()
        energies_by_spin = band_structure.get_energies_by_spin(blocks, settings.QUASIPARTICLE_ENERGY_COLUMN)
        valence_band_maximum, conduction_band_minimum = get_band_edges(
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
        return len(band_structure.get_spin_channels(self.txt_parser.quasiparticle_energy_blocks()))

    def eigenvalues_at_kpoints(self) -> list:
        """
        Returns the quasiparticle (GW) energies at the k-points of the band structure path, with the k-points in
        crystal coordinates.

        Reference:
            func: express.parsers.mixins.electronic.ElectronicDataMixin.eigenvalues_at_kpoints
        """
        blocks = self.txt_parser.quasiparticle_energy_blocks()
        crystal_kpoints = band_structure.get_crystal_kpoints(blocks)
        energies_by_spin = band_structure.get_energies_by_spin(blocks, settings.QUASIPARTICLE_ENERGY_COLUMN)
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
