# Szakdolgozat-GruberKornel
Algorithmic Generation of Monthly Bus Driver Schedules

# Szakdolgozat – Buszsofőrök havi vezénylésének algoritmikus előállítása

Ez a repozitórium a buszsofőrök havi vezénylési tervének automatizált, algoritmikus előállítását megvalósító szakdolgozati projektet tartalmazza.

-----

## Repozitórium elérése

A projekt forráskódja az alábbi hivatkozáson érhető el:  
`https://github.com/gruberkornel98-dev/Szakdolgozat-GruberKornel.git`


## Rendszerkövetelmények és függőségek

  * **Python verzió:** Python 3.10 vagy újabb
  * **Szükséges Python könyvtárak:** `pandas`, `numpy`, `holidays`

A függőségek telepítése helyi környezetben:

``` bash
pip install pandas numpy holidays

```

-----

## A program felépítése és projektstruktúra

A rendszer modularizált felépítésű, az egyes feladatkörök külön fájlokba vannak kiszervezve:

  * **`config.py`**: A futtatási paramétereket és konfigurációs változókat (pl. keresési mélység, eltolás, megengedett hibák, teszteset azonosító) tartalmazó modul.
  * **`main.py`**: A globális időszakbeállításokért (év, hónap) és a használt kódkészletek felépítéséért felelős modul.
  * **`classes.py`**: Az adatstruktúrákat és üzleti objektumokat defináló osztályok gyűjteménye:
      * `Autubuszvezeto`: Sofőrök adatai, munkaidő-kerete, szabadság- és munkaidő-nyilvántartása.
      * `Ritmus`: Sofőrök alapértelmezett munkarendjei/beosztásai.
      * `Forda`: Egyes napi fordák paraméterei (kezdés, végzés, munkaidő, vezetés, pihenőidő).
      * `Stat`: A tesztfuttatások statisztikáinak és mutatóinak gyűjtésére szolgáló osztály.
      * `OperationLogger`: A végrehajtott műveletek és stratégiák naplózója.
  * **`read.py`**: Bemeneti adatfájlok beolvasása és előfeldolgozása, segédmátrixok (pl. napi pihenőidők mátrixa) előállítása.
  * **`functions.py`**: A vezényléskészítés segédfüggvényei, szabály- és korlátozásellenőrzők, loggerek, csere- és eltolási algoritmusok.
  * **`megoldo.py`**: A vezénylésgeneráló algoritmus fő törzse, amely a fázis alapú feldolgozási folyamatot koordinálja.
  * **`run_github.py`**: Belépési pont a GitHub Actions automatizált tesztekhez.
  * **`run_single.py`**: Belépési pont egyedi helyi tesztfuttatásokhoz.
  * **`run_tests.py`**: Kötegelt tesztfuttató szkript több paraméterkombináció egymás utáni ellenőrzésére.

-----

## A program működési logikája

A beosztás-előállítási algoritmus több, egymásra épülő fázisban dolgozza fel az adatokat:

1.  **Alapstruktúra és gurgatás előállítása:**
    
      * Bemeneti adatok (névsorok, fordaadatok, távollétek és ritmusok) betöltése.
      * Gurítási hálózat előállítása az előre megadott ritmusok alapján.
      * A távolléti kérelmek felülírják a ritmust; a kieső/leeső fordák összegyűjtésre kerülnek.
      * Kéhavi összefűzéses ellenőrzés a szabályok betartására.

2.  **1. Fázis – Leeső fordák elosztása:**
    
      * **Blokkos elosztás:** A leeső fordák összefüggő blokkokba rendezése és kiosztása a szabad kapacitással rendelkező sofőrök között.
      * **Láncolatos csere és eltolás:** A fennmaradó feladatok elosztása láncolatos feladatcserével (`feladat_csere`), eltolásos módszerrel (`feladat_csere_elvetellel`), illetve szükség esetén engedményes/hibatűrő cserével (`feladat_csere_hibaval`).

3.  **2. Fázis – Kötelező szabadságok kiadása (FSZM):**
    
      * A fennmaradó szabadságkeretek és kötelező kiadási előírások alapján a szabadságok beillesztése a munkatervbe a jogszabályi feltételek betartásával.

4.  **3. Fázis – Kötelező munkaidő elérése:**
    
      * A munkaidő-alulvállalások (hiányzó órák) korrigálása passzív szabadság kiadásával vagy plusz feladatok hozzárendelésével.

5.  **Statisztika és eredmények mentése:**
    
      * Pontszámítások, egyéni mutatók, futási idők és naplófájlok előállítása és elmentése a `statisztika/<teszt_id>/` mappába, valamint az `eredmenyek.csv` fájlba.

-----

## Futtatás

### 1\. Futtatás GitHub Actions segítségével

A repozitóriumban be van állítva egy GitHub Actions munkafolyamat (`Egyedi Teszt Futtatasa`), amely lehetővé teszi a modell tesztelését és futtatását közvetlenül a GitHub felületéről.

**Lépések a futtatáshoz:**

1.  Nyisd meg a repozitóriumot a GitHubon: `https://github.com/gruberkornel98-dev/Szakdolgozat-GruberKornel.git`.
2.  Navigálj az **Actions** fülre.
3.  A bal oldali sávban válaszd ki az **Egyedi Teszt Futtatasa** munkafolyamatot.
4.  Kattints a jobb oldalon megjelenő **Run workflow** gombra.
5.  Állítsd be a futtatási paramétereket:
      * **Teszteset azonosítója (`teszt_eset`):** A futtatni kívánt teszteset száma (pl. `999`).
      * **Kérelmek szintje (`kerelmek`):** A kérelmek feldolgozási szintje (`1`, `2`, `3`, `4`; alapértelmezett: `1`).
      * **Keresési mélység / Lánchossz (`melyseg`):** A keresési algoritmus mélysége (`1`, `2`, `3`, `4`, `5`; alapértelmezett: `3`).
      * **Eltolás mértéke (`eltolas`):** Az eltolás beállítása (`0` = kikapcsolva; opciók: `0`, `1`, `2`, `3`).
      * **Megengedett hibaszám (`hiba`):** A megengedett hibák korlátja (`0` = kikapcsolva; opciók: `0`, `1`, `2`, `3`).
6.  Indítsd el a folyamatot a zöld **Run workflow** gombra kattintva.

**Eredmények letöltése:**  
A munkafolyamat lefutása után a generált kimenetek a futtatás részletező oldaláról, az **Artifacts** szekcióból tölthetők le:

  * **`statisztika/`** mappa
  * **`eredmenyek.csv`** fájl


### 2\. Helyi futtatás

Egyedi helyi teszt futtatása a `run_single.py` beállításaival:

``` bash
python run_single.py

```

GitHub környezetet szimuláló futtatás a környezeti változók alapján:

``` bash
python run_github.py

```

Több teszteset kötegelt futtatása:

``` bash
python run_tests.py

```

-----

-----

## Szerző

  * **Gruber Kornél**
