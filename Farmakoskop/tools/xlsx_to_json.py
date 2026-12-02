#!/usr/bin/env python3
"""Jednorazowa migracja Farmakologia.xlsx -> data/*.json.

Użycie (z katalogu projektu):
    python3 tools/xlsx_to_json.py Farmakologia.xlsx data

Wymaga tylko biblioteki standardowej Pythona. Po migracji drukuje raport
(liczby, niespójności, automatycznie zaproponowane etykiety i tagi wskazań),
który zapisuje także do tools/raport_migracji.md.
"""
import json
import os
import re
import sys
import unicodedata
import zipfile
import xml.etree.ElementTree as ET

NS = {
    'm': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'rel': 'http://schemas.openxmlformats.org/package/2006/relationships',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'xdr': 'http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing',
}
M = '{%s}' % NS['m']
A = '{%s}' % NS['a']
XDR = '{%s}' % NS['xdr']

REPORT = []


def report(section, msg):
    REPORT.append((section, msg))


# --------------------------------------------------------------- narzędzia

def slug(text):
    t = unicodedata.normalize('NFKD', text.replace('ł', 'l').replace('Ł', 'L'))
    t = ''.join(c for c in t if not unicodedata.combining(c)).lower()
    t = t.replace('β', 'b').replace('α', 'a').replace('+', ' ')
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    return t


def col_index(letters):
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n


def split_ref(ref):
    m = re.match(r'([A-Z]+)(\d+)', ref)
    return int(m.group(2)), col_index(m.group(1))


def clean(v):
    if v is None:
        return None
    v = v.replace('\xa0', ' ').strip()
    return v or None


def cap_name(text):
    """AMLODYPINA -> Amlodypina, SEMAGLUTYD s.c. -> Semaglutyd s.c.; skróty HCT/SR/XR zostają."""
    if text is None:
        return None
    keep = {'HCT', 'SR', 'XR', 'MR', 'ODT'}
    words = re.split(r'(\s+|-)', text)
    out = []
    for w in words:
        if w.upper() in keep or re.fullmatch(r'\(?[IVX]+\)?', w):
            out.append(w.upper())
        elif len(w) > 1 and w.isupper():
            out.append(w.lower())
        else:
            out.append(w)
    res = ''.join(out)
    return res[0].upper() + res[1:] if res else res


# --------------------------------------------------------------- odczyt xlsx

class Workbook:
    def __init__(self, path):
        self.z = zipfile.ZipFile(path)
        self.shared = self._shared()
        self.sheets = self._sheets()

    def _xml(self, name):
        return ET.fromstring(self.z.read(name))

    def _shared(self):
        root = self._xml('xl/sharedStrings.xml')
        return [''.join(t.text or '' for t in si.iter(M + 't')) for si in root.findall('m:si', NS)]

    def _rels(self, path):
        d, f = os.path.split(path)
        rp = d + '/_rels/' + f + '.rels'
        if rp not in self.z.namelist():
            return {}
        root = self._xml(rp)
        out = {}
        for r in root:
            tgt = r.get('Target')
            if tgt.startswith('/'):
                tgt = tgt[1:]
            else:
                tgt = os.path.normpath(os.path.join(d, tgt)).replace('\\', '/')
            out[r.get('Id')] = (r.get('Type').rsplit('/', 1)[-1], tgt)
        return out

    def _sheets(self):
        wb = self._xml('xl/workbook.xml')
        rels = self._rels('xl/workbook.xml')
        out = {}
        for sh in wb.find('m:sheets', NS):
            rid = sh.get('{%s}id' % NS['r'])
            out[sh.get('name')] = rels[rid][1]
        return out

    def sheet(self, name):
        path = self.sheets[name]
        root = self._xml(path)
        cells = {}
        for c in root.iter(M + 'c'):
            t = c.get('t')
            v = c.find('m:v', NS)
            if t == 'inlineStr':
                val = ''.join(x.text or '' for x in c.iter(M + 't'))
            elif v is None:
                continue
            elif t == 's':
                val = self.shared[int(v.text)]
            else:
                val = v.text
            val = clean(val)
            if val is not None:
                cells[split_ref(c.get('r'))] = val
        merges = []
        mc = root.find('m:mergeCells', NS)
        if mc is not None:
            for m in mc:
                a, b = m.get('ref').split(':')
                merges.append((split_ref(a), split_ref(b)))
        rels = self._rels(path)
        comments, boxes = {}, []
        for typ, tgt in rels.values():
            if typ == 'comments':
                croot = self._xml(tgt)
                for cm in croot.iter(M + 'comment'):
                    txt = ''.join(t.text or '' for t in cm.iter(M + 't'))
                    txt = re.sub(r'^[^\n:]{2,40}:\s*\n', '', txt)  # autor komentarza
                    comments[split_ref(cm.get('ref'))] = txt.strip()
            elif typ == 'drawing':
                droot = self._xml(tgt)
                for anc in droot:
                    fr = anc.find(XDR + 'from')
                    if fr is None:
                        continue
                    paras = []
                    for p in anc.iter(A + 'p'):
                        paras.append(''.join(x.text or '' for x in p.iter(A + 't')))
                    text = '\n'.join(paras).strip()
                    if text:
                        boxes.append({'row': int(fr.find(XDR + 'row').text) + 1,
                                      'col': int(fr.find(XDR + 'col').text) + 1,
                                      'text': text})
        return Sheet(name, cells, merges, comments, boxes)


class Sheet:
    def __init__(self, name, cells, merges, comments, boxes):
        self.name, self.cells, self.merges = name, cells, merges
        self.comments, self.boxes = comments, boxes
        self.max_row = max((r for r, _ in cells), default=0)

    def get(self, r, c):
        return self.cells.get((r, c))

    def get_merged(self, r, c):
        """Wartość z uwzględnieniem scalonych komórek (lewy-górny róg)."""
        v = self.cells.get((r, c))
        if v is not None:
            return v
        for (r1, c1), (r2, c2) in self.merges:
            if r1 <= r <= r2 and c1 <= c <= c2:
                return self.cells.get((r1, c1))
        return None


# --------------------------------------------------------------- słowniki

