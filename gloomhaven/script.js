//Info
//Symbole do pobrania: https://www.dropbox.com/sh/0qan16qx19tknvq/AADDj4b9UEFHECtU_bq0mgn6a?dl=0
//Paleta kolorów: https://coolors.co/1c140a-c44e28-725542-9a876b-f7f5f3
//Tła do pobrania:
//https://www.gloomhavencards.com/gh/characters/SC

const STORAGE_KEY = 'gloomhaven-tracker-v2';

const PLAYERS = [
    { name: 'Davy Jones', art: 1, className: 'Dreszczowiec', player: 'Adrian' },
    { name: 'Thyme', art: 2, className: 'Przywoływaczka', player: 'Mateusz' },
    { name: 'Ulmus', art: 4, className: 'Orchid', player: 'Kuba' },
    { name: 'Baller', art: 5, className: 'Łapiduch', player: 'Maciek' }
];

const SUMMON_COLORS = [
    ['fioletowy', '#624A78'], ['zielony', '#7B9169'], ['czerwony', '#8F484A'], ['niebieski', '#96B3C1'],
    ['różowy', '#BE95B6'], ['pomarańczowy', '#9D6E5F'], ['żółty', '#B7A16F'], ['szary', '#857B78']
];

// Poziomy żywiołu: 0 zgaszony, 1 słaby, 2 silny.
const ELEMENTS = [
    { id: 'fire', name: 'Ogień' },
    { id: 'ice', name: 'Lód' },
    { id: 'air', name: 'Powietrze' },
    { id: 'earth', name: 'Ziemia' },
    { id: 'light', name: 'Światło' },
    { id: 'dark', name: 'Mrok' }
];

const crossIcon = '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>';
const plusIcon = '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v16M4 12h16"/></svg>';

const $ = (id) => document.getElementById(id);

/* ---------- Stan ---------- */

function newId() {
    return Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
}

function defaultState() {
    return {
        entries: PLAYERS.map((p, i) => ({ id: 'p' + i, kind: 'player', initiative: null, summons: [], ...p })),
        round: 1,
        phase: 'entry',
        activeId: null,
        elements: Object.fromEntries(ELEMENTS.map((e) => [e.id, 0]))
    };
}

function load() {
    try {
        const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
        if (saved && Array.isArray(saved.entries) && saved.elements) {
            return saved;
        }
    } catch (error) {
        console.warn('Nie udało się odczytać zapisu', error);
    }
    return defaultState();
}

function save() {
    try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (error) {
        console.warn('Nie udało się zapisać stanu', error);
    }
}

let state = load();

const findEntry = (id) => state.entries.find((e) => e.id === id);
const activeIndex = () => state.entries.findIndex((e) => e.id === state.activeId);

/* ---------- Kolejność ---------- */

// Brak inicjatywy na koniec; przy remisie postacie przed przeciwnikami.
function compareByInitiative(a, b) {
    const missingA = !a.initiative;
    const missingB = !b.initiative;
    if (missingA || missingB) {
        return missingA - missingB;
    }
    if (a.initiative !== b.initiative) {
        return a.initiative - b.initiative;
    }
    return (a.kind === 'monster') - (b.kind === 'monster');
}

// Wstawia pozycję we właściwe miejsce, ale dopiero za aktywną.
function placeAfterActive(entry) {
    const rest = state.entries.filter((e) => e !== entry);
    let index = rest.findIndex((e) => e.id === state.activeId) + 1;
    while (index < rest.length && compareByInitiative(rest[index], entry) <= 0) {
        index++;
    }
    rest.splice(index, 0, entry);
    state.entries = rest;
}

/* ---------- Widok ---------- */

