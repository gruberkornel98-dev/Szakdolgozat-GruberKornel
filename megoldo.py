import time
from functions import *
import csv
import os
import config

stat = config.STAT

print("Vezénylés kezdete")
# Ritmusok alapján a gurítások elkészítése:
df_guritas, df_vezenyles_alap = guritas(vezenyelt_ev, vezenyelt_honap, ritmusok)
guritas_vezenyles = {}
for index, row in df_guritas.iterrows():
    sztsz = int(row['sztsz'])
    vezenyles = {}
    for datum in df_guritas.columns[1:]:
        day = map_datum_index[datum]
        day_date = str_to_date(datum)
        kod = row[datum]

        if kod not in ossz_tavollet_kodok:
            kod = datum + "_" + kod
        vezenyles[day_date] = kod

    guritas_vezenyles[sztsz] = vezenyles

#csv_keszit(guritas_vezenyles, "GURITAS.csv", date(vezenyelt_ev, vezenyelt_honap, 1), date(vezenyelt_ev, vezenyelt_honap, 28 ))

#Akinek nincsen ütemezett ritmusa annaka  vezényelt hónapját feltöltjük HPN-l
for sztsz in nevsor_betoltesre:
    if sztsz not in guritas_vezenyles.keys():
        v = {}
        for i in range(1, honap_hossz+1):
            d = date(vezenyelt_ev,vezenyelt_honap, i)
            v[d] = "HPN"
        guritas_vezenyles[sztsz] = v


# Távollétek betöltése a vezénylés struktúrába
df_tavolletek = pd.read_csv(f"inputs/GK/tavolletek/tavolletek202602{config.KERELMEK}.csv", sep=";", dtype=str,keep_default_na=False, encoding="cp1250")
datum_oszlopok = df_tavolletek.columns.drop('sztsz')
df_tavolletek[datum_oszlopok] = df_tavolletek[datum_oszlopok].replace('', pd.NA) # Ha üres a cella  akkor pd.NA legyen benne

# Távollét vezénylés létrehozása és tavollétek számolása
kert_tavolletek = 0
tavollet_vezenyles = {}
for sor_index, tavollet_sor in df_tavolletek.iterrows():
    sztsz_int = int(tavollet_sor["sztsz"])
    v = {}
    for datum_str in df_tavolletek.columns[1:]:
        datum_date = str_to_date(datum_str)
        tavollet_kod = tavollet_sor.get(datum_str)
        if tavollet_kod in ossz_tavollet_kodok:
            v[datum_date] = tavollet_kod
            if tavollet_kod != "HPN":
                kert_tavolletek +=1
        else:
            v[datum_date] = ""
    tavollet_vezenyles[sztsz_int] = v

stat.kerelmek_szama = kert_tavolletek

# Ha valaki nem lenne benne a távollétekben
for sztsz in nevsor_betoltesre:
    if sztsz not in tavollet_vezenyles.keys():
        v = {}
        for i in range(1, honap_hossz+1):
            d = date(vezenyelt_ev,vezenyelt_honap, i)
            v[d] = ""
        guritas_vezenyles[sztsz] = v


# Gurítás/Ritmusok felülírása a távollétekkel
akt_vezenyles = {}
for sztsz in nevsor_betoltesre:
    v = {}
    for d in range(1, honap_hossz + 1):
        da = date(vezenyelt_ev, vezenyelt_honap, d)
        v[da] = ''
    akt_vezenyles[sztsz] = v

# Gurítás felül írása a távollétekkel és a leeső fordák gyűjtése
leeso_forda = []
fordas_forda = []

for sztsz, vez in guritas_vezenyles.items():
    uj = {}
    for datum, kod in vez.items():
        if tavollet_vezenyles[sztsz][datum] != "" :
            akt_vezenyles[sztsz][datum] = tavollet_vezenyles[sztsz][datum]
            if kod in vezenyelt_fordak:
                leeso_forda.append((datum, kod, sztsz))
                fordas_forda.append(kod)

        else:
            if kod in vezenyelt_fordak:
                akt_vezenyles[sztsz][datum] = kod
                fordas_forda.append(kod)
            else:
                akt_vezenyles[sztsz][datum] = "HPN"