KRAJE = {
    'PL': ('Polska', True), 'AT': ('Austria', True), 'BE': ('Belgia', True), 'CZ': ('Czechy', True),
    'DE': ('Niemcy', True), 'DK': ('Dania', True), 'ES': ('Hiszpania', True), 'FI': ('Finlandia', True),
    'FR': ('Francja', True), 'HU': ('Węgry', True), 'IT': ('Włochy', True), 'NL': ('Holandia', True),
    'SE': ('Szwecja', True), 'SI': ('Słowenia', True), 'SK': ('Słowacja', True), 'IE': ('Irlandia', True),
    'PT': ('Portugalia', True), 'GR': ('Grecja', True), 'HR': ('Chorwacja', True), 'LT': ('Litwa', True),
    'LV': ('Łotwa', True), 'EE': ('Estonia', True), 'RO': ('Rumunia', True), 'BG': ('Bułgaria', True),
    'LU': ('Luksemburg', True), 'CY': ('Cypr', True), 'MT': ('Malta', True),
    'GB': ('Wielka Brytania', False), 'CH': ('Szwajcaria', False), 'UA': ('Ukraina', False),
    'CA': ('Kanada', False), 'KR': ('Korea Południowa', False), 'US': ('Stany Zjednoczone', False),
    'IN': ('Indie', False), 'IL': ('Izrael', False), 'JP': ('Japonia', False), 'CN': ('Chiny', False),
    'IS': ('Islandia', False), 'NO': ('Norwegia', False), 'TR': ('Turcja', False),
}


def flag(code):
    return ''.join(chr(0x1F1E6 + ord(ch) - 65) for ch in code)


def country_code(raw):
    if not raw:
        return None
    raw = raw.replace(' ', '')
    if raw.startswith('UE/'):
        raw = raw[3:]
    return {'UK': 'GB', 'USA': 'US'}.get(raw, raw)


KATEGORIE = [
    # id, nazwa, skrót, arkusze, domyślny tag
    ('szczepionki', 'Szczepionki', 'Szczep.', ['Szczepienia'], 'Szczepienia'),
    ('leki-hipotensyjne', 'Hipotensyjne', 'NT', ['NT', 'NT Łączone'], 'Nadciśnienie tętnicze'),
    ('leki-przeciwcukrzycowe', 'Przeciwcukrzycowe', 'Cukrzyca', ['DM2', 'DM2 Łączone'], 'Cukrzyca'),
    ('leki-hipolipemizujace', 'Normolipemizujące', 'Lipidy', ['Hipolipemizujące'], 'Dyslipidemia'),
    ('leki-przeciwkrzepliwe', 'Przeciwkrzepliwe', 'Antykoag.', ['P-krzepliwe'], None),
    ('leki-przeciwdepresyjne', 'Przeciwdepresyjne', 'Depresja', ['P-depresyjne'], 'Depresja'),
    ('antybiotyki', 'Antybiotyki', 'Antybiotyki', ['Antybiotyki'], 'Zakażenia'),
    ('nlpz', 'Przeciwzapalne i przeciwbólowe', 'Przeciwbólowe', ['NLPZ'], None),
    ('miorelaksanty', 'Miorelaksanty', 'Miorelaksanty', [], None),
    ('ipp-i-leki-zoladkowe', 'IPP i leki żołądkowe', 'Żołądkowe', [], 'Choroba refluksowa'),
    ('astma-i-pochp', 'Astma i POChP', 'Astma/POChP', [], 'Astma'),
    ('przeciwhistaminowe', 'Przeciwhistaminowe', 'Alergia', [], 'Alergia'),
    ('przeciwgrzybicze-i-przeciwwirusowe', 'Przeciwgrzybicze i przeciwwirusowe', 'Grzyby/wirusy', [], None),
    ('zelazo-b12-kwas-foliowy', 'Suplementy', 'Niedobory', [], 'Niedokrwistość'),
    ('dermatologiczne-miejscowe', 'Dermatologiczne miejscowe', 'Dermatologia', [], 'Choroby skóry'),
]

# tytuł tabeli w Excelu -> (pełna nazwa, skrót)
GRUPY = {
    'BKW / CRB | Blokery kanału wapniowego': ('Blokery kanału wapniowego', 'CCB'),
    'Diuretyki': ('Diuretyki', 'Diuretyki'),
    'ACEI': ('Inhibitory konwertazy angiotensyny', 'ACEI'),
    'ARB': ('Antagoniści receptora angiotensyny II (sartany)', 'ARB'),
    'β-blokery': ('β-adrenolityki', 'β-bloker'),
    'ACEI + CRB': ('ACEI + bloker kanału wapniowego', 'ACEI + CCB'),
    'ARB + CRB': ('ARB + bloker kanału wapniowego', 'ARB + CCB'),
    'ACEI + diuretyk tiazydowy/tiazydopodobny': ('ACEI + diuretyk tiazydowy / tiazydopodobny', 'ACEI + D'),
    'ARB + diuretyk tiazydowy/tiazydopodobny': ('ARB + diuretyk tiazydowy / tiazydopodobny', 'ARB + D'),
    'β-bloker + ACEI': ('β-adrenolityk + ACEI', 'β-bloker + ACEI'),
    'β-bloker + diuretyk tiazydowy': ('β-adrenolityk + diuretyk tiazydowy', 'β-bloker + D'),
    'β-bloker + CRB': ('β-adrenolityk + bloker kanału wapniowego', 'β-bloker + CCB'),
    '3 leki hipotensyjne': ('Preparaty trójskładnikowe', '3 leki'),
    'Pochodna biguanidu': ('Pochodne biguanidu', 'Biguanidy'),
    'Pochodna tiazolidynonu': ('Pochodne tiazolidynodionu (glitazony)', 'Glitazony'),
    'Inhibitory dipeptydylopeptydazy 4 (DPP-4) / gliptyny': ('Inhibitory DPP-4 (gliptyny)', 'DPP-4'),
    'Agoniści receptora GLP-1': ('Agoniści receptora GLP-1', 'GLP-1 RA'),
    'Podwójny agonista receptorów peptydu glukozozależnego peptydu insulinotropowego (GIP) i GLP-1':
        ('Podwójni agoniści receptorów GIP i GLP-1', 'GIP/GLP-1'),
    'Inhibitory SGLT2 / flozyny': ('Inhibitory SGLT2 (flozyny)', 'SGLT2'),
    'Pochodne sulfonylomocznika': ('Pochodne sulfonylomocznika', 'SU'),
    'Inhibitor α-glukozydazy': ('Inhibitory α-glukozydazy', 'α-glukozydaza'),
    'Insuliny długo działające': ('Insuliny długo działające', 'Insuliny bazalne'),
    'Metformina + flozyny': ('Metformina + flozyna', 'MET + SGLT2'),
    'Metformina + gliptyny': ('Metformina + gliptyna', 'MET + DPP-4'),
    'Insulina długo działająca + aGLP1': ('Insulina długo działająca + agonista GLP-1', 'Insulina + GLP-1'),
    'Statyny': ('Statyny', 'Statyny'),
    'Inhibitory wchłaniania cholesterolu': ('Inhibitory wchłaniania cholesterolu', 'Ezetymib'),
    'Fibraty': ('Fibraty', 'Fibraty'),
    'Statyny + ezetymib': ('Statyna + ezetymib', 'Statyna + EZE'),
    'Statyny + leki normotensyjne': ('Statyna + leki hipotensyjne', 'Statyna + NT'),
    'DOAC (doustne bezpośrednie antykoagulanty)': ('Doustne bezpośrednie antykoagulanty', 'DOAC'),
    'VKA - antagoniści wit. K': ('Antagoniści witaminy K', 'VKA'),
    'SSRI - inh. zwrotnego wychwytu serotoniny': ('Selektywne inhibitory wychwytu zwrotnego serotoniny', 'SSRI'),
    'SNRI - inh. zwrotnego wychwytu serotoniny NA': ('Inhibitory wychwytu zwrotnego serotoniny i noradrenaliny', 'SNRI'),
    'NRI - inh. zwrotnego wychwytu NA': ('Inhibitory wychwytu zwrotnego noradrenaliny', 'NRI'),
    'SARI - Inhibitory wychwytu serotoniny, blokujące receptor serotoninowy 5HT2':
        ('Antagoniści 5-HT2 i inhibitory wychwytu zwrotnego serotoniny', 'SARI'),
    'NDRI - inh. wychwytu zwrotnego NA i dopaminy': ('Inhibitory wychwytu zwrotnego noradrenaliny i dopaminy', 'NDRI'),
    'NaSSA - Antagonisty receptorów adrenergicznych alfa2, 5HT2, 5HT3':
        ('Noradrenergiczne i specyficznie serotoninergiczne leki przeciwdepresyjne', 'NaSSA'),
    'Antagonisty receptora alfa2': ('Antagoniści receptora α2', 'α2'),
    'TLPD - trójpierścieniowe leki p/depresyjne': ('Trójpierścieniowe leki przeciwdepresyjne', 'TLPD'),
    'SMS - Inhibitory wychwytu zwrotnego serotoniny i modulatory receptorów serotoninowych':
        ('Inhibitory wychwytu zwrotnego i modulatory receptorów serotoninowych', 'SMS'),
    'Miejsco p/gronkowcowe, p/paciorkowcowe': ('Miejscowe przeciwgronkowcowe i przeciwpaciorkowcowe', 'Miejscowe'),
}

