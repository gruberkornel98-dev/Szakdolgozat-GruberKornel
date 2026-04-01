import importlib
import os
import sys
import config
from classes import Stat
import functions

# ==========================================================
# 1. LÉPÉS: ITT ÁLLÍTSD BE A KÍVÁNT TESZT PARAMÉTEREIT!
# ==========================================================
config.TESZT_ESET = 999             # Egyedi azonosító (ez lesz a statisztika mappa neve)
config.KERELMEK = 3                 # Kérelemszint (1, 2, 3 vagy 4)

config.BASIC_CSERE = True           # Sima feladatcsere (True/False)
config.MELYSEG = 3                  # Keresési lánc max hossza

config.CSERE_ELTOLASSAL = True      # Eltolásos módszer (True/False)
config.MAX_ELTOLAS = 3# Eltolás mértéke

config.CSERE_HIBAVAL = False        # Hibás csere (True/False)
config.MAX_HIBA = 0                 # Max megengedett hibaszám
# ==========================================================

print("=================================")
print(f"EGYEDI TESZT FUT: {config.TESZT_ESET} (Kérelemszint: {config.KERELMEK})")
print("=================================")

# 2. Loggerek nullázása (tiszta lappal indul)
functions.logger.data = []
functions.summary_logger.data = []
functions.logger._muvelet = 0
functions.logger._strategia = 0

# 3. Statisztikai mappa és objektum létrehozása
mappa = f"statisztika/{config.TESZT_ESET}"
os.makedirs(mappa, exist_ok=True)

stat = Stat(
    teszt_id=config.TESZT_ESET,
    blokkos=config.BASIC_CSERE,
    melyseg=config.MELYSEG,
    eltolas=config.MAX_ELTOLAS,
    hibaszam=config.MAX_HIBA
)
config.STAT = stat

# 4. Modulok betöltése (sorrend fontos!)
if "read" in sys.modules:
    importlib.reload(sys.modules["read"])
else:
    import read

if "megoldo" in sys.modules:
    importlib.reload(sys.modules["megoldo"])
else:
    import megoldo

print("=================================")
print(f"EGYEDI TESZT ({config.TESZT_ESET}) BEFEJEZŐDÖTT!")
print("=================================")