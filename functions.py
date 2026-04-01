import copy
import math
from read import *
from datetime import datetime, date, timedelta
from collections import defaultdict
import csv
from classes import OperationLogger
from itertools import combinations
import config


logger = OperationLogger()
summary_logger = OperationLogger()
logger.data = []
logger._muvelet = 0
logger._strategia = 0

def munkaido_szamitas(kethavi_vezenyles, sztsz):

    havi_munkaido = 0
    autobuszvezeto = abv[sztsz]

    for datum, kod in kethavi_vezenyles.items():

        if not vezenyelt_idoszak(datum):
            continue

        if kod in ossz_tavollet_kodok:
            if kod in ["FSZM", "FSZD", "B", "HHT", "MVK"]:
                havi_munkaido += autobuszvezeto.munkaido
            elif kod in ["OKT", "TART", "GKI"]:
                havi_munkaido += 8
            elif kod == "ORV":
                havi_munkaido += 4
            # HPN, PIH, HB → 0 perc

        elif kod in szukseges_fordak:
            havi_munkaido += (forda[kod].munkaido / 60)

    ossz_ora = round(havi_munkaido, 2)

    return ossz_ora
def log_sor(fazis, strategia, strategia_id, modszer, modszer_id, probalkozas, feladat, from_sztsz, to_sztsz, siker ):
    sor = {}
    sor["fazis"] = fazis
    sor["strategia"] = strategia
    sor["strategia_id"] = strategia_id
    sor["modszer"] = modszer
    sor["modszer_id"] = modszer_id
    sor["probalkozas"] = probalkozas
    sor["kod"] = feladat
    sor["from"] = from_sztsz
    sor["to"] = to_sztsz
    sor["siker"] = siker

    return sor

def log_summary_sor(fazis, id, modszer, probalkozas, siker, feladat, melyseg, eltolas, hibaszam ):
    sor = {}
    sor["fazis"] = fazis
    sor["modszer"] = modszer
    sor["probalkozas"] = probalkozas
    sor["kod"] = feladat
    sor["siker"] = siker
    sor["melyseg"] = melyseg
    sor["eltolas"] = eltolas
    sor["hibaszam"] = hibaszam
    sor["id"] = id

    return sor
def guritas(ev, honap, ritmusok):

    elso_nap, honap_hossz = calendar.monthrange(ev, honap)

    #Panda dataframe létrehozása a vezénylés ritmusára
    #Fejlec szovegek
    fejlec = []
    fejlec.append("sztsz")
    for nap_szam in range(1, honap_hossz+1):
        datum = date(ev, honap, nap_szam)
        fejlec.append(datum.strftime("%Y.%m.%d"))

    #Adatok összeszedése a dataframbe soronként
    data = []
    data_2 = []

    for r in ritmusok:
        sztsz = r.abv
        sor = [sztsz]
        sor_alap = [sztsz] + ([pd.NA] * honap_hossz)
        data_2.append(sor_alap)

        for nap in range(1, honap_hossz+1):
            vizsgalt_nap = date(ev, honap, nap)
            kezdo_nap = r.tol.date()
            ido_kulonbseg = vizsgalt_nap - kezdo_nap
            eltelt_nap = ido_kulonbseg.days + 1 # +1 kell a korrekció miatt

            kulcs = eltelt_nap % r.hossz
            if (kulcs == 0):
                kulcs = r.hossz

            sor = sor + r.ritmus[kulcs]


        data.append(sor)

    # DataFrame létrehozása a teljes listából és az oszlopnevekből
    df_guritas = pd.DataFrame(data, columns=fejlec)
    df_vezenyles_alap = pd.DataFrame(data_2, columns=fejlec)

    return df_guritas, df_vezenyles_alap

def str_to_date(s: str) -> date:
    return datetime.strptime(s, "%Y.%m.%d").date()

def date_to_str(d: date) -> str:
    return d.strftime("%Y.%m.%d")
#----------------------- CP-SAT ellenőrzők! -------------------------------------------
def check_heti_munkaido(vezenyles_2havi):

    het_szamlalo = 1
    het_ellenorzo = []
    heti_ido_osszesen = 0

    #Elzo hónap darab hetének az adatai
    if elso_nap != 0:
        #elozo_honap egy dict lesz mint a vezenyles
        for day in range(index_heti_ellenorzeshez, index_elozo_vege + 1):
            datum_str = map_index_datum[day]
            datum_date = str_to_date(datum_str)
            kod = vezenyles_2havi[datum_date]
            if kod in ["OKT", "TART", "GKI"]:
                heti_ido_osszesen += 480
            elif kod == "ORV":
                heti_ido_osszesen += 240
            elif kod in szukseges_fordak:
                heti_ido_osszesen += forda[kod].munkaido

    for day in range(index_vezenyles_kezdete, index_vezenyles_vege + 1):
        datum_str = map_index_datum[day]
        datum_date = str_to_date(datum_str)
        kod = vezenyles_2havi[datum_date]

        if kod in szukseges_fordak:
            heti_ido_osszesen += forda[kod].munkaido
        elif kod in ["OKT", "TART", "GKI"]:
            heti_ido_osszesen += 480
        elif kod == "ORV":
            heti_ido_osszesen += 240

        nap_tipus = datum_date.weekday()

        if nap_tipus == 6  or day == index_vezenyles_vege:
            if heti_ido_osszesen > 3600:
                #Ha van túllépés akkor 1 amúgy 0
                het_ellenorzo.append(1)
            else:
                het_ellenorzo.append(0)

            heti_ido_osszesen = 0

    ellenorzes = sum(het_ellenorzo)

    if ellenorzes == 0:
        return True
    else:
        return False

def check_napi_PIH(vezenyles_2havi): #KÉSZ
    for day in range(index_vezenyles_kezdete, index_vezenyles_vege):
        datum_1 = str_to_date(map_index_datum[day])
        datum_2 = str_to_date(map_index_datum[day + 1])
        if vezenyles_2havi[datum_1] in ossz_tavollet_kodok:
            vezenyles1 = date_to_str(datum_1) + "_" + vezenyles_2havi[datum_1]
        else:
            vezenyles1 = vezenyles_2havi[datum_1]

        if vezenyles_2havi[datum_2] in ossz_tavollet_kodok:
            vezenyles2 = date_to_str(datum_2) + "_" + vezenyles_2havi[datum_2]
        else:
            vezenyles2 = vezenyles_2havi[datum_2]

        adott_index = index_map[vezenyles1]
        kov_index = index_map[vezenyles2]

        ertek = int(matrix[adott_index, kov_index])
        if ertek == -1:
            return False
    else:
        return True

def check_szabad_hetvege(vezenyles_2havi): #KÉSZ
    szamlalo = 0

    for datum, kod in vezenyles_2havi.items():
        start = date(vezenyelt_ev, vezenyelt_honap, 1)
        if datum >= start and datum < date(vezenyelt_ev, vezenyelt_honap, honap_hossz):
            ma = datum
            masnap = datum + timedelta(days=1)
            nap_tipus_1 = ma.weekday()

            if (nap_tipus_1 in [5, 6]
                and vezenyles_2havi[ma] in ["HPN", "PIH", "FSZD", "FSZM", "B", "HB"]
                and vezenyles_2havi[masnap] in ["HPN", "PIH", "FSZD", "FSZM", "B", "HB"]):
                szamlalo += 1

    if szamlalo == 0:
        return False
    else:
        return True

def check_MIN_pihenonapok(vezenyles_2havi): #KÉSZ
    pihenonapok = 0

    for datum, kod in vezenyles_2havi.items():
        start = date(vezenyelt_ev, vezenyelt_honap, 1)
        if datum >= start and datum <= date(vezenyelt_ev, vezenyelt_honap, honap_hossz):
            if kod in ["HPN", "PIH", "B", "HB"]:
                pihenonapok += 1

    if pihenonapok < int(hetvegek_szama):
        return False
    else:
        return True

def check_max_6_nap_munka(vezenyles_2havi):
    """
    True → megfelel
    False → sérti (van 7 egymást követő munkanap)
    """

    SZABADNAP_KODOK = ["HPN", "PIH", "B", "HB", "FSZD", "FSZM", "HHT"]

    # napok sorrendbe rakása
    napok = sorted(vezenyles_2havi.keys())

    munkanap_counter = 0

    for datum in napok:
        if vezenyelt_idoszak(datum):
            kod = vezenyles_2havi[datum]

            if kod in vezenyelt_fordak or kod in ["OKT", "GKI", "ORV"]:
                munkanap_counter += 1
                if munkanap_counter > 6:
                    return False
            else:
                munkanap_counter = 0


    return True
def check_havi_MAX_munkaido(vezenyles_2havi, sztsz):
    munkaido = 0
    sztsz_munkaido = abv[sztsz].munkaido_percben
    for datum, egyedi_kod in vezenyles_2havi.items():
        if datum >= date(vezenyelt_ev, vezenyelt_honap, 1) and datum <= date(vezenyelt_ev, vezenyelt_honap, honap_hossz):
            if egyedi_kod in ossz_tavollet_kodok:
                if egyedi_kod in ["FSZM", "FSZD", "B" , "HHT", "MVK"]:
                    munkaido += sztsz_munkaido
                elif egyedi_kod in ["HB"]:
                    munkaido += 0
                elif egyedi_kod in ["OKT", "TART", "GKI"]:
                    munkaido += 480 # 8 óra / 480 prc
                elif egyedi_kod in ["ORV"]:
                    munkaido += 240 # 4 óra / 240 perc
                elif egyedi_kod in ["PIH", "HPN"]:
                    munkaido += 0 # 0 óra
            elif egyedi_kod in szukseges_fordak:
                munkaido += forda[egyedi_kod].munkaido

    if munkaido > havi_max_munkaido_percben[sztsz]:
        return False
    else:
        return True

def tudja_e_feladat(vezenyles_2havi, sztsz):

    for datum, kod in vezenyles_2havi.items():
        if vezenyelt_idoszak(datum) and kod in vezenyelt_fordak:
            ford = forda_kod_atalakitas(kod.split("_")[1])
            ertek = int(forda_pont(sztsz, ford))
            if ertek < 1:
                return False

    return True

