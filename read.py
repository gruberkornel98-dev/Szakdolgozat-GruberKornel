import calendar
from classes import *
from main import *
from datetime import datetime, date, timedelta
import pandas as pd
import numpy as np
import holidays

# Az adott hónapban felmerülő feladatok betöltése egy Panda df-be (datum, forda)
df_kiosztando_feladat = pd.read_csv("inputs/GK/feladatok/feladatok202602.csv", sep=";", dtype=str,keep_default_na=False, encoding="cp1250")
df_kiosztando_feladat["kiosztva"] = pd.NA

# Autóbuszvezetői névsor betöltése és autobuszvezeto objektumok létrehozása
df_nevsor = pd.read_csv("inputs/GK/nevsor202602.csv", sep=";", dtype=str,keep_default_na=False, encoding="utf-8")
abv = {}
for index, row in df_nevsor.iterrows():
    autobuszvezeto = Autubuszvezeto(row['sztsz'], row['nev'],row['munkaido'],row['szabadsagkeret'],row['felhasznaltszabadsag'],row['maradekszabadsag'],row['belepes'],row['kilepes'])
    abv[int(row['sztsz'])] = autobuszvezeto


# Vezényelt időszak és az azt megelőző hónap létrehozása
df_nevsor['belepes'] = pd.to_datetime(df_nevsor['belepes'], format="%Y.%m.%d")
df_nevsor['kilepes'] = pd.to_datetime(df_nevsor['kilepes'], format="%Y.%m.%d")

elso_nap, honap_hossz = calendar.monthrange(vezenyelt_ev, vezenyelt_honap)
elozo_honap = 0
elozo_ev = 0

if (vezenyelt_honap == 1):
    elozo_honap = 12
    elozo_ev = vezenyelt_ev -1
else:
    elozo_honap = vezenyelt_honap - 1
    elozo_ev = vezenyelt_ev
elozo_elso_nap, elozo_honap_hossz = calendar.monthrange(elozo_ev, elozo_honap)
periodus_hossz = elozo_honap_hossz + honap_hossz

index_elozo_kezdete = 0
index_elozo_vege = elozo_honap_hossz - 1
index_vezenyles_kezdete = elozo_honap_hossz
index_vezenyles_vege = periodus_hossz - 1
index_heti_ellenorzeshez = index_vezenyles_kezdete - elso_nap

map_index_datum = {}
for i in range(index_elozo_kezdete, index_vezenyles_vege + 1):
    datum = date(elozo_ev, elozo_honap, 1) + timedelta(i)
    datum_str = datum.strftime("%Y.%m.%d")
    map_index_datum[i] = datum_str

map_datum_index = {datum: idx for idx, datum in map_index_datum.items()}

start_date_obj = date(vezenyelt_ev, vezenyelt_honap, 1)
end_date_obj = date(vezenyelt_ev, vezenyelt_honap, honap_hossz)

start_date = pd.Timestamp(start_date_obj)
end_date = pd.Timestamp(end_date_obj)

belepes_feltetel = df_nevsor['belepes'] <= end_date
kilepes_feltetel = (pd.isna(df_nevsor['kilepes'])) | (df_nevsor['kilepes'] > start_date)
df_vezenyelt_nevsor = df_nevsor[belepes_feltetel & kilepes_feltetel].copy()
nevsor_sztsz = df_vezenyelt_nevsor['sztsz'].tolist()
nevsor_betoltesre = []

# Azok az abv-k akik a vezényelt időszakban itt vannak.
for i in nevsor_sztsz:
    nevsor_betoltesre.append(int(i))


# Vezényelt hónapot jellemző adatok betöltése.
df_honap_datok = pd.read_csv("inputs/honap_adatok.csv", sep=";", dtype=str, keep_default_na=False, encoding="cp1250")

df_honap_datok['ev'] = df_honap_datok['ev'].astype(int)
df_honap_datok['honap'] = df_honap_datok['honap'].astype(int)

honap_adatok = df_honap_datok[
    (df_honap_datok['ev'] == vezenyelt_ev) &
    (df_honap_datok['honap'] == vezenyelt_honap)
]

