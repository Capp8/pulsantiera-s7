/* Funzioni comuni. Il telefono ha Chrome 70: niente ?. e ??, niente moduli recenti. */
'use strict';

const trova = (id) => document.getElementById(id);

function crea(tipo, classe, testo) {
  const elemento = document.createElement(tipo);
  if (classe) elemento.className = classe;
  if (testo !== undefined) elemento.textContent = testo;
  return elemento;
}

function bottone(classe, testo, azione, segno) {
  const b = crea('button', classe);
  if (segno) b.appendChild(creaSegno(segno));
  if (testo && segno) b.appendChild(crea('span', '', testo));
  else if (testo) b.textContent = testo;
  b.addEventListener('click', azione);
  return b;
}

/* pagina.js vi mette l'invio vero quando il collegamento è aperto. */
let manda = () => {};

/* Tipo di pagina -> come si costruisce (una volta) e come si aggiorna (a ogni dato). */
const COSTRUISCI = {};
const AGGIORNA = {};

/* --- Opzioni, salvate sul telefono --- */

const PREDEFINITE = {
  colore: 'blu', nero: false, vibrazione: true,
  velocita: 50, rotella: 50, naturale: true, tocco: true,
  luminosita: 0, attenua: 5, lista: 'continua', infinito: false, avvisi: true
};
const opzioni = Object.assign({}, PREDEFINITE, JSON.parse(localStorage.getItem('opzioni') || '{}'));

function vibra(durata) {
  if (opzioni.vibrazione && navigator.vibrate) navigator.vibrate(durata || 18);
}

/* --- Avvisi e fogli --- */

let fineAvviso = null;
function avvisa(testo) {
  const avviso = trova('avviso');
  avviso.textContent = testo;
  avviso.hidden = false;
  clearTimeout(fineAvviso);
  fineAvviso = setTimeout(() => { avviso.hidden = true; }, 4000);
}

/* Un foglio dal basso, uno solo alla volta. riempi(corpo, chiudi) ne crea il contenuto. */
let alChiudere = null;
function apriFoglio(titolo, riempi, chiuso) {
  chiudiFoglio();
  const foglio = trova('foglio');
  const scatola = crea('div', 'scatola');
  const capo = crea('div', 'capo-foglio');
  const corpo = crea('div', 'corpo-foglio');
  capo.appendChild(crea('h2', '', titolo));
  const x = bottone('tondo', '', chiudiFoglio, 'chiudi');
  x.setAttribute('aria-label', 'Chiudi');
  capo.appendChild(x);
  scatola.appendChild(capo);
  scatola.appendChild(corpo);
  scatola.setAttribute('role', 'dialog');
  scatola.setAttribute('aria-label', titolo);
  foglio.appendChild(scatola);
  foglio.className = '';
  foglio.hidden = false;
  alChiudere = chiuso || null;
  riempi(corpo);
  return corpo;
}

/* Lo stesso, ma come riquadro al centro dello schermo: per ciò che va confermato. */
function apriPopup(titolo, riempi, chiuso) {
  apriFoglio(titolo, riempi, chiuso);
  trova('foglio').className = 'popup';
}

function chiudiFoglio() {
  const foglio = trova('foglio');
  if (foglio.hidden) return;
  foglio.hidden = true;
  foglio.textContent = '';
  const chiuso = alChiudere;
  alChiudere = null;
  if (chiuso) chiuso();
}

trova('foglio').addEventListener('click', (e) => {
  if (e.target.id === 'foglio') chiudiFoglio();
});

/* Domanda con un sì: pericolo la colora di rosso. */
function chiedi(titolo, dettaglio, si, azione) {
  apriPopup(titolo, (corpo) => {
    if (dettaglio) corpo.appendChild(crea('p', 'spiega', dettaglio));
    const riga = crea('div', 'bottoni');
    riga.appendChild(bottone('grande', 'Annulla', chiudiFoglio));
    riga.appendChild(bottone('grande pericolo', si, () => { chiudiFoglio(); azione(); }));
    corpo.appendChild(riga);
  });
}