# Fordák összegyűjtése melyek nincsnek ritmusban vagy nincsenek kiosztva.
for f in vezenyelt_fordak:
    if f not in fordas_forda:
        leeso_forda.append((str_to_date(f.split("_")[0]), f, 9999999))

# A későbbi ellenőrzéshez a múlt és aktuális havi vezénylés összefűzése
kethavi_vezenylesek = {}
for sztsz in nevsor_betoltesre:
    kethavi = osszefuzott_2havi_vezenyles(sztsz, elozo_honap_vezenyles, akt_vezenyles)
    kethavi_vezenylesek[sztsz] = kethavi

print("Kéthavi vezénylés alap elkészült, leeső feladatok megvannak.")

#Ellenőrzés hogy szabályosak e ritmusok a kérelmekkel ha nem akkor feladat elvétel a leeseo fordaba
for sztsz, vez in kethavi_vezenylesek.items():
    if chek_osszes(vez, sztsz):
        continue
    temp = copy.deepcopy(vez)

    # Elvétel (csak vezényelt időszak + csak forda)
    elvett = []
    for datum, kod in list(temp.items()):
        if kod in vezenyelt_fordak and vezenyelt_idoszak(datum):
            elvett.append((datum, kod))
            temp[datum] = "HPN"

    # Visszaadás egyesével
    vissza = []
    for datum, kod in elvett:
        temp[datum] = kod

        if not chek_osszes(temp, sztsz):
            # nem fér vissza → leeső
            if (datum, kod, sztsz) not in leeso_forda:
                leeso_forda.append((datum, kod, sztsz))
            temp[datum] = "HPN"
        else:
            # visszakerült
            vissza.append((datum, kod))

    # Visszaírás
    kethavi_vezenylesek[sztsz] = temp

print("Hibás ritmusok kijavítva")

# 1. FÁZIS: leeső fordafeladatok elosztása több körben.
#csv_keszit(kethavi_vezenylesek, "GURITAS_KERELMEKKEL.csv", date(vezenyelt_ev, vezenyelt_honap, 1), date(vezenyelt_ev, vezenyelt_honap, 28 ))

# Feladatelosztó fázis időmérés START
start_feladat = time.perf_counter()

# 1.rész blokkos elosztás:
# Sorrendbe rakás: sztsz, majd datum
leeso_forda.sort(key=lambda x: (x[2], x[0]))
blokkok = rendez_blokkok_meret_szerint(osszes_blokk(leeso_forda))

aktualis = copy.deepcopy(kethavi_vezenylesek)
kio = []
le = []

# Statisztikák rögzítése
stat.leeso_feladat = len(leeso_forda)
stat.osszes_feladat = len(vezenyelt_fordak)


for (datum, kod, sztsz) in leeso_forda:
    le.append(kod)

for blokk in blokkok:
    # Feladat elosztása blokkos módszerrel
    uj, kiosztott = probald_blokkot_valahova(aktualis, blokk, nevsor_betoltesre)

    # Sikertelen elosztás
    if uj is None:
        continue

    # Sikeres elosztás
    stat.fe_blokkos += len(kiosztott)
    # Felülírás
    aktualis = uj
    # Kiosztott feladatok gyűjtése
    kio.extend(kiosztott)

# Blokkos feladat elosztás után maradt feladatok
maradek = normalizal(le) - normalizal(kio)
kethavi_akt_teszt = aktualis
uj_leeso = []
for (datum, kod, sztsz) in leeso_forda:
    if kod in maradek:
        uj_leeso.append((datum, kod, sztsz))


#print("Nem elosztott feldatok blokkos megoldással:",len(maradek), maradek)

kio = []
#csv_keszit(kethavi_akt_teszt, "BLOKKOS_VÉGE.csv", date(vezenyelt_ev, vezenyelt_honap, 1), date(vezenyelt_ev, vezenyelt_honap, 28 ))

