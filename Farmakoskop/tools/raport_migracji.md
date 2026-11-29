# Raport migracji Farmakologia.xlsx → data/*.json

| Kategoria | Grupy | Substancje | Leki | Wskazania |
|---|---|---|---|---|
| szczepionki | 1 | 16 | 28 | 5 |
| leki-hipotensyjne | 13 | 46 | 150 | 17 |
| leki-przeciwcukrzycowe | 12 | 23 | 62 | 15 |
| leki-hipolipemizujace | 5 | 14 | 38 | 5 |
| leki-przeciwkrzepliwe | 2 | 5 | 27 | 5 |
| leki-przeciwdepresyjne | 9 | 13 | 56 | 7 |
| antybiotyki | 11 | 25 | 74 | 2 |
| nlpz | 0 | 0 | 0 | 0 |

Producenci: 73

## Niespójności (5)
- Producenci › Neuraxpharm: zapis „UE/ DE” (brak spacji)
- Producenci › Cheplapharm: zapis „UE/ DE” (brak spacji)
- Szczepienia › Tdap: wpisana Efluelda (szczepionka przeciw grypie) – do weryfikacji
- DM2 › Agoniści receptora GLP-1 › Semaglutyd p.o.: dawkowanie „@@@” (pominięte)
- Nazwa „Bympero” u różnych producentów: Bisoprolol + Peryndopryl (krka), Nebiwolol + HCT (menarini)

## Poprawione literówki (6)
- NT › Diuretyki: „HYDROCHLORO-
TIAZYD” → „HYDROCHLOROTIAZYD”
- NT › β-blokery (1): „niedokrienna” → „niedokrwienna”
- NT Łączone › ARB + CRB: „AMDLODYPINA” → „AMLODYPINA”
- Normolipemizujące › Statyny + leki normotensyjne: „ATORWASTATYA” → „ATORWASTATYNA”
- Normolipemizujące › Statyny + leki normotensyjne: „ATORWASTATYA” → „ATORWASTATYNA”
- P-depresyjne › SSRI - inh. zwrotnego wychwytu serotoniny: „Flueoksetyna EGIS” → „Fluoksetyna EGIS”

## Do potwierdzenia (1)
- Berlin-Chemie: kraj IT (koncern Menarini), siedziba w Niemczech

## Warianty (1)
- P-krzepliwe › DOAC (doustne bezpośrednie antykoagulanty) › Telexer: osobny wariant „180 szt.”

