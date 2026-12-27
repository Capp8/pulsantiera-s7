/* Modifica dei pulsanti dal telefono: ordine, pulsanti nuovi, cartelle, voci della barra.
   Il PC controlla ogni richiesta e salva in config.yaml. */
'use strict';

const modifica = { attiva: false, toccato: null };
let catalogo = null;
let quandoArriva = null;

function chiediModifica(richiesta) {
  modifica.creato = richiesta.cosa === 'crea'; // all'arrivo si scorre fino al pulsante nuovo
  manda({ modifica: richiesta });
}

/* Dove si trova una griglia: {pagina: id} oppure {cartella: id}. */
function posto(griglia) {
  return griglia.dataset.cartella ? { cartella: griglia.dataset.cartella } : { pagina: griglia.dataset.pagina };
}

function apriModifica() {
  if (modifica.attiva) return;
  modifica.attiva = true;
  vibra(30);
  document.body.classList.add('modifica');
  document.addEventListener('touchmove', trattieni, { passive: false });
  disegnaBarra();
  if (!griglia()) vaiA(vista.pagine.findIndex((p) => p.tipo === 'tasti'), false);
  preparaListe();
  disegnaTestata();
}

function chiudiModifica() {
  modifica.attiva = false;
  document.body.classList.remove('modifica');
  document.removeEventListener('touchmove', trattieni);
  disegnaBarra();
  preparaListe();
  disegnaTestata();
}

/* --- Trascinamento --- */

let presa = null;

/* Se la griglia è più lunga dello schermo, un movimento verticale rapido la fa scorrere:
   per prendere il pulsante basta tenerlo premuto un istante. */
function inizia(tasto, e) {
  const r = tasto.getBoundingClientRect();
  const g = tasto.parentNode;
  const p = presa = {
    tasto: tasto, id: e.pointerId, dx: e.clientX - r.left, dy: e.clientY - r.top,
    x0: e.clientX, y0: e.clientY, mosso: false, prima: ordine(g), sopra: null,
    pronta: g.scrollHeight <= g.clientHeight
  };
  setTimeout(() => {
    if (presa !== p || p.pronta) return;
    p.pronta = true;
    vibra();
  }, 180);
  tasto.setPointerCapture(e.pointerId);
}

/* Con un pulsante in mano il browser non deve far scorrere la pagina. */
function trattieni(e) {
  if (presa && (presa.pronta || presa.mosso) && e.cancelable) e.preventDefault();
}

/* A ogni fotogramma: vicino al bordo la griglia scorre da sola, e chi si è fermato prende posto. */
function scorriDaSola() {
  if (!presa || !presa.mosso) return;
  const g = presa.tasto.parentNode;
  const r = g.getBoundingClientRect();
  const y = presa.ultimo.clientY;
  const passo = y < r.top + 36 && y > r.top - 20 ? -7 : y > r.bottom - 36 && y < r.bottom ? 7 : 0;
  const prima = g.scrollTop;
  g.scrollTop += passo;
  const sosta = presa.accanto && Date.now() - presa.accanto.da > SOSTA;
  if (sosta) mettiAccanto();
  if (sosta || g.scrollTop !== prima) segui(presa.ultimo);
  requestAnimationFrame(scorriDaSola);
}

const ordine = (g) => Array.prototype.map.call(g.querySelectorAll('.tasto'), (t) => t.dataset.id);

function muoviPresa(e) {
  if (!presa || e.pointerId !== presa.id) return;
  const tasto = presa.tasto;
  if (!presa.mosso) {
    const dx = Math.abs(e.clientX - presa.x0);
    const dy = Math.abs(e.clientY - presa.y0);
    if (Math.hypot(dx, dy) < 8) return;
    if (!presa.pronta && dy > dx) { presa = null; return; } // sta scorrendo
    presa.mosso = true;
    presa.ultimo = e;
    tasto.classList.add('in-mano');
    vibra();
    requestAnimationFrame(scorriDaSola);
  }
  presa.ultimo = e;
  segui(e);
}

