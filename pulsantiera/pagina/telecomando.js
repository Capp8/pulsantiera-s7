/* Trackpad e tastiera. Usa gli eventi pointer: un dito, più dita e mouse allo stesso modo. */
'use strict';

/* --- Movimenti: uno per fotogramma, con i resti dei decimali --- */

const somma = { muovi: { x: 0, y: 0 }, rotella: { x: 0, y: 0 } };
let inviato = false;

function accumula(gesto, x, y) {
  somma[gesto].x += x;
  somma[gesto].y += y;
  if (inviato) return;
  inviato = true;
  requestAnimationFrame(() => { inviato = false; svuota(); });
}

function svuota() {
  Object.keys(somma).forEach((g) => {
    const x1 = Math.trunc(somma[g].x);
    const y1 = Math.trunc(somma[g].y);
    if (!x1 && !y1) return;
    somma[g].x -= x1;
    somma[g].y -= y1;
    manda({ mouse: g, x: x1, y: y1 });
  });
}

/* gesto: 'clic', 'giu' o 'su'. Prima arrivano gli spostamenti in sospeso, o il tasto si
   premerebbe e si lascerebbe nel punto sbagliato. */
function mandaTasto(gesto, tasto) {
  svuota();
  manda({ mouse: gesto, tasto: tasto });
}

function muovi(dx, dy) {
  const k = 0.7 * Math.pow(10, opzioni.velocita / 100);
  accumula('muovi', dx * k, dy * k);
}

function scorri(dx, dy) {
  // 120 è uno scatto di rotella. Verso destra e verso l'alto sono positivi per il PC.
  const k = 2.5 * Math.pow(4, (opzioni.rotella - 50) / 50) * (opzioni.naturale ? 1 : -1);
  accumula('rotella', -dx * k, dy * k);
}

/* --- Trackpad --- */

const FERMO = 6;           // pixel sotto i quali il dito non si è mosso
const TOCCO_MS = 280;      // più lungo non è un tocco
const DOPPIO_MS = 170;     // attesa di un secondo tocco prima di lasciare il tasto
const TRE_DITA = 45;       // pixel per un gesto a tre dita
const BORDO = 26;          // striscia ai lati da cui lo swipe cambia pagina