function escapeHtml(text) {
    return String(text).replace(/[&<>"']/g, (c) => '&#' + c.charCodeAt(0) + ';');
}

function summonHtml(summon, owner) {
    const name = escapeHtml(summon.name);
    return '<div class="summon-line-wrapper">' +
        '<div class="summon-token" style="background-color:' + escapeHtml(summon.color) + '">' + Number(summon.number) + '</div>' +
        '<div class="summon-line"><span class="summon-name">' + name + '</span><span class="summon-title"><span>Sojusznik</span><span>' + escapeHtml(owner.name) + '</span></span>' +
        '<button class="delete-summon" data-action="delete-summon" data-summon="' + summon.id + '" aria-label="Usuń sojusznika: ' + name + '">' + crossIcon + '</button></div></div>';
}

function initiativeHtml(entry) {
    return '<input class="player-line-initiative-input" type="number" min="0" max="99" inputmode="numeric" pattern="[0-9]{2}" placeholder="0" ' +
        'aria-label="Inicjatywa: ' + escapeHtml(entry.name) + '" value="' + (entry.initiative || '') + '">';
}

function entryHtml(entry) {
    const name = escapeHtml(entry.name);
    const remove = '<button class="delete-player" data-action="delete" aria-label="Usuń: ' + name + '">' + crossIcon + '</button>';
    const classes = ['entry-group'];
    if (entry.summons.length) classes.push('has-summons', 'owner-' + entry.art);
    if (state.phase === 'round') {
        if (entry.id === state.activeId) classes.push('active');
        if (!entry.initiative) classes.push('missing');
    }

    let html = '<div class="' + classes.join(' ') + '" data-id="' + entry.id + '">' +
        entry.summons.map((summon) => summonHtml(summon, entry)).join('') +
        '<div class="player-line">';

    if (entry.kind === 'monster') {
        html += '<div class="player-line-top art-monster">' + initiativeHtml(entry) +
            '<span class="monster-name">' + name + '</span>' + remove + '</div>';
    } else {
        html += '<div class="player-line-top art-' + entry.art + '">' + initiativeHtml(entry) +
            '<div class="player-line-top-titles"><span class="titles-class-name">' + escapeHtml(entry.className) + '</span>' +
            '<span class="titles-player-real-name">' + escapeHtml(entry.player) + '</span></div>' + remove + '</div>' +
            '<div class="player-line-bottom">' +
            '<img class="character-symbol character-symbol-of-default-player' + entry.art + '" src="symbols/' + entry.art + '.svg" alt="">' +
            '<span class="player-name">' + name + '</span>' +
            '<button class="add-summon-button" data-action="add-summon" aria-label="Dodaj sojusznika: ' + name + '">' + plusIcon + '</button></div>';
    }
    return html + '</div></div>';
}

// Każdy żywioł ma w każdej strefie swoje stałe miejsce; żeton leży w jednym z trzech.
function renderElements() {
    document.querySelectorAll('.zone-tokens').forEach((zone, level) => {
        zone.innerHTML = ELEMENTS.map((element) => {
            const token = (state.elements[element.id] || 0) !== level ? '' :
                '<button class="element" data-element="' + element.id + '" ' +
                'aria-label="' + element.name + '" title="' + element.name + '">' +
                '<img src="elements/' + element.id + '.png" alt="" draggable="false"></button>';
            return '<span class="slot"><i class="slot-mark" style="background-image:url(elements/' +
                element.id + '.png)"></i>' + token + '</span>';
        }).join('');
    });
}

function renderControls() {
    document.body.dataset.phase = state.phase;
    $('round-label').textContent = 'Runda ' + state.round;
    $('next').disabled = activeIndex() >= state.entries.length - 1;
}

function render() {
    $('player-table').innerHTML = state.entries.map(entryHtml).join('');
    renderElements();
    renderControls();
}

function commit() {
    save();
    render();
}

function scrollToActive() {
    const node = document.querySelector('.entry-group.active');
    if (node) node.scrollIntoView({ block: 'nearest' });
}

/* ---------- Tury i rundy ---------- */

function sortAndStart() {
    state.entries.sort(compareByInitiative);
    state.phase = 'round';
    state.activeId = state.entries.length ? state.entries[0].id : null;
    document.activeElement.blur();
    commit();
    window.scrollTo(0, 0);
    $('player-table').scrollTop = 0;
}

function nextTurn() {
    const next = state.entries[activeIndex() + 1];
    if (!next) return;
    state.activeId = next.id;
    commit();
    scrollToActive();
}

let undoAction = null;
let toastTimer;

// Jedno „Cofnij” naraz: nowsza czynność zastępuje poprzednią.
function showUndo(message, action) {
    undoAction = action;
    $('toast-text').textContent = message;
    $('toast').hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(hideToast, 6000);
}

function newRound() {
    const snapshot = JSON.stringify(state);
    state.round++;
    state.phase = 'entry';
    state.activeId = null;
    state.entries.forEach((e) => { e.initiative = null; });
    for (const id in state.elements) {
        state.elements[id] = Math.max(0, state.elements[id] - 1);
    }
    commit();
    showUndo('Zaczęta nowa runda', () => {
        state = JSON.parse(snapshot);
    });
    window.scrollTo(0, 0);
    $('player-table').scrollTop = 0;
    // W obsłudze kliknięcia, żeby iOS pokazał klawiaturę.
    const first = document.querySelector('.player-line-initiative-input');
    if (first) first.focus({ preventScroll: true });
}

function hideToast() {
    $('toast').hidden = true;
    undoAction = null;
}

function undo() {
    if (!undoAction) return;
    undoAction();
    hideToast();
    document.activeElement.blur();
    commit();
    scrollToActive();
}

function newScenario() {
    state = defaultState();
    hideToast();
    closeDialogs();
    commit();
    window.scrollTo(0, 0);
}

/* ---------- Wpisywanie inicjatywy ---------- */

// Pozycje poprawione w trakcie rundy, do przestawienia po wyjściu z pól.
const edited = new Set();

function handleInitiativeInput(input) {
    const entry = findEntry(input.closest('.entry-group').dataset.id);
    const value = parseInt(input.value.slice(0, 2), 10);
    entry.initiative = value > 0 ? value : null;
    if (state.phase === 'round') edited.add(entry.id);
    save();

    if (input.value.length >= 2) {
        const inputs = [...document.querySelectorAll('.player-line-initiative-input')];
        const next = inputs[inputs.indexOf(input) + 1];
        if (next) {
            next.focus();
            next.select();
        }
    }
}

function applyEdits() {
    if (document.activeElement.classList.contains('player-line-initiative-input') || !edited.size) return;
    // Kto już miał turę (i aktywna pozycja), zostaje na miejscu.
    const waiting = state.entries.slice(activeIndex() + 1);
    waiting.filter((e) => edited.has(e.id)).forEach(placeAfterActive);
    edited.clear();
    commit();
}

/* ---------- Żywioły: stuknięcie i przeciąganie ---------- */

function setElement(id, level) {
    state.elements[id] = level;
    save();
    renderElements();
}

// Stuknięcie: zgaszony → silny → słaby → zgaszony.
function cycleElement(id) {
    setElement(id, (state.elements[id] + 2) % 3);
}

function zoneAt(x) {
    const zones = [...document.querySelectorAll('.zone')];
    const index = zones.findIndex((z) => {
        const box = z.getBoundingClientRect();
        return x >= box.left && x < box.right;
    });
    return index >= 0 ? zones[index] : null;
}

function highlightZone(zone) {
    document.querySelectorAll('.zone').forEach((z) => z.classList.toggle('over', z === zone));
}

let drag = null;

function endDrag() {
    if (!drag) return;
    drag.token.classList.remove('dragging');
    drag.token.style.transform = '';
    highlightZone(null);
    drag = null;
}

function setupElements() {
    const board = $('elements');

    board.addEventListener('pointerdown', (event) => {
        const token = event.target.closest('.element');
        if (!token || drag) return;
        // Bez tego stuknięcie w żywioł zamykałoby klawiaturę przy wpisywaniu.
        event.preventDefault();
        token.setPointerCapture(event.pointerId);
        drag = { token, pointer: event.pointerId, x: event.clientX, y: event.clientY, moved: false };
    });

    board.addEventListener('pointermove', (event) => {
        if (!drag || event.pointerId !== drag.pointer) return;
        const dx = event.clientX - drag.x;
        const dy = event.clientY - drag.y;
        if (!drag.moved && Math.hypot(dx, dy) < 8) return;
        drag.moved = true;
        drag.token.classList.add('dragging');
        drag.token.style.transform = 'translate(' + dx + 'px, ' + dy + 'px)';
        highlightZone(zoneAt(event.clientX));
    });

    board.addEventListener('pointerup', (event) => {
        if (!drag || event.pointerId !== drag.pointer) return;
        const id = drag.token.dataset.element;
        const moved = drag.moved;
        const zone = zoneAt(event.clientX);
        endDrag();
        if (!moved) cycleElement(id);
        else if (zone) setElement(id, Number(zone.dataset.zone));
    });

    board.addEventListener('pointercancel', endDrag);

    // Klawiatura (Enter/spacja); dotyk i mysz obsługuje pointerup.
    board.addEventListener('click', (event) => {
        const token = event.target.closest('.element');
        if (token && event.detail === 0) cycleElement(token.dataset.element);
    });
}

/* ---------- Okna ---------- */

let summonOwnerId = null;

function openDialog(id) {
    $('backdrop').hidden = false;
    $(id).hidden = false;
}

function closeDialogs() {
    document.querySelectorAll('.dialog').forEach((d) => { d.hidden = true; });
    $('backdrop').hidden = true;
}

const fold = (text) => text.toLowerCase().replace(/ł/g, 'l').normalize('NFD').replace(/[̀-ͯ]/g, '');

function renderSuggestions() {
    const query = fold($('enemy-name').value.trim());
    $('suggestions').innerHTML = MONSTERS
        .filter((name) => fold(name).includes(query))
        .sort((a, b) => a.localeCompare(b, 'pl'))
        .map((name) => '<button type="button" class="suggestion">' + escapeHtml(name) + '</button>')
        .join('');
}

function openEnemyDialog() {
    $('enemy-form').reset();
    renderSuggestions();
    openDialog('enemy-dialog');
    $('enemy-name').focus();
}

function addEnemy() {
    const name = $('enemy-name').value.trim();
    if (!name) {
        $('enemy-name').focus();
        return;
    }
    const value = parseInt($('enemy-initiative').value.slice(0, 2), 10);
    const entry = {
        id: newId(), kind: 'monster', name, summons: [],
        initiative: state.phase === 'round' && value > 0 ? value : null
    };
    state.entries.push(entry);
    if (state.phase === 'round') placeAfterActive(entry);
    closeDialogs();
    commit();
}

function openSummonDialog(ownerId) {
    summonOwnerId = ownerId;
    $('summon-form').reset();
    selectSummonNumber(1);
    openDialog('summon-dialog');
    $('summon-name').focus();
}

function selectSummonNumber(number) {
    document.querySelectorAll('.summon-number').forEach((button) => {
        button.classList.toggle('selected', Number(button.textContent) === number);
    });
}

function addSummon() {
    const name = $('summon-name').value.trim();
    const owner = findEntry(summonOwnerId);
    if (!name || !owner) {
        $('summon-name').focus();
        return;
    }
    owner.summons.push({
        id: newId(), name,
        color: $('summon-color').value,
        number: Number(document.querySelector('.summon-number.selected').textContent)
    });
    closeDialogs();
    commit();
}

/* ---------- Usuwanie ---------- */

let deleteId = null;

// Postaci nie da się dodać ponownie, więc najpierw pytamy. Przeciwnicy znikają od razu.
function requestDelete(id) {
    const entry = findEntry(id);
    if (entry.kind !== 'player') {
        deleteEntry(id);
        return;
    }
    deleteId = id;
    $('delete-text').textContent = entry.name + ' (' + entry.player + ') zniknie z kolejki' +
        (entry.summons.length ? ' razem z sojusznikami.' : '.');
    document.activeElement.blur();
    openDialog('delete-dialog');
}

function confirmDelete() {
    closeDialogs();
    if (findEntry(deleteId)) deleteEntry(deleteId);
}

// Cofnięcie przywraca tylko usuniętą pozycję, bez ruszania tego, co zmieniono później.
function deleteEntry(id) {
    const index = state.entries.findIndex((e) => e.id === id);
    const [entry] = state.entries.splice(index, 1);
    const wasActive = state.activeId === id;
    if (wasActive) {
        const next = state.entries[Math.min(index, state.entries.length - 1)];
        state.activeId = next ? next.id : null;
    }
    const successorId = state.activeId;
    commit();
    showUndo('Usunięto: ' + entry.name, () => {
        state.entries.splice(index, 0, entry);
        if (wasActive && state.activeId === successorId) state.activeId = id;
    });
}

function deleteSummon(ownerId, summonId) {
    const owner = findEntry(ownerId);
    const index = owner.summons.findIndex((s) => s.id === summonId);
    const [summon] = owner.summons.splice(index, 1);
    commit();
    showUndo('Usunięto: ' + summon.name, () => {
        findEntry(ownerId).summons.splice(index, 0, summon);
    });
}

/* ---------- Start ---------- */

function init() {
    $('summon-color').innerHTML = SUMMON_COLORS.map(([name, color]) => '<option value="' + color + '">' + name + '</option>').join('');
    $('summon-numbers').innerHTML = [1, 2, 3, 4].map((n) => '<button type="button" class="summon-number">' + n + '</button>').join('');
    document.querySelectorAll('.dialog-close').forEach((button) => {
        button.innerHTML = crossIcon;
        button.addEventListener('click', closeDialogs);
    });

    // Ten sam warunek co w styles.css: jedna kolumna nie pobiera odtwarzacza.
    const wide = window.matchMedia('(min-width: 768px) and (min-height: 600px) and (orientation: landscape)');
    const loadMusic = () => {
        const player = $('music');
        if (wide.matches && !player.src) player.src = player.dataset.src;
    };
    wide.addEventListener('change', loadMusic);
    loadMusic();

    $('sort').addEventListener('click', sortAndStart);
    $('next').addEventListener('click', nextTurn);
    $('new-round').addEventListener('click', newRound);
    $('undo').addEventListener('click', undo);
    $('delete-confirm').addEventListener('click', confirmDelete);
    $('add-enemy').addEventListener('click', openEnemyDialog);
    $('new-scenario').addEventListener('click', () => openDialog('reset-dialog'));
    $('reset-confirm').addEventListener('click', newScenario);
    $('backdrop').addEventListener('click', closeDialogs);
    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') closeDialogs();
    });

    const table = $('player-table');
    table.addEventListener('input', (event) => handleInitiativeInput(event.target));
    table.addEventListener('click', (event) => {
        if (event.target.classList.contains('player-line-initiative-input')) {
            event.target.select();
            return;
        }
        const button = event.target.closest('[data-action]');
        if (!button) return;
        const id = button.closest('.entry-group').dataset.id;
        if (button.dataset.action === 'delete') requestDelete(id);
        if (button.dataset.action === 'add-summon') openSummonDialog(id);
        if (button.dataset.action === 'delete-summon') deleteSummon(id, button.dataset.summon);
    });
    table.addEventListener('focusout', () => setTimeout(applyEdits, 0));

    $('enemy-name').addEventListener('input', renderSuggestions);
    $('suggestions').addEventListener('click', (event) => {
        const button = event.target.closest('.suggestion');
        if (!button) return;
        $('enemy-name').value = button.textContent;
        renderSuggestions();
        if (state.phase === 'round') $('enemy-initiative').focus();
    });
    $('enemy-form').addEventListener('submit', (event) => {
        event.preventDefault();
        addEnemy();
    });
    $('summon-numbers').addEventListener('click', (event) => {
        if (event.target.classList.contains('summon-number')) selectSummonNumber(Number(event.target.textContent));
    });
    $('summon-form').addEventListener('submit', (event) => {
        event.preventDefault();
        addSummon();
    });

    setupElements();
    render();
}

init();