def elso_fazis_ellenorzesek(vezenyles_2havi, sztsz):

    if (
        check_max_6_nap_munka(vezenyles_2havi) and
        check_heti_munkaido(vezenyles_2havi) and
        check_napi_PIH(vezenyles_2havi) and
        check_szabad_hetvege(vezenyles_2havi) and
        check_MIN_pihenonapok(vezenyles_2havi) and
        tudja_e_feladat(vezenyles_2havi, sztsz) and
        check_havi_MAX_munkaido(vezenyles_2havi, sztsz)
    ):
        return True
    else:
        return False

# -------------------- Heti pihenődiő ellenőrzése ----------------------------------
# Ezek a kódok számítanak heti pihenőnek (HPN, PIH, FSZD, FSZM, B, HB)
HETI_PIHENO_KODOK = {"HPN", "PIH", "FSZD", "FSZM", "B", "HB"}

def osszefuzott_2havi_vezenyles(sztsz, elozo_honap_vezenyles, CP_vezenyles):
    """
    Egy sofőrre (sztsz) elkészíti az egybefüggő naptárat:
    dict[date] -> kod
    """
    ideiglenes = {}

    # Előző hónap napjai
    if sztsz in elozo_honap_vezenyles.keys():
        for datum_str, kod in elozo_honap_vezenyles[sztsz].items():
            if isinstance(datum_str, str):
                datum = str_to_date(datum_str)
            elif isinstance(datum_str, date):
                datum = datum_str
            else:
                raise TypeError(f"Ismeretlen dátum típus: {type(datum_str)}")

            ideiglenes[datum] = kod

    # Aktuális hónap (CP_vezenyles) napjai
    if sztsz in CP_vezenyles.keys():
        for datum_str, kod in CP_vezenyles[sztsz].items():
            if isinstance(datum_str, str):
                datum = str_to_date(datum_str)
            elif isinstance(datum_str, date):
                datum = datum_str
            else:
                raise TypeError(f"Ismeretlen dátum típus: {type(datum_str)}")

            ideiglenes[datum] = kod

    if not ideiglenes:
        return {}

    # Biztosítjuk, hogy ne legyen lyuk a napok között
    osszes_datum = sorted(ideiglenes.keys())
    elso_nap = osszes_datum[0]
    utolso_nap = osszes_datum[-1]

    osszefuzott = {}
    nap = elso_nap
    while nap <= utolso_nap:
        if nap in ideiglenes:
            osszefuzott[nap] = ideiglenes[nap]
        else:
            # Ha valahol lyuk lenne, alapból HPN-nek vesszük (vagy amit szeretnél)
            osszefuzott[nap] = "HPN"
        nap += timedelta(days=1)

    return osszefuzott

'''def piheno_blokkok_keresese(osszefuzott_2havi_vezenyles):
    """
    Bemenet: dict[date] -> kod
    Kimenet: lista [(kezdet, veg)] piheno blokkokra.
    """
    napok = sorted(osszefuzott_2havi_vezenyles.keys())
    blokkok = []
    blokban_vagyunk = False
    kezdet = None

    for nap in napok:
        kod = osszefuzott_2havi_vezenyles[nap]
        piheno_e = kod in HETI_PIHENO_KODOK

        if piheno_e:
            if not blokban_vagyunk:
                blokban_vagyunk = True
                kezdet = nap
            veg = nap
        else:
            if blokban_vagyunk:
                blokkok.append((kezdet, veg))
                blokban_vagyunk = False

    if blokban_vagyunk:
        blokkok.append((kezdet, veg))

    return blokkok

def heti_piheno_minositese(piheno_blokkok):
    """
    Kimenet: lista dict-ekkel:
      {
        "kezdet": date,
        "veg": date,
        "napok_szama": int,
        "tipus": "rendes" vagy "csokkentett"
      }
    """
    eredmeny = []

    for kezdet, veg in piheno_blokkok:
        napok_szama = (veg - kezdet).days + 1
        if napok_szama == 1:
            tipus = "csokkentett"
        else:
            tipus = "rendes"
        eredmeny.append({
            "kezdet": kezdet,
            "veg": veg,
            "napok_szama": napok_szama,
            "tipus": tipus
        })

    return eredmeny'''

def elso_hetfo(osszefuzott_2havi_vezenyles):
    napok = sorted(osszefuzott_2havi_vezenyles.keys())
    elso_hetfo = None
    for nap in napok:
        if nap.weekday() == 0:
            return nap

    return None

def hetek_meghatarozasa(osszefuzott_2havi_vezenyles):
    hetfo_kezdet = elso_hetfo(osszefuzott_2havi_vezenyles)
    napok = sorted(osszefuzott_2havi_vezenyles.keys())
    utolso_nap = napok[-1]
    elso_nap = hetfo_kezdet
    hetek = []
    het_kezdete = hetfo_kezdet

    while het_kezdete <= utolso_nap:
        het_vege = het_kezdete + timedelta(days=6)
        if het_vege <= utolso_nap:
            # csak olyan hetet veszünk fel, amely legalább 1 napot érint a vizsgált tartományban
            if het_vege >= elso_nap:
                hetek.append((het_kezdete, het_vege))


        het_kezdete = het_kezdete + timedelta(days=7)

    return hetek

def check_2Havi_heti_PIH_VISSZAPOTLAS(osszefuzott_2havi_vezenyles):
    kezdo_datum = elso_hetfo(osszefuzott_2havi_vezenyles)
    hetek = hetek_meghatarozasa(osszefuzott_2havi_vezenyles)
    heti_PIH = [0] * (len(hetek) + 1)

    szamlalo = 0
    for kezd, veg in hetek:
        datum = kezd
        pih_45 = 0
        szombat_vasarnap = False
        while datum < veg:
            if (osszefuzott_2havi_vezenyles[datum] in HETI_PIHENO_KODOK
                    and osszefuzott_2havi_vezenyles[datum + timedelta(days=1)] in HETI_PIHENO_KODOK):
                pih_45 += 1
                if datum.weekday() == 5:
                    szombat_vasarnap = True

            datum = datum + timedelta(days=1)

        vasarnap = veg
        hetfo = veg + timedelta(days=1)
        kedd = veg + timedelta(days=2)

        vas_es_hetfo = ( vasarnap in osszefuzott_2havi_vezenyles.keys()
                         and hetfo in osszefuzott_2havi_vezenyles.keys()
                         and osszefuzott_2havi_vezenyles[vasarnap] in HETI_PIHENO_KODOK
                         and osszefuzott_2havi_vezenyles[hetfo] in HETI_PIHENO_KODOK
            )
        hetfo_es_kedd = ( hetfo in osszefuzott_2havi_vezenyles.keys()
                         and kedd in osszefuzott_2havi_vezenyles.keys()
                         and osszefuzott_2havi_vezenyles[hetfo] in HETI_PIHENO_KODOK
                         and osszefuzott_2havi_vezenyles[kedd] in HETI_PIHENO_KODOK
            )

        heti_PIH[szamlalo] += pih_45
        if vas_es_hetfo:
            if pih_45 == 0 and hetfo_es_kedd:
                heti_PIH[szamlalo] += 1
                heti_PIH[szamlalo + 1] -= 1
            elif pih_45 == 0 and not hetfo_es_kedd:
                heti_PIH[szamlalo] += 1
            elif pih_45 == 1 and szombat_vasarnap and not hetfo_es_kedd:
                heti_PIH[szamlalo] += 1
            elif pih_45 == 1 and szombat_vasarnap and hetfo_es_kedd:
                heti_PIH[szamlalo] += 1
            elif pih_45 == 1 and not szombat_vasarnap:
                heti_PIH[szamlalo + 1] += 1
            elif pih_45 == 2 and szombat_vasarnap and hetfo_es_kedd:
                pih_45 += 0
            elif pih_45 == 2 and szombat_vasarnap and not hetfo_es_kedd:
                pih_45 += 0
            elif pih_45 == 2 and not szombat_vasarnap:
                heti_PIH[szamlalo + 1] += 1
            elif pih_45 > 2 and szombat_vasarnap:
                heti_PIH[szamlalo + 1] += 1
                heti_PIH[szamlalo] -= 1
            elif pih_45 > 2 and not szombat_vasarnap:
                heti_PIH[szamlalo + 1] += 1


        szamlalo += 1

    heti_PIH.pop()

    kezdes = date(vezenyelt_ev, vezenyelt_honap, 1)
    szamolo = 0
    kezdo_het = 0
    for kezd, veg in hetek:
        if kezd <= kezdes and veg >= kezdes:
            kezdo_het = szamolo
        szamolo += 1


    hiba_1 = False
    hiba_2 = False

    vissza_1 = True
    vissza_2 = True
    for i in range(kezdo_het, len(heti_PIH) - 1):
        if heti_PIH[i] == 0 and heti_PIH[i + 1] == 0:
            hiba_1 = True

        if heti_PIH[i] == 0 and heti_PIH[i + 1] < 2:
            vissza_1 = False


    for i in range(kezdo_het - 2, len(heti_PIH) - 2):
        kov_2_het = heti_PIH[i+1] + heti_PIH[i+2]
        if (heti_PIH[i] == 0 and kov_2_het < 3):
            vissza_2 = False

    if (not vissza_1 and not vissza_2):
        hiba_2 = True

    if hiba_2:
        return False
    else:
        return True