# literówki w nazwach substancji
POPRAWKI = {
    'AMDLODYPINA': 'AMLODYPINA',
    'ATORWASTATYA': 'ATORWASTATYNA',
    'HYDROCHLORO-\nTIAZYD': 'HYDROCHLOROTIAZYD',
    'Flueoksetyna EGIS': 'Fluoksetyna EGIS',
}
TEKST_POPRAWKI = {'niedokrienna': 'niedokrwienna', 'prof.. ': 'prof. '}
SKLADNIKI_ALIAS = {'hct': 'hydrochlorotiazyd'}

# rozpoznania (tagi) wykrywane słowami kluczowymi w treści wskazań
TAGI = [
    ('Nadciśnienie tętnicze', [r'\bNT\b', r'nadciśnieni']),
    ('Niewydolność serca', [r'\bHF', r'niewydolnoś\w* (mięśnia )?serca', r'niewydolność mięśnia sercowego', r'NYHA']),
    ('Choroba niedokrwienna serca', [r'wieńcow', r'niedokr\w*enn', r'zawał', r'\bCAD\b']),
    ('Migotanie przedsionków', [r'migotani', r'\bAF\b']),
    ('Żylna choroba zakrzepowo-zatorowa', [r'zakrzep', r'zatorowoś']),
    ('Cukrzyca', [r'cukrzyc']),
    ('Otyłość', [r'otyłoś', r'BMI']),
    ('Niewydolność nerek', [r'choroba nerek', r'eGFR']),
    ('Dyslipidemia', [r'cholesterol', r'hiperlipidem', r'hipertrójgliceryd']),
    ('Prewencja sercowo-naczyniowa', [r'zdarzeniom sercow', r'ryzyk\w* sercowo']),
    ('Depresja', [r'depres']),
    ('Lęk', [r'lęk']),
    ('Choroby psychiczne', [r'psychiczn']),
    ('Ból neuropatyczny', [r'neuropat', r'neuralgi']),
    ('Zakażenia', [r'zakażeń', r'zakażeni', r'zapaleni\w* (płuc|pęcherza|zatok|migdałk)']),
    ('Insulinooporność', [r'insulinooporn']),
    ('Półpasiec', [r'półpaś']),
    ('Pneumokoki', [r'pneumokok']),
    ('Zakażenia RSV', [r'\bRSV\b']),
    ('Ciąża', [r'ciąż']),
]


# skróty pełnych nazw tagów – do wyszukiwania (np. „NT” znajduje „Nadciśnienie tętnicze”)
TAGI_SKROTY = {"Nadciśnienie tętnicze": "NT", "Niewydolność serca": "HF", "Choroba niedokrwienna serca": "ChNS", "Migotanie przedsionków": "AF", "Żylna choroba zakrzepowo-zatorowa": "ŻChZZ", "Niewydolność nerek": "PChN", "Prewencja sercowo-naczyniowa": "Prewencja SN", "Choroba tętnic obwodowych": "PAD", "Zakażenia RSV": "RSV"}


def detect_tags(text, default):
    tags = []
    for tag, pats in TAGI:
        if any(re.search(p, text, re.I if tag not in ('Nadciśnienie tętnicze', 'Migotanie przedsionków', 'Niewydolność serca', 'Zakażenia RSV') else 0) for p in pats):
            tags.append(tag)
    if default and (not tags or 'zarejestrowanych wskazaniach' in text) and default not in tags:
        tags.insert(0, default)
    return tags


def auto_label(text):
    first = text.split('\n')[0].strip()
    m = re.match(r'We wszystkich zarejestrowanych wskazaniach\s*(.*)', first)
    if m:
        rest = m.group(1).strip(' ;')
        rest = re.sub(r';?\s*NT\s+inne niż w ChPL', '', rest).strip(' ;')
        return 'Wszystkie wskazania z ChPL' + (' ' + rest if rest else '')
    first = first.rstrip(':;, ')
    if len(first) <= 48:
        return first
    cut = first[:46].rsplit(' ', 1)[0]
    return cut.rstrip(',;:') + '…'


def parse_indications(text, default_tag, where):
    items, cur = [], None
    for line in text.split('\n'):
        m = re.match(r'^\s*\((\d+)\)\s*(.*)$', line)
        if m:
            cur = {'nr': int(m.group(1)), 'lines': [m.group(2).strip()]}
            items.append(cur)
        elif cur is not None:
            cur['lines'].append(line.rstrip())
        elif line.strip():
            report('Wskazania', f'{where}: tekst przed pierwszym numerem: „{line.strip()[:60]}”')
    out = []
    for it in items:
        txt = '\n'.join(it['lines']).strip()
        for a, b in TEKST_POPRAWKI.items():
            if a in txt:
                report('Poprawione literówki', f'{where} ({it["nr"]}): „{a}” → „{b}”')
                txt = txt.replace(a, b)
        txt = re.sub(r'\n{3,}', '\n\n', txt)
        w = {
            'nr': it['nr'],
            'etykieta': auto_label(txt),
            'tekst': txt,
            'tagi': detect_tags(txt, default_tag),
        }
        if 'inne niż w ChPL' in txt:
            w['pozaChPL'] = True
        out.append(w)
    return out