/* Il pulsante in mano segue il dito; sotto si decide dove andrebbe. */
function segui(e) {
  const tasto = presa.tasto;
  // Senza trasformazione si legge il posto vero nella griglia, poi si segue il dito.
  tasto.style.transform = 'none';
  const r = tasto.getBoundingClientRect();
  tasto.style.pointerEvents = 'none';
  const sotto = document.elementFromPoint(e.clientX, e.clientY);
  tasto.style.pointerEvents = '';
  tasto.style.transform = 'translate(' + (e.clientX - presa.dx - r.left) + 'px,' +
    (e.clientY - presa.dy - r.top) + 'px) scale(1.04)';
  const capo = sotto && sotto.closest('.capo-cartella');
  mira(tasto, capo ? trova('torna') : sotto && sotto.closest('.tasto, .linguetta'), e);
}

/* Come sulla Home dell'iPhone: al centro di un altro pulsante si entra nella cartella o se ne
   crea una; ai suoi lati, fermandosi un attimo, ci si mette al suo posto. */
const SOSTA = 220;
function mira(tasto, bersaglio, e) {
  if (!bersaglio || bersaglio === tasto) { evidenzia(null); presa.accanto = null; return; }
  if (!bersaglio.classList.contains('tasto')) {
    presa.accanto = null;
    evidenzia(accetta(bersaglio) ? bersaglio : null);
    return;
  }
  const b = bersaglio.getBoundingClientRect();
  const centro = Math.abs(e.clientX - b.left - b.width / 2) < b.width * 0.3 &&
    Math.abs(e.clientY - b.top - b.height / 2) < b.height * 0.32;
  const unibili = !tasto.classList.contains('raccoglie') &&
    (bersaglio.classList.contains('raccoglie') || !tasto.parentNode.dataset.cartella);
  if (centro && unibili) {
    presa.accanto = null;
    evidenzia(bersaglio);
    return;
  }
  evidenzia(null);
  if (!presa.accanto || presa.accanto.tasto !== bersaglio) presa.accanto = { tasto: bersaglio, da: Date.now() };
}

function mettiAccanto() {
  const tasto = presa.tasto;
  const altro = presa.accanto.tasto;
  presa.accanto = null;
  const dopo = tasto.compareDocumentPosition(altro) & Node.DOCUMENT_POSITION_FOLLOWING;
  tasto.parentNode.insertBefore(tasto, dopo ? altro.nextSibling : altro);
}

function accetta(bersaglio) {
  if (bersaglio.id === 'torna') return true;
  const p = vista.pagine[Number(bersaglio.dataset.indice)];
  return p.tipo === 'tasti' && (p.id !== presa.tasto.parentNode.dataset.pagina);
}

function evidenzia(elemento) {
  if (presa.sopra === elemento) return;
  if (presa.sopra) presa.sopra.classList.remove('sopra');
  presa.sopra = elemento;
  if (!elemento) return;
  elemento.classList.add('sopra');
  vibra(10);
}

/* Il foglio si apre al click e non quando si alza il dito: altrimenti lo stesso tocco
   finirebbe anche sulla voce del foglio comparsa lì sotto. */
function toccaInModifica(tasto) {
  if (modifica.toccato !== tasto) return;
  modifica.toccato = null;
  if (tasto.classList.contains('raccoglie')) apriCartella(tasto.dataset.id);
  else menuTasto(tasto.dataset.id);
}