honap_adatok_dict = honap_adatok.iloc[0].to_dict()
munkanapok_szama = int(honap_adatok_dict['munkanapok'])
hetvegek_szama = int(honap_adatok_dict['hetvegek_szama'])
max_ora_percben = int(honap_adatok_dict['max_ora_percben'])

# Havi munkaidők számítása
havi_munkaido_percben = {}
havi_max_munkaido_percben = {}
havi_munkaido_oraban = {}
for sztsz  in nevsor_betoltesre:
    havi_munkaido = munkanapok_szama * abv[sztsz].munkaido_percben
    havi_munkaido_percben[sztsz] = havi_munkaido
    oraban = munkanapok_szama * abv[sztsz].munkaido
    havi_munkaido_oraban[sztsz] = oraban

    max_munkaido = int(round(max_ora_percben / (8*60) * abv[sztsz].munkaido_percben))
    havi_max_munkaido_percben[sztsz] = max_munkaido

# Időarányos szabadságkeret számolása
idoaranyos_szabadsag = {}
for sztsz, buszv in abv.items():
    belepes = buszv.belepes.date()
    szabadsagkeret = buszv.szabadsagkeret

    # Hány hónapra jogosult az adott évben
    if belepes <= date(vezenyelt_ev, 1, 1):
        jogosult_honapok = 12
    else:
        jogosult_honapok = 12 - belepes.month + 1

    # Időarányos szabadság az adott hónap végéig
    idoaranyos = szabadsagkeret * vezenyelt_honap / jogosult_honapok

    idoaranyos_szabadsag[sztsz] = round(idoaranyos, 2)


# Kötelezően kiadandó szabadságok betöltése
df_kotelezo_szabi = pd.read_csv("inputs/GK/kotelezo_szabi_202602.csv", sep=";", dtype=str, keep_default_na=False, encoding="cp1250")
kotelezo_szabadsag_ora = {}
for index, row in df_kotelezo_szabi.iterrows():
    sztsz = int(row["sztsz"])
    ora_str = str(row["kotelezo"]).strip().replace(",", ".")
    ora = float(ora_str)
    kotelezo_szabadsag_ora[sztsz] = ora

# Távollét kódok betoltése
df_tavollet_kodok = pd.read_csv("inputs/tavollet_kodok.csv", sep=";", dtype=str,keep_default_na=False, encoding="cp1250")
ossz_tavollet_kodok = set(df_tavollet_kodok['kod'].tolist())
tiltando_tavollet_kodok = [kod for kod in ossz_tavollet_kodok if kod not in ['HPN']]


#Kiosztandó feldatok egyedi azonosítójának létrehozása
df_kiosztando_feladat['datum_dt'] = pd.to_datetime(df_kiosztando_feladat['datum'], format="%Y.%m.%d")
df_kiosztando_feladat['egyedi_kod'] = df_kiosztando_feladat['datum'] + "_" + df_kiosztando_feladat['forda']
df_kiosztando_feladat = df_kiosztando_feladat.sort_values('datum_dt')

# Alap bontás (időrendben)
fordak_temp = (
    df_kiosztando_feladat
    .groupby('datum', sort=False)['egyedi_kod']
    .apply(list)
    .to_dict()
)


# Kulcsok számozása index_vezenyles_kezdete-től indulva
fordak_napi_bontasban = {}
for idx, (datum, fordak) in enumerate(fordak_temp.items(), start=index_vezenyles_kezdete):
    fordak_napi_bontasban[idx] = fordak

# Előző hónap vezénylésének betöltése
df_elozo_honap = pd.read_csv("inputs/GK/vezenylesek/202601vezenyles.csv", sep=";", dtype=str,keep_default_na=False, encoding="cp1250")

elozo_honap_vezenyles = {}
for index, row in df_elozo_honap.iterrows():
    vezenyles = {}
    sztsz = int(row["sztsz"])
    for datum in df_elozo_honap.columns[1:]:
        vezenyles[datum] = row[datum]

    elozo_honap_vezenyles[sztsz] = vezenyles