# Ręcznie dobrane etykiety i tagi wskazań: (kategoria, grupa, nr) -> (etykieta, tagi)
WSK_OVERRIDE = {
    ('szczepionki', 'szczepienia-doroslych', 1): ('Wszystkie wskazania z ChPL', ['Szczepienia']),
    ('szczepionki', 'szczepienia-doroslych', 2): ('Półpasiec ≥18 l. – grupy ryzyka', ['Szczepienia', 'Półpasiec']),
    ('szczepionki', 'szczepienia-doroslych', 3): ('Pneumokoki ≥65 l. – grupy ryzyka', ['Szczepienia', 'Pneumokoki']),
    ('szczepionki', 'szczepienia-doroslych', 4): ('RSV ≥60 l.', ['Szczepienia', 'Zakażenia RSV']),
    ('szczepionki', 'szczepienia-doroslych', 5): ('RSV – ciąża (ochrona niemowlęcia)', ['Szczepienia', 'Zakażenia RSV', 'Ciąża']),
    ('leki-hipotensyjne', 'ccb', 1): ('Wszystkie z ChPL (NT)', ['Nadciśnienie tętnicze']),
    ('leki-hipotensyjne', 'diuretyki', 1): ('Wszystkie z ChPL (NT)', ['Nadciśnienie tętnicze']),
    ('leki-hipotensyjne', 'diuretyki', 2): ('NT (dodatkowo); HF NYHA III–IV', ['Nadciśnienie tętnicze', 'Niewydolność serca']),
    ('leki-hipotensyjne', 'diuretyki', 3): ('Wszystkie z ChPL (NT, HF)', ['Nadciśnienie tętnicze', 'Niewydolność serca']),
    ('leki-hipotensyjne', 'diuretyki', 4): ('Niewydolność serca', ['Niewydolność serca']),
    ('leki-hipotensyjne', 'acei', 1): ('Wszystkie z ChPL (NT)', ['Nadciśnienie tętnicze']),
    ('leki-hipotensyjne', 'arb', 1): ('Wszystkie z ChPL (NT)', ['Nadciśnienie tętnicze']),
    ('leki-hipotensyjne', 'b-bloker', 1): ('NT, ChNS, stabilna HFrEF', ['Nadciśnienie tętnicze', 'Choroba niedokrwienna serca', 'Niewydolność serca']),
    ('leki-hipotensyjne', 'b-bloker', 2): ('NT, stabilna ChW', ['Nadciśnienie tętnicze', 'Choroba niedokrwienna serca']),
    ('leki-hipotensyjne', 'b-bloker', 3): ('NT, stabilna ChW, HF ≥70 l.', ['Nadciśnienie tętnicze', 'Choroba niedokrwienna serca', 'Niewydolność serca']),
    ('leki-hipotensyjne', 'b-bloker', 4): ('HF NYHA II–IV', ['Niewydolność serca']),
    ('leki-hipotensyjne', 'acei-ccb', 1): ('Wszystkie z ChPL + NT poza ChPL', ['Nadciśnienie tętnicze']),
    ('leki-hipotensyjne', 'arb-ccb', 1): ('Wszystkie z ChPL + NT poza ChPL', ['Nadciśnienie tętnicze']),
    ('leki-hipotensyjne', 'acei-d', 1): ('Wszystkie z ChPL + NT poza ChPL', ['Nadciśnienie tętnicze']),
    ('leki-hipotensyjne', 'arb-d', 1): ('Wszystkie z ChPL + NT poza ChPL', ['Nadciśnienie tętnicze']),
    ('leki-hipotensyjne', 'b-bloker-acei', 1): ('Wszystkie z ChPL', ['Nadciśnienie tętnicze']),
    ('leki-hipotensyjne', '3-leki', 1): ('Wszystkie z ChPL + NT poza ChPL', ['Nadciśnienie tętnicze']),
    ('leki-przeciwcukrzycowe', 'biguanidy', 1): ('Cukrzyca; insulinooporność', ['Cukrzyca', 'Insulinooporność']),
    ('leki-przeciwcukrzycowe', 'dpp-4', 1): ('Cukrzyca (wszystkie z ChPL)', ['Cukrzyca']),
    ('leki-przeciwcukrzycowe', 'dpp-4', 2): ('DM2 + metformina, HbA1c >7%', ['Cukrzyca']),
    ('leki-przeciwcukrzycowe', 'glp-1-ra', 1): ('DM2, ≥2 leki, HbA1c ≥7,5%, BMI ≥30, b. duże ryzyko SN', ['Cukrzyca', 'Otyłość']),
    ('leki-przeciwcukrzycowe', 'sglt2', 1): ('PChN; DM2 b. duże ryzyko SN; HF', ['Niewydolność nerek', 'Cukrzyca', 'Niewydolność serca']),
    ('leki-przeciwcukrzycowe', 'sglt2', 2): ('Cukrzyca (jak wyżej)', ['Cukrzyca']),
    ('leki-przeciwcukrzycowe', 'sglt2', 3): ('PChN eGFR 20–45; DM2; HF', ['Niewydolność nerek', 'Cukrzyca', 'Niewydolność serca']),
    ('leki-przeciwcukrzycowe', 'su', 1): ('Cukrzyca', ['Cukrzyca']),
    ('leki-przeciwcukrzycowe', 'insuliny-bazalne', 1): ('Cukrzyca >2 r.ż.', ['Cukrzyca']),
    ('leki-przeciwcukrzycowe', 'insuliny-bazalne', 2): ('Cukrzyca >6 r.ż.', ['Cukrzyca']),
    ('leki-przeciwcukrzycowe', 'insuliny-bazalne', 3): ('Cukrzyca >1 r.ż.', ['Cukrzyca']),
    ('leki-przeciwcukrzycowe', 'insuliny-bazalne', 4): ('Cukrzyca >1 r.ż. (tylko 10 wkładów)', ['Cukrzyca']),
    ('leki-przeciwcukrzycowe', 'met-dpp-4', 1): ('Wszystkie z ChPL', ['Cukrzyca']),
    ('leki-przeciwcukrzycowe', 'met-dpp-4', 2): ('DM2 + metformina, HbA1c >7%', ['Cukrzyca']),
    ('leki-przeciwcukrzycowe', 'met-sglt2', 1): ('Wszystkie z ChPL', ['Cukrzyca']),
    ('leki-przeciwcukrzycowe', 'met-sglt2', 2): ('DM2 + metformina, HbA1c >7%', ['Cukrzyca']),
    ('leki-przeciwcukrzycowe', 'insulina-glp-1', 1): ('DM2, ≥2 leki, HbA1c ≥7,5%, BMI ≥30, b. duże ryzyko SN', ['Cukrzyca', 'Otyłość']),
    ('leki-hipolipemizujace', 'statyny', 1): ('Hipercholesterolemia; prewencja SN', ['Dyslipidemia', 'Prewencja sercowo-naczyniowa']),
    ('leki-hipolipemizujace', 'ezetymib', 1): ('Ze statyną lub nietolerancja ≥2 statyn; ryzyko SN ≥ duże', ['Dyslipidemia', 'Prewencja sercowo-naczyniowa']),
    ('leki-hipolipemizujace', 'fibraty', 1): ('Ciężka hipertriglicerydemia; mieszana – gdy statyny p/wsk.', ['Dyslipidemia']),
    ('leki-hipolipemizujace', 'statyna-eze', 1): ('Terapia substytucyjna (hipercholesterolemia, ChNS/OZW)', ['Dyslipidemia', 'Choroba niedokrwienna serca', 'Prewencja sercowo-naczyniowa']),
    ('leki-hipolipemizujace', 'statyna-eze', 2): ('Prewencja SN; substytucja hipercholesterolemii', ['Dyslipidemia', 'Prewencja sercowo-naczyniowa']),
    ('leki-przeciwkrzepliwe', 'doac', 1): ('Prewencja ŻChZZ po alloplastyce biodra/kolana', ['Żylna choroba zakrzepowo-zatorowa', 'Alloplastyka']),
    ('leki-przeciwkrzepliwe', 'doac', 2): ('Leczenie i prewencja nawrotu ZŻG/ZP', ['Żylna choroba zakrzepowo-zatorowa']),
    ('leki-przeciwkrzepliwe', 'doac', 3): ('Profilaktyka udaru w AF (≥1 czynnik ryzyka)', ['Migotanie przedsionków']),
    ('leki-przeciwkrzepliwe', 'vka', 1): ('Profilaktyka i leczenie powikłań zakrzepowo-zatorowych', ['Żylna choroba zakrzepowo-zatorowa']),
    ('leki-przeciwkrzepliwe', 'vka', 2): ('ZŻG/ZP; po zawale; AF/zastawki', ['Żylna choroba zakrzepowo-zatorowa', 'Choroba niedokrwienna serca', 'Migotanie przedsionków']),
    ('leki-przeciwdepresyjne', 'ssri', 1): ('Choroby psychiczne lub upośledzenia umysłowe', ['Choroby psychiczne', 'Depresja', 'Lęk']),
    ('leki-przeciwdepresyjne', 'snri', 1): ('Lęk <18 r.ż.; depresja u dorosłych (F32, F33)', ['Depresja', 'Lęk']),
    ('leki-przeciwdepresyjne', 'snri', 2): ('Choroby psychiczne; polineuropatia cukrzycowa; neuralgia twarzy', ['Choroby psychiczne', 'Depresja', 'Ból neuropatyczny']),
    ('leki-przeciwdepresyjne', 'sari', 1): ('Choroby psychiczne lub upośledzenia umysłowe', ['Choroby psychiczne', 'Depresja']),
    ('leki-przeciwdepresyjne', 'ndri', 1): ('Depresja u dorosłych (F32, F33)', ['Depresja']),
    ('leki-przeciwdepresyjne', 'a2', 1): ('Choroby psychiczne lub upośledzenia umysłowe', ['Choroby psychiczne', 'Depresja']),
    ('leki-przeciwdepresyjne', 'sms', 1): ('Duża depresja po nieskutecznym SSRI/SNRI', ['Depresja']),
    ('antybiotyki', 'penicyliny', 1): ('Zakażenia ucha, nosa, gardła, dróg oddechowych, skóry', ['Zakażenia']),
    ('antybiotyki', 'penicyliny', 2): ('Zatoki, gardło, oskrzela, płuca, ZUM, H. pylori, borelioza', ['Zakażenia']),
}