# További feladatelosztási sikerességek
sima_csere_siker = 0
csere_elvetel_siker = 0
csere_hibaval_siker = 0
elosztas_sikertelen = 0


# 2. rész: különböző féle módszerekkel elosztás (feladat_csere, feldat_csere_elvetellel, feladat_csere_hibaval)
for feladat in sorted(list(maradek)):
    aktualis_t = copy.deepcopy(kethavi_akt_teszt)


    # sima csere: feladat_csere
    strategia_id = logger.uj_strategia_id()
    if config.BASIC_CSERE:
        temp = feladat_csere(aktualis_t, feladat, config.MELYSEG, None, "basic_csere", strategia_id)
        # Ha sikeres a csere és az összes abv vezénylése szabályos
        if temp is not None and check_osszes_ember(temp):
            kethavi_akt_teszt = temp
            kio.append(feladat)
            stat.fe_csere += 1
            continue


    # eltolásos javítás: feladat_csere_elvetellel
    if config.CSERE_ELTOLASSAL:
        temp = feladat_csere_elvetellel(aktualis_t,feladat,config.MELYSEG,None,config.MAX_ELTOLAS)

        if temp is not None and check_osszes_ember(temp):
            kethavi_akt_teszt = temp
            kio.append(feladat)
            stat.fe_eltolas += 1
            continue


    # hibát engedő javítás: feladat_csere_hibaval
    if config.CSERE_HIBAVAL:
        temp = feladat_csere_hibaval(aktualis_t,feladat,config.MELYSEG,None,config.MAX_ELTOLAS,config.MAX_HIBA)

        if temp is not None and check_osszes_ember(temp):
            kethavi_akt_teszt = temp
            kio.append(feladat)
            stat.fe_hibaval += 1
            continue

    # Nem sikerült elosztani
    elosztas_sikertelen += 1


#Feladat elosztó fázis statisztikájának mentése
stat.fe_blokkos_proba = stat.blokkos_proba
stat.fe_csere_proba = stat.csere_proba
stat.fe_eltolas_proba = stat.eltolas_proba
stat.fe_hibaval_proba = stat.hibaval_proba
# Feladat elosztás idő : END
end_feladat = time.perf_counter()
time_feladat_elosztas = round(end_feladat - start_feladat, 3)


#csv_keszit(kethavi_akt_teszt, "ELOSZTAS_VÉGE.csv", date(vezenyelt_ev, vezenyelt_honap, 1), date(vezenyelt_ev, vezenyelt_honap, 28 ))


nem_elosztott = []
for m in maradek:
    if m not in kio:
        nem_elosztott.append(m)

summary_sor = log_summary_sor("FELADAT_ELOSZTAS_END", 0, "END", 0, 0, 0, None,None, None)
summary_logger.log(summary_sor)

# ----------------------------- FSZM Fázis-----------------------------------------------

summary_sor = log_summary_sor("KOTELEZO_SZABI_START", 0, "END", 0, 0, 0, None,None, None)
summary_logger.log(summary_sor)
print("Kötelező szabadságok kiadása")

# Szabadságoltatás idő: START
start_szabi = time.perf_counter()

# Szabadságelmaradás kiszámítása majd annak kiadása
for sztsz, vez in kethavi_akt_teszt.items():
    db, ora = szabadsag_db_szamlalo(vez, sztsz)

    kotelezo_ora = kotelezo_szabadsag_ora[sztsz]

    # van-e szabadság elmaradás?
    if ora >= kotelezo_ora:
        continue

    elmaradas = kotelezo_ora - ora
    munkaido = abv[sztsz].munkaido

    # hány FSZM kellene még kiadni
    tovabbi_szab = math.ceil(elmaradas / munkaido)

    temp = copy.deepcopy(kethavi_akt_teszt)
    uj, kiadott = fszm_komplex(temp, sztsz, tovabbi_szab, config.MELYSEG, None, config.MAX_ELTOLAS, config.MAX_HIBA)

    # Siker esetén felülírás
    if kiadott > 0:
        kethavi_akt_teszt = uj

# szabadság idő: END
end_szabi = time.perf_counter()
time_szabi = round(end_szabi - start_szabi, 3)