function lascia(e) {
  if (!presa || e.pointerId !== presa.id) return;
  const p = presa;
  const g = p.tasto.parentNode;
  const sopra = p.sopra;
  if (!sopra && p.accanto && e.type === 'pointerup') mettiAccanto(); // lasciato senza aspettare
  evidenzia(null);
  presa = null;
  p.tasto.classList.remove('in-mano');
  p.tasto.style.transform = '';
  if (!p.mosso) {
    if (e.type === 'pointerup') modifica.toccato = p.tasto;
    return;
  }
  const id = p.tasto.dataset.id;
  if (e.type !== 'pointerup') { // il telefono ha interrotto il gesto: tutto torna com'era
    const tasti = {};
    g.querySelectorAll('.tasto').forEach((x) => { tasti[x.dataset.id] = x; });
    p.prima.forEach((x) => g.insertBefore(tasti[x], g.querySelector('.aggiungi')));
    return;
  }
  if (sopra) {
    if (sopra.id === 'torna') chiediModifica({ cosa: 'sposta', id: id, pagina: vista.pagine[vista.attuale].id });
    else if (sopra.classList.contains('raccoglie')) chiediModifica({ cosa: 'sposta', id: id, cartella: sopra.dataset.id });
    else if (sopra.dataset.id) {
      modifica.unito = sopra.dataset.id; // all'arrivo si apre la cartella nuova
      chiediModifica({ cosa: 'raggruppa', id: id, su: sopra.dataset.id });
    }
    else chiediModifica({ cosa: 'sposta', id: id, pagina: vista.pagine[Number(sopra.dataset.indice)].id });
  } else if (ordine(g).join() !== p.prima.join()) {
    chiediModifica(Object.assign({ cosa: 'ordina', ids: ordine(g) }, posto(g)));
  }
}

document.addEventListener('pointermove', muoviPresa);
document.addEventListener('pointerup', lascia);
document.addEventListener('pointercancel', lascia);

/* --- Voci della barra e di "Altro" --- */

/* Due voci si scambiano di posto: trascinando una sull'altra, o toccandole una dopo l'altra. Lo scambio
   lascia ferme tutte le altre, così nessuna esce dalla barra senza che lo si voglia. */
