from datetime import datetime


class Autubuszvezeto:
    def __init__(self, sztsz, nev, munkaido, szabadsakeret, felhasznalt_szab, maradek_szab, belepes, kilepes):

        def safe_float(value):
            """Biztonságosan alakít stringet float-tá, kezeli a '-', ',', és üres értéket."""
            try:
                val = str(value).strip()
                if val == "" or val == "-":
                    return 0.0
                return float(val.replace(",", "."))
            except ValueError:
                return 0.0

        self._sztsz = int(sztsz)
        self._nev = nev
        self._munkaido = int(munkaido)
        self._szabadsagkeret = safe_float(szabadsakeret)
        self._felhasznalt_szab = safe_float(felhasznalt_szab)
        self._maradek_szab = safe_float(maradek_szab)
        self._belepes = datetime.strptime(belepes, "%Y.%m.%d")
        self._kilepes = datetime.strptime(kilepes, "%Y.%m.%d")

        self._munkaido_percben = int(munkaido) * 60
        self._szabadsagkeret_percben = int(round(self._szabadsagkeret * 60))
        self._felhasznalt_szab_percben = int(round(self._felhasznalt_szab * 60))
        self._maradek_szab_percben = int(round(self._maradek_szab * 60))
        self._veacs = None

    @property
    def sztsz(self):
        return self._sztsz

    @property
    def veacs(self):
        return self._veacs

    @property
    def nev(self):
        return self._nev

    @property
    def munkaido(self):
        return self._munkaido

    @property
    def szabadsagkeret(self):
        return self._szabadsagkeret

    @property
    def felhasznalt_szab(self):
        return self._felhasznalt_szab

    @felhasznalt_szab.setter
    def felhasznalt_szab(self, value):
        """
        value: float (óra)
        """
        self._felhasznalt_szab = float(value)

    @property
    def maradek_szab(self):
        return self._maradek_szab

    @property
    def belepes(self):
        return self._belepes

    @property
    def kilepes(self):
        return self._kilepes

    @property
    def munkaido_percben(self):
        return self._munkaido_percben

    @property
    def szabadsagkeret_percben(self):
        return self._szabadsagkeret_percben

    @property
    def felhasznalt_szab_percben(self):
        return self._felhasznalt_szab_percben

    @property
    def maradek_szab_percben(self):
        return self._maradek_szab_percben

    @veacs.setter
    def veacs(self, value):
        self._veacs = value


class Ritmus:
    def __init__(self, id, abv, rendszam , tol, ig, hossz, ritmus):
        self._id = id
        self._abv = abv
        self._rendszam = rendszam
        self._tol = tol
        self._ig = ig
        self._hossz = hossz
        self._ritmus = ritmus

    @property
    def id(self):
        return self._id

    @property
    def abv(self):
        return self._abv

    @property
    def rendszam(self):
        return self._rendszam

    @property
    def tol(self):
        return self._tol

    @property
    def ig(self):
        return self._ig

    @property
    def hossz(self):
        return self._hossz

    @property
    def ritmus(self):
        return self._ritmus



