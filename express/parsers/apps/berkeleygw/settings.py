# Written by inteqp.x: the mean-field and quasiparticle (GW) energies interpolated onto the fine k-points of WFN_fi
BAND_STRUCTURE_FILE = "bandstructure.dat"
# Input of inteqp.x; its number_val_bands_fine is the number of valence bands in bandstructure.dat, which inteqp.x
# lists as the lowest bands, so the highest valence band is the n-th lowest band listed
INTEQP_INPUT_FILE = "inteqp.inp"
NUMBER_OF_VALENCE_BANDS_REGEX = r"^\s*number_val_bands_fine\s+(\d+)"

# Columns of bandstructure.dat: spin, band, kx, ky, kz, E(MF), E(QP), E(QP) - E(MF). The k-point is in Cartesian
# coordinates in units of inverse bohr; the energies are in eV. Lines starting with "#" are the header.
SPIN_COLUMN = 0
BAND_COLUMN = 1
KPOINT_COLUMNS = slice(2, 5)
MEAN_FIELD_ENERGY_COLUMN = 5
QUASIPARTICLE_ENERGY_COLUMN = 6

# bandstructure.dat numbers the spin channels 1 and 2; express labels them 0.5 and -0.5
SPIN_BY_CHANNEL = {1: 0.5, 2: -0.5}