def check_2Havi_heti_PIH_CSOKKENTETT(osszefuzott_2havi_vezenyles):
    kezdo_datum = elso_hetfo(osszefuzott_2havi_vezenyles)
    hetek = hetek_meghatarozasa(osszefuzott_2havi_vezenyles)
    heti_PIH = [0] * (len(hetek) + 1)

    szamlalo = 0
    for kezd, veg in hetek:
        datum = kezd
        pih_45 = 0
        szombat_vasarnap = False
        while datum < veg:
            if (osszefuzott_2havi_vezenyles[datum] in HETI_PIHENO_KODOK
                    and osszefuzott_2havi_vezenyles[datum + timedelta(days=1)] in HETI_PIHENO_KODOK):
                pih_45 += 1
                if datum.weekday() == 5:
                    szombat_vasarnap = True

            datum = datum + timedelta(days=1)

        vasarnap = veg
        hetfo = veg + timedelta(days=1)
        kedd = veg + timedelta(days=2)

        vas_es_hetfo = ( vasarnap in osszefuzott_2havi_vezenyles.keys()
                         and hetfo in osszefuzott_2havi_vezenyles.keys()
                         and osszefuzott_2havi_vezenyles[vasarnap] in HETI_PIHENO_KODOK
                         and osszefuzott_2havi_vezenyles[hetfo] in HETI_PIHENO_KODOK
            )
        hetfo_es_kedd = ( hetfo in osszefuzott_2havi_vezenyles.keys()
                         and kedd in osszefuzott_2havi_vezenyles.keys()
                         and osszefuzott_2havi_vezenyles[hetfo] in HETI_PIHENO_KODOK
                         and osszefuzott_2havi_vezenyles[kedd] in HETI_PIHENO_KODOK
            )

        heti_PIH[szamlalo] += pih_45
        if vas_es_hetfo:
            if pih_45 == 0 and hetfo_es_kedd:
                heti_PIH[szamlalo] += 1
                heti_PIH[szamlalo + 1] -= 1
            elif pih_45 == 0 and not hetfo_es_kedd:
                heti_PIH[szamlalo] += 1
            elif pih_45 == 1 and szombat_vasarnap and not hetfo_es_kedd:
                heti_PIH[szamlalo] += 1
            elif pih_45 == 1 and szombat_vasarnap and hetfo_es_kedd:
                heti_PIH[szamlalo] += 1
            elif pih_45 == 1 and not szombat_vasarnap:
                heti_PIH[szamlalo + 1] += 1
            elif pih_45 == 2 and szombat_vasarnap and hetfo_es_kedd:
                pih_45 += 0
            elif pih_45 == 2 and szombat_vasarnap and not hetfo_es_kedd:
                pih_45 += 0
            elif pih_45 == 2 and not szombat_vasarnap:
                heti_PIH[szamlalo + 1] += 1
            elif pih_45 > 2 and szombat_vasarnap:
                heti_PIH[szamlalo + 1] += 1
                heti_PIH[szamlalo] -= 1
            elif pih_45 > 2 and not szombat_vasarnap:
                heti_PIH[szamlalo + 1] += 1


        szamlalo += 1

    heti_PIH.pop()

    kezdes = date(vezenyelt_ev, vezenyelt_honap, 1)
    szamolo = 0
    kezdo_het = 0
    for kezd, veg in hetek:
        if kezd <= kezdes and veg >= kezdes:
            kezdo_het = szamolo
        szamolo += 1


    hiba_1 = False
    hiba_2 = False

    vissza_1 = True
    vissza_2 = True
    for i in range(kezdo_het, len(heti_PIH) - 1):
        if heti_PIH[i] == 0 and heti_PIH[i + 1] == 0:
            hiba_1 = True

        if heti_PIH[i] == 0 and heti_PIH[i + 1] < 2:
            vissza_1 = False


    for i in range(kezdo_het - 2, len(heti_PIH) - 2):
        kov_2_het = heti_PIH[i+1] + heti_PIH[i+2]
        if (heti_PIH[i] == 0 and kov_2_het < 3):
            vissza_2 = False

    if (not vissza_1 and not vissza_2):
        hiba_2 = True

    if hiba_1:
        return False
    else:
        return True

def check_fszm_blokkok(vezenyles, sztsz):
    """
    Ellenőrzi, hogy minden FSZM-et tartalmazó pihenőblokk:
    - elég hosszú (>= FSZM_db + 2)
    - valódi pihenőhöz kapcsolódik (szombat+vasárnap VAGY ünnepnap)
    """

    piheno_blokkok = piheno_blokk_kereses(vezenyles)

    for blokk in piheno_blokkok:

        # FSZM-ek ebben a blokkban
        fszm_db = sum(1 for _, kod in blokk if kod == "FSZM")

        if fszm_db == 0:
            continue  # ezt a blokkot nem kell ellenőrizni

        # hosszfeltétel
        if len(blokk) < fszm_db + 2:
            return False

        # pihenőkapcsolat
        napok = [d for d, _ in blokk]

        van_valodi_hetvege = (
            any(d.weekday() == 5 for d in napok) and
            any(d.weekday() == 6 for d in napok)
        )

        van_unnepnap = any(d in UNNEPNAPOK for d in napok)

        if not (van_valodi_hetvege or van_unnepnap):
            return False

    return True
def check_max_3_csokkentett(osszefuzott_2havi_vezenyles):
    csokkentett_szamlalo = 0
    for datum, kod in osszefuzott_2havi_vezenyles.items():
        if date(vezenyelt_ev, vezenyelt_honap, 1) <= datum < date(vezenyelt_ev, vezenyelt_honap, honap_hossz):
            ma = datum
            holnap = datum + timedelta(days=1)
            ma_kod = None
            holnap_kod = None
            if kod in ossz_tavollet_kodok:
                ma_kod = date_to_str(ma) + "_" + kod
            else:
                ma_kod = kod

            if osszefuzott_2havi_vezenyles[holnap] in ossz_tavollet_kodok:
                holnap_kod = date_to_str(holnap) + "_" + osszefuzott_2havi_vezenyles[holnap]
            else:
                holnap_kod = osszefuzott_2havi_vezenyles[holnap]

            ma_idx = index_map[ma_kod]
            holnap_idx = index_map[holnap_kod]

            if matrix[ma_idx][holnap_idx] == 2:
                csokkentett_szamlalo +=1

            if osszefuzott_2havi_vezenyles[ma] in HETI_PIHENO_KODOK and osszefuzott_2havi_vezenyles[holnap] in HETI_PIHENO_KODOK:
                csokkentett_szamlalo = 0

            if csokkentett_szamlalo > 3:
                return False
                break

    return True

def chek_osszes(kethavi_vezenyles, sztsz):
    return (
        elso_fazis_ellenorzesek(kethavi_vezenyles, sztsz)
        and check_2Havi_heti_PIH_CSOKKENTETT(kethavi_vezenyles)
        and check_2Havi_heti_PIH_VISSZAPOTLAS(kethavi_vezenyles)
        and check_max_3_csokkentett(kethavi_vezenyles)
        and check_fszm_blokkok(kethavi_vezenyles, sztsz)
    )

def check_osszes_ember(vezenylesek):

    for sztsz, vezenyles in vezenylesek.items():
        if chek_osszes(vezenyles, sztsz) == False:
            return False
    return True


def normalizal(lista):
    return {
        str(x).strip().replace("\ufeff", "")
        for x in lista
    }
#--------------------------- Megoldás kereső funkciók------------------------

'''def tudja_e(sztsz, egyedi_kod, veacs_alkalmas_lista, forda_to_veacs):
    forda = egyedi_kod.split("_")[1]
    veacs = forda_to_veacs[forda]
    if sztsz in veacs_alkalmas_lista[veacs]:
        return True
    else:
        return False'''

'''def temp_vezenyles(eredeti_vezenyles, datum, uj_kod):
    new_vezenyles = copy.deepcopy(eredeti_vezenyles)
    new_vezenyles[datum] = uj_kod

    return new_vezenyles'''


'''def egyeni_pont(vezenyles, sztsz, fordas_nevsor, kivaltos_nevsor, ritmus_vezenyles):
    pontszam = 0
    elteresek = 0
    if sztsz in fordas_nevsor:
        for datum, egyeni_kod in vezenyles.items():
            if date(vezenyelt_ev, vezenyelt_honap, 1) <= datum <= date(vezenyelt_ev, vezenyelt_honap, honap_hossz):
                if egyeni_kod != ritmus_vezenyles[sztsz][datum]:

                    if egyeni_kod in szukseges_fordak:
                        forda = egyeni_kod.split("_")[1]
                        forda_nev = forda_kod_atalakitas(forda)

                        ertek = int(forda_pont(sztsz, forda_nev))
                        pontszam += ((ertek - 1) * 3)
                    elif egyeni_kod in ["HPN", "FSZM"]:
                        pontszam += 2

    else:
        for datum, egyeni_kod in vezenyles.items():
            if date(vezenyelt_ev, vezenyelt_honap, 1) <= datum <= date(vezenyelt_ev, vezenyelt_honap, honap_hossz):
                if egyeni_kod in ossz_tavollet_kodok:
                    pontszam += 0
                elif egyeni_kod in szukseges_fordak:
                    forda = egyeni_kod.split("_")[1]
                    forda_nev = forda_kod_atalakitas(forda)

                    ertek = int(forda_pont(sztsz, forda_nev))
                    pontszam += (ertek-1)

    return pontszam


def pontszam_ossszes(kethavi_vezenylesek, fordas_nevsor, kivaltos_nevsor, ritmus_vezenyles):
    total = 0
    for ember, vezenyles in kethavi_vezenylesek.items():
        pont = egyeni_pont(vezenyles, ember, fordas_nevsor, kivaltos_nevsor, ritmus_vezenyles)
        total += pont

    return(total)'''
#----------- CSERE ellenőrzések -------------------------#

def vezenyles_csere(osszes_vezenyles, datum, csere_lanc, strategia, st_id, feladat=None):
    uj_vezenylesek = copy.deepcopy(osszes_vezenyles)

    eredeti_kodok = {}
    for from_sztsz, _ in csere_lanc:
        if from_sztsz is not None:
            eredeti_kodok[from_sztsz] = osszes_vezenyles[from_sztsz][datum]
        else:
            if feladat is None:
                raise ValueError(
                    "from_sztsz=None esetén a feladat paraméter kötelező"
                )
            eredeti_kodok[None] = feladat

    # Csere alkalmazása
    for from_sztsz, to_sztsz in csere_lanc:
        uj_vezenylesek[to_sztsz][datum] = eredeti_kodok[from_sztsz]
        md_id = logger.uj_muvelet_id()
        sor = log_sor("feladat_elosztas", strategia, st_id, "vezenyles_csere", md_id, 1, eredeti_kodok[from_sztsz], from_sztsz, to_sztsz, 1)
        #logger.log(sor)

    return uj_vezenylesek