class Forda:
    def __init__(self, datum, forda, forda_nev, kezdes, vegzes, munkaido, felett_50km, jel_ido, vez_ido, npih):
        self._egyedi_kod = datum + "_" + forda
        self._datum = datum
        self._forda = forda
        self._forda_nev = forda_nev
        self._felett_50km = int(felett_50km)
        self._npih = int(npih)

        # KEZDÉS
        kezdes_ido = kezdes.split(':')
        kezdes_ora = int(kezdes_ido[0])
        kezdes_perc = int(kezdes_ido[1])
        self._kezdes = kezdes_ora * 60 + kezdes_perc

        # VÉGZÉS
        vegzes_ido = vegzes.split(':')
        vegzes_ora = int(vegzes_ido[0])
        vegzes_perc = int(vegzes_ido[1])
        self._vegzes = vegzes_ora * 60 + vegzes_perc

        # MUNKAIDŐ
        munkaido_ido = munkaido.split(':')
        munkaido_ora = int(munkaido_ido[0])
        munkaido_perc = int(munkaido_ido[1])
        self._munkaido = munkaido_ora * 60 + munkaido_perc

        # JELENTÉSI IDŐ
        jel_ido_reszek = jel_ido.split(':')
        jel_ido_ora = int(jel_ido_reszek[0])
        jel_ido_perc = int(jel_ido_reszek[1])
        self._jel_ido = jel_ido_ora * 60 + jel_ido_perc

        # VEZETÉSI IDŐ
        vez_ido_reszek = vez_ido.split(':')
        vez_ido_ora = int(vez_ido_reszek[0])
        vez_ido_perc = int(vez_ido_reszek[1])
        self._vez_ido = vez_ido_ora * 60 + vez_ido_perc


    @property
    def egyedi_kod(self):
        return self._egyedi_kod

    @property
    def datum(self):
        return self._datum

    @property
    def forda(self):
        return self._forda

    @property
    def forda_nev(self):
        return self._forda_nev

    @property
    def kezdes(self):
        return self._kezdes

    @property
    def vegzes(self):
        return self._vegzes

    @property
    def munkaido(self):
        return self._munkaido

    @property
    def felett_50km(self):
        return self._felett_50km

    @property
    def jel_ido(self):
        return self._jel_ido

    @property
    def vez_ido(self):
        return self._vez_ido

    @property
    def npih(self):
        return self._npih


class Feladatcsoport:
    def __init__(self, kod, nev):
        self._kod = kod
        self._nev = nev

        self._autobuszvezetok = []
        self._fordak = []

    @property
    def kod(self):
        return self._kod

    @property
    def nev(self):
        return self._nev

    @property
    def autobuszvezetok(self):
        return self._autobuszvezetok

    @property
    def fordak(self):
        return self._fordak


class OperationLogger:
    def __init__(self):
        self.data = []
        self._muvelet = 0
        self._strategia = 0# belső számláló

    def uj_muvelet_id(self):
        self._muvelet += 1
        return self._muvelet

    def uj_strategia_id(self):
        self._strategia += 1
        return self._strategia

    def log(self, sor):
        self.data.append(sor)


