# Written by inteqp.x: the mean-field and quasiparticle (GW) energies interpolated onto the fine k-points of WFN_fi.
# Each k-point is a header line (the k-point in crystal coordinates and the number of energy rows that follow), then
# one row per spin and band: spin, band, E(MF), E(QP), with the energies in eV.
QUASIPARTICLE_ENERGIES_FILE = "eqp.dat"
# Input of inteqp.x; its number_val_bands_fine is the number of valence bands in eqp.dat, which inteqp.x lists as the
# lowest bands, so the highest valence band is the n-th lowest band listed
INTEQP_INPUT_FILE = "inteqp.inp"
NUMBER_OF_VALENCE_BANDS_REGEX = r"^\s*number_val_bands_fine\s+(\d+)"

# Columns of a header line of eqp.dat
KPOINT_COLUMNS = slice(0, 3)
NUMBER_OF_ROWS_COLUMN = 3

# Columns of an energy row of eqp.dat
SPIN_COLUMN = 0
BAND_COLUMN = 1
MEAN_FIELD_ENERGY_COLUMN = 2
QUASIPARTICLE_ENERGY_COLUMN = 3

# eqp.dat numbers the spin channels 1 and 2; express labels them 0.5 and -0.5
SPIN_BY_CHANNEL = {1: 0.5, 2: -0.5}