REFUND_RE = re.compile(r'(R|\d+\s*%)\s*:\s*((?:\(\d+\)\s*,?\s*)+)')


def parse_refund(raw, where):
    if not raw or raw.strip() in ('—', '-', '–'):
        return []
    out = []
    for m in REFUND_RE.finditer(raw):
        nums = [int(n) for n in re.findall(r'\((\d+)\)', m.group(2))]
        out.append({'poziom': m.group(1).replace(' ', ''), 'wskazania': nums})
    if not out:
        report('Niespójności', f'{where}: nierozpoznana refundacja „{raw}”')
    return out


def parse_senior(raw, refund):
    if not raw or raw.strip() in ('—', '-', '–'):
        return False
    raw = raw.strip()
    if raw in ('+', 'S'):
        return 'auto' if refund else False
    nums = [int(n) for n in re.findall(r'\((\d+)\)', raw)]
    if nums:
        all_nums = sorted({n for r in refund for n in r['wskazania']})
        return 'auto' if sorted(nums) == all_nums else nums
    return False


def parse_price(raw):
    if not raw:
        return None
    nums = [float(n.replace(',', '.')) for n in re.findall(r'\d+(?:[.,]\d+)?', raw)]
    nums = [int(n) if n.is_integer() else n for n in nums]
    if len(nums) == 1:
        return nums[0]
    if len(nums) == 2:
        return {'min': nums[0], 'max': nums[1]}
    return raw


SUSP_STR = r'\d[\d,]*(?:[/+]\d[\d,]*)?\s*mg/ml'


def split_suspension(x):
    """„zaw. 50 mg/ml: 60, 100 ml; 100 mg/ml: 60, 100 ml” -> osobna pozycja dla każdego stężenia."""
    m = re.match(r'^(zawiesina|zaw\.)\s+(.*)$', x)
    if not m:
        return [x]
    prefix, body = m.groups()
    parts = [p.strip() for seg in body.split(';') for p in re.split(r',\s+(?=' + SUSP_STR + ')', seg)]
    out, pending = [], []
    for p in parts:
        mm = re.match(r'^(' + SUSP_STR + r')\s*:?\s*(.*)$', p)
        if not mm:
            return [x]
        pending.append(mm.group(1))
        vols = mm.group(2).strip()
        if vols:
            out += [f'{prefix} {st}: {vols}' for st in pending]
            pending = []
    if pending or len(out) < 2:
        return [x]
    return out


def parse_doses(raw):
    if not raw:
        return []
    if re.match(r'^(zawiesina|zaw\.)\s', raw):
        return split_suspension(raw)
    if ':' in raw or ';' in raw or not raw[0].isdigit():
        return [raw]
    parts = [p.strip() for p in re.split(r',\s+', raw) if p.strip()]
    unit = re.search(r'[a-zA-Zµ][\w./µ]*\s*$', parts[-1])
    if unit and all(not re.search(r'[a-zA-Z]', p) for p in parts[:-1]):
        u = unit.group(0)
        parts = [p if re.search(r'[a-zA-Z]', p) else f'{p} {u}' for p in parts]
    return parts