class Stat:
    def __init__(self, teszt_id, blokkos, melyseg, eltolas, hibaszam):
        self.teszt_id = teszt_id

        # --- PARAMÉTEREK ---
        self.blokkos = blokkos
        self.melyseg = melyseg
        self.eltolas = eltolas
        self.hibaszam = hibaszam

        # --- FELADAT STAT ---
        self.osszes_feladat = 0
        self.kerelmek_szama = 0
        self.leeso_feladat = 0
        self.elosztott_feladat = 0
        self.nem_elosztott_feladat = 0
        self.elosztasi_arany = 0

        # --- SZABADSÁG ÉS ÓRA ---
        self.nem_kiadott_szabi = 0
        self.ossz_orahiany = 0

        # --- FUTÁSI IDŐK ---
        self.ido_feladat_elosztas = 0
        self.ido_kotelezo_szabi = 0
        self.ido_kotelezo_ora = 0
        self.ido_osszes = 0

        # --- BLOKKOS ---
        self.blokkos_proba = 0
        self.blokkos_siker = 0
        self.blokkos_blokk_meret_sum = 0
        self.blokkos_blokk_db = 0

        # --- CSERE ---
        self.csere_proba = 0
        self.csere_siker = 0
        self.csere_lanchossz_sum = 0
        self.csere_lanchossz_db = 0

        # --- ELTOLÁS ---
        self.eltolas_proba = 0
        self.eltolas_siker = 0
        self.eltolas_mertek_sum = 0
        self.eltolas_db = 0

        # --- HIBÁVAL ---
        self.hibaval_proba = 0
        self.hibaval_siker = 0
        self.hibaszam_sum = 0
        self.hibaszam_db = 0

        # ==================================================
        # 🆕 FELADAT ELOSZTÁS MEGOSZLÁS és próba
        # ==================================================
        self.fe_blokkos = 0
        self.fe_csere = 0
        self.fe_eltolas = 0
        self.fe_hibaval = 0
        self.fe_blokkos_proba = 0
        self.fe_csere_proba = 0
        self.fe_eltolas_proba = 0
        self.fe_hibaval_proba = 0
        self.fe_sikertelen = 0

        # --- PONTSZÁM ---
        self.pontok = []

    # ==================================================
    # 🔢 NÖVELŐ FÜGGVÉNYEK
    # ==================================================

    def add_blokkos(self, siker, blokk_meret=None):
        self.blokkos_proba += 1
        if siker:
            self.blokkos_siker += 1
            if blokk_meret is not None:
                self.blokkos_blokk_meret_sum += blokk_meret
                self.blokkos_blokk_db += 1

    def add_csere(self, siker, lanchossz=None):
        self.csere_proba += 1
        if siker:
            self.csere_siker += 1
            if lanchossz is not None:
                self.csere_lanchossz_sum += lanchossz
                self.csere_lanchossz_db += 1

    def add_eltolas(self, siker, mertek=None):
        self.eltolas_proba += 1
        if siker:
            self.eltolas_siker += 1
            if mertek is not None:
                self.eltolas_mertek_sum += mertek
                self.eltolas_db += 1

    def add_hibaval(self, siker, hibaszam=None):
        self.hibaval_proba += 1
        if siker:
            self.hibaval_siker += 1
            if hibaszam is not None:
                self.hibaszam_sum += hibaszam
                self.hibaszam_db += 1

    def add_pont(self, pont):
        self.pontok.append(pont)

    # ==================================================
    # 🆕 FELADAT ELOSZTÁS TÍPUS
    # ==================================================

    def add_feladat_elosztas(self, tipus):
        """
        tipus:
            "blokkos"
            "csere"
            "eltolas"
            "hibaval"
            "sikertelen"
        """

        if tipus == "blokkos":
            self.fe_blokkos += 1
        elif tipus == "csere":
            self.fe_csere += 1
        elif tipus == "eltolas":
            self.fe_eltolas += 1
        elif tipus == "hibaval":
            self.fe_hibaval += 1
        elif tipus == "sikertelen":
            self.fe_sikertelen += 1

    # ==================================================
    # 📊 SEGÉD
    # ==================================================

    def _atlag(self, osszeg, db):
        return round(osszeg / db, 3) if db > 0 else 0

    def _arany(self, siker, proba):
        return round(siker / proba, 3) if proba > 0 else 0

    def _pont_statisztika(self):
        if not self.pontok:
            return 0, 0, 0, 0

        import statistics

        ossz = sum(self.pontok)
        atlag = round(statistics.mean(self.pontok), 2)
        szoras = round(statistics.pstdev(self.pontok), 2)
        median = round(statistics.median(self.pontok), 2)

        return ossz, atlag, szoras, median

    def szamol(self):
        if self.osszes_feladat > 0:
            self.elosztasi_arany = self.elosztott_feladat / self.osszes_feladat

    # ==================================================
    # 📄 CSV
    # ==================================================



    def print_stat(stat):

        print("\n" + "=" * 50)
        print("📊 TESZT STATISZTIKA")
        print("=" * 50)

        # --- PARAMÉTEREK ---
        print("\n--- PARAMÉTEREK ---")
        print(f"Teszt ID: {stat.teszt_id}")
        print(f"Blokkos: {stat.blokkos}")
        print(f"Mélység: {stat.melyseg}")
        print(f"Eltolás max: {stat.eltolas}")
        print(f"Hibaszám max: {stat.hibaszam}")

        # --- FELADAT ---
        print("\n--- FELADAT STAT ---")
        print(f"Összes feladat: {stat.osszes_feladat}")
        print(f"Elosztott: {stat.elosztott_feladat}")
        print(f"Nem elosztott: {stat.nem_elosztott_feladat}")
        print(f"Elosztási arány: {round(stat.elosztasi_arany, 3)}")

        # --- SZABADSÁG / ÓRA ---
        print("\n--- SZABADSÁG / ÓRA ---")
        print(f"Nem kiadott szabadság: {stat.nem_kiadott_szabi}")
        print(f"Össz órahiány: {stat.ossz_orahiany}")

        # --- IDŐK ---
        print("\n--- FUTÁSI IDŐK ---")
        print(f"Feladat elosztás idő: {stat.ido_feladat_elosztas}")
        print(f"Kötelező szabadság idő: {stat.ido_kotelezo_szabi}")
        print(f"Kötelező óra idő: {stat.ido_kotelezo_ora}")
        print(f"Összes idő: {stat.ido_osszes}")

        # --- BLOKKOS ---
        print("\n--- BLOKKOS ---")
        blokkos_arany = stat.blokkos_siker / stat.blokkos_proba if stat.blokkos_proba else 0
        blokk_atlag = stat.blokkos_blokk_meret_sum / stat.blokkos_blokk_db if stat.blokkos_blokk_db else 0

        print(f"Próba: {stat.blokkos_proba}")
        print(f"Siker: {stat.blokkos_siker}")
        print(f"Sikerarány: {round(blokkos_arany, 3)}")
        print(f"Átlag blokk méret: {round(blokk_atlag, 2)}")

        # --- CSERE ---
        print("\n--- CSERE ---")
        csere_arany = stat.csere_siker / stat.csere_proba if stat.csere_proba else 0
        csere_atlag = stat.csere_lanchossz_sum / stat.csere_lanchossz_db if stat.csere_lanchossz_db else 0

        print(f"Próba: {stat.csere_proba}")
        print(f"Siker: {stat.csere_siker}")
        print(f"Sikerarány: {round(csere_arany, 3)}")
        print(f"Átlag lánchossz: {round(csere_atlag, 2)}")

        # --- ELTOLÁS ---
        print("\n--- ELTOLÁS ---")
        eltolas_arany = stat.eltolas_siker / stat.eltolas_proba if stat.eltolas_proba else 0
        eltolas_atlag = stat.eltolas_mertek_sum / stat.eltolas_db if stat.eltolas_db else 0

        print(f"Próba: {stat.eltolas_proba}")
        print(f"Siker: {stat.eltolas_siker}")
        print(f"Sikerarány: {round(eltolas_arany, 3)}")
        print(f"Átlag eltolas: {round(eltolas_atlag, 2)}")

        # --- HIBÁVAL ---
        print("\n--- HIBÁVAL ---")
        hibaval_arany = stat.hibaval_siker / stat.hibaval_proba if stat.hibaval_proba else 0
        hibaval_atlag = stat.hibaszam_sum / stat.hibaszam_db if stat.hibaszam_db else 0

        print(f"Próba: {stat.hibaval_proba}")
        print(f"Siker: {stat.hibaval_siker}")
        print(f"Sikerarány: {round(hibaval_arany, 3)}")
        print(f"Átlag hibaszám: {round(hibaval_atlag, 2)}")

        # --- FELOSZTÁS MEGOSZLÁS ---
        print("\n--- FELADAT ELOSZTÁS MEGOSZLÁS ---")
        print(f"Blokkos: {stat.fe_blokkos}")
        print(f"Csere: {stat.fe_csere}")
        print(f"Eltolás: {stat.fe_eltolas}")
        print(f"Hibával: {stat.fe_hibaval}")
        print(f"Sikertelen: {stat.fe_sikertelen}")

        print("\n" + "=" * 50 + "\n")

    def to_csv_dict(self):

        import statistics

        # --- ALAP SZÁMÍTÁSOK ---
        self.szamol()

        blokkos_sikerarany = self.blokkos_siker / self.blokkos_proba if self.blokkos_proba else 0
        csere_sikerarany = self.csere_siker / self.csere_proba if self.csere_proba else 0
        eltolas_sikerarany = self.eltolas_siker / self.eltolas_proba if self.eltolas_proba else 0
        hibaval_sikerarany = self.hibaval_siker / self.hibaval_proba if self.hibaval_proba else 0

        csere_atlag = self.csere_lanchossz_sum / self.csere_lanchossz_db if self.csere_lanchossz_db else 0
        eltolas_atlag = self.eltolas_mertek_sum / self.eltolas_db if self.eltolas_db else 0
        hibaval_atlag = self.hibaszam_sum / self.hibaszam_db if self.hibaszam_db else 0

        # --- PONT STAT ---
        if self.pontok:
            ossz_pont = sum(self.pontok)
            pont_max = max(self.pontok)
            pont_atlag = statistics.mean(self.pontok)
            pont_szoras = statistics.pstdev(self.pontok)
            pont_median = statistics.median(self.pontok)
        else:
            ossz_pont = pont_max = pont_atlag = pont_szoras = pont_median = 0

        # --- DICT ---
        return {

            # PARAMÉTEREK
            "teszt_id": self.teszt_id,
            "blokkos": self.blokkos,
            "melyseg": self.melyseg,
            "eltolas": self.eltolas,
            "hibaszam": self.hibaszam,

            # FELADAT
            "osszes_feladat": self.osszes_feladat,
            "kerelmek_szama": self.kerelmek_szama,
            "leeso_feladat": self.leeso_feladat,
            "elosztott_feladat": self.elosztott_feladat,
            "nem_elosztott_feladat": self.nem_elosztott_feladat,
            "elosztasi_arany": round(self.elosztasi_arany, 4),

            # SZABADSÁG / ÓRA
            "nem_kiadott_szabadsag": self.nem_kiadott_szabi,
            "ossz_orahiany": self.ossz_orahiany,

            # IDŐK
            "ido_feladat_elosztas": self.ido_feladat_elosztas,
            "ido_kotelezo_szabi": self.ido_kotelezo_szabi,
            "ido_kotelezo_ora": self.ido_kotelezo_ora,
            "ido_osszesen": self.ido_osszes,

            # BLOKKOS
            "blokkos_proba": self.blokkos_proba,
            "blokkos_siker": self.blokkos_siker,
            "blokkos_sikerarany": round(blokkos_sikerarany, 4),

            # CSERE
            "csere_proba": self.csere_proba,
            "csere_siker": self.csere_siker,
            "csere_sikerarany": round(csere_sikerarany, 4),
            "csere_atlag_lanchossz": round(csere_atlag, 3),

            # ELTOLÁS
            "eltolas_proba": self.eltolas_proba,
            "eltolas_siker": self.eltolas_siker,
            "eltolas_sikerarany": round(eltolas_sikerarany, 4),
            "eltolas_atlag": round(eltolas_atlag, 3),

            # HIBÁVAL
            "hibaval_proba": self.hibaval_proba,
            "hibaval_siker": self.hibaval_siker,
            "hibaval_sikerarany": round(hibaval_sikerarany, 4),
            "hibaval_atlag_hibaszam": round(hibaval_atlag, 3),

            # PONT
            "ossz_pont": ossz_pont,
            "pont_egyeni_max": pont_max,
            "pont_atlag": round(pont_atlag, 2),
            "pont_szoras": round(pont_szoras, 2),
            "pont_median": round(pont_median, 2),

            #Feladat elostás rész
            "FE_blokkos_proba": self.fe_blokkos_proba,
            "FE_blokkos" : self.fe_blokkos,
            "FE_csere_proba": self.fe_csere_proba,
            "FE_csere" : self.fe_csere,
            "FE_eltolas_proba": self.fe_eltolas_proba,
            "FE_eltolas" : self.fe_eltolas,
            "FE_hibaval_proba": self.fe_hibaval_proba,
            "FE_hibaval" : self.fe_hibaval,
            "FE_nem_elosztott" : self.fe_sikertelen,

        }