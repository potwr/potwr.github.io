/* =========================================================
   przeziebienie.js – kategoria „Przeziębienie”: ściągi generowane z rekordów + narzędzie doboru preparatów dla dzieci
   Dane: data/przeziebienie.json → "preparaty" (jedno źródło prawdy), "sciagi" (układ tabel: kolumny, dymki), "ostrzezenia".
   Trzy ściągi nie mają własnych komórek: R.cheat wywołuje R.pz.expand(), które składa tabelę z rekordów.
   Narzędzie (R.tools['przeziebienie-dzieci']) filtruje te same rekordy wg wieku, masy ciała, objawów i postaci.
   ========================================================= */
/* global $, DB, R, App, esc */
(function () {
  var KAT = 'przeziebienie';
  var TOOL = 'przeziebienie-dzieci';
  var STATE = {};

  function data() { return DB.kat[KAT] || { preparaty: {}, sciagi: [], ostrzezenia: [], postaci: [] }; }

  /* ---------- rekordy: zagnieżdżony zapis z JSON → płaska lista ----------
     "preparaty": { objaw: { substancja: { "postać" | "postać · grupa": { "etykieta wieku": [ pozycja, … ] } } } }
     pozycja = "**Nazwa** opis" (tekst jak w tabeli) albo { "t": "**Nazwa** opis", dodatek?, skladnik?, wiekOd?, wiekDo?, masaOd?, masaDo?, ograniczenie?, uwaga? } */
  var FLAT = { src: null, list: [] };
  function recs() {
    var src = data().preparaty;
    if (FLAT.src === src) return FLAT.list;
    var out = [];
    Object.keys(src || {}).forEach(function (objaw) {
      Object.keys(src[objaw]).forEach(function (subst) {
        Object.keys(src[objaw][subst]).forEach(function (pk) {
          var pp = pk.split(' · '), postac = pp[0], grupa = pp[1];
          Object.keys(src[objaw][subst][pk]).forEach(function (wiek) {
            src[objaw][subst][pk][wiek].forEach(function (it) {
              var o = typeof it === 'string' ? { t: it } : it, m = String(o.t).match(/^\*\*(.+?)\*\*(?: ?([\s\S]*))?$/);
              var r = { nazwa: m ? m[1] : o.t, objaw: objaw, substancja: subst, postac: postac, wiek: typo(wiek) };
              if (m && m[2]) r.opis = m[2];
              if (grupa) r.grupa = grupa;
              ['dodatek', 'skladnik', 'wiekOd', 'wiekDo', 'masaOd', 'masaDo', 'ograniczenie', 'uwaga'].forEach(function (k) { if (o[k] != null) r[k] = o[k]; });
              out.push(r);
            });
          });
        });
      });
    });
    FLAT = { src: src, list: out };
    return out;
  }
  /* typografia etykiety wieku (twarde spacje), żeby w JSON wystarczały zwykłe: „od 2 lat” → „od\u00a02 lat”, „2–6 lat” → „2–6\u00a0lat” */
  function typo(w) { return /^od /.test(w) ? 'od\u00a0' + w.slice(3) : w.replace(/ /g, '\u00a0'); }

  /* ---------- wiek: etykieta z rekordu → zakres w miesiącach ----------
     „do N lat” oznacza wiek N lat włącznie (do dnia przed N+1. urodzinami), „1 rok” – do ukończenia 1. r.ż. */
  function parseWiek(s) {
    var m;
    s = String(s || '').replace(/ /g, ' ').trim();
    if (s === 'od urodzenia') return { od: 0, do: Infinity };
    if ((m = s.match(/^od (\d+) mies\.$/))) return { od: +m[1], do: Infinity };
    if (s === 'od 1 roku') return { od: 12, do: Infinity };
    if ((m = s.match(/^od (\d+) lat$/))) return { od: m[1] * 12, do: Infinity };
    if ((m = s.match(/^< (\d+) mies\.$/))) return { od: 0, do: m[1] - 1 };
    if ((m = s.match(/^> (\d+) lat$/))) return { od: m[1] * 12, do: Infinity };
    if ((m = s.match(/^(\d+) mies\.–(\d+) (rok|lat)$/))) return { od: +m[1], do: m[3] === 'rok' ? m[2] * 12 - 1 : m[2] * 12 + 11 };
    if ((m = s.match(/^(\d+)–(\d+) lat$/))) return { od: m[1] * 12, do: m[2] * 12 + 11 };
    return null;
  }
  function lat(s) { var m = String(s).replace(/\u00a0/g, ' ').match(/^(\d+) lat$/); return m ? +m[1] : null; }
  function shortLat(s) { return String(s).replace(/[\s\u00a0]lat$/, ' l.'); }
  function kg(n) { return String(n).replace('.', ','); }

  /* zakres wieku preparatu w miesiącach: wiek (etykieta) zawężony przez opcjonalne wiekOd / wiekDo */
  function range(r) {
    var w = parseWiek(r.wiek) || { od: 0, do: Infinity }, od = w.od, dd = w.do;
    if (r.wiekOd && lat(r.wiekOd) !== null) od = Math.max(od, lat(r.wiekOd) * 12);
    if (r.wiekDo && lat(r.wiekDo) !== null) dd = Math.min(dd, lat(r.wiekDo) * 12 + 11);
    return { od: od, do: dd };
  }

  /* ograniczenia preparatu poza wiekiem z etykiety: ["do 12 l.", "≥ 30 kg", "na zlecenie lekarza"] */
  function limits(r) {
    var p = [];
    if (r.wiekDo) p.push('do ' + shortLat(r.wiekDo));
    if (r.wiekOd) p.push('od ' + shortLat(r.wiekOd));
    if (r.masaOd != null && r.masaDo != null) p.push(kg(r.masaOd) + '–' + kg(r.masaDo) + ' kg');
    else if (r.masaOd != null) p.push('≥ ' + kg(r.masaOd) + ' kg');
    else if (r.masaDo != null) p.push('do ' + kg(r.masaDo) + ' kg');
    if (r.ograniczenie) p.push(r.ograniczenie);
    return p;
  }
  /* kursywa w tabeli: „+ dodatek (ograniczenia)” */
  function inline(r) {
    var p = limits(r), t = [];
    if (r.dodatek) t.push(r.dodatek);
    if (p.length) t.push('(' + p.join(', ') + ')');
    return t.join(' ');
  }
  function line(r, withOpis) {
    var i = inline(r);
    return '**' + r.nazwa + '**' + (withOpis && r.opis ? (r.opis.charAt(0) === '\u00a0' ? '' : ' ') + r.opis : '') + (i ? ' *' + i + '*' : '');
  }

  /* ---------- generator ściąg ---------- */
  function colMatch(col, r) {
    return (!col.objaw || col.objaw === r.objaw) && (!col.substancja || col.substancja === r.substancja) && (!col.postac || col.postac === r.postac);
  }
  function inObjaw(def, r) { return def.zRekordow.objaw.indexOf(r.objaw) >= 0; }
  function sortRows(a, b) { return a.od - b.od || (a.do === b.do ? 0 : a.do < b.do ? -1 : 1); }

  function cellText(rs) {
    var lines = [], groups = {}, notes = [];
    rs.forEach(function (r) {
      if (r.grupa) {
        if (!groups[r.grupa]) { groups[r.grupa] = { g: r.grupa, names: [] }; lines.push(groups[r.grupa]); }
        groups[r.grupa].names.push(line(r, false));
      } else {
        lines.push(line(r, true));
        if (r.skladnik) lines.push('*' + r.skladnik + '*');
      }
      if (r.uwaga && notes.indexOf(r.uwaga) < 0) notes.push(r.uwaga);
    });
    return lines.map(function (l) { return typeof l === 'string' ? l : l.g + ': ' + l.names.join(', '); })
      .concat(notes.map(function (n) { return '*' + n + '*'; })).join('\n');
  }

  /* wiersze i komórki ściągi: [{ label, od, do, cells: [[rekordy] na kolumnę] }] */
  function grid(def) {
    var d = data(), rows = {}, list = [];
    function row(label) {
      if (!rows[label]) {
        var w = parseWiek(label) || { od: 0, do: Infinity };
        rows[label] = { label: label, od: w.od, do: w.do, cells: def.kolumny.map(function () { return []; }) };
        list.push(rows[label]);
      }
      return rows[label];
    }
    (def.wierszeDodatkowe || []).forEach(row);
    recs().filter(function (r) { return inObjaw(def, r); }).forEach(function (r) {
      def.kolumny.forEach(function (col, ci) { if (ci && colMatch(col, r)) row(r.wiek).cells[ci].push(r); });
    });
    return list.sort(sortRows);
  }

  function infoOf(def, label, ci) {
    var f = (def.komorki || []).filter(function (k) { return k.wiek === label && k.kolumna === ci; })[0];
    return f ? f.info : '';
  }

  function expand(def) {
    var d = data(), ost = d.ostrzezenia.filter(function (o) {
      return o.objaw.some(function (x) { return def.zRekordow.objaw.indexOf(x) >= 0; });
    }).map(function (o) { return o.tekst; });
    var out = {
      tytul: def.tytul, kolumny: def.kolumny.map(function (c) { return c.tekst; }),
      wiersze: grid(def).map(function (row) {
        return ['**' + row.label + '**'].concat(row.cells.slice(1).map(function (rs, i) {
          if (!rs.length) return '—';
          var txt = cellText(rs), info = infoOf(def, row.label, i + 1);
          return info ? { tekst: txt, info: info } : txt;
        }));
      }),
      uwagi: [def.uwagi].concat(ost).filter(Boolean).join('\n'),
      zrodlo: def.zrodlo
    };
    ['podtytul', 'szerokosci', 'grupyKolumn'].forEach(function (k) { if (def[k]) out[k] = def[k]; });
    return out;
  }

  /* dymek z dawkowaniem komórki, w której stoi rekord (ten sam tekst co w ściądze) */
  function infoFor(r) {
    var res = '';
    d_each(function (def) {
      if (res || !inObjaw(def, r)) return;
      def.kolumny.forEach(function (col, ci) { if (ci && !res && colMatch(col, r)) res = infoOf(def, r.wiek, ci); });
    });
    return res;
  }
  function d_each(fn) { data().sciagi.forEach(function (c) { if (c.zRekordow) fn(c); }); }

  /* rekordy, które nie trafiają do żadnej kolumny żadnej ściągi, i błędy etykiet wieku – dla „Sprawdź bazę” */
  function problems() {
    var out = [], pos = [];
    (data().postaci || []).forEach(function (q) { pos = pos.concat(q[2] || [q[0]]); });
    recs().forEach(function (r) {
      var name = r.nazwa + (r.opis ? ' ' + r.opis : '') + ' (' + r.wiek + ')';
      if (!parseWiek(r.wiek)) out.push([name, 'Nierozpoznana etykieta wieku „' + r.wiek + '”']);
      if (pos.indexOf(r.postac) < 0) out.push([name, 'Nieznana postać „' + r.postac + '”']);
      var placed = false;
      d_each(function (def) { if (inObjaw(def, r) && def.kolumny.some(function (c, ci) { return ci && colMatch(c, r); })) placed = true; });
      if (!placed) out.push([name, 'Preparat nie pasuje do żadnej kolumny ściągi (objaw / substancja / postać)']);
    });
    return out;
  }

  R.pz = { recs: recs, expand: expand, parseWiek: parseWiek, range: range, limits: limits, infoFor: infoFor, problems: problems, data: data };

  /* =========================================================
     narzędzie
     ========================================================= */
  /* name = pole formularza, id = objaw w danych; kolejność = kolejność sekcji wyniku */
  var OBJAWY = [
    { name: 'katar', id: 'katar', nazwa: 'Katar', btn: 'Katar' },
    { name: 'suchy', id: 'kaszel-suchy', nazwa: 'Kaszel suchy', btn: 'Kaszel suchy' },
    { name: 'mokry', id: 'kaszel-mokry', nazwa: 'Kaszel produktywny', btn: 'Kaszel produktywny' },
    { name: 'goraczka', id: 'goraczka', nazwa: 'Gorączka lub leczenie przeciwzapalne', btn: 'Gorączka / przeciwzapalne' }
  ];
  var DEF = { lat: '', mies: '', kg: '', katar: false, suchy: false, mokry: false, goraczka: false, postaci: [] };

  function num(v) {
    var n = parseFloat(String(v).replace(',', '.'));
    return isFinite(n) ? n : null;
  }
  function nb(s) { return s.replace(/(^|[\s>])([aiouwzAIOUWZ]) /g, '$1$2&nbsp;'); }
  function pl(n) { var m = n % 100, k = n % 10; return n + ' ' + (n === 1 ? 'preparat' : k >= 2 && k <= 4 && (m < 12 || m > 14) ? 'preparaty' : 'preparatów'); }
  function fmtWiek(m) {
    var y = Math.floor(m / 12), r = m % 12, t = [];
    if (y) t.push(y + ' ' + (y === 1 ? 'rok' : y < 5 ? 'lata' : 'lat'));
    if (r || !y) t.push(r + ' mies.');
    return t.join(' ');
  }

  function numIn(name, unit, ph, max) {
    return '<label class="pz-num"><input type="text" name="' + name + '" inputmode="decimal" autocomplete="off" placeholder="' + ph + '" maxlength="' + max + '" aria-label="' + unit + '"><span>' + unit + '</span></label>';
  }
  function row(label, ctl, id) {
    return '<div class="pz-row" role="group" aria-labelledby="pz-l-' + id + '"><div class="pz-lbl" id="pz-l-' + id + '">' + label + '</div><div class="pz-ctl">' + ctl + '</div></div>';
  }

  function render() {
    var post = data().postaci.map(function (q) {
      return '<button type="button" class="pz-tog pz-pos" data-p="' + q[0] + '" aria-pressed="false">' + esc(q[1]) + '</button>';
    }).join('');
    var sym = OBJAWY.map(function (o) {
      return '<label class="pz-tog"><input type="checkbox" name="' + o.name + '"><span>' + esc(o.btn) + '</span></label>';
    }).join('');
    return '<div class="pz" data-tool="' + TOOL + '">' +
      '<section class="pz-form" aria-label="Dane dziecka">' +
        row('Wiek', '<div class="pz-pair">' + numIn('lat', 'lat', '0–17', 2) + numIn('mies', 'mies.', '0–11', 2) + '</div><button type="button" class="btn btn-sm pz-clear">Wyczyść formularz</button><div class="pz-err pz-err-age"></div>', 'wiek') +
        row('Masa ciała', numIn('kg', 'kg', '', 5) + '<span class="pz-hint">opcjonalnie, do progów masy i dawek</span><div class="pz-err pz-err-kg"></div>', 'masa') +
        row('Objawy', '<div class="pz-togs">' + sym + '</div>', 'objawy') +
        row('Postać', '<div class="pz-togs">' + post + '</div>', 'postac') +
      '</section>' +
      '<section class="pz-res" aria-label="Propozycje preparatów" aria-live="polite"></section>' +
      '<p class="pz-foot">' + nb('Propozycje pochodzą z tych samych rekordów co trzy ściągi kategorii Przeziębienie; wiek i masę ciała zestawiono z zakresami z ulotek i ChPL. Narzędzie nie zastępuje oceny klinicznej.') + '</p>' +
      '</div>';
  }

  /* ---------- stan formularza ---------- */
  function read($root) {
    var st = $.extend({}, DEF);
    st.lat = $.trim($root.find('[name="lat"]').val());
    st.mies = $.trim($root.find('[name="mies"]').val());
    st.kg = $.trim($root.find('[name="kg"]').val());
    OBJAWY.forEach(function (o) { st[o.name] = $root.find('[name="' + o.name + '"]').prop('checked'); });
    st.postaci = $root.find('.pz-pos.on').map(function () { return $(this).data('p'); }).get();
    return st;
  }
  function restore($root, st) {
    $root.find('[name="lat"]').val(st.lat); $root.find('[name="mies"]').val(st.mies); $root.find('[name="kg"]').val(st.kg);
    OBJAWY.forEach(function (o) { $root.find('[name="' + o.name + '"]').prop('checked', !!st[o.name]); });
    $root.find('.pz-pos').each(function () {
      var on = st.postaci.indexOf($(this).data('p')) >= 0;
      $(this).toggleClass('on', on).attr('aria-pressed', on);
    });
  }

  function parse(st) {
    var out = { errs: {}, wiek: null, kg: null };
    var l = st.lat === '' ? null : num(st.lat), m = st.mies === '' ? null : num(st.mies);
    if (st.lat !== '' && (l === null || l < 0 || l > 17 || l % 1)) out.errs.age = 'Lata: liczba całkowita 0–17 (narzędzie dotyczy dzieci).';
    else if (st.mies !== '' && (m === null || m < 0 || m > 11 || m % 1)) out.errs.age = 'Miesiące: liczba całkowita 0–11.';
    else if (st.lat !== '' || st.mies !== '') out.wiek = (l || 0) * 12 + (m || 0);
    if (st.kg !== '') {
      var k = num(st.kg);
      if (k === null || k < 1 || k > 120) out.errs.kg = 'Masa ciała: 1–120 kg.';
      else out.kg = k;
    }
    return out;
  }

  /* ---------- wynik ---------- */
  function limitText(r, kgGiven) {
    var p = limits(r);
    if (!kgGiven && (r.masaOd != null || r.masaDo != null)) p = p.map(function (x) { return /kg/.test(x) ? '<mark>' + esc(x) + '</mark>' : esc(x); });
    else p = p.map(esc);
    return p.join(', ');
  }
  /* jedna pozycja = jedna linia: **nazwa** opis (ograniczenia; uwaga). Wiek pomijamy – wynik jest już przefiltrowany po wieku. */
  function item(r, kgGiven) {
    var x = limits(r).map(function (t) { return !kgGiven && /kg/.test(t) ? '<mark>' + esc(t) + '</mark>' : esc(t); });
    if (r.uwaga) x.push(esc(r.uwaga));
    var sub = [r.grupa, r.skladnik, r.dodatek].filter(Boolean).map(esc).join(' · ');
    return '<li class="pz-item"><b>' + esc(r.nazwa) + '</b>' + (r.opis ? esc(' ' + r.opis).replace(/^\s+/, ' ') : '') +
      (sub ? ' <i>' + sub + '</i>' : '') + (x.length ? ' <span class="pz-x">' + x.join(' · ') + '</span>' : '') + '</li>';
  }

  /* filtr postaci: chip = kilka postaci naraz (np. „Aerozol / żel”, „Tabletki / kapsułki”); definicja w "postaci": [id, etykieta, [postacie]] */
  function chipOf(postac) {
    return data().postaci.filter(function (q) { return (q[2] || [q[0]]).indexOf(postac) >= 0; })[0] || [postac, postac];
  }
  function wanted(st) {
    var out = [];
    data().postaci.forEach(function (q) { if (st.postaci.indexOf(q[0]) >= 0) out = out.concat(q[2] || [q[0]]); });
    return out;
  }

  function compute($root, st) {
    var p = parse(st), d = data(), $res = $root.find('.pz-res');
    $root.find('.pz-err-age').text(p.errs.age || ''); $root.find('.pz-err-kg').text(p.errs.kg || '');
    $root.find('[name="lat"],[name="mies"]').attr('aria-invalid', p.errs.age ? 'true' : null);
    $root.find('[name="kg"]').attr('aria-invalid', p.errs.kg ? 'true' : null);
    $root.data('copy', '');
    if (p.errs.age) { $res.html('<div class="pz-empty">Popraw wiek dziecka.</div>'); return; }
    if (p.wiek === null) { $res.html('<div class="pz-empty">Wpisz wiek dziecka i zaznacz objawy, aby zobaczyć propozycje preparatów.</div>'); return; }
    var sel = OBJAWY.filter(function (o) { return st[o.name]; });
    if (!sel.length) { $res.html('<div class="pz-empty">Zaznacz co najmniej jeden objaw.</div>'); return; }

    var anyMass = false, txt = ['Wiek: ' + fmtWiek(p.wiek) + (p.kg ? ', masa: ' + kg(p.kg) + ' kg' : '')], hiddenKg = 0;
    var h = '<div class="pz-sum"><span><b>' + esc(fmtWiek(p.wiek)) + '</b>' + (p.kg ? ' · ' + esc(kg(p.kg)) + ' kg' : '') + '</span>' +
      '<button type="button" class="btn btn-sm pz-copy">Kopiuj wynik</button></div>';

    // ostrzeżenia ze ściąg dla wybranych objawów (bez powtórzeń)
    var ost = [];
    d.ostrzezenia.forEach(function (o) {
      if (o.objaw.some(function (x) { return sel.some(function (q) { return q.id === x; }); }) && ost.indexOf(o.tekst) < 0) ost.push(o.tekst);
    });
    if (ost.length) h += '<ul class="pz-warn">' + ost.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>';

    OBJAWY.forEach(function (ob) {
      if (!st[ob.name]) return;
      var all = recs().filter(function (r) { return r.objaw === ob.id; }), ok = [];
      all.forEach(function (r) {
        var rg = range(r);
        if (p.wiek < rg.od || p.wiek > rg.do) return;
        if (p.kg !== null && ((r.masaOd != null && p.kg < r.masaOd) || (r.masaDo != null && p.kg > r.masaDo))) { hiddenKg++; return; }
        if (st.postaci.length && !wanted(st).some(function (x) { return x === r.postac; })) return;
        if (p.kg === null && (r.masaOd != null || r.masaDo != null)) anyMass = true;
        ok.push(r);
      });
      h += '<section class="pz-sec"><h3 class="pz-h">' + esc(ob.nazwa) + ' <small>' + pl(ok.length) + '</small></h3>';
      txt.push('', ob.nazwa.toUpperCase());
      if (!ok.length) {
        h += '<div class="pz-empty">Brak preparatów dla podanego wieku' + (p.kg !== null ? ', masy ciała' : '') + (st.postaci.length ? ' i wybranej postaci' : '') + '.</div></section>';
        txt.push('— brak preparatów dla podanych kryteriów');
        return;
      }
      // grupowanie: katar wg postaci, kaszel i gorączka wg substancji
      var groups = [], idx = {};
      ok.forEach(function (r) {
        var key = ob.id === 'katar' ? chipOf(r.postac)[0] : r.substancja;
        if (!(key in idx)) {
          var lbl = ob.id === 'katar' ? chipOf(key)[1] : key;
          idx[key] = groups.length; groups.push({ lbl: lbl, recs: [] });
        }
        groups[idx[key]].recs.push(r);
      });
      groups.forEach(function (g) {
        h += '<div class="pz-grp"><div class="pz-grp-h">' + esc(g.lbl) + '</div><div><ul class="pz-list">' + g.recs.map(function (r) { return item(r, p.kg !== null); }).join('') + '</ul>';
        txt.push(g.lbl + ':');
        g.recs.forEach(function (r) {
          txt.push('- ' + r.nazwa + (r.opis ? ' ' + r.opis : '') + (r.grupa ? ' (' + r.grupa + ')' : '') + ' – ' + r.wiek + (limits(r).length ? ', ' + limits(r).join(', ') : '') + (r.uwaga ? ' [' + r.uwaga + ']' : ''));
        });
        // dawkowanie (dymek ze ściągi) – tylko dla komórek, w których stoją pokazane preparaty
        if (ob.id === 'goraczka') {
          var infos = [];
          g.recs.forEach(function (r) { var i = infoFor(r); if (i && infos.indexOf(i) < 0) infos.push(i); });
          if (infos.length) h += '<details class="pz-dose"><summary>Dawkowanie</summary>' + infos.map(function (i) { return R.md(i); }).join('') + '</details>';
        }
        h += '</div></div>';
      });
      h += '</section>';
    });
    if (hiddenKg) h += '<p class="pz-hid">Pominięto ' + pl(hiddenKg) + ' niedopasowanych do masy ciała.</p>';
    if (anyMass) h += '<p class="pz-hid">Bez masy ciała nie sprawdzono progów masy (zaznaczone na żółto).</p>';
    $res.html(h);
    $root.data('copy', txt.join('\n'));
  }

  function bind($card) {
    var $root = $card.find('.pz');
    if (!$root.length) return;
    restore($root, $.extend({}, DEF, STATE));
    compute($root, read($root));
    function upd() { STATE = read($root); compute($root, STATE); }
    $root.on('input change', 'input', upd);
    $root.on('click', '.pz-pos', function () {
      var on = !$(this).hasClass('on');
      $(this).toggleClass('on', on).attr('aria-pressed', on); upd();
    });
    $root.on('click', '.pz-clear', function () {
      STATE = {}; restore($root, $.extend({}, DEF)); compute($root, read($root)); $root.find('[name="lat"]').trigger('focus');
    });
    $root.on('click', '.pz-copy', function () {
      var t = $root.data('copy') || '';
      if (!t) return;
      App.copyText(t).then(function () { App.toast('Skopiowano wynik'); }, function () { App.toast('Nie udało się skopiować – zaznacz tekst ręcznie'); });
    });
  }

  R.tools[TOOL] = { render: render, bind: bind };
})();