for sztsz in nevsor_betoltesre:
    if sztsz not in elozo_honap_vezenyles.keys():
        vezenyles = {}
        for day in range(index_elozo_kezdete, index_vezenyles_vege + 1):
            datum = map_index_datum[day]
            vezenyles[datum] = "HPN"
        elozo_honap_vezenyles[sztsz] = vezenyles



#Függvény a heti munkaidő létrehozásához:

def get_elozo_honap_kod(df, sztsz, datum):
    sor = df.loc[df['sztsz'] == sztsz, datum]
    if not sor.empty:
        return sor.values[0]
    return None

def get_df_ertek(df, keresendo_oszlop, keresendo_ertek, vissza_oszlop):
    """
    df: a DataFrame
    keresendo_oszlop: melyik oszlopban keresünk (pl. 'sztsz')
    keresendo_ertek: mit keresünk (pl. 87123456)
    vissza_oszlop: melyik oszlopból kérjük az értéket
    """
    sor = df.loc[df[keresendo_oszlop] == keresendo_ertek, vissza_oszlop]
    if not sor.empty:
        return sor.values[0]
    return None


szukseges_fordak = []
for index, row in df_elozo_honap.iterrows():
    sztsz = int(row['sztsz'])
    for datum in df_elozo_honap.columns[1:]:
        kod = row[datum]
        if kod not in ossz_tavollet_kodok:
            szukseges_fordak.append(f"{datum}_{kod}")

vezenyelt_fordak = []
for index, row in df_kiosztando_feladat.iterrows():
    szukseges_fordak.append(row['egyedi_kod'])
    vezenyelt_fordak.append(row['egyedi_kod'])


df_forda_adatok = pd.read_csv("inputs/forda_adatok_osszes_202602.csv", sep=";", dtype=str,keep_default_na=False, encoding="cp1250")
df_forda_adatok['egyedi_kod'] = df_forda_adatok['datum'] + "_" + df_forda_adatok['forda']


forda = {}
for index, row in df_forda_adatok.iterrows():
    if row['egyedi_kod'] in szukseges_fordak:
        forda_obj = Forda(row['datum'], row['forda'], row['forda_nev'], row['kezdes'], row['vegzes'], row['munkaido'], row['felett_50km'], row['jel_ido'], row['vez_ido'], row['npih'])
        forda[row['egyedi_kod']] = forda_obj


# A vezénylés ritmusok betöltése csv fájlból egy Panda DataFrame-be
# DataFrame-ből a ritmus hosszától függően létrehozza az egyes Ritmus egyedeket
# Ritmusok gyűjtése a ritmusok[] tömbben

df_ritmusok = pd.read_csv("inputs/GK/ritmus202602.csv", sep=";", dtype=str,keep_default_na=False, encoding="utf-8")

ritmusok = []
ritmus_id = 1
for _, row in df_ritmusok.iterrows():
    id = ritmus_id
    ritmus_id += 1
    abv_temp = row["sztsz"]
    rendszam = row["rendszam"]
    tol = row["tol"]
    tol_date = pd.to_datetime(tol, format="%Y.%m.%d")
    ig = row["ig"]
    ig_date = pd.to_datetime(ig, format="%Y.%m.%d")

    ritmus = {}
    nap_index = 1

    while str(nap_index) in row and pd.notna(row[str(nap_index)]) and row[str(nap_index)].strip() != "":
        ritmus[nap_index] = [str(row[str(nap_index)])]
        nap_index += 1

    hossz = nap_index - 1

    r = Ritmus(id, abv_temp, rendszam, tol_date, ig_date, hossz, ritmus)
    ritmusok.append(r)



# Segédmátrix létrehozása a napi pihenőidő vizsgálathoz
def forda_kod_atalakitas(kod: str) -> str:
    """
    Pl: '310031E1' -> '1003-1-E'
    """
    # bemenet ellenőrzés
    if len(kod) < 7:
        raise ValueError(f"Hibás forda kód: {kod}")

    forda_szam = int(kod[1:5])        # '003' -> 3    # -> 1003
    muszak = kod[-1]                 # '1'
    sofor = kod[-2]                  # 'E'

    return f"{forda_szam}-{muszak}-{sofor}"