function creaPad(classe) {
  const pad = crea('div', 'pad nogesti ' + (classe || ''));
  const alone = crea('span', 'alone');
  const dita = new Map();
  let massimo = 0, mosso = false, inizio = 0, secondo = false, trascina = false;
  let doppio = false; // il primo tocco ha già fatto clic: questo è il secondo
  let bordo = 0; // 1 dal lato sinistro, -1 dal destro
  let attesaClic = null; // il tocco ha premuto il tasto e, se non ne arriva un altro, sta per lasciarlo
  let tre = { x: 0, y: 0 }, spinta = { x: 0, y: 0 }, ultimo = 0, inerzia = 0;

  pad.appendChild(alone);
  pad.setAttribute('aria-label', 'Trackpad');

  const mostraAlone = (e) => {
    const r = pad.getBoundingClientRect();
    alone.style.transform = 'translate(' + (e.clientX - r.left) + 'px,' + (e.clientY - r.top) + 'px)';
  };

  pad.addEventListener('pointerdown', (e) => {
    cancelAnimationFrame(inerzia);
    dita.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY });
    if (dita.size === 1) {
      massimo = 0;
      mosso = false;
      inizio = Date.now();
      tre = { x: 0, y: 0 };
      spinta = { x: 0, y: 0 };
      secondo = attesaClic !== null;
      doppio = false;
      clearTimeout(attesaClic);
      attesaClic = null;
      const r = pad.getBoundingClientRect();
      bordo = secondo ? 0 : e.clientX - r.left < BORDO ? 1 : r.right - e.clientX < BORDO ? -1 : 0;
      vista.daBordo = false;
      pad.classList.add('attivo');
      mostraAlone(e);
    }
    massimo = Math.max(massimo, dita.size);
    if (massimo > 1) lascia(); // due dita non trascinano
  });

  pad.addEventListener('pointermove', (e) => {
    const d = dita.get(e.pointerId);
    if (!d) return;
    if (!mosso) {
      const x = e.clientX - d.x0;
      const y = e.clientY - d.y0;
      if (Math.hypot(x, y) < (bordo ? FERMO * 2 : FERMO)) return;
      if (massimo === 1 && x * bordo > Math.abs(y)) {
        // Dal bordo verso l'interno: il gesto passa alle pagine, il puntatore resta fermo.
        vista.daBordo = true;
        dita.clear();
        pad.classList.remove('attivo');
        return;
      }
      mosso = true;
      pad.classList.add('usato');
    }
    const dx = e.clientX - d.x;
    const dy = e.clientY - d.y;
    d.x = e.clientX;
    d.y = e.clientY;
    if (massimo === 1) {
      if (secondo && !trascina) { // il tasto è già premuto dal primo tocco
        trascina = true;
        vibra();
      }
      mostraAlone(e);
      muovi(dx, dy);
    } else if (massimo === 2 && dita.size === 2) {
      // Ogni dito vale metà: insieme fanno lo spostamento vero.
      scorri(dx / 2, dy / 2);
      const ora = performance.now();
      const dt = Math.max(ora - ultimo, 4);
      ultimo = ora;
      spinta.x = spinta.x * 0.8 + (dx / dt) * 0.2 * 8;
      spinta.y = spinta.y * 0.8 + (dy / dt) * 0.2 * 8;
    } else if (massimo >= 3) {
      tre.x += dx / 3;
      tre.y += dy / 3;
    }
  });

  const fine = (e) => {
    if (!dita.delete(e.pointerId) || dita.size) return;
    pad.classList.remove('attivo');
    const trascinava = trascina;
    lascia();
    if (trascinava || e.type === 'pointercancel') return;
    if (!mosso) {
      if (Date.now() - inizio < TOCCO_MS) tocco();
    } else if (massimo === 2) {
      if (performance.now() - ultimo < 60) rilancia();
    } else if (massimo >= 3) {
      treDita();
    }
  };
  pad.addEventListener('pointerup', fine);
  pad.addEventListener('pointercancel', fine);

  function clic(tasto) {
    mandaTasto('clic', tasto);
  }

  /* Lascia il tasto rimasto premuto dal primo tocco, se il secondo c'è stato. */
  function lascia() {
    trascina = false;
    if (!secondo) return;
    secondo = false;
    doppio = true;
    mandaTasto('su', 'sinistro');
  }

  /* Il tasto si preme appena il dito si stacca, così il PC risponde subito, e si lascia dopo un
     attimo: se intanto il dito torna giù e si muove, sta trascinando. */
  function tocco() {
    if (!opzioni.tocco) return;
    pad.classList.add('usato');
    vibra(10);
    if (massimo === 2) clic('destro');
    else if (massimo >= 3) clic('centrale');
    else if (doppio) clic('sinistro');
    else {
      mandaTasto('giu', 'sinistro');
      attesaClic = setTimeout(() => { attesaClic = null; mandaTasto('su', 'sinistro'); }, DOPPIO_MS);
    }
  }

  function rilancia() {
    let x = spinta.x, y = spinta.y;
    const avanti = () => {
      x *= 0.94;
      y *= 0.94;
      if (Math.hypot(x, y) < 0.4) return;
      scorri(x, y);
      inerzia = requestAnimationFrame(avanti);
    };
    avanti();
  }

  function treDita() {
    const orizzontale = Math.abs(tre.x) > Math.abs(tre.y);
    if (Math.max(Math.abs(tre.x), Math.abs(tre.y)) < TRE_DITA) return;
    vibra();
    const cambia = vista.mac ? 'win' : 'alt'; // su Mac "win" è il tasto Comando
    if (orizzontale) manda({ tasto: 'tab', con: tre.x > 0 ? [cambia] : [cambia, 'shift'] });
    else if (tre.y < 0) manda(vista.mac ? { tasto: 'su', con: ['ctrl'] } : { tasto: 'tab', con: ['win'] });
    else manda(vista.mac ? { tasto: 'f11', con: [] } : { tasto: 'd', con: ['win'] });
  }

  return pad;
}

function tastoMouse(tasto, nome, classe) {
  const b = crea('div', 'tasto-mouse ' + (classe || ''), nome);
  b.setAttribute('role', 'button');
  let giu = false;
  b.addEventListener('pointerdown', () => {
    giu = true;
    b.classList.add('premuto');
    vibra();
    mandaTasto('giu', tasto);
  });
  const su = () => {
    if (!giu) return;
    giu = false;
    b.classList.remove('premuto');
    mandaTasto('su', tasto);
  };
  b.addEventListener('pointerup', su);
  b.addEventListener('pointercancel', su);
  return b;
}