NERKI = {'TAK': 'tak', 'NIE': 'nie', '+/-': 'ostroznie', 'T/N': 'zalezy', 'NIE*': 'zalezy'}


# --------------------------------------------------------------- parser tabel

HEADER_KEYS = [
    ('subst', r'^Nazwa subst'), ('dawkowanie', r'^Dawkowanie'), ('gfr', r'^GFR'),
    ('lek', r'^Nazwa leku'), ('producent', r'^Producent'), ('kraj', r'^Kraj'),
    ('dawki', r'^Dawki'), ('refundacja', r'^Refundacja'), ('s', r'^S$'), ('cena', r'^Cena'),
    ('wskazania', r'^Wskazania refundacyjne'),
]


class Ctx:
    def __init__(self):
        self.producers = {}      # nazwa -> dict
        self.used_producers = {}  # nazwa -> kod kraju z wiersza leku


def parse_tables(sh, ctx, cat_default_tag, combined_sheet):
    headers = []
    for (r, c), v in sh.cells.items():
        if c == 2 and re.match(r'^Nazwa subst', v):
            headers.append(r)
    headers.sort()
    groups = []
    for i, hr in enumerate(headers):
        cmap = {}
        for c in range(2, 40):
            v = sh.get(hr, c)
            if not v:
                continue
            for key, pat in HEADER_KEYS:
                if re.match(pat, v) and key not in cmap:
                    cmap[key] = c
        limit = cmap.get('wskazania', 16)
        title_row = max(r for r in range(1, hr) if sh.get(r, 2))
        title = sh.get(title_row, 2).strip()
        end = (max(r for r in range(hr + 1, headers[i + 1]) if True) if i + 1 < len(headers) else sh.max_row)
        if i + 1 < len(headers):
            nxt_title = max(r for r in range(1, headers[i + 1]) if sh.get(r, 2))
            end = nxt_title - 1
        nazwa, skrot = GRUPY.get(title, (None, None))
        if nazwa is None:
            m = re.match(r'^(\S+)\s+-\s+(.*)$', title)
            nazwa, skrot = (m.group(2), m.group(1)) if m else (title, title)
        gid = slug(skrot if len(skrot) <= 20 else nazwa)
        group = {'id': gid, 'nazwa': nazwa, 'skrot': skrot, 'typ': 'mono',
                 'wskazania': [], 'substancje': [], '_rows': (hr, end), '_title': title}
        where = f'{sh.name} › {title}'

        subst, lek = None, None
        for r in range(hr + 1, end + 1):
            row = {k: sh.get(r, c) for k, c in cmap.items() if c < limit}
            if 'kraj' in cmap:
                row['kraj_kod'] = sh.get(r, cmap['kraj'] + 1)
            if not any(v for k, v in row.items()):
                continue
            if row.get('subst'):
                raw = POPRAWKI.get(row['subst'], row['subst'])
                if raw != row['subst']:
                    report('Poprawione literówki', f'{where}: „{row["subst"]}” → „{raw}”')
                # linia zaczynająca się małą literą to dalszy ciąg nazwy (np. „Cefuroksymu\naksetyl”)
                raw = re.sub(r'\n(?=[a-ząćęłńóśźż])', ' ', raw)
                parts = [p.strip(' +') for p in re.split(r'\n|\s\+\s?|\+', raw) if p.strip(' +')]
                for p in parts:
                    if p in POPRAWKI:
                        report('Poprawione literówki', f'{where}: „{p}” → „{POPRAWKI[p]}”')
                parts = [POPRAWKI.get(p, p) for p in parts]
                nazwa_s = ' + '.join(cap_name(p) for p in parts)
                subst = {'id': slug(nazwa_s), 'nazwa': nazwa_s}
                if len(parts) > 1:
                    sk = []
                    for p in parts:
                        s = slug(p.replace('kw.', 'kwas'))
                        sk.append(SKLADNIKI_ALIAS.get(s, s))
                    subst['sklad'] = sk
                if row.get('dawkowanie') and row['dawkowanie'] != '@@@':
                    subst['dawkowanie'] = row['dawkowanie']
                elif row.get('dawkowanie') == '@@@':
                    report('Niespójności', f'{where} › {nazwa_s}: dawkowanie „@@@” (pominięte)')
                if 'gfr' in cmap:
                    g = row.get('gfr')
                    subst['nerki'] = {'korekta': NERKI.get(g) if g else None}
                    if g and g not in NERKI:
                        report('Niespójności', f'{where} › {nazwa_s}: nieznana wartość GFR „{g}”')
                    report('Nerki', f'{sh.name} › {nazwa_s}: {g or "—"} → {subst["nerki"]["korekta"]}')
                subst['leki'] = []
                subst['_row'] = r
                group['substancje'].append(subst)
                lek = None
            if subst is None:
                continue
            name = row.get('lek')
            if name == '-':
                continue
            if name:
                if name in POPRAWKI:
                    report('Poprawione literówki', f'{where}: „{name}” → „{POPRAWKI[name]}”')
                name = POPRAWKI.get(name, name)
                refund = parse_refund(row.get('refundacja'), f'{where} › {name}')
                prod = row.get('producent')
                lek = {'nazwa': name,
                       'producent': slug(prod) if prod else None,
                       'dawki': parse_doses(row.get('dawki')),
                       'refundacja': refund,
                       'senior': parse_senior(row.get('s'), refund),
                       'cena': parse_price(row.get('cena'))}
                if prod:
                    ctx.used_producers.setdefault(prod, country_code(row.get('kraj_kod')))
                else:
                    report('Niespójności', f'{where} › {name}: brak producenta')
                lek['_row'] = r
                subst['leki'].append(lek)
            elif lek is not None:
                has_own = row.get('refundacja') or row.get('cena') or row.get('s')
                if has_own:
                    refund = parse_refund(row.get('refundacja'), f'{where} › {lek["nazwa"]}')
                    var = dict(lek)
                    var['wariant'] = row.get('dawki')
                    var['dawki'] = parse_doses(row.get('dawki'))
                    var['refundacja'] = refund
                    var['senior'] = parse_senior(row.get('s'), refund)
                    var['cena'] = parse_price(row.get('cena'))
                    var['_row'] = r
                    subst['leki'].append(var)
                    report('Warianty', f'{where} › {lek["nazwa"]}: osobny wariant „{row.get("dawki")}”')
                elif row.get('dawki'):
                    lek['dawki'].extend(split_suspension(row['dawki']))
        if group['substancje'] and all('sklad' in s for s in group['substancje']):
            group['typ'] = 'zlozone'
        elif combined_sheet:
            group['typ'] = 'zlozone'

        # wskazania refundacyjne z pól tekstowych
        boxes = [b for b in sh.boxes if hr <= b['row'] <= max(end, hr + 1)]
        for b in boxes:
            group['wskazania'].extend(parse_indications(b['text'], cat_default_tag, where))
            b['_used'] = True
        # sprawdź odwołania
        nrs = {w['nr'] for w in group['wskazania']}
        for s in group['substancje']:
            for l in s['leki']:
                for rf in l['refundacja']:
                    for n in rf['wskazania']:
                        if n not in nrs:
                            report('Niespójności', f'{where} › {l["nazwa"]}: odwołanie do wskazania ({n}), '
                                                   f'którego nie ma w polu tekstowym grupy')
        # komentarze
        for (r, c), txt in sh.comments.items():
            if not (hr < r <= end) or c >= limit:
                continue
            s = next((s for s in reversed(group['substancje']) if s['_row'] <= r), None)
            if s is None:
                continue
            if c == cmap.get('gfr'):
                s.setdefault('nerki', {'korekta': None})['opis'] = txt
            elif c == cmap.get('dawkowanie'):
                s['dawkowanieUwaga'] = txt
            elif c == cmap.get('subst'):
                s['uwagi'] = txt
            else:
                l = next((l for l in reversed(s['leki']) if l['_row'] <= r), None)
                if l is not None:
                    l['uwagi'] = (l.get('uwagi', '') + '\n' + txt).strip()
        groups.append(group)

    # nieprzypisane pola tekstowe
    for b in sh.boxes:
        if not b.get('_used'):
            report('Niespójności', f'{sh.name}: pole tekstowe (wiersz {b["row"]}) nie pasuje do żadnej tabeli')
    return groups