forda_nevek_opt = []
for index, row in df_kiosztando_feladat.iterrows():
    nev = forda_kod_atalakitas(row['forda'])
    if nev not in forda_nevek_opt:
        forda_nevek_opt.append(nev)

df_sztsz_forda_pont = pd.read_csv("inputs/GK/veacs/sztsz_forda_pont202602UJ.csv", sep=";", dtype=str,keep_default_na=False, encoding="cp1250")

# SZTSZ lista + index
sztsz_lista = df_sztsz_forda_pont["sztsz"].astype(int).tolist()
sztsz_index = {sztsz: i for i, sztsz in enumerate(sztsz_lista)}

# Forda név → oszlop index
forda_index = {nev: j for j, nev in enumerate(forda_nevek_opt)}

# 0 = nem tudja (alapértelmezett)
matrix_pontozo = np.zeros(
    (len(sztsz_lista), len(forda_nevek_opt)),
    dtype=np.int8
)

# Mátrix feltöltése csv-ből:
for _, sor in df_sztsz_forda_pont.iterrows():

    sztsz = int(sor["sztsz"])
    i = sztsz_index[sztsz]

    for forda_nev in forda_nevek_opt:
        if forda_nev in sor:
            ertek = sor[forda_nev]
            if ertek != "":
                matrix_pontozo[i, forda_index[forda_nev]] = int(ertek)

def forda_pont(sztsz: int, forda_nev: str) -> int:
    return matrix_pontozo[sztsz_index[sztsz],forda_index[forda_nev]]

forda_sztsz_sorrend = {}

for forda_nev in forda_nevek_opt:
    jeloltek = []

    for sztsz in sztsz_lista:
        pont = forda_pont(sztsz, forda_nev)
        if pont > 0 and sztsz in nevsor_betoltesre:  # 0 = nem tudja, kihagyjuk
            jeloltek.append((pont, sztsz))

    # Rendezés pontszám szerint: 1 (legjobb) → 5 (legrosszabb)
    jeloltek.sort(key=lambda x: x[0])

    # Csak az sztsz-ek maradnak, sorrend megtartva
    forda_sztsz_sorrend[forda_nev] = [sztsz for _, sztsz in jeloltek]


# ---------------------- NAPI PIHENŐODŐ SEGÉD MÁTRIX-------------------------------------

negy_kezes_fordak = [] #Ahol M betű van a fordanévben. E:első ,M: második sofőr
for index, row in df_forda_adatok.iterrows():
    forda_nev = row["forda"]
    if "M" in forda_nev and forda_nev not in negy_kezes_fordak:
        negy_kezes_fordak.append(forda_nev)
        forda_nev = forda_nev.replace("M", "E")
        negy_kezes_fordak.append(forda_nev)


seged_tavollet = []
for nap in range(1, honap_hossz + 1):
    datum = date(vezenyelt_ev, vezenyelt_honap, nap)
    datum_str = datum.strftime("%Y.%m.%d")
    for tav in ossz_tavollet_kodok:
        kod = datum_str + "_" + tav
        seged_tavollet.append(kod)
seged_fordak = []
for index, row in df_kiosztando_feladat.iterrows():
    seged_fordak.append(row['egyedi_kod'])

seged_lista = seged_fordak + seged_tavollet

allapotok_per_nap = {}

for kod in seged_lista:
    datum_str, _ = kod.split("_")
    if datum_str not in allapotok_per_nap:
        allapotok_per_nap[datum_str] = []
    allapotok_per_nap[datum_str].append(kod)

n = len(seged_lista)
matrix = np.zeros((n, n), dtype=np.int8)

# gyors index lookup
index_map = {kod: i for i, kod in enumerate(seged_lista)}