#------------------- Feladat szétosztás  a kiváltósok között blokkosítva --------------------------
def csoportosit_sztsz_szerint(leeso_forda):
    csoportok = defaultdict(list)

    for datum, kod, sztsz in leeso_forda:
        csoportok[sztsz].append((datum, kod))

    return csoportok


def bont_blokkokra(lista):
    """
    lista: [(datum, kod), ...]  -- dátum szerint rendezett!
    visszatér: [ [(datum,kod), ...], ... ]
    """
    if not lista:
        return []

    blokkok = []
    aktualis_blokk = [lista[0]]

    for i in range(1, len(lista)):
        elozo_datum = lista[i-1][0]
        aktualis_datum = lista[i][0]

        if aktualis_datum == elozo_datum + timedelta(days=1):
            aktualis_blokk.append(lista[i])
        else:
            blokkok.append(aktualis_blokk)
            aktualis_blokk = [lista[i]]

    blokkok.append(aktualis_blokk)
    return blokkok

def osszes_blokk(leeso_forda):
    csoportok = csoportosit_sztsz_szerint(leeso_forda)
    minden_blokk = []

    for sztsz, lista in csoportok.items():
        lista.sort(key=lambda x: x[0])  # biztonság kedvéért
        blokkok = bont_blokkokra(lista)

        for blokk in blokkok:
            minden_blokk.append({
                "eredeti_sztsz": sztsz,
                "napok": blokk  # [(datum, kod), ...]
            })

    return minden_blokk

def rendez_blokkok_meret_szerint(blokkok):
    return sorted(
        blokkok,
        key=lambda b: len(b["napok"]),
        reverse=True
    )

def blokkot_odaad(osszes_allapot, blokk, to_sztsz, log_id = None, probalkozas_id = None):
    """
    Megpróbálja a blokk összes napját egy kiváltósra tenni.
    Ha szabályos → új állapotot ad vissza.
    Ha nem → None.
    """
    #muvelet_id = logger.uj_muvelet_id()
    uj_allapot = copy.deepcopy(osszes_allapot)

    feladat_lista = [k for d, k in blokk["napok"]]
    feladat_str = " | ".join(feladat_lista)

    # Előellenőrzések
    for datum, kod in blokk["napok"]:

        # Az adott napon legyen HPN
        if uj_allapot[to_sztsz][datum] != "HPN":
            sor = log_sor("feladat_elosztas", "blokkos", 0, "blokkos", log_id, probalkozas_id, feladat_str, blokk["eredeti_sztsz"], to_sztsz, 0)
            logger.log(sor)
            return None

        # Forda alkalmasság
        forda = kod.split("_")[1]
        forda_nev = forda_kod_atalakitas(forda)
        ertek = forda_pont(to_sztsz, forda_nev)

        if ertek == 0:
            sor = log_sor("feladat_elosztas", "blokkos", 0, "blokkos", log_id, probalkozas_id, feladat_str,
                          blokk["eredeti_sztsz"], to_sztsz, 0)
            logger.log(sor)
            return None

    # Ideiglenes beillesztés
    for datum, kod in blokk["napok"]:
        uj_allapot[to_sztsz][datum] = kod

    # 4️⃣ Teljes szabályellenőrzés CSAK a kiváltósra
    v = uj_allapot[to_sztsz]

    if not (
        elso_fazis_ellenorzesek(v, to_sztsz)
        and check_2Havi_heti_PIH_CSOKKENTETT(v)
        and check_2Havi_heti_PIH_VISSZAPOTLAS(v)
        and check_max_3_csokkentett(v)
    ):
        sor = log_sor("feladat_elosztas", "blokkos", 0, "blokkos", log_id, probalkozas_id, feladat_str,
                      blokk["eredeti_sztsz"], to_sztsz, 0)
        logger.log(sor)
        #summary_sor = log_summary_sor("feladat_elosztas", log_id, "blokkos", probalkozas_id, 1, None, None, None)
        ##summary_logger.log(summary_sor)
        return None

    sor = log_sor("feladat_elosztas", "blokkos", 0, "blokkos", log_id, probalkozas_id, feladat_str,
                  blokk["eredeti_sztsz"], to_sztsz, 1)
    logger.log(sor)


    return uj_allapot

def forda_ertek_szerint(forda_nev, nevsor, vezenylesek):
    """
    visszaad egy dict-et:
    {ertek: [sztsz, sztsz, ...]}
    """
    from collections import defaultdict
    csoportok = defaultdict(list)

    for sztsz in nevsor:
        ertek = forda_pont(sztsz, forda_nev)
        csoportok[ertek].append(sztsz)

    for ertek, lista in csoportok.items():
        lista.sort(
            key=lambda sztsz: havi_munkaido_oraban[sztsz]
                              - munkaido_szamitas(vezenylesek[sztsz], sztsz),
            reverse=True  # nagyobb órahiány előrébb
        )

    return dict(sorted(csoportok.items()))

def probald_blokkot_valahova(osszes_allapot, blokk, kivaltos_nevsor):

    stat = config.STAT  # 👉 STAT ELÉRÉS

    kiosztott_kodok = []

    # --- blokk alapadatok ---
    kod0 = blokk["napok"][0][1]
    forda = kod0.split("_")[1]
    forda_nev = forda_kod_atalakitas(forda)

    blokk_meret = len(blokk["napok"])  # 👉 fontos stathoz

    # =========================================================
    # PRIORITÁSOS CSOPORTOSÍTÁS
    # =========================================================
    csoportok = forda_ertek_szerint(forda_nev, kivaltos_nevsor, osszes_allapot)

    for ertek, lista in csoportok.items():
        lista.sort(
            key=lambda sztsz: munkaido_szamitas(
                osszes_allapot[sztsz],
                sztsz
            )
        )

    log_id = logger.uj_muvelet_id()
    proba = 1

    csoportok[0] = []

    feladat_lista = [k for d, k in blokk["napok"]]
    feladat_str = " | ".join(feladat_lista)

    # =========================================================
    # BLOKKOS PRÓBÁK
    # =========================================================
    for ertek in sorted(csoportok.keys()):
        for kivaltos in csoportok[ertek]:

            stat.add_blokkos(False)  # 👉 MINDEN PRÓBA

            uj_allapot = blokkot_odaad(osszes_allapot, blokk, kivaltos, log_id, proba)

            if uj_allapot is not None:

                # 👉 STAT SIKER
                stat.add_blokkos(True, blokk_meret)

                for d, k in blokk["napok"]:
                    kiosztott_kodok.append(k)

                summary_sor = log_summary_sor(
                    "feladat_elosztas", log_id, "blokkos",
                    proba, 1, feladat_str, None, None, None
                )
                summary_logger.log(summary_sor)

                return uj_allapot, kiosztott_kodok

            proba += 1

    # 👉 STAT: ha ide jut → minden próbálkozás sikertelen volt
    # (nem kell külön hívni, mert már minden próbát számoltunk)

    summary_sor = log_summary_sor(
        "feladat_elosztas", log_id, "blokkos",
        proba, 0, feladat_str, None, None, None
    )
    summary_logger.log(summary_sor)

    # =========================================================
    # BLOKK BONTÁS
    # =========================================================
    if len(blokk["napok"]) > 1:

        kozep = len(blokk["napok"]) // 2

        bal = {
            "eredeti_sztsz": blokk["eredeti_sztsz"],
            "napok": blokk["napok"][:kozep]
        }

        jobb = {
            "eredeti_sztsz": blokk["eredeti_sztsz"],
            "napok": blokk["napok"][kozep:]
        }

        uj_allapot = copy.deepcopy(osszes_allapot)
        osszes_kiosztott = []

        for resz in (bal, jobb):
            uj_allapot, resz_kodok = probald_blokkot_valahova(
                uj_allapot, resz, kivaltos_nevsor
            )

            if uj_allapot is None:
                return None, []

            osszes_kiosztott.extend(resz_kodok)

        return uj_allapot, osszes_kiosztott

    # =========================================================
    # SEMMI NEM SIKERÜLT
    # =========================================================
    return osszes_allapot, []

def uj_maradek(elosztando, elosztott):
    # set gyorsabb és biztos nem duplikál
    elosztott_set = set(elosztott)

    maradek = [k for k in elosztando if k not in elosztott_set]

    return maradek


# ---------------- Feledat el és újraosztáshoz a függvények!-------------------

def abvk_fordahoz(feladat):
    f = feladat.split("_")[1]
    forda = forda_kod_atalakitas(f)

    nev_lista = forda_sztsz_sorrend[forda]
    ##print("ELLE: ", nev_lista)
    return nev_lista

def csere_lanc_lancos(vezenylesek, feladat, max_melyseg, first_sztsz):
    """
    Láncos csere tervezése – AZ ÖSSZES lehetséges lánc összegyűjtése.

    Paraméterek:
        vezenylesek : dict[sztsz][date] = kod
        feladat     : 'YYYY.MM.DD_XXXX'
        max_melyseg : int (pl. 2 vagy 3)
        first_sztsz : None (elosztatlan) vagy konkrét sztsz

    Visszatérés:
        lancok : list[list[(from_sztsz, to_sztsz)]]
    """

    datum = str_to_date(feladat.split("_")[0])
    jeloltek = abvk_fordahoz(feladat)
    korrigalt_jeloltek = []
    for sztsz in jeloltek:
        if vezenylesek[sztsz][datum] in vezenyelt_fordak or vezenylesek[sztsz][datum] in ["HPN"]:
            korrigalt_jeloltek.append(sztsz)

    SZABAD_KODOK = ["HPN"]

    osszes_lanc = []  # IDE gyűjtjük az összes megoldást

    # --- rekurzív DFS ---
    def dfs(current_from, visited, depth, aktualis_lanc):
        if depth > max_melyseg:
            return

        for to_sztsz in korrigalt_jeloltek:
            if to_sztsz in visited:
                continue

            if to_sztsz not in vezenylesek.keys():
                continue

            kod = vezenylesek[to_sztsz][datum]

            # Új láncszem
            uj_lanc = aktualis_lanc + [(current_from, to_sztsz)]

            # 1️⃣ Ha szabad → EZ EGY TELJES MEGOLDÁS
            if kod in SZABAD_KODOK:
                osszes_lanc.append(uj_lanc)
                # NEM return! – keresünk tovább

            # 2️⃣ Ha dolgozik → tovább bővíthető
            if kod in vezenyelt_fordak:
                dfs(
                    current_from=to_sztsz,
                    visited=visited | {to_sztsz},
                    depth=depth + 1,
                    aktualis_lanc=uj_lanc
                )

    # --- indítás ---
    dfs(
        current_from=first_sztsz,   # None vagy sztsz
        visited=set() if first_sztsz is None else {first_sztsz},
        depth=1,
        aktualis_lanc=[]
    )
    # Rövidebb láncok előre
    osszes_lanc.sort(key=len)

    return osszes_lanc