function foglioOrdine() {
  let ids = [], scelta = null, mano = null, trascinata = false;

  apriFoglio(tr('Riordina'), (corpo) => {
    corpo.appendChild(crea('p', 'spiega', tr('Trascina una voce su un\'altra, o toccale entrambe, per scambiarle.')));
    const zone = crea('div', 'zone');
    corpo.appendChild(zone);

    const scambia = (a, b) => {
      const i = ids.indexOf(a), j = ids.indexOf(b);
      ids[i] = b;
      ids[j] = a;
      vibra(20);
      disegna();
      chiediModifica({ cosa: 'ordina_pagine', ids: ids });
    };

    const mira = (e) => {
      const t = mano.tessera;
      t.style.pointerEvents = 'none';
      const sotto = document.elementFromPoint(e.clientX, e.clientY);
      t.style.pointerEvents = '';
      const nuova = sotto && sotto.closest('.zone .tessera');
      if (nuova === mano.sopra) return;
      if (mano.sopra) mano.sopra.classList.remove('sopra');
      mano.sopra = nuova;
      if (nuova) { nuova.classList.add('sopra'); vibra(10); }
    };

    const lascia = (e) => {
      if (!mano || e.pointerId !== mano.id) return;
      const m = mano;
      mano = null;
      m.tessera.classList.remove('in-mano');
      m.tessera.style.transform = '';
      if (m.sopra) m.sopra.classList.remove('sopra');
      if (m.sopra && e.type === 'pointerup') scambia(m.tessera.dataset.id, m.sopra.dataset.id);
      else if (m.mosso) aggiorna(); // intanto il PC può aver cambiato le pagine
    };

    const voceOrdine = (p) => {
      const t = creaTessera(nomeBreve(p.nome), p.icona, p.id === scelta ? ' scelto' : '');
      t.setAttribute('aria-label', p.nome);
      t.dataset.id = p.id;
      t.setAttribute('aria-pressed', p.id === scelta);
      t.addEventListener('pointerdown', (e) => {
        if (mano) return;
        trascinata = false;
        // Se il foglio scorre, un movimento rapido lo fa scorrere: per prendere la voce si aspetta un istante.
        const m = mano = { tessera: t, id: e.pointerId, x: e.clientX, y: e.clientY, mosso: false, sopra: null,
          pronta: corpo.scrollHeight <= corpo.clientHeight };
        setTimeout(() => { if (mano === m && !m.pronta) { m.pronta = true; vibra(); } }, 180);
        t.setPointerCapture(e.pointerId);
      });
      t.addEventListener('pointermove', (e) => {
        if (!mano || e.pointerId !== mano.id) return;
        const dx = e.clientX - mano.x, dy = e.clientY - mano.y;
        if (!mano.mosso) {
          if (Math.hypot(dx, dy) < 8) return;
          if (!mano.pronta) { mano = null; return; }
          mano.mosso = trascinata = true;
          t.classList.add('in-mano');
        }
        t.style.transform = 'translate(' + dx + 'px,' + dy + 'px) scale(1.06)';
        mira(e);
      });
      t.addEventListener('pointerup', lascia);
      t.addEventListener('pointercancel', lascia);
      t.addEventListener('click', () => {
        if (trascinata) return;
        if (scelta && scelta !== p.id) {
          const altra = scelta;
          scelta = null;
          scambia(altra, p.id);
          return;
        }
        scelta = scelta ? null : p.id;
        vibra();
        disegna();
      });
      return t;
    };

    const disegna = () => {
      const quante = inBarra().length;
      zone.textContent = '';
      [[tr('Nella barra'), ids.slice(0, quante)], [tr('In Altro'), ids.slice(quante)]].forEach(([titolo, sue]) => {
        if (!sue.length) return;
        const zona = crea('section', 'zona');
        zona.appendChild(crea('h3', '', titolo));
        const mosaico = crea('div', 'mosaico');
        sue.forEach((id) => mosaico.appendChild(voceOrdine(vista.pagine.find((p) => p.id === id))));
        zona.appendChild(mosaico);
        zone.appendChild(zona);
      });
    };

    const aggiorna = () => {
      if (mano) return;
      ids = vista.pagine.map((p) => p.id);
      if (ids.indexOf(scelta) < 0) scelta = null;
      disegna();
    };

    corpo.addEventListener('touchmove', (e) => {
      if (mano && (mano.pronta || mano.mosso) && e.cancelable) e.preventDefault();
    }, { passive: false });
    aggiorna();
    vista.ordine = aggiorna; // il PC conferma mandando le pagine nel nuovo ordine
  }, () => { vista.ordine = null; });
}

/* --- Fogli --- */

function campoNome(corpo, valore) {
  const campo = crea('input', 'campo');
  campo.type = 'text';
  campo.maxLength = 40;
  campo.value = valore || '';
  campo.placeholder = tr('Nome');
  campo.autocomplete = 'off';
  campo.setAttribute('aria-label', tr('Nome'));
  campo.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter') return;
    campo.blur();
    const conferma = corpo.querySelector('.primario');
    if (conferma) conferma.click();
  });
  corpo.appendChild(campo);
  return campo;
}

/* Griglia di icone; con logo si può tornare a quello del programma. */
function sceltaIcona(corpo, attuale, logo) {
  const griglia = crea('div', 'icone');
  const scelta = { icona: attuale };
  const aggiungi = (nome, disegno) => {
    const b = bottone(nome === attuale ? 'scelto' : '', '', () => {
      for (const altro of griglia.children) altro.className = '';
      b.className = 'scelto';
      scelta.icona = nome;
      vibra();
    });
    b.setAttribute('aria-label', nome ? tr(nome.replace(/_/g, ' ')) : tr('Logo originale'));
    b.appendChild(disegno);
    griglia.appendChild(b);
  };
  if (logo) aggiungi(null, crea('span', 'scritta', tr('Logo')));
  Object.keys(ICONE).forEach((nome) => aggiungi(nome, creaIcona(nome)));
  corpo.appendChild(griglia);
  return scelta;
}