## Nerki (100)
- NT › Amlodypina: NIE → nie
- NT › Lacydypina: TAK → tak
- NT › Lerkanidypina: NIE → nie
- NT › Nitrendypina: NIE → nie
- NT › Werapamil: +/- → ostroznie
- NT › Werapamil SR: +/- → ostroznie
- NT › Hydrochlorotiazyd: TAK → tak
- NT › Indapamid: TAK → tak
- NT › Indapamid SR: TAK → tak
- NT › Spironolakton: TAK → tak
- NT › Furosemid: NIE → nie
- NT › Torasemid: NIE → nie
- NT › Ramipryl: TAK → tak
- NT › Peryndopryl: TAK → tak
- NT › Enalapryl: +/- → ostroznie
- NT › Cilazapryl: TAK → tak
- NT › Walsartan: NIE → nie
- NT › Telmisartan: NIE → nie
- NT › Losartan: NIE → nie
- NT › Kandesartan: TAK → tak
- NT › Bisoprolol: — → None
- NT › Metoprolol SR: — → None
- NT › Nebiwolol: — → None
- NT › Karwedilol: — → None
- DM2 › Metformina: TAK → tak
- DM2 › Pioglitazon: NIE → nie
- DM2 › Linagliptyna: NIE → nie
- DM2 › Sitagliptyna: TAK → tak
- DM2 › Wildagliptyna: TAK → tak
- DM2 › Dulaglutyd: TAK → tak
- DM2 › Liraglutyd: NIE → nie
- DM2 › Semaglutyd s.c.: NIE → nie
- DM2 › Semaglutyd p.o.: NIE → nie
- DM2 › Tirzepatyd: NIE → nie
- DM2 › Dapagliflozyna: T/N → zalezy
- DM2 › Empagliflozyna: T/N → zalezy
- DM2 › Kanagliflozyna: TAK → tak
- DM2 › Gliklazyd: TAK → tak
- DM2 › Glimepiryd: TAK → tak
- DM2 › Akarboza: — → None
- DM2 › Glargine: — → None
- DM2 › Detemir: — → None
- DM2 › Degludec: — → None
- Normolipemizujące › Atorwastatyna: NIE → nie
- Normolipemizujące › Rozuwastatyna: TAK → tak
- Normolipemizujące › Lowastatyna: NIE → nie
- Normolipemizujące › Pitawastatyna: TAK → tak
- Normolipemizujące › Simwastatyna: TAK → tak
- Normolipemizujące › Ezetymib: NIE → nie
- Normolipemizujące › Fenofibrat: TAK → tak
- Normolipemizujące › Ciprofibrat: TAK → tak
- Normolipemizujące › Atorwastatyna + Ezetymib: — → None
- Normolipemizujące › Rozuwastatyna + Ezetymib: — → None
- Normolipemizujące › Atorwastatyna + Amlodypina: — → None
- Normolipemizujące › Atorwastatyna + Amlodypina + Peryndopryl: — → None
- Normolipemizujące › Rozuwastatyna + Walsartan: — → None
- Normolipemizujące › Rozuwastatyna + Peryndopryl + Indapamid: — → None
- P-krzepliwe › Apiksaban: NIE* → zalezy
- P-krzepliwe › Dabigatran: TAK → tak
- P-krzepliwe › Rywaroksaban: TAK → tak
- P-krzepliwe › Acenokumarol: — → None
- P-krzepliwe › Warfaryna: — → None
- P-depresyjne › Fluoksetyna: — → None
- P-depresyjne › Sertralina: — → None
- P-depresyjne › Citalopram: — → None
- P-depresyjne › Escitalopram: — → None
- P-depresyjne › Duloksetyna: — → None
- P-depresyjne › Wenlafaksyna: — → None
- P-depresyjne › Reboksetyna: — → None
- P-depresyjne › Trazodon: — → None
- P-depresyjne › Bupropion: — → None
- P-depresyjne › Mirtazapina: — → None
- P-depresyjne › Mianseryna: — → None
- P-depresyjne › Amitryptylina: — → None
- P-depresyjne › Wortioksetyna: — → None
- Antybiotyki › Penicylina V: — → None
- Antybiotyki › Amoksycylina: — → None
- Antybiotyki › Amoksycylina + Kw. klawulanowy: — → None
- Antybiotyki › Kloksacylina: — → None
- Antybiotyki › Cefadroksyl (I): — → None
- Antybiotyki › Cefaklor (II): — → None
- Antybiotyki › Cefuroksymu aksetyl (II): — → None
- Antybiotyki › Cefiksym: — → None
- Antybiotyki › Azytromycyna: — → None
- Antybiotyki › Erytromycyna: — → None
- Antybiotyki › Klarytromycyna: — → None
- Antybiotyki › Klindamycyna: — → None
- Antybiotyki › Gentamycyna: — → None
- Antybiotyki › Netylmycyna: — → None
- Antybiotyki › Tobramycyna: — → None
- Antybiotyki › Ryfaksymina: — → None
- Antybiotyki › Trimetoprim: — → None
- Antybiotyki › Trimetoprim + Sulfametoksazol: — → None
- Antybiotyki › Metronidazol: — → None
- Antybiotyki › Furazydyna: — → None
- Antybiotyki › Ciprofloksacyna: — → None
- Antybiotyki › Lewofloksacyna: — → None
- Antybiotyki › Mupirocyna: — → None
- Antybiotyki › Kwas fusydowy: — → None
- Antybiotyki › Kw. fusydowy + Hydrokortyzon: — → None