def csere_lanc_korkoros(vezenylesek, feladat, max_melyseg, first_sztsz):
    """
    Körkörös csere tervezése – AZ ÖSSZES lehetséges kör összegyűjtése.

    Paraméterek:
        vezenylesek : dict[sztsz][date] = kod
        feladat     : 'YYYY.MM.DD_XXXX'
        max_melyseg : int (pl. 2 vagy 3)
        first_sztsz : induló sofőr (NEM None!)

    Visszatérés:
        korok : list[list[(from_sztsz, to_sztsz)]]
    """
    if first_sztsz is None:
        return None
    else:
        datum = str_to_date(feladat.split("_")[0])
        jeloltek = abvk_fordahoz(feladat)

        osszes_kor = []

        # --- rekurzív DFS ---
        def dfs(current_from, visited, depth, aktualis_lanc):
            if depth > max_melyseg:
                return

            for to_sztsz in jeloltek:
                # 1️⃣ visszaértünk a kezdőhöz → KÉSZ A KÖR
                if to_sztsz == first_sztsz and len(visited) >= 2:
                    osszes_kor.append(aktualis_lanc + [(current_from, to_sztsz)])
                    continue

                # 2️⃣ körvédelem
                if to_sztsz in visited:
                    continue

                kod = vezenylesek[to_sztsz][datum]

                # 3️⃣ körben csak dolgozó jöhet szóba
                if kod in vezenyelt_fordak:
                    dfs(
                        current_from=to_sztsz,
                        visited=visited | {to_sztsz},
                        depth=depth + 1,
                        aktualis_lanc=aktualis_lanc + [(current_from, to_sztsz)]
                    )

        # --- indítás ---
        dfs(
            current_from=first_sztsz,
            visited={first_sztsz},
            depth=1,
            aktualis_lanc=[]
        )

        # rövidebb körök előre
        osszes_kor.sort(key=len)

        return osszes_kor

def csere_lanc_osszes(vezenylesek, feladat, melyseg, first_sztsz):
    lancos = csere_lanc_lancos(vezenylesek, feladat, melyseg, first_sztsz)
    korkoros = csere_lanc_korkoros(vezenylesek, feladat, melyseg, first_sztsz)

    osszes = []

    if lancos:
        osszes.extend(lancos)

    if korkoros:
        osszes.extend(korkoros)

    # rövidebb láncok/körök előre
    osszes.sort(key=len)

    return osszes


def feladat_csere(vezenylesek, feladat, melyseg, first_sztsz, strategia="", strategia_id=0):

    stat = config.STAT  #  STAT ELÉRÉS

    datum = str_to_date(feladat.split("_")[0])
    osszes_lanc = csere_lanc_osszes(vezenylesek, feladat, melyseg, first_sztsz)

    log_id = logger.uj_muvelet_id()
    proba = 0
    lanc_hossz = 0

    for lanc in osszes_lanc:

        lanc_hossz = len(lanc)
        proba += 1

        # 👉 STAT: próba
        stat.csere_proba += 1

        mod_vezenyles = vezenyles_csere(
            vezenylesek, datum, lanc,
            strategia, strategia_id, feladat
        )

        # érintettek
        erintett_sztsz = {
            sztsz
            for (from_sztsz, to_sztsz) in lanc
            for sztsz in (from_sztsz, to_sztsz)
            if sztsz is not None
        }

        # ellenőrzés
        minden_ok = True
        for sztsz in erintett_sztsz:
            if not chek_osszes(mod_vezenyles[sztsz], sztsz):
                minden_ok = False
                break

        # ---- LOG ----
        for from_sztsz, to_sztsz in lanc:

            if from_sztsz not in vezenylesek.keys():
                fe = feladat
            else:
                fe = vezenylesek[from_sztsz][datum]

            sor = log_sor(
                "feladat_elosztas",
                strategia,
                strategia_id,
                "csere",
                log_id,
                proba,
                fe,
                from_sztsz,
                to_sztsz,
                siker=1 if minden_ok else 0
            )
            logger.log(sor)

        # ==================================================
        # ✅ SIKER
        # ==================================================
        if minden_ok:

            # 👉 STAT: siker + lánchossz
            stat.add_csere(True, lanc_hossz)

            summary_sor = log_summary_sor(
                "feladat_elosztas",
                log_id,
                "feladat_csere",
                proba,
                1,
                feladat,
                lanc_hossz,
                None,
                None
            )
            summary_logger.log(summary_sor)

            return mod_vezenyles

    # ==================================================
    # ❌ NEM SIKERÜLT
    # ==================================================
    summary_sor = log_summary_sor(
        "feladat_elosztas",
        log_id,
        "feladat_csere",
        proba,
        0,
        feladat,
        lanc_hossz,
        None,
        None
    )
    summary_logger.log(summary_sor)

    return None


def vezenyelt_idoszak(datum):
    if date(vezenyelt_ev,vezenyelt_honap,1) <= datum <= date(vezenyelt_ev,vezenyelt_honap,honap_hossz):
        return True
    else:
        return False

def visszaadas_kombinaciok(ujra_osztando):
    """
    Az elvett feladatok összes visszaadási kombinációja.
    A sorrend olyan, hogy először a legtöbb visszaadás kerül kipróbálásra.

    Bemenet:
        ujra_osztando: list[(sztsz, datum, kod)]

    Kimenet:
        list[list[(sztsz, datum, kod)]]
    """

    MAX_KIESES = 2

    n = len(ujra_osztando)
    osszes = []

    min_visszaadas = max(0, n - MAX_KIESES)

    for k in range(n, min_visszaadas - 1, -1):
        for comb in combinations(ujra_osztando, k):
            osszes.append(list(comb))

    return osszes


def feladat_csere_elvetellel(vezenylesek, feladat, melyseg, first_sztsz, max_eltolas):

    stat = config.STAT  # 👉 STAT

    st_id = logger.uj_strategia_id()
    md_id = logger.uj_muvelet_id()
    datum = str_to_date(feladat.split("_")[0])
    jeloltek = abvk_fordahoz(feladat)

    IRANYOK = [-1, 1, 0]
    proba = 0

    summary_sor = log_summary_sor(
        "feladat_elosztas", md_id, "csere_elvetel_START",
        proba, 0, feladat, melyseg, max_eltolas, None
    )
    summary_logger.log(summary_sor)

    for jelolt in jeloltek:

        kod_5 = vezenylesek[jelolt][datum]
        if kod_5 != "HPN":
            continue

        # 🔁 ELTOLÁS KÍVÜL, IRÁNY BELÜL
        for eltolas in range(1, max_eltolas + 1):
            for irany in IRANYOK:

                proba += 1

                # 👉 STAT: próba
                stat.eltolas_proba += 1

                temp_vezenyles = copy.deepcopy(vezenylesek)
                ujra_osztando = []

                # =========================
                # NAPOK
                # =========================
                if irany == -1:
                    napok = [
                        datum - timedelta(days=i)
                        for i in range(1, eltolas + 1)
                    ]

                elif irany == 1:
                    napok = [
                        datum + timedelta(days=i)
                        for i in range(1, eltolas + 1)
                    ]

                else:
                    napok = (
                        [datum - timedelta(days=i) for i in range(1, eltolas + 1)] +
                        [datum + timedelta(days=i) for i in range(1, eltolas + 1)]
                    )

                # =========================
                # ELVÉTEL
                # =========================
                for nap in napok:

                    if not vezenyelt_idoszak(nap):
                        continue

                    if jelolt not in nevsor_betoltesre:
                        continue

                    kod = temp_vezenyles[jelolt].get(nap)

                    if kod not in vezenyelt_fordak:
                        continue

                    temp_vezenyles[jelolt][nap] = "HPN"
                    ujra_osztando.append((jelolt, nap, kod))

                # fő nap
                if temp_vezenyles[jelolt][datum] in vezenyelt_fordak:
                    k = vezenylesek[jelolt][datum]
                    temp_vezenyles[jelolt][datum] = "HPN"
                    ujra_osztando.append((jelolt, datum, k))

                # =========================
                # FELADAT ODAADÁS
                # =========================
                temp = copy.deepcopy(temp_vezenyles)
                temp[jelolt][datum] = feladat

                if not check_osszes_ember(temp):
                    continue

                # =========================
                # KOMBINÁCIÓK
                # =========================
                if len(ujra_osztando) == 0:
                    continue

                kombok = visszaadas_kombinaciok(ujra_osztando)

                for visszaadando in kombok:

                    aktualis = copy.deepcopy(temp)

                    # visszaadás
                    for eredeti_sztsz, nap, kod in visszaadando:
                        if nap == datum:
                            continue
                        aktualis[eredeti_sztsz][nap] = kod

                    if not check_osszes_ember(aktualis):
                        continue

                    visszaadando_set = set(visszaadando)
                    maradek = [x for x in ujra_osztando if x not in visszaadando_set]

                    # =========================
                    # ÚJRAOSZTÁS
                    # =========================
                    siker = True
                    for _, _, f in maradek:

                        temp2 = feladat_csere(
                            aktualis,
                            f,
                            melyseg,
                            None,
                            "csere_elvetellel",
                            st_id
                        )

                        if temp2 is None:
                            siker = False
                            break

                        aktualis = temp2

                    # =========================
                    # ✅ SIKER
                    # =========================
                    if siker:

                        # 👉 STAT: siker + eltolas mérték
                        stat.add_eltolas(True, eltolas)

                        summary_sor = log_summary_sor(
                            "feladat_elosztas", md_id, "csere_elvetel_END",
                            proba, 1, feladat, None, f"{eltolas}-{irany}", None
                        )
                        summary_logger.log(summary_sor)

                        return aktualis

    # =========================
    # ❌ NEM SIKERÜLT
    # =========================
    summary_sor = log_summary_sor(
        "feladat_elosztas", md_id, "csere_elvetel_END",
        proba, 0, feladat, melyseg, max_eltolas, None
    )
    summary_logger.log(summary_sor)

    return None