function riga(corpo, disegno, nome, azione, classe) {
  const b = crea('button', 'riga-foglio ' + (classe || ''));
  b.appendChild(disegno);
  b.appendChild(crea('span', 'nome-voce', nome));
  b.addEventListener('click', () => { vibra(); azione(); });
  corpo.appendChild(b);
  return b;
}

function menuTasto(id) {
  const t = vista.tasti[id];
  if (!t) return;
  const cartella = Boolean(t.tasti);
  apriFoglio(t.nome, (corpo) => {
    if (cartella) riga(corpo, creaSegno('cartella'), tr('Apri la cartella'), () => { chiudiFoglio(); apriCartella(id); });
    riga(corpo, creaSegno('matita'), tr('Nome e icona'), () => foglioNome(t));
    riga(corpo, creaSegno('sposta'), tr('Sposta in…'), () => foglioSposta(t));
    riga(corpo, creaSegno('cestino'), tr('Elimina'), () => chiediElimina(t), 'rossa');
  });
}

function chiediElimina(t) {
  const dentro = t.tasti ? t.tasti.length : 0;
  const testo = dentro === 1 ? tr('Si elimina anche il pulsante che contiene.')
    : dentro ? tr('Si eliminano anche i {n} pulsanti che contiene.', { n: dentro })
      : t.programma ? tr('Il programma sul PC non viene toccato.') : tr('Potrai aggiungerlo di nuovo con +.');
  chiedi(tr('Eliminare "{nome}"?', { nome: t.nome }), testo, tr('Elimina'), () => chiediModifica({ cosa: 'elimina', id: t.id }));
}

function foglioNome(t) {
  apriFoglio(tr('Nome e icona'), (corpo) => {
    const campo = campoNome(corpo, t.nome);
    const scelta = sceltaIcona(corpo, t.logo ? null : t.icona, t.programma || t.sito);
    corpo.appendChild(bottone('grande primario', tr('Salva'), () => {
      const richiesta = { cosa: 'cambia', id: t.id };
      // Solo se cambiato: un nome già pronto si vede tradotto, ma in config.yaml resta com'è.
      if (campo.value !== t.nome) richiesta.nome = campo.value;
      if (scelta.icona !== (t.logo ? null : t.icona)) richiesta.icona = scelta.icona;
      chiediModifica(richiesta);
      chiudiFoglio();
    }));
  });
}

function foglioSposta(t) {
  apriFoglio(tr('Sposta "{nome}" in…', { nome: t.nome }), (corpo) => {
    const qui = griglia();
    vista.pagine.forEach((p) => {
      if (p.tipo !== 'tasti') return;
      if (p.id !== qui.dataset.pagina) {
        riga(corpo, creaSegno(p.icona), p.nome, () => {
          chiudiFoglio();
          chiediModifica({ cosa: 'sposta', id: t.id, pagina: p.id });
        });
      }
      if (t.tasti) return;
      p.tasti.filter((c) => c.tasti && c.id !== qui.dataset.cartella).forEach((c) => {
        riga(corpo, creaIcona(c.icona), p.nome + ' › ' + c.nome, () => {
          chiudiFoglio();
          chiediModifica({ cosa: 'sposta', id: t.id, cartella: c.id });
        });
      });
    });
  });
}

/* --- Pulsanti nuovi --- */

function foglioNuovo() {
  const dove = posto(griglia());
  apriFoglio(tr('Aggiungi'), (corpo) => {
    riga(corpo, creaIcona('finestra'), tr('Programma del PC'), () => foglioCatalogo(dove, 'programmi'));
    riga(corpo, creaIcona('internet'), tr('Sito web in Chrome'), () => foglioSito(dove));
    riga(corpo, creaIcona('stella'), tr('Azione pronta'), () => foglioCatalogo(dove, 'pronte'));
    riga(corpo, creaIcona('tastiera'), tr('Scorciatoia da tastiera'), () => foglioScorciatoia(dove));
    if (!dove.cartella) riga(corpo, creaIcona('cartella'), tr('Cartella'), () => foglioCartella(dove));
  });
}

