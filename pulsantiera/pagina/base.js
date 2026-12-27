/* Funzioni comuni. Il telefono ha Chrome 70: niente ?. e ??, niente moduli recenti. */
'use strict';

const trova = (id) => document.getElementById(id);

/* La lingua la decide il PC (config.yaml) e la scrive in index.html. I testi sono in italiano: tr() dà quello inglese di
   inglese.js, con {nome} sostituito dal valore. Una frase senza traduzione resta com'è. */
const LINGUA = document.documentElement.lang === 'en' ? 'en' : 'it';

function tr(testo, valori) {
  const frase = LINGUA === 'en' && window.INGLESE && window.INGLESE[testo] || testo;
  return valori ? frase.replace(/\{(\w+)\}/g, (_, nome) => valori[nome]) : frase;
}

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

/* Quando non c'è niente da mostrare: che cosa comparirà qui. */
function vuoto(segno, testo) {
  const v = crea('div', 'vuota');
  v.appendChild(creaSegno(segno));
  v.appendChild(crea('p', '', testo));
  return v;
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
  luminosita: 0, attenua: 5, lista: 'schermate', infinito: false, avvisi: true,
  scatti: true // manca nelle opzioni salvate quando la lista predefinita era ancora "continua"
};
const salvate = JSON.parse(localStorage.getItem('opzioni') || '{}');
if (salvate.lista === 'continua' && !salvate.scatti) delete salvate.lista;
const opzioni = Object.assign({}, PREDEFINITE, salvate);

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
  x.setAttribute('aria-label', tr('Chiudi'));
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

/* Un pulsante in più nel titolo del foglio aperto. */
function nelTitolo(b) {
  const capo = trova('foglio').querySelector('.capo-foglio');
  capo.insertBefore(b, capo.lastChild);
}

/* Un cursore salta sotto il dito appena lo si tocca, anche a chi voleva solo scorrere la pagina. Il valore nuovo si vede
   subito ma vale quando il dito si sposta di lato o si alza; se invece la pagina scorre, torna quello di prima. */
function seguiCursore(c, mostra, conferma) {
  let prima = null, x = 0;
  const certo = () => {
    if (prima === null) return;
    const cambiato = prima !== c.value;
    prima = null;
    if (cambiato) conferma();
  };
  c.addEventListener('pointerdown', (e) => { prima = c.value; x = e.clientX; });
  c.addEventListener('pointermove', (e) => { if (Math.abs(e.clientX - x) > 6) certo(); });
  c.addEventListener('pointerup', certo);
  c.addEventListener('change', certo);
  c.addEventListener('pointercancel', () => {
    if (prima === null) return;
    c.value = prima;
    prima = null;
    mostra();
  });
  c.addEventListener('input', () => {
    mostra();
    if (prima === null) conferma();
  });
}

/* Tenuto premuto: il tocco non vale più come clic, e chi scorre non fa partire nulla. */
function tieniPremuto(elemento, azione) {
  let attesa = null, x = 0, y = 0, tenuto = false;
  const ferma = () => clearTimeout(attesa);
  elemento.addEventListener('pointerdown', (e) => {
    x = e.clientX;
    y = e.clientY;
    tenuto = false;
    ferma();
    attesa = setTimeout(() => { tenuto = true; vibra(30); azione(); }, 600);
  });
  elemento.addEventListener('pointermove', (e) => { if (Math.hypot(e.clientX - x, e.clientY - y) > 10) ferma(); });
  ['pointerup', 'pointercancel', 'pointerleave'].forEach((tipo) => elemento.addEventListener(tipo, ferma));
  elemento.addEventListener('click', (e) => { if (tenuto) e.stopImmediatePropagation(); }, true);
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

/* Fuori dal foglio, un tocco lo chiude. Non quello che lo ha aperto tenendo premuto: era cominciato altrove. */
let toccato = null;
document.addEventListener('pointerdown', (e) => { toccato = e.target; }, true);
trova('foglio').addEventListener('click', (e) => {
  if (e.target.id === 'foglio' && toccato === e.target) chiudiFoglio();
});

/* Domanda con un sì: pericolo la colora di rosso. */
function chiedi(titolo, dettaglio, si, azione) {
  apriPopup(titolo, (corpo) => {
    if (dettaglio) corpo.appendChild(crea('p', 'spiega', dettaglio));
    const riga = crea('div', 'bottoni');
    riga.appendChild(bottone('grande', tr('Annulla'), chiudiFoglio));
    riga.appendChild(bottone('grande pericolo', si, () => { chiudiFoglio(); azione(); }));
    corpo.appendChild(riga);
  });
}