COSTRUISCI.trackpad = (pagina) => {
  const pad = creaPad();
  const guida = crea('div', 'guida');
  [[tr('1 dito'), tr('muove, tocca = clic')], [tr('2 dita'), tr('scorre, tocca = clic destro')],
    [tr('3 dita'), tr('su finestre, giù desktop, lati cambia')], [tr('Tocca e trascina'), tr('sposta o seleziona')],
    [tr('Dal bordo'), tr('cambia pagina')]
  ].forEach(([gesto, cosa]) => {
    const riga = crea('p');
    riga.appendChild(crea('b', '', gesto));
    riga.appendChild(crea('span', '', cosa));
    guida.appendChild(riga);
  });
  pad.appendChild(guida);
  const tasti = crea('div', 'tasti-mouse nogesti');
  tasti.appendChild(tastoMouse('sinistro', tr('Sinistro')));
  tasti.appendChild(tastoMouse('centrale', tr('Centro'), 'stretto'));
  tasti.appendChild(tastoMouse('destro', tr('Destro')));
  pagina.appendChild(pad);
  pagina.appendChild(tasti);
};

/* --- Tastiera --- */

/* Un tasto è un carattere, oppure [nome per il PC, cosa mostrare, larghezza]. */
const L = (testo) => testo.split('');
/* Come sono scritti sulle tastiere vere. A parte, perché "Fine" è anche il pulsante che chiude la modifica. */
const NOMI_TASTI = LINGUA === 'en'
  ? { invio: 'Enter', canc: 'Del', home: 'Home', fine: 'End', stamp: 'PrtSc', maiusc: 'Shift' }
  : { invio: 'Invio', canc: 'Canc', home: 'Inizio', fine: 'Fine', stamp: 'Stamp', maiusc: 'Maiusc' };
const SHIFT = ['+shift', '^maiuscole', 1.5];
const INDIETRO = ['backspace', '^cancella', 1.5];
const MODIFICATORI = [['+ctrl', 'Ctrl'], ['+win', '^win'], ['+alt', 'Alt']];
const MODIFICATORI_MAC = [['+ctrl', 'Ctrl'], ['+alt', '^opzione'], ['+win', '^comando']];
const rigaAlta = () => [['esc', 'Esc'], ['tab', 'Tab']].concat(vista.mac ? MODIFICATORI_MAC : MODIFICATORI, [['canc', NOMI_TASTI.canc],
  ['sinistra', '^indietro'], ['su', '^su'], ['giu', '^giu'], ['destra', '^avanti']]);
const STRATI = {
  abc: [L('1234567890'), L('qwertyuiop'), L('asdfghjkl\''), [SHIFT].concat(L('zxcvbnm'), [INDIETRO])],
  simboli: [L('!"£$%&/()='), L('èéìòàùç€@#'), L('[]{}+*-_?^'), [SHIFT].concat(L('<>\\|~;:°'), [INDIETRO])],
  fn: [
    ['f1', 'f2', 'f3', 'f4', 'f5', 'f6'].map((f) => [f, f.toUpperCase()]),
    ['f7', 'f8', 'f9', 'f10', 'f11', 'f12'].map((f) => [f, f.toUpperCase()]),
    [['home', NOMI_TASTI.home], ['fine', NOMI_TASTI.fine], ['pagsu', tr('Pag ↑')], ['paggiu', tr('Pag ↓')], ['ins', 'Ins'], ['stamp', NOMI_TASTI.stamp]],
    [SHIFT, ['precedente', '|◀'], ['play', '▶ ||'], ['successivo', '▶|'], ['muto', tr('Muto')], INDIETRO]
  ]
};
const RIPETE = 420, OGNI = 45; // ms: tenendo premuto un tasto si ripete