def feladat_csere_hibaval(vezenylesek, feladat, melyseg, first_sztsz, max_eltolas, max_hibaszam):

    stat = config.STAT  # STAT

    st_id = logger.uj_strategia_id()
    datum = str_to_date(feladat.split("_")[0])
    osszes_lanc = csere_lanc_osszes(vezenylesek, feladat, melyseg, None)

    md_id = logger.uj_muvelet_id()
    proba = 0

    summary_sor = log_summary_sor(
        "feladat_elosztas", md_id, "csere_hibaval_START",
        proba, "?", feladat, None, None, max_hibaszam
    )
    summary_logger.log(summary_sor)

    # ==================================================
    # LÁNCOK VÉGIGPRÓBÁLÁSA
    # ==================================================
    for lanc in osszes_lanc:

        proba += 1

        # 👉 STAT: próba (lánc szintű)
        stat.hibaval_proba += 1

        # ===============================
        # A – csere-lánc végrehajtása
        # ===============================
        mod_vezenyles = vezenyles_csere(
            vezenylesek,
            datum,
            lanc,
            "feladat_elosztas",
            st_id,
            feladat
        )

        # érintettek
        erintett_sztsz = {
            sztsz
            for (f, t) in lanc
            for sztsz in (f, t)
            if sztsz is not None
        }

        # hibásak
        hibas_sztsz = sorted([
            sztsz for sztsz in erintett_sztsz
            if not chek_osszes(mod_vezenyles[sztsz], sztsz)
        ])

        # ==================================================
        # ✅ NINCS HIBA
        # ==================================================
        if not hibas_sztsz:

            stat.add_hibaval(True, 0)

            summary_sor = log_summary_sor(
                "feladat_elosztas", md_id, "csere_hibaval_END",
                proba, 1, feladat, len(lanc), None, 0
            )
            summary_logger.log(summary_sor)

            return mod_vezenyles

        # túl sok hibás → skip
        if len(hibas_sztsz) > max_hibaszam:
            continue

        # ==================================================
        # B–D: SZEKVENCIÁLIS JAVÍTÁS
        # ==================================================
        aktualis_allapot = copy.deepcopy(mod_vezenyles)
        osszes_siker = True

        for h_sztsz in hibas_sztsz:

            temp_vezenyles = copy.deepcopy(aktualis_allapot)
            elvett_feladatok = []

            # ===============================
            # B – ELVÉTEL
            # ===============================
            for d, f in list(temp_vezenyles[h_sztsz].items()):

                if d == datum:
                    continue

                if f in vezenyelt_fordak and vezenyelt_idoszak(d):
                    temp_vezenyles[h_sztsz][d] = "HPN"
                    elvett_feladatok.append((h_sztsz, d, f))

            if len(elvett_feladatok) == 0:
                continue

            # ===============================
            # C – KOMBINÁCIÓK
            # ===============================
            kombok = visszaadas_kombinaciok(elvett_feladatok)

            sikeres_javitas = False

            for visszaadando in kombok:

                aktualis = copy.deepcopy(temp_vezenyles)

                # 🔵 visszaadás
                for sztsz, d, f in visszaadando:
                    aktualis[sztsz][d] = f

                if not chek_osszes(aktualis[h_sztsz], h_sztsz):
                    continue

                # 🔴 maradék
                visszaadando_set = set(visszaadando)
                maradek = [
                    x for x in elvett_feladatok
                    if x not in visszaadando_set
                ]

                # ===============================
                # D – ÚJRAOSZTÁS
                # ===============================
                siker = True

                for _, _, f in maradek:

                    temp2 = feladat_csere(
                        aktualis,
                        f,
                        melyseg,
                        None,
                        "csere_hibaval",
                        st_id
                    )

                    if temp2 is None:
                        siker = False
                        break

                    aktualis = temp2

                if siker:
                    aktualis_allapot = aktualis
                    sikeres_javitas = True
                    break

            # ha ezt az embert nem tudtuk javítani
            if not sikeres_javitas:
                osszes_siker = False
                break

        # ==================================================
        # ✅ SIKERES JAVÍTÁS
        # ==================================================
        if osszes_siker:

            # 👉 STAT: siker + hibaszám
            stat.add_hibaval(True, len(hibas_sztsz))

            summary_sor = log_summary_sor(
                "feladat_elosztas", md_id, "csere_hibaval_END",
                proba, 1, feladat, len(lanc), None, len(hibas_sztsz)
            )
            summary_logger.log(summary_sor)

            return aktualis_allapot

    # ==================================================
    # ❌ NEM SIKERÜLT
    # ==================================================
    summary_sor = log_summary_sor(
        "feladat_elosztas", md_id, "csere_hibaval_END",
        proba, 0, feladat, None, None, max_hibaszam
    )
    summary_logger.log(summary_sor)

    return None


def komplex_feladat_elosztas(vezenylesek, feladat, melyseg, first_sztsz, max_eltolas, max_hibaszam):
    temp = copy.deepcopy(vezenylesek)

    st_id = logger.uj_strategia_id()

    if config.BASIC_CSERE:
        mod_temp = feladat_csere(temp, feladat, melyseg, first_sztsz, "aktiv_fszm", st_id)

        if mod_temp is not None:
            return mod_temp

    if config.CSERE_ELTOLASSAL:
        mod_temp = feladat_csere_elvetellel(temp, feladat, melyseg, first_sztsz, max_eltolas)

        if mod_temp is not None:
            return mod_temp

    if config.CSERE_HIBAVAL:
        mod_temp = feladat_csere_hibaval(temp, feladat, melyseg, first_sztsz, max_eltolas, max_hibaszam)

        if mod_temp is not None:
            return mod_temp

    return None

def csv_keszit(vezenyles, cim, kezd, vege):
    """
    Vezénylés CSV fájl készítése.

    Paraméterek:
        vezenyles : dict[sztsz][date] = kod
        cim       : str   (fájlnév, pl. 'VEZENYLES-3-fazis.csv')
        kezd      : date  (időszak kezdete)
        vege      : date  (időszak vége)
    """

    # dátumlista előállítása
    datumok = []
    d = kezd
    while d <= vege:
        datumok.append(d)
        d += timedelta(days=1)

    with open(cim, mode="w", newline="", encoding="cp1250") as f:
        writer = csv.writer(f, delimiter=";")

        # ---- fejléc ----
        fejlec = (
            ["sztsz", "nev", "ossz_ora", "veacs"]
            + [d.strftime("%Y%m%d") for d in datumok]
        )
        writer.writerow(fejlec)

        # ---- sorok ----
        for sztsz in sorted(vezenyles.keys()):

            # csak aktív sofőrök
            if sztsz not in abv:
                continue

            vezeto = abv[sztsz]
            nev = vezeto.nev
            veacs = vezeto.veacs if vezeto.veacs is not None else ""

            napi_vezenyles = vezenyles[sztsz]

            # ---- össz munkaóra számítás ----
            ossz_perc = 0

            for d in datumok:
                kod = napi_vezenyles.get(d, "")

                if kod in ossz_tavollet_kodok:
                    if kod in ["FSZM", "FSZD", "B", "HHT", "MVK"]:
                        ossz_perc += vezeto.munkaido_percben
                    elif kod in ["OKT", "TART", "GKI"]:
                        ossz_perc += 8 * 60
                    elif kod == "ORV":
                        ossz_perc += 4 * 60
                    # HPN, PIH, HB → 0 perc

                elif kod in szukseges_fordak:
                    ossz_perc += forda[kod].munkaido

            ossz_ora = round(ossz_perc / 60, 2)

            # ---- CSV sor ----
            sor = [sztsz, nev, ossz_ora, veacs]

            for d in datumok:
                sor.append(napi_vezenyles.get(d, ""))

            writer.writerow(sor)

def piheno_blokk_kereses(kethavi_vezenyles):
    keresendo_kodok = {"HPN", "PIH", "FSZD", "FSZM", "B", "HB"}

    pih_blokkok = []

    blokkon_belul = False
    aktualis_blokk = []

    # dátum szerint rendezve
    for datum in sorted(kethavi_vezenyles.keys()):

        # csak vezényelt időszak
        if not vezenyelt_idoszak(datum):
            continue

        kod = kethavi_vezenyles[datum]

        if kod in keresendo_kodok:
            if not blokkon_belul:
                blokkon_belul = True
                aktualis_blokk = []

            aktualis_blokk.append((datum, kod))

        else:
            if blokkon_belul:
                pih_blokkok.append(aktualis_blokk)
                blokkon_belul = False
                aktualis_blokk = []

    # ha a végén még blokkban voltunk
    if blokkon_belul:
        pih_blokkok.append(aktualis_blokk)

    return pih_blokkok