summary_sor = log_summary_sor("KOTELEZO_SZABI_END", 0, "END", 0, 0, 0, None,None, None)
summary_logger.log(summary_sor)

# ------------------------------ Kötelező munkaidő elérése FÁZIS ----------------------------
summary_sor = log_summary_sor("KOTELEZO_ORA_START", 0, "END", 0, 0, 0, None,None, None)
summary_logger.log(summary_sor)
#csv_keszit(kethavi_akt_teszt, "FSZM_VÉGE.csv", date(vezenyelt_ev, vezenyelt_honap, 1), date(vezenyelt_ev,vezenyelt_honap, honap_hossz))


# Szabadságoltatás akinek csak 1 nap hiányzik hogy meglegyen a kötelező órája
print("Kötelező óra elérése fázis")
# ora idő: START
strat_kotelezo_ora = time.perf_counter()

minusz, plusz = ora_minusz_plusz(kethavi_akt_teszt)
for sztsz, elteres in minusz:
    hiany = elteres * -1
    osszes_vez = copy.deepcopy(kethavi_akt_teszt)
    adott_vez = osszes_vez[sztsz]
    # ÉS IDŐARÁNYOSAN EL VAN MARADVA
    if hiany <= abv[sztsz].munkaido:
        uj = passziv_fszm(adott_vez, 1 , sztsz)

        if uj is not None:
            kethavi_akt_teszt[sztsz] = uj
            continue

        continue


# Akinek több mint 1 nap szabadság hiányzik és időarányosan el van maradva.
minusz, plusz = ora_minusz_plusz(kethavi_akt_teszt)

for sztsz, hiany in minusz:
    uj = kotelezo_ora_elerese_plusz_szabadsag(kethavi_akt_teszt, sztsz)
    if uj is not None:
        kethavi_akt_teszt = uj

# Akinek plusz feladatot kell adni
minusz, plusz = ora_minusz_plusz(kethavi_akt_teszt)
nevek = []
for sztsz, hiany in minusz:
    nevek.append(sztsz)

for ember in nevek:
    teszt_munkaido = munkaido_szamitas(kethavi_akt_teszt[ember], ember)
    while teszt_munkaido < havi_munkaido_oraban[ember]:
        temp = copy.deepcopy(kethavi_akt_teszt)
        uj = kotelezo_ora_elerese(temp, ember)
        if uj is not None:
            kethavi_akt_teszt = uj
            teszt_munkaido = munkaido_szamitas(uj[ember], ember)
        else:
            break

# ora idő: END
end_kotelezo_ora = time.perf_counter()
time_kotelezo_ora = round(end_kotelezo_ora - strat_kotelezo_ora, 3)

summary_sor = log_summary_sor("KOTELEZO_ORA_END", 0, "END", 0, 0, 0, None,None, None)
summary_logger.log(summary_sor)


csv_keszit(kethavi_akt_teszt, f"statisztika/{config.TESZT_ESET}/VEZENYLES_{config.TESZT_ESET}.csv", date(vezenyelt_ev, vezenyelt_honap, 1), date(vezenyelt_ev,vezenyelt_honap, honap_hossz))
#csv_keszit(kethavi_akt_teszt, "ORA_VÉGE.csv", date(vezenyelt_ev, vezenyelt_honap, 1), date(vezenyelt_ev, vezenyelt_honap, 28 ))

# --------- Statisztika kiírása --------------------------------------

# Egyéni pontok, FSZM és nem kaidott FSZM számítása
pontok = []
pontok_2 = []
nem_kiadott_szabadsag = 0