def parse_vaccines(sh, ctx):
    hr = 6
    group = {'id': 'szczepienia-doroslych', 'nazwa': 'Szczepienia dorosłych', 'skrot': 'Dorośli',
             'typ': 'szczepionki', 'wskazania': [], 'substancje': []}
    subst = None
    for r in range(8, 36):
        g = lambda c: sh.get(r, c)
        if g(2):
            subst = {'id': slug(g(2)), 'nazwa': g(2), 'patogen': g(2), 'leki': [], '_row': r}
            group['substancje'].append(subst)
        if not g(3) or subst is None:
            continue
        where = f'Szczepienia › {subst["nazwa"]} › {g(3)}'
        refund = parse_refund(g(12), where)
        prod = g(6)
        ctx.used_producers.setdefault(prod, country_code(g(5)))
        lek = {'nazwa': g(3), 'producent': slug(prod),
               'rodzaj': g(7), 'wskazaniaKliniczne': None if g(8) in (None, '-') else g(8),
               'schemat': None if g(9) in (None, '-') else g(9),
               'liczbaDawek': None if g(10) in (None, '-') else g(10),
               'dawki': [], 'refundacja': refund,
               'senior': 'auto' if g(13) == 'S' and refund else False,
               'dzieci': g(14) == 'DZ', 'ciaza': g(15) == 'C',
               'cena': parse_price(g(11)), 'cenaPoRefundacji': parse_price(g(16)), '_row': r}
        subst['leki'].append(lek)
    if any(s['nazwa'] == 'Tdap' and any(l['nazwa'] == 'Efluelda' for l in s['leki']) for s in group['substancje']):
        report('Niespójności', 'Szczepienia › Tdap: wpisana Efluelda (szczepionka przeciw grypie) – do weryfikacji')
    for b in sh.boxes:
        group['wskazania'].extend(parse_indications(b['text'], 'Szczepienia', 'Szczepienia'))
    for (r, c), txt in sh.comments.items():
        s = next((s for s in reversed(group['substancje']) if s['_row'] <= r), None)
        l = next((l for l in reversed(s['leki']) if l['_row'] <= r), None) if s else None
        if l is not None:
            key = 'schematUwaga' if c == 9 else 'uwagi'
            l[key] = txt
    return [group]


def TEKST_FIX(c):
    for a, b in TEKST_POPRAWKI.items():
        c = c.replace(a, b)
    return c


def region(sh, title, r1, r2, c1, c2, header_rows, note=None, skip_head=()):
    rows = []
    for r in range(r1, r2 + 1):
        rows.append([sh.get_merged(r, c) or '' for c in range(c1, c2 + 1)])
    head = [h for i, h in enumerate(rows[:header_rows]) if i not in skip_head]
    body = rows[header_rows:]
    cols = []
    for j in range(c2 - c1 + 1):
        parts = []
        for h in head:
            if h[j] and h[j] not in parts:
                parts.append(h[j])
        cols.append(' · '.join(parts))
    out_rows, prev, row_map = [], None, {}
    for i, row in enumerate(body):
        if not any(row) or row == prev:
            prev = row if any(row) else prev
            if any(row):
                row_map[r1 + header_rows + i] = len(out_rows) - 1
            continue
        out_rows.append([TEKST_FIX(c) for c in row])
        row_map[r1 + header_rows + i] = len(out_rows) - 1
        prev = row
    # komentarz do komórki -> dymek przy tej komórce ({"tekst", "info"})
    for (r, c), txt in sh.comments.items():
        if r in row_map and c1 <= c <= c2:
            j = c - c1
            cell = out_rows[row_map[r]][j]
            if not isinstance(cell, dict):
                out_rows[row_map[r]][j] = {'tekst': cell, 'info': re.sub(r'\s*\n\s*', ' ', txt).strip()}
    d = {'tytul': title, 'kolumny': cols, 'wiersze': out_rows}
    if note:
        d['uwagi'] = note
    return d


def sciagi_for(sheet_name, sh):
    S, R, X, AD, V = col_index('S'), col_index('R'), col_index('X'), col_index('AD'), col_index('V')
    if sheet_name == 'Normolipemizujące':
        return [region(sh, 'Strategie interwencji wg ryzyka S-N i stężenia LDL-C', 4, 15, R, X, 2,
                       'ZSŻ = zmiana stylu życia')]
    if sheet_name == 'P-krzepliwe':
        return [region(sh, 'Porównanie DOAC', 5, 19, S, V, 1),
                region(sh, 'Zasady odstawiania DOAC przed planowymi zabiegami', 5, 12, X, AD, 3,
                       'Małe / duże = ryzyko krwawienia związane z zabiegiem', skip_head=(1,))]
    return []


# --------------------------------------------------------------- główna

def strip_private(obj):
    if isinstance(obj, dict):
        return {k: strip_private(v) for k, v in obj.items() if not k.startswith('_')}
    if isinstance(obj, list):
        return [strip_private(v) for v in obj]
    return obj