def feladat_blokk_kereses(kethavi_vezenyles):
    feladat_blokkok = []

    blokkon_belul = False
    aktualis_blokk = []

    # dátum szerint rendezve
    for datum in sorted(kethavi_vezenyles.keys()):

        # csak vezényelt időszak
        if not vezenyelt_idoszak(datum):
            continue

        kod = kethavi_vezenyles[datum]

        # CSAK valódi feladat (forda)
        if kod in vezenyelt_fordak:
            if not blokkon_belul:
                blokkon_belul = True
                aktualis_blokk = []

            aktualis_blokk.append((datum, kod))

        else:
            if blokkon_belul:
                feladat_blokkok.append(aktualis_blokk)
                blokkon_belul = False
                aktualis_blokk = []

    # ha a végén még blokkban voltunk
    if blokkon_belul:
        feladat_blokkok.append(aktualis_blokk)

    return feladat_blokkok

def munkanap(datum):
    return datum.weekday() < 5 and datum not in UNNEPNAPOK

def passziv_fszm(kethavi_vezenyles, fszm_db, sztsz):
    """
    PASSZÍV FSZM elhelyezése (egy blokkba próbálva).

    Szabályok:
    - csak HPN -> FSZM
    - csak munkanapon
    - csak pihenőblokkban
    - az ÖSSZES szükséges FSZM egyetlen blokkba kerül
    - ha nem fér bele egy blokkba sem, nem darabolunk
    """
    temp_vez = copy.deepcopy(kethavi_vezenyles)
    if fszm_db <= 0:
        return None

    piheno_blokkok = piheno_blokk_kereses(temp_vez)

    # hosszabb pihenőblokkok előnyben
    piheno_blokkok = sorted(piheno_blokkok, key=len, reverse=True)

    for blokk in piheno_blokkok:

        # kell valódi pihenő (hétvége vagy ünnep)
        napok = [d for d, _ in blokk]

        van_valodi_hetvege = (
                any(d.weekday() == 5 for d in napok) and
                any(d.weekday() == 6 for d in napok)
        )

        van_unnepnap = any(d in UNNEPNAPOK for d in napok)

        #Nincs hétvége/ünnep vagy rövidebb mint 3 nap.
        if not (van_valodi_hetvege or van_unnepnap) or len(blokk) < fszm_db + 2:
            continue

        # munkanapi HPN-ek indexelve
        hpn_indexek = [
            i for i, (d, kod) in enumerate(blokk)
            if kod == "HPN"
            and d.weekday() < 5
            and d not in UNNEPNAPOK
        ]

        # ha ebbe a blokkba nem fér bele az összes FSZM → tovább
        if len(hpn_indexek) < fszm_db:
            continue

        # HPN-ek rangsorolása pihenőmaghoz közel
        def hpn_score(idx):
            score = 0

            for n in (idx - 1, idx + 1):
                if 0 <= n < len(blokk):
                    if blokk[n][1] in {"PIH", "FSZD", "FSZM"}:
                        score += 10

            center = (len(blokk) - 1) / 2
            score -= abs(idx - center)

            return score

        hpn_indexek.sort(key=hpn_score, reverse=True)

        # IDE tesszük be az ÖSSZES FSZM-et ebbe a blokkba
        for idx in hpn_indexek[:fszm_db]:
            datum, _ = blokk[idx]
            temp_vez[datum] = "FSZM"

        if not chek_osszes(temp_vez, sztsz):
            # ez a blokk nem jó, próbáljuk a következőt
            continue

        return temp_vez  # sikeres elhelyezés egy blokkban

    # ha egyik blokk sem volt alkalmas

    return None

def piheno_noveles_score(kethavivezenyles, fszm_db, sztsz):
    # itt adja vissza egy listában a feladatelvételek hasznossága alapján sorba rendezve ahova a feladtelvétellel( ami nem muszáj az egész feladat blokk) létrejön akkora pih_blokk amiben elfér a fszm_db és passziv_fszm be is tudom tenni!
    feladat_blokkok = feladat_blokk_kereses(kethavivezenyles)
    lehetosegek = []

    for blokk in feladat_blokkok:
        #Balról aztán jobbról elvenni a feldatokat és úgy megnézi hogy jó e a passzív!
        L = len(blokk)
        max_elvetel = min(fszm_db, L)

        #BALRÓL 1-vel
        for elvetel_db in range(1, max_elvetel + 1):
            temp_vez = copy.deepcopy(kethavivezenyles)

            elvett_feladatok = []
            elvett_datumok = []
            for idx in range(elvetel_db):
                datum, _feladatkod = blokk[idx]
                temp_vez[datum] = "HPN"
                elvett_feladatok.append(_feladatkod)
                elvett_datumok.append(datum)

            uj = passziv_fszm(temp_vez, fszm_db, sztsz)
            if uj is not None:
                opcio = {}
                uj_pih_blokk = piheno_blokk_kereses(uj)
                ref_datum = elvett_datumok[0]
                for b in uj_pih_blokk:
                    for d, kod in b:
                        if d == ref_datum:
                            letrejott_pih_hossz = len(b)
                            break
                koltseg = len(elvett_feladatok)
                hasznossag = letrejott_pih_hossz - koltseg

                opcio["elvett_feladatok"] = elvett_feladatok
                opcio["hasznossag"] = hasznossag
                if opcio not in lehetosegek:
                    lehetosegek.append(opcio)


        # JOBBRÓL 1-vel
        for elvetel_db in range(1, max_elvetel + 1):
            temp_vez = copy.deepcopy(kethavivezenyles)

            elvett_feladatok = []
            elvett_datumok = []
            for idx in range(L - elvetel_db, L):
                datum, _feladatkod = blokk[idx]
                temp_vez[datum] = "HPN"
                elvett_feladatok.append(_feladatkod)
                elvett_datumok.append(datum)

            uj = passziv_fszm(temp_vez, fszm_db, sztsz)
            if uj is not None:
                opcio = {}
                uj_pih_blokk = piheno_blokk_kereses(uj)
                ref_datum = elvett_datumok[0]
                for b in uj_pih_blokk:
                    for d, kod in b:
                        if d == ref_datum:
                            letrejott_pih_hossz = len(b)
                            break
                koltseg = len(elvett_feladatok)
                hasznossag = letrejott_pih_hossz - koltseg

                opcio["elvett_feladatok"] = elvett_feladatok
                opcio["hasznossag"] = hasznossag
                if opcio not in lehetosegek:
                    lehetosegek.append(opcio)


            #ide jön a sorba rendezés hasznossag és elvett feladatok szerint.
    lehetosegek.sort(key=lambda x: (-x["hasznossag"], len(x["elvett_feladatok"])))

    if lehetosegek:
        return lehetosegek
    else:
        return None


def aktiv_fszm(ket_havi_vezenylesek, sztsz, fszm_db, melyseg, first_sztsz, max_eltolas, max_hibaszam):
    adott_vez = ket_havi_vezenylesek[sztsz]
    masolat_vez = copy.deepcopy(ket_havi_vezenylesek)
    fszm_lehetoseg = piheno_noveles_score(adott_vez,  fszm_db, sztsz)
    st_id = logger.uj_strategia_id()
    summary_sor = log_summary_sor("aktiv_fszm_START", st_id, "START", 0, 0, 0, None,
                                  None, None)
    summary_logger.log(summary_sor)

    i = 1
    if fszm_lehetoseg is None:
        summary_sor = log_summary_sor("aktiv_fszm_END", st_id, "END", 0, 0, 0, None,
                                      None, None)
        summary_logger.log(summary_sor)
        return None

    for opcio in fszm_lehetoseg:
        i += 1
        elosztano_feladat = opcio["elvett_feladatok"]
        temp = copy.deepcopy(adott_vez)
        blokk = {"eredeti_sztsz": sztsz,"napok": []}

        for f in elosztano_feladat:
            datum = str_to_date(f.split("_")[0])
            blokk["napok"].append((datum, f))

            temp[datum] = "HPN"

        temp_2 = passziv_fszm(temp, fszm_db, sztsz)

        if temp_2 is None:
            continue

        masolat_vez[sztsz] = temp_2

        uj, kiosztott = probald_blokkot_valahova(masolat_vez, blokk, nevsor_betoltesre)

        maradek = uj_maradek(elosztano_feladat, kiosztott)

        if not maradek:
            return uj

        siker = True
        for feladat in maradek:

            aktualis = komplex_feladat_elosztas(uj, feladat, melyseg, first_sztsz, max_eltolas, max_hibaszam)

            if aktualis is None:
                siker = False
                break
            uj = aktualis

        if siker:
            summary_sor = log_summary_sor("aktiv_fszm_END", st_id, "END", 0, 1, 0, None,
                                          None, None)
            summary_logger.log(summary_sor)
            return uj  # csak itt térünk vissza

        # egyik FSZM opció sem volt teljes siker
    summary_sor = log_summary_sor("aktiv_fszm_END", st_id, "END", 0, 0, 0, None,
                                  None, None)
    summary_logger.log(summary_sor)
    return None

def fszm_komplex(ket_havi_vezenylesek, sztsz, fszm_db, melyseg, first_sztsz, max_eltolas, max_hibaszam):
    """
    Többlépcsős FSZM kiadás.

    Visszatérés:
        (uj_vezenyles, kiadott_fszm_db)
    """

    aktualis = copy.deepcopy(ket_havi_vezenylesek)
    maradek = fszm_db
    kiadott = 0

    while maradek > 0:
        sikerult = False

        for k in range(maradek, 0, -1):

            # 1️⃣ PASSZÍV
            temp = copy.deepcopy(aktualis)
            passziv = passziv_fszm(temp[sztsz], k, sztsz)

            if passziv is not None:
                temp[sztsz] = passziv
                aktualis = temp
                maradek -= k
                kiadott += k
                sikerult = True
                break

            # 2️⃣ AKTÍV
            aktiv = aktiv_fszm(aktualis, sztsz, k, melyseg, first_sztsz, max_eltolas, max_hibaszam)

            if aktiv is not None:
                aktualis = aktiv
                maradek -= k
                kiadott += k
                sikerult = True
                break

        # ebben a körben semmi nem ment
        if not sikerult:
            break

    if kiadott == 0:
        return None, 0

    return aktualis, kiadott