function foglioCatalogo(dove, quale) {
  const programmi = quale === 'programmi';
  apriFoglio(programmi ? tr('Programmi del PC') : tr('Azioni pronte'), (corpo) => {
    const cerca = campoNome(corpo, '');
    cerca.placeholder = tr('Cerca');
    cerca.setAttribute('aria-label', tr('Cerca'));
    const elenco = crea('div', 'elenco');
    corpo.appendChild(elenco);
    // I loghi si caricano solo quando la riga sta per vedersi: i programmi sono centinaia.
    const vede = new IntersectionObserver((righe) => righe.forEach((r) => {
      if (!r.isIntersecting) return;
      vede.unobserve(r.target);
      const img = r.target.querySelector('img');
      if (img) img.src = img.dataset.src;
    }), { rootMargin: '200px' });
    const disegna = () => {
      if (!catalogo) { elenco.textContent = tr('Lettura dei programmi…'); return; }
      const testo = cerca.value.trim().toLowerCase();
      elenco.textContent = '';
      catalogo[quale].filter((v) => v.nome.toLowerCase().indexOf(testo) >= 0).forEach((v) => {
        const disegno = programmi ? creaLogo(v.logo, true) : creaIcona(v.icona);
        const chiave = programmi ? 'programma' : 'pronta';
        vede.observe(riga(elenco, disegno, v.nome, () => {
          chiudiFoglio();
          chiediModifica(Object.assign({ cosa: 'crea', [chiave]: v.id }, dove));
        }));
      });
      if (!elenco.children.length) elenco.appendChild(crea('p', 'spiega', tr('Nessun risultato')));
    };
    cerca.addEventListener('input', disegna);
    quandoArriva = disegna;
    disegna();
    manda({ chiedi: 'catalogo' });
  }, () => { quandoArriva = null; });
}

const SITI = [['Paramount+', 'https://www.paramountplus.com/'], ['YouTube', 'https://www.youtube.com/'],
  ['Netflix', 'https://www.netflix.com/'], ['Prime Video', 'https://www.primevideo.com/'],
  ['Disney+', 'https://www.disneyplus.com/'], ['RaiPlay', 'https://www.raiplay.it/'],
  ['DAZN', 'https://www.dazn.com/'], ['Twitch', 'https://www.twitch.tv/'],
  ['Spotify', 'https://open.spotify.com/'], ['Gmail', 'https://mail.google.com/'],
  ['Google Drive', 'https://drive.google.com/']];

function foglioSito(dove) {
  const creaSito = (nome, sito) => {
    chiudiFoglio();
    chiediModifica(Object.assign({ cosa: 'crea', nome: nome, sito: sito }, dove));
  };
  apriFoglio(tr('Sito web'), (corpo) => {
    const indirizzo = campoNome(corpo, '');
    indirizzo.type = 'url';
    indirizzo.maxLength = 2000;
    indirizzo.placeholder = tr('Indirizzo, per esempio paramountplus.com');
    indirizzo.setAttribute('aria-label', tr('Indirizzo'));
    const nome = campoNome(corpo, '');
    nome.placeholder = tr('Nome (facoltativo)');
    corpo.appendChild(bottone('grande', tr('Usa la scheda aperta in Chrome'), () => { vibra(); manda({ chiedi: 'scheda' }); }));
    quandoArriva = (m) => {
      if (m.indirizzo === undefined) return;
      indirizzo.value = m.indirizzo;
      nome.value = dividi(m.titolo).sito || m.titolo.slice(0, 40);
    };
    corpo.appendChild(crea('h3', '', tr('Oppure scegli')));
    const proposte = crea('div', 'proposte');
    SITI.forEach(([n, s]) => proposte.appendChild(bottone('', n, () => { vibra(); creaSito(n, s); })));
    corpo.appendChild(proposte);
    corpo.appendChild(bottone('grande primario', tr('Crea'), () => {
      if (!indirizzo.value.trim()) { avvisa(tr('Scrivi l\'indirizzo del sito')); return; }
      creaSito(nome.value.trim(), indirizzo.value.trim());
    }));
  }, () => { quandoArriva = null; });
}

