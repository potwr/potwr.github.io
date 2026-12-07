/* =========================================================
   score2-modyfikatory.js – lista stanów nieuwzględnianych w SCORE2 / SCORE2-OP (modyfikatory ryzyka)
   Dane: wpis "narzedzia" w data/leki-hipolipemizujace.json; lista czynników zapisana w GROUPS poniżej.
   Układ współdzieli klasy .sc2-* ze SCORE2; własne klasy mają prefiks .sm-*.
   ========================================================= */
/* global $, R */
(function () {
  /* zaznaczenia trzymamy tylko w pamięci strony: po odświeżeniu nie wracają */
  var STATE = {};

  var GROUPS = [
    { id: 'k', title: 'Czynniki demograficzne i kliniczne', items: [
      'Przedwczesna choroba sercowo-naczyniowa w wywiadzie rodzinnym',
      'Pochodzenie o zwiększonym ryzyku sercowo-naczyniowym, np. z Azji Południowej',
      'Objawy przewlekłego stresu, psychospołeczne czynniki stresujące',
      'Niski status społeczno-ekonomiczny',
      'Siedzący tryb życia',
      'Przewlekłe choroby autoimmunologiczne i przewlekłe stany zapalne',
      'Choroby psychiczne',
      'Przedwczesna menopauza w wywiadzie',
      'Stan przedrzucawkowy lub nadciśnienie w ciąży',
      'Zakażenie HIV',
      'Obturacyjny bezdech senny'
    ] },
    { id: 'l', title: 'Czynniki laboratoryjne', items: [
      'Lipoproteina(a) > 50 mg/dl (125 nmol/l)',
      'Przewlekle podwyższone hs-CRP > 2 mg/l'
    ] }
  ];

  /* spójnik/przyimek jednoliterowy nie może zostać na końcu wiersza */
  function nb(s) { return s.replace(/(^|[\s>])([aiouwzAIOUWZ]) /g, '$1$2&nbsp;'); }
  function plural(n) { return n + (n === 1 ? ' czynnik' : (n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 10 || n % 100 > 20)) ? ' czynniki' : ' czynników'); }
  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }

  function update($root) {
    var n = 0, $res = $root.find('.sm-result');
    GROUPS.forEach(function (g) {
      var c = 0;
      g.items.forEach(function (_, i) { if (STATE[g.id + i]) c++; });
      n += c;
      $root.find('.sm-cnt[data-g="' + g.id + '"]').text(c ? c + ' z ' + g.items.length : '');
    });
    $root.find('.sm-clear').prop('disabled', !n);
    $root.find('.sm-sum').toggleClass('is-on', !!n);
    if (!n) {
      $res.html('<div class="sm-num" aria-hidden="true">0</div><div class="sm-txt"><b>Brak zaznaczonych czynników</b>' +
        '<span>' + nb('Zaznacz czynniki obecne u pacjenta. Nie zmieniają wyniku z karty, ale mogą przesunąć pacjenta do wyższej kategorii ryzyka.') + '</span></div>');
      return;
    }
    $res.html('<div class="sm-num" aria-hidden="true">' + n + '</div><div class="sm-txt"><b>' + plural(n) + ' poza kartą SCORE2</b>' +
      '<span>' + nb('Gdy ryzyko pacjenta jest na granicy dwóch kategorii, przydziel go do <u>wyższej</u> kategorii ryzyka sercowo-naczyniowego.') + '</span></div>');
  }

  function render() {
    var h = '<div class="sm" data-tool="score2-modyfikatory">' +
      '<section class="sm-sum" aria-label="Wynik"><div class="sm-result" aria-live="polite"></div><button type="button" class="btn btn-sm sm-clear">Wyczyść formularz</button></section>';
    GROUPS.forEach(function (g) {
      h += '<fieldset class="sm-grp"><legend class="sc2-h sm-leg">' + g.title + '<span class="sm-cnt" data-g="' + g.id + '"></span></legend><div class="sm-list">';
      g.items.forEach(function (t, i) {
        h += '<label class="sm-it"><input type="checkbox" name="' + g.id + i + '"><span>' + nb(esc(t)) + '</span></label>';
      });
      h += '</div></fieldset>';
    });
    return h + '<p class="sc2-foot">' + nb('Dotyczy osób, u których ryzyko wg SCORE2 i SCORE2-OP jest na granicy dwóch kategorii. Lista nie zastępuje oceny klinicznej.') + '</p></div>';
  }

  function bind($card) {
    var $root = $card.find('.sm');
    if (!$root.length) return;
    $root.find('input[type="checkbox"]').each(function () { this.checked = !!STATE[this.name]; });
    $root.on('change', 'input[type="checkbox"]', function () {
      if (this.checked) STATE[this.name] = true; else delete STATE[this.name];
      update($root);
    });
    $root.on('click', '.sm-clear', function () {
      STATE = {}; $root.find('input[type="checkbox"]').prop('checked', false); update($root);
    });
    update($root);
  }

  R.tools['score2-modyfikatory'] = { render: render, bind: bind };
})();
