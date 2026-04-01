import importlib
import os
import sys
import config
from classes import Stat
import functions

print("=================================")
print("GITHUB EGYEDI TESZT INDÍTÁSA")

# A GitHub űrlapjáról érkező adatok beolvasása (ha nincs, alapértelmezett érték)
config.TESZT_ESET = int(os.getenv("INPUT_TESZT_ESET", 999))
config.KERELMEK = int(os.getenv("INPUT_KERELMEK", 1))
config.MELYSEG = int(os.getenv("INPUT_MELYSEG", 3))
config.MAX_ELTOLAS = int(os.getenv("INPUT_ELTOLAS", 0))
config.MAX_HIBA = int(os.getenv("INPUT_HIBA", 0))

# Logikai kapcsolók automatikus beállítása
config.BASIC_CSERE = True
config.CSERE_ELTOLASSAL = True if config.MAX_ELTOLAS > 0 else False
config.CSERE_HIBAVAL = True if config.MAX_HIBA > 0 else False

print(f"TESZT_ESET: {config.TESZT_ESET} | KÉRELMEK: {config.KERELMEK}")
print(f"MELYSEG: {config.MELYSEG} | ELTOLAS: {config.MAX_ELTOLAS} | HIBA: {config.MAX_HIBA}")
print("=================================")

# Loggerek nullázása a tiszta induláshoz
functions.logger.data = []
functions.summary_logger.data = []
functions.logger._muvelet = 0
functions.logger._strategia = 0

# Statisztika mappa és objektum inicializálása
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

# Modulok frissítése és a megoldó indítása
if "read" in sys.modules:
    importlib.reload(sys.modules["read"])
else:
    import read

if "megoldo" in sys.modules:
    importlib.reload(sys.modules["megoldo"])
else:
    import megoldo

print("=================================")
print("GITHUB TESZT BEFEJEZŐDÖTT!")
print("=================================")