def main(xlsx, out_dir):
    wb = Workbook(xlsx)
    ctx = Ctx()
    os.makedirs(out_dir, exist_ok=True)

    # producenci z arkusza
    psh = wb.sheet('Producenci')
    producenci = {}
    for r in range(3, psh.max_row + 1):
        name = psh.get(r, 2)
        if not name:
            continue
        raw = psh.get(r, 3)
        if raw and raw.replace(' ', '') != raw.replace('/ ', '/').replace(' ', '') or (raw and '/ ' not in raw and '/' in raw):
            pass
        if raw and re.search(r'UE/\s?\S', raw) and 'UE / ' not in raw:
            report('Niespójności', f'Producenci › {name}: zapis „{raw}” (brak spacji)')
        producenci[name] = {'id': slug(name), 'nazwa': name, 'kraj': country_code(raw)}
    if 'Berlin-Chemie' in producenci:
        report('Do potwierdzenia', 'Berlin-Chemie: kraj IT (koncern Menarini), siedziba w Niemczech')

    stats = {}
    kategorie_index = []
    for cid, nazwa, skrot, sheets, default_tag in KATEGORIE:
        kategorie_index.append({'id': cid, 'nazwa': nazwa, 'skrot': skrot,
                                'plik': cid + '.json', 'domyslnyTag': default_tag})
        path = os.path.join(out_dir, cid + '.json')
        if not sheets and os.path.exists(path):
            # kategoria dodana w aplikacji (nie ma jej w Excelu) – zostaw plik bez zmian
            continue
        groups, sciagi = [], []
        for sname in sheets:
            sh = wb.sheet(sname)
            if sname == 'Szczepienia':
                groups += parse_vaccines(sh, ctx)
            else:
                groups += parse_tables(sh, ctx, default_tag, sname.endswith('Łączone'))
            sciagi += sciagi_for(sname, sh)
        # unikalne ID grup w kategorii
        seen = {}
        for g in groups:
            if g['id'] in seen:
                seen[g['id']] += 1
                g['id'] = f'{g["id"]}-{seen[g["id"]]}'
            else:
                seen[g['id']] = 1
        for g in groups:
            for w in g['wskazania']:
                o = WSK_OVERRIDE.get((cid, g['id'], w['nr']))
                if o:
                    w['etykieta'], w['tagi'] = o[0], list(o[1])
                else:
                    report('Etykiety', f'{cid}/{g["id"]} ({w["nr"]}): brak ręcznej etykiety – użyto automatycznej')
        data = {'id': cid, 'nazwa': nazwa, 'skrot': skrot, 'grupy': groups, 'sciagi': sciagi}
        with open(os.path.join(out_dir, cid + '.json'), 'w', encoding='utf-8') as f:
            json.dump(strip_private(data), f, ensure_ascii=False, indent=2)
        n_s = sum(len(g['substancje']) for g in groups)
        n_l = sum(len(s['leki']) for g in groups for s in g['substancje'])
        n_w = sum(len(g['wskazania']) for g in groups)
        stats[cid] = (len(groups), n_s, n_l, n_w)

    # producenci używani w lekach, a brakujący w arkuszu
    for name, code in ctx.used_producers.items():
        if name not in producenci:
            producenci[name] = {'id': slug(name), 'nazwa': name, 'kraj': code}
            report('Niespójności', f'Producent „{name}” użyty w lekach, ale brak go w arkuszu Producenci – dodany ({code})')
        elif code and producenci[name]['kraj'] != code:
            report('Niespójności', f'Producent „{name}”: kraj w arkuszu {producenci[name]["kraj"]}, w wierszu leku {code}')

    names = {}
    for cid in [k[0] for k in KATEGORIE]:
        if not os.path.exists(os.path.join(out_dir, cid + '.json')):
            continue
        d = json.load(open(os.path.join(out_dir, cid + '.json'), encoding='utf-8'))
        for g in d['grupy']:
            for su in g['substancje']:
                for l in su['leki']:
                    names.setdefault(l['nazwa'], set()).add((su['nazwa'], l['producent']))
    for n, subs in names.items():
        if len({p for _, p in subs}) > 1:
            report('Niespójności', f'Nazwa „{n}” u różnych producentów: '
                                   + ', '.join(f'{s} ({p})' for s, p in sorted(subs)))

    plist = sorted(producenci.values(), key=lambda p: p['nazwa'].lower())
    for p in plist:
        if p['kraj'] not in KRAJE:
            report('Niespójności', f'Producent {p["nazwa"]}: nieznany kod kraju {p["kraj"]}')

    with open(os.path.join(out_dir, 'producenci.json'), 'w', encoding='utf-8') as f:
        json.dump(plist, f, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, 'kategorie.json'), 'w', encoding='utf-8') as f:
        json.dump(kategorie_index, f, ensure_ascii=False, indent=2)
    kraje = {k: {'nazwa': n, 'flaga': flag(k), 'ue': ue} for k, (n, ue) in sorted(KRAJE.items(), key=lambda x: x[1][0])}
    with open(os.path.join(out_dir, 'kraje.json'), 'w', encoding='utf-8') as f:
        json.dump(kraje, f, ensure_ascii=False, indent=2)
    ust_path = os.path.join(out_dir, 'ustawienia.json')
    if not os.path.exists(ust_path):
        ust = {
            'poziomy': [
                {'id': 1, 'nazwa': 'Polska', 'kraje': ['PL']},
                {'id': 2, 'nazwa': 'Unia Europejska', 'kraje': ['@UE']},
                {'id': 3, 'nazwa': 'Szwajcaria, Wielka Brytania, Ukraina', 'kraje': ['CH', 'GB', 'UA']},
                {'id': 4, 'nazwa': 'Kanada, Korea Południowa', 'kraje': ['CA', 'KR']},
                {'id': 5, 'nazwa': 'USA, Indie i pozostałe', 'kraje': ['US', 'IN', '@INNE']},
            ],
            'unikane': ['IL'],
            'tagi': [t for t, _ in TAGI] + ['Szczepienia', 'Alloplastyka'],
            'tagiSkroty': TAGI_SKROTY,
        }
        with open(ust_path, 'w', encoding='utf-8') as f:
            json.dump(ust, f, ensure_ascii=False, indent=2)

    # raport
    lines = ['# Raport migracji Farmakologia.xlsx → data/*.json', '']
    lines.append('| Kategoria | Grupy | Substancje | Leki | Wskazania |')
    lines.append('|---|---|---|---|---|')
    for cid, (g, s, l, w) in stats.items():
        lines.append(f'| {cid} | {g} | {s} | {l} | {w} |')
    lines.append(f'\nProducenci: {len(plist)}\n')
    for section in ['Niespójności', 'Poprawione literówki', 'Do potwierdzenia', 'Warianty', 'Etykiety', 'Nerki', 'Wskazania']:
        items = [m for s, m in REPORT if s == section]
        if items:
            lines.append(f'## {section} ({len(items)})')
            lines += [f'- {m}' for m in items]
            lines.append('')
    rep = '\n'.join(lines)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'raport_migracji.md'), 'w', encoding='utf-8') as f:
        f.write(rep)
    print(rep)


if __name__ == '__main__':
    xlsx = sys.argv[1] if len(sys.argv) > 1 else 'Farmakologia.xlsx'
    out = sys.argv[2] if len(sys.argv) > 2 else 'data'
    main(xlsx, out)