for sztsz, vez in kethavi_akt_teszt.items():
    sor = {}
    # pontszám
    pont = score_abv(vez, sztsz, guritas_vezenyles)
    pontok_2.append(float(round(pont,2)))

    # FSZM darabszám
    fszm_db = 0
    for nap, kod in vez.items():
        if vezenyelt_idoszak(nap) and kod == "FSZM":
            fszm_db += 1

    # szabadság számítás
    db, ora = szabadsag_db_szamlalo(vez, sztsz)
    kotelezo_ora = kotelezo_szabadsag_ora[sztsz]
    munkai = abv[sztsz].munkaido

    hiany_nap = 0

    if ora < kotelezo_ora:
        marad = kotelezo_ora - ora

        if munkai > 0:
            hiany_nap = math.ceil(marad / munkai)

        nem_kiadott_szabadsag += hiany_nap

    sor["sztsz"] = sztsz
    sor["pont"] = pont
    sor["fszm"] = fszm_db
    sor["hiany_nap"] = hiany_nap

    pontok.append(sor)


stat.pontok = pontok_2

minusz, plusz = ora_minusz_plusz(kethavi_akt_teszt)

# Összes órahiány számítása
ossz_orahiany = 0
for sztsz, hiany in minusz:
    ossz_orahiany += -hiany

stat.ossz_orahiany = ossz_orahiany
stat.nem_kiadott_szabi = nem_kiadott_szabadsag
df_pontok = pd.DataFrame(pontok)
df_pontok.to_csv(f"statisztika/{config.TESZT_ESET}/szemelyi_pontok.csv", sep=";", index=False)

# Végeleg nem elosztott fordák megtalálása
vegleg_nem_elosztott = []
el_van = []
for forda in vezenyelt_fordak:
    for sztsz, vez in kethavi_akt_teszt.items():
        for datum, kod in vez.items():
            if forda == kod:
                el_van.append(forda)

for f in vezenyelt_fordak:
    if f not in el_van:
        vegleg_nem_elosztott.append(f)

stat.nem_elosztott_feladat = len(vegleg_nem_elosztott)
stat.elosztott_feladat = len(el_van)
stat.elosztasi_arany = round(1-(len(vegleg_nem_elosztott)/len(vezenyelt_fordak)), 2)

df_nem_elosztott = pd.DataFrame(vegleg_nem_elosztott)
df_nem_elosztott.to_csv(f"statisztika/{config.TESZT_ESET}/nem_elosztott.csv", sep=";", index=False)

df = pd.DataFrame(logger.data)
df.to_csv(f"statisztika/{config.TESZT_ESET}/operation_log.csv", sep=";", index=False)

df_summary = pd.DataFrame(summary_logger.data)
df_summary.to_csv(f"statisztika/{config.TESZT_ESET}/summary_log.csv", sep=";", index=False)

# Futási idők összegzése
idok = [{"elosztas" : time_feladat_elosztas}, {"szabi": time_szabi}, {"kotelezo_ora": time_kotelezo_ora}]
df_idok = pd.DataFrame(idok)
df_idok.to_csv(f"statisztika/{config.TESZT_ESET}/idok.csv", sep=";", index=False)

stat.ido_feladat_elosztas = time_feladat_elosztas
stat.ido_kotelezo_szabi = time_szabi
stat.ido_kotelezo_ora = time_kotelezo_ora
stat.ido_osszes = time_feladat_elosztas + time_szabi + time_kotelezo_ora

df_egyeb = pd.DataFrame([{
    "feladat": len(vezenyelt_fordak),
    "nem_elosztott": len(vegleg_nem_elosztott),
    "Orahiany": ossz_orahiany,
    "nem_szabi": nem_kiadott_szabadsag,
    "leeso_fora": len(leeso_forda),
    "Ossz_kerelem": kert_tavolletek,
    "Sima_csere": sima_csere_siker,
    "Eltolasos skier": csere_elvetel_siker,
    "hibas siker": csere_hibaval_siker
}])
df_egyeb.to_csv(f"statisztika/{config.TESZT_ESET}/egyeb.csv", sep=";", index=False)


file_path = "eredmenyek.csv"

# KÜLÖN NÉV: stat_row, hogy ne keveredjen össze a fenti Pandas 'row' változókkal!
stat_row = stat.to_csv_dict()
fields = list(stat_row.keys())

file_exists = os.path.isfile(file_path)

with open(file_path, mode="a", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=fields,
        delimiter=";"
    )

    # fejléc csak egyszer
    if not file_exists:
        writer.writeheader()

    writer.writerow(stat_row)