function foglioCartella(dove) {
  apriFoglio(tr('Nuova cartella'), (corpo) => {
    const campo = campoNome(corpo, '');
    const scelta = sceltaIcona(corpo, 'cartella');
    corpo.appendChild(bottone('grande primario', tr('Crea'), () => {
      if (!campo.value.trim()) { avvisa(tr('Scrivi un nome per la cartella')); return; }
      chiediModifica(Object.assign({ cosa: 'crea', nome: campo.value, icona: scelta.icona }, dove));
      chiudiFoglio();
    }));
  });
}

const TASTI_SCELTA = [['', tr('Tasto…')], ['invio', NOMI_TASTI.invio], ['esc', 'Esc'], ['tab', 'Tab'], ['spazio', tr('Spazio')],
  ['backspace', 'Backspace'], ['canc', NOMI_TASTI.canc], ['ins', 'Ins'], ['home', NOMI_TASTI.home], ['fine', NOMI_TASTI.fine],
  ['pagsu', tr('Pagina su')], ['paggiu', tr('Pagina giù')], ['su', tr('Freccia su')], ['giu', tr('Freccia giù')],
  ['sinistra', tr('Freccia sinistra')], ['destra', tr('Freccia destra')], ['stamp', NOMI_TASTI.stamp], ['punto', '.'], ['virgola', ',']]
  .concat(L('abcdefghijklmnopqrstuvwxyz0123456789').map((c) => [c, c.toUpperCase()]))
  .concat(Array.from({ length: 12 }, (_, i) => ['f' + (i + 1), 'F' + (i + 1)]));

function foglioScorciatoia(dove) {
  apriFoglio(tr('Scorciatoia da tastiera'), (corpo) => {
    const campo = campoNome(corpo, '');
    const premuti = crea('div', 'segmenti');
    const scelti = {};
    const modificatori = vista.mac
      ? [['ctrl', 'Ctrl'], ['alt', tr('Opzione')], ['shift', NOMI_TASTI.maiusc], ['cmd', tr('Comando')]]
      : [['ctrl', 'Ctrl'], ['shift', NOMI_TASTI.maiusc], ['alt', 'Alt'], ['win', 'Win']];
    modificatori.forEach(([m, nome]) => {
      const b = bottone('', nome, () => {
        scelti[m] = !scelti[m];
        b.className = scelti[m] ? 'scelto' : '';
        vibra();
      });
      premuti.appendChild(b);
    });
    const tasto = crea('select', 'campo');
    tasto.setAttribute('aria-label', tr('Tasto'));
    TASTI_SCELTA.forEach(([valore, nome]) => {
      const o = crea('option', '', nome);
      o.value = valore;
      tasto.appendChild(o);
    });
    corpo.appendChild(premuti);
    corpo.appendChild(tasto);
    const scelta = sceltaIcona(corpo, 'tastiera');
    corpo.appendChild(bottone('grande primario', tr('Crea'), () => {
      if (!tasto.value) { avvisa(tr('Scegli il tasto da premere')); return; }
      const nomi = modificatori.map(([m]) => m).filter((m) => scelti[m]).concat(tasto.value);
      chiediModifica(Object.assign({
        cosa: 'crea', nome: campo.value || nomi.join('+'), icona: scelta.icona, scorciatoia: nomi.join('+')
      }, dove));
      chiudiFoglio();
    }));
  });
}