for datum_str, akt_lista in allapotok_per_nap.items():

    day_1 = datetime.strptime(datum_str, "%Y.%m.%d")
    day_2 = day_1 + timedelta(days=1)
    day_2_str = day_2.strftime("%Y.%m.%d")

    if day_2_str not in allapotok_per_nap:
        continue   # nincs következő nap → skip

    next_lista = allapotok_per_nap[day_2_str]

    for adott in akt_lista:
        adott_idx = index_map[adott]
        kod_1 = adott.split("_")[1]
        day_1_vegzes = None
        day_1_forda = False
        day_1_tav = False

        if kod_1 in ossz_tavollet_kodok:
            day_1_tav = True
        else:  # Fordafeladat
            day_1_forda = True
            forda_1 = forda[adott]
            forda_1_kezdes = day_1 + timedelta(minutes=forda_1.kezdes)
            day_1_vegzes = forda_1_kezdes + timedelta(minutes=forda_1.jel_ido)


        for kov in next_lista:
            kov_idx = index_map[kov]
            kod_2 = kov.split("_")[1]
            day_2_kezdes = None
            day_2_tav = False
            day_2_forda = False

            if kod_2 in ossz_tavollet_kodok:
                day_2_tav = True
            else: #Fordafeladat
                day_2_forda = True
                forda_2 = forda[kov]
                day_2_kezdes = day_2 + timedelta(minutes=forda_2.kezdes)

                #pihenoido = day_2_kezdes - day_1_vegzes
                #pihenoido_oraban = pihenoido.total_seconds() / 3600


            # -------------- Ellenőrzés ------------------------
            # 1. Távollét + Távollét
            # 2. Távollét + Forda
            # 3. Forda + Távollét
            # 4. Forda + Forda
            #   4.1 4-kezes forda
            #   4.2 Szimpla forda

            if day_1_tav and day_2_tav:
                matrix[adott_idx, kov_idx] = 1
            elif day_1_tav and day_2_forda:
                matrix[adott_idx, kov_idx] = 1
            elif day_1_forda and day_2_tav:
                matrix[adott_idx, kov_idx] = 1
            elif day_1_forda and day_2_forda:
                pihenoido = day_2_kezdes - day_1_vegzes
                pihenoido_oraban = pihenoido.total_seconds() / 3600
                # 4-kezes forda esetén
                if kod_1 in negy_kezes_fordak:
                    if pihenoido_oraban >= 9:
                        matrix[adott_idx, kov_idx] = 1
                    else:
                        matrix[adott_idx, kov_idx] = -1
                # Szimpla forda esetén
                else:
                    # HA 50km alatti és NINCS 3 NPIH -> 11 óra pihenő
                    if forda_1.felett_50km == 0 and forda_1.npih == 0:
                        if pihenoido_oraban >= 11:
                            matrix[adott_idx, kov_idx] = 1
                        else:
                            matrix[adott_idx, kov_idx] = -1
                    # HA 50km alatti és VAN 3 NPIH -> 9 óra pihenő
                    elif forda_1.felett_50km == 0 and forda_1.npih != 0:
                        if pihenoido_oraban >= 9:
                            matrix[adott_idx, kov_idx] = 1
                        else:
                            matrix[adott_idx, kov_idx] = -1
                    # HA 50km feletti -> 9 óra elég (MAX 3x ez későbbi körben kerül beállításra)
                    elif forda_1.felett_50km == 1 and forda_1.npih != 0:
                        if pihenoido_oraban >= 9:
                            matrix[adott_idx, kov_idx] = 1
                        else:
                            matrix[adott_idx, kov_idx] = -1
                    elif forda_1.felett_50km == 1 and forda_1.npih == 0:
                        if pihenoido_oraban >= 11:
                            matrix[adott_idx, kov_idx] = 1
                        elif 9 <= pihenoido_oraban < 11:
                            matrix[adott_idx, kov_idx] = 2
                        else:
                            matrix[adott_idx, kov_idx] = -1
                    else:
                        print(adott, "NEM ESETT SEHOVA")
            else:
                continue

df_napi_PIH = pd.DataFrame(matrix, index=seged_lista, columns=seged_lista)


hu_holidays = holidays.Hungary(years=vezenyelt_ev)

UNNEPNAPOK = {
    d for d in hu_holidays
    if d.month == vezenyelt_honap
}

