function creaTastiera() {
  const tastiera = crea('div', 'tastiera nogesti');
  const mod = { shift: 0, ctrl: 0, alt: 0, win: 0 }; // 1 per un tasto solo, 2 bloccato
  let strato = 'abc';
  let ripetizione = null;

  const attivi = () => Object.keys(mod).filter((m) => mod[m]);

  function batti(nome) {
    const con = attivi();
    if (nome.length === 1 && !con.some((m) => m !== 'shift')) {
      manda({ testo: mod.shift ? nome.toUpperCase() : nome });
    } else {
      manda({ tasto: nome, con: con });
    }
  }

  function sciogli() {
    let cambiato = false;
    Object.keys(mod).forEach((m) => { if (mod[m] === 1) { mod[m] = 0; cambiato = true; } });
    if (cambiato) segna();
  }

  function modificatore(m) {
    // Win due volte apre il menu Start; gli altri al secondo tocco restano bloccati.
    if (m === 'win' && mod.win && !vista.mac) {
      mod.win = 0;
      manda({ tasto: 'win' });
    } else {
      mod[m] = (mod[m] + 1) % 3;
    }
    segna();
  }

  function segna() {
    tastiera.classList.toggle('maiuscole', mod.shift > 0);
    tastiera.querySelectorAll('[data-mod]').forEach((t) => {
      const stato = mod[t.dataset.mod];
      t.classList.toggle('armato', stato > 0);
      t.classList.toggle('bloccato', stato === 2);
    });
  }

  function crea1(definizione) {
    const [nome, mostra, largo] = typeof definizione === 'string' ? [definizione, definizione, 1] : definizione;
    const t = crea('div', 'k' + (nome.length > 1 ? ' speciale' : ''));
    t.style.flexGrow = largo || 1;
    t.setAttribute('role', 'button');
    if (mostra[0] === '^' && mostra.length > 1) {
      t.appendChild(creaSegno(mostra.slice(1)));
      t.setAttribute('aria-label', tr(nome.replace('+', '')));
    } else {
      t.appendChild(crea('span', '', mostra));
    }
    if (nome[0] === '+' && nome.length > 1) t.dataset.mod = nome.slice(1);
    t.addEventListener('pointerdown', () => {
      vibra(8);
      t.classList.add('premuto');
      if (nome[0] === '=' && nome.length > 1) {
        strato = nome.slice(1);
        disegna();
      } else if (t.dataset.mod) {
        modificatore(t.dataset.mod);
      } else {
        batti(nome);
        clearInterval(ripetizione);
        ripetizione = setTimeout(() => {
          ripetizione = setInterval(() => batti(nome), OGNI);
        }, RIPETE);
      }
    });
    const su = () => {
      if (!t.classList.contains('premuto')) return;
      t.classList.remove('premuto');
      if (t.dataset.mod || nome[0] === '=' && nome.length > 1) return;
      clearTimeout(ripetizione);
      clearInterval(ripetizione);
      sciogli();
    };
    t.addEventListener('pointerup', su);
    t.addEventListener('pointercancel', su);
    return t;
  }

  function disegna() {
    clearTimeout(ripetizione);
    clearInterval(ripetizione);
    tastiera.textContent = '';
    const altri = { abc: [['=simboli', '!?#', 1.3], ['=fn', 'Fn', 1.1]],
      simboli: [['=abc', 'abc', 1.3], ['=fn', 'Fn', 1.1]],
      fn: [['=abc', 'abc', 1.3], ['=simboli', '!?#', 1.1]] };
    const basso = altri[strato].concat([',', ['spazio', tr('spazio'), 3.6], '.', ['invio', '^invio', 1.8]]);
    [rigaAlta()].concat(STRATI[strato], [basso]).forEach((righe) => {
      const riga = crea('div', 'r');
      righe.forEach((d) => riga.appendChild(crea1(d)));
      tastiera.appendChild(riga);
    });
    segna();
  }

  disegna();
  return tastiera;
}

COSTRUISCI.tastiera = (pagina) => {
  // Testo lungo: si scrive con la tastiera di Android (suggerimenti, dettatura) e si manda.
  const riga = crea('form', 'scrivi nogesti');
  const campo = crea('input');
  campo.type = 'text';
  campo.placeholder = tr('Scrivi o detta un testo…');
  campo.maxLength = 5000;
  campo.setAttribute('aria-label', tr('Testo da scrivere sul PC'));
  campo.autocomplete = 'off';
  const invia = bottone('piccolo', tr('Invia'), () => {});
  invia.type = 'submit';
  riga.appendChild(campo);
  riga.appendChild(invia);
  riga.addEventListener('submit', (e) => {
    e.preventDefault();
    if (!campo.value) return;
    manda({ testo: campo.value });
    campo.value = '';
    vibra();
  });
  pagina.appendChild(riga);
  pagina.appendChild(creaPad('piccolo-pad'));
  pagina.appendChild(creaTastiera());
};