def ora_minusz_plusz(kethavi_vezenylesek):
    plusz = []
    minusz = []

    for sztsz, vez in kethavi_vezenylesek.items():
        ora = munkaido_szamitas(vez, sztsz)
        if ora < havi_munkaido_oraban[sztsz]:
            minusz.append((sztsz, ora - havi_munkaido_oraban[sztsz] ))
        else:
            plusz.append((sztsz, ora - havi_munkaido_oraban[sztsz]))

    minusz.sort(key=lambda x: x[1])

    plusz.sort(key=lambda x: x[1], reverse=True)

    return minusz, plusz

def szabadsag_db_szamlalo(kethavi_vezenyles, sztsz):
    db = 0
    ora = 0
    for datum, kod in kethavi_vezenyles.items():
        if not vezenyelt_idoszak(datum):
            continue

        if kod in ["FSZM", "FSZD"]:
            db += 1
    ora = db * abv[sztsz].munkaido
    return db, ora

def szabadsag_idoaranyos_allapot(kethavi_vezenyles, sztsz):
    korabbi = abv[sztsz].felhasznalt_szab
    db, ora = szabadsag_db_szamlalo(kethavi_vezenyles, sztsz)
    osszesen = korabbi + ora
    idoaranyos = idoaranyos_szabadsag[sztsz]

    allapot = osszesen - idoaranyos

    return allapot

def donor_jeloltek(kethavi_vezenylesek, sztsz):
    jeloltek = []
    minusz, plusz = ora_minusz_plusz(kethavi_vezenylesek)

    for donor, elteres in plusz:
        # végigmegyünk a donor napjain
        for datum, kod in kethavi_vezenylesek[donor].items():

            if not vezenyelt_idoszak(datum):
                continue

            if kod not in vezenyelt_fordak:
                continue

            forda = forda_kod_atalakitas(kod.split("_")[1])
            ertek = forda_pont(sztsz, forda)

            if ertek > 0:
                jeloltek.append(donor)
                break

    return jeloltek


def feladat_elvetel_lehetosegek_komplex(kethavi_vezenylesek, sztsz):
    jeloltek = donor_jeloltek(kethavi_vezenylesek, sztsz)
    lhet_feladat = []
    for donor in jeloltek:
        temp_vezenylesek = copy.deepcopy(kethavi_vezenylesek)
        adott_vez = temp_vezenylesek[donor]
        munkaido = abv[donor].munkaido
        donor_havi_ora = munkaido_szamitas(adott_vez, donor)
        ora_tobblet = round(donor_havi_ora - havi_munkaido_oraban[donor],2)

        # Szabadság állapot
        kivett_db, kivett_ora = szabadsag_db_szamlalo(adott_vez, donor)
        idoaranyos_kotelezettseg = idoaranyos_szabadsag[donor]

        szabi_elmaradas = idoaranyos_kotelezettseg - kivett_ora

        # Passzív FSZM feltételek
        fszm_puffer = 0  # paraméterezhető
        max_kiadhato_fszm = math.floor((szabi_elmaradas - fszm_puffer * munkaido) / munkaido)
        if max_kiadhato_fszm < 0:
            max_kiadhato_fszm = 0

        ossz_lehetoseg = []
        for i in range(1, 7):
            l = piheno_noveles_score(adott_vez, i, donor)
            if l is not None:
                for k in l:
                    if k not in ossz_lehetoseg:
                        ossz_lehetoseg.append(k)
        #lehetosegek = piheno_noveles_score(adott_vez, 4, donor)
        # HA fszm_db nem 1
        eredeti_havi_ora = munkaido_szamitas(temp_vezenylesek[donor], donor)

        for elvetel in ossz_lehetoseg:

            feladatok = elvetel["elvett_feladatok"]
            hasznossag = elvetel["hasznossag"]
            ora_csokkenes = 0
            tudja = True
            feladat_db = 0
            ossz_ertek = 0
            for feladat in feladatok:
                ford = forda_kod_atalakitas(feladat.split("_")[1])
                datum = str_to_date(feladat.split("_")[0])
                ertek = int(forda_pont(sztsz, ford))
                if ertek < 1:
                    tudja = False

                adott_vez[datum] = "HPN"
                ora_csokkenes += round(forda[feladat].munkaido / 60, 2)
                feladat_db +=1
                ossz_ertek +=ertek

            csokkentett_munkaido = eredeti_havi_ora - ora_csokkenes
            elteres =  round(csokkentett_munkaido - havi_munkaido_oraban[donor],2)
            atlag_ertek = round(ossz_ertek/feladat_db, 2)
            if elteres >= 0:
                szukseges_fszm_db = 0
            else:
                szukseges_fszm_db = math.ceil(-elteres/munkaido)

            if not tudja :
                continue

            if szukseges_fszm_db > 0 and szukseges_fszm_db <= max_kiadhato_fszm:
                uj = passziv_fszm(adott_vez, szukseges_fszm_db, donor)
                if uj is not None:
                    lhet_feladat.append((donor, feladatok, hasznossag, ora_csokkenes, atlag_ertek, szukseges_fszm_db, szabi_elmaradas, ora_tobblet))

                else:
                    continue

            if szukseges_fszm_db == 0:
                lhet_feladat.append((donor, feladatok, hasznossag, ora_csokkenes, atlag_ertek, szukseges_fszm_db, szabi_elmaradas, ora_tobblet))


    '''lhet_feladat.sort(
        key=lambda x: (
            -(x[7] + 0.5 * x[6]),  # ora_tobblet + elmaradas
            -x[2],  # hasznosság
            len(x[1]),  # kevesebb feladat
            x[4]  # ← kisebb átlag előrébb
        )
    )'''

    lhet_feladat.sort(
        key=lambda x: (
            x[4],  # 1. atlag_ertek (kisebb jobb)
            -(x[7] + 0.8 * x[6]),  # 2. donor-erő (nagyobb jobb)
            -x[2]  # 3. hasznosság (nagyobb jobb)
        )
    )
    return lhet_feladat


def kotelezo_ora_elerese_feladatelvetellel_komplex(kethavi_vezenylesek, sztsz):
    st_id = logger.uj_strategia_id()
    alap = copy.deepcopy(kethavi_vezenylesek)
    lehetosegek = feladat_elvetel_lehetosegek_komplex(alap, sztsz)

    for donor, feladatok, hasznossag, ora_csokkenes, atlag_ertek, szukseges_fszm_db, szabi_elmaradas, ora_tobblet in lehetosegek:

        probalt = copy.deepcopy(alap)
        sikeres = True

        for feladat in feladatok:
            datum = str_to_date(feladat.split("_")[0])

            if probalt[sztsz][datum] != "HPN":
                sikeres = False
                break

            csere_lanc = [(donor, sztsz), (sztsz, donor)]
            uj = vezenyles_csere(probalt, datum, csere_lanc, "ora_noveles", st_id, feladat)
            if uj is None:
                sikeres = False
                break

            probalt = uj

        if not sikeres:
            continue

        if not chek_osszes(probalt[sztsz], sztsz):
            continue

        if szukseges_fszm_db > 0:
            uj_donor = passziv_fszm(probalt[donor], szukseges_fszm_db, donor)
            if uj_donor is None:
                continue
            probalt[donor] = uj_donor


        return probalt

    return None

def kotelezo_ora_elerese_plusz_szabadsag(kethavi_vezenylesek, sztsz):
    temp_vezenylesek = copy.deepcopy(kethavi_vezenylesek)
    adott_vez = temp_vezenylesek[sztsz]

    # Munkaóra eltérés
    havi_munkaido = munkaido_szamitas(adott_vez, sztsz)
    elteres = round(havi_munkaido - havi_munkaido_oraban[sztsz], 2)

    # nincs órahiány
    if elteres >= 0:
        return None

    hiany = -elteres
    munkaido = abv[sztsz].munkaido
    tovabbi_fszm = math.ceil(hiany / munkaido)

    # Szabadság állapot
    kivett_db, kivett_ora = szabadsag_db_szamlalo(adott_vez, sztsz)
    idoaranyos_kotelezettseg = idoaranyos_szabadsag[sztsz]

    szabi_elmaradas = idoaranyos_kotelezettseg - kivett_ora

    # Passzív FSZM feltételek
    fszm_puffer = 2  # paraméterezhető
    max_kiadhato_fszm = math.floor(
        (szabi_elmaradas - fszm_puffer * munkaido) / munkaido
    )

    if max_kiadhato_fszm >= tovabbi_fszm:
        uj = passziv_fszm(adott_vez, tovabbi_fszm, sztsz)
        if uj is not None:
            temp_vezenylesek[sztsz] = uj
            return temp_vezenylesek


    return None

def kotelezo_ora_elerese(kethavi_vezenylesek, sztsz):


    uj = kotelezo_ora_elerese_plusz_szabadsag(kethavi_vezenylesek, sztsz)
    if uj is not None:
        return uj

    uj = kotelezo_ora_elerese_feladatelvetellel_komplex(kethavi_vezenylesek, sztsz)
    if uj is not None:
        return uj

    return None


def score_abv(kethavi_vezenyles, sztsz, guritas_vezenylesek):
    elteres = havi_munkaido_oraban[sztsz] - munkaido_szamitas(kethavi_vezenyles, sztsz)
    orahiany_pont = max(elteres, 0)

    forda_ertek_pont = 0
    fszm_db = 0
    ritmus_elteres_pont = 0

    for datum, egyedi_kod in kethavi_vezenyles.items():
        if not vezenyelt_idoszak(datum):
            continue


        if egyedi_kod not in vezenyelt_fordak:
            if egyedi_kod == "FSZM":
                fszm_db += 1

            continue


        forda = forda_kod_atalakitas(egyedi_kod.split("_")[1])
        ertek = forda_pont(sztsz, forda)
        forda_ertek_pont += (ertek - 1)

    if sztsz in guritas_vezenylesek.keys():
        for datum, guritas_kod in guritas_vezenylesek[sztsz].items():
            teny_kod = kethavi_vezenyles[datum]

            if guritas_kod in vezenyelt_fordak and teny_kod in vezenyelt_fordak and guritas_kod != teny_kod:
                ritmus_elteres_pont += 1




    score = orahiany_pont + forda_ertek_pont + fszm_db + ritmus_elteres_pont
    return score

