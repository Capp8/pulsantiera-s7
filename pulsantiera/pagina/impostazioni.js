/* Opzioni del telefono: aspetto, schermo, mouse. Restano sul telefono, non sul PC. */
'use strict';

const COLORI = {
  blu: '#4c8dff', ciano: '#1fc3d8', verde: '#35cb84', ambra: '#f5ad3c', rosa: '#f2649f', viola: '#9d80ff'
};

function cambia(nome, valore) {
  opzioni[nome] = valore;
  localStorage.setItem('opzioni', JSON.stringify(opzioni));
  applicaOpzioni();
}

function applicaOpzioni() {
  const colore = COLORI[opzioni.colore] || COLORI.blu;
  document.documentElement.style.setProperty('--accento', colore);
  document.documentElement.style.setProperty('--accento-tenue', colore + '2e');
  document.documentElement.classList.toggle('nero', opzioni.nero);
  luceNormale();
}

/* --- Luminosità: cala da sola quando non si tocca, per batteria e schermo AMOLED --- */

let timerLuce = null;
let attenuato = false;

function luceNormale() {
  if (!window.Telefono) return;
  window.Telefono.luminosita(opzioni.luminosita || -1);
  attenuato = false;
  clearTimeout(timerLuce);
  if (opzioni.attenua) timerLuce = setTimeout(attenua, opzioni.attenua * 60000);
}

function attenua() {
  attenuato = true;
  window.Telefono.luminosita(1);
}

let ultimoTocco = 0;
let ultimaLuce = 0;
document.addEventListener('pointerdown', () => {
  ultimoTocco = Date.now();
  if (attenuato || ultimoTocco - ultimaLuce > 5000) { ultimaLuce = ultimoTocco; luceNormale(); }
}, true);

/* Un'immagine ferma per ore segna gli schermi AMOLED: ogni minuto si sposta di un pixel. */
const PASSI = [[0, 0], [1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]];
let passo = 0;
setInterval(() => {
  if (document.hidden) return;
  passo = (passo + 1) % PASSI.length;
  trova('app').style.transform = 'translate(' + PASSI[passo][0] + 'px,' + PASSI[passo][1] + 'px)';
}, 60000);

/* --- Elementi della pagina --- */

function gruppo(pagina, titolo) {
  const g = crea('section', 'gruppo');
  g.appendChild(crea('h2', '', titolo));
  pagina.appendChild(g);
  return g;
}

function voce(gruppo, nome, elemento, dettaglio) {
  const v = crea('div', 'voce');
  const testo = crea('div', 'testo');
  testo.appendChild(crea('span', 'nome-voce', nome));
  if (dettaglio) testo.appendChild(crea('span', 'spiega', dettaglio));
  v.appendChild(testo);
  if (elemento) v.appendChild(elemento);
  gruppo.appendChild(v);
  return v;
}

function levetta(gruppo, nome, opzione, dettaglio) {
  const l = crea('button', 'levetta');
  const mostra = () => {
    l.classList.toggle('su', opzioni[opzione]);
    l.setAttribute('aria-checked', opzioni[opzione]);
  };
  l.setAttribute('role', 'switch');
  l.setAttribute('aria-label', nome);
  l.appendChild(crea('span', 'pomello'));
  mostra();
  // Si tocca tutta la riga, non solo la levetta.
  voce(gruppo, nome, l, dettaglio).addEventListener('click', () => {
    cambia(opzione, !opzioni[opzione]);
    mostra();
    vibra();
  });
}

function cursore(gruppo, nome, opzione, testo) {
  const valore = crea('span', 'valore');
  const v = voce(gruppo, nome, valore);
  const c = crea('input');
  const mostra = () => {
    const ora = Number(c.value);
    valore.textContent = testo ? testo(ora) : ora + '%';
    c.style.setProperty('--pieno', ora + '%');
  };
  c.type = 'range'; c.min = 0; c.max = 100; c.step = 5;
  c.value = opzioni[opzione];
  c.setAttribute('aria-label', nome);
  seguiCursore(c, mostra, () => cambia(opzione, Number(c.value)));
  v.classList.add('con-cursore');
  v.appendChild(c);
  mostra();
}

function scelta(gruppo, nome, valori, attuale, scegli) {
  const s = crea('div', 'segmenti');
  valori.forEach(([valore, testo]) => {
    const b = bottone(valore === attuale ? 'scelto' : '', testo, () => {
      for (const altro of s.children) altro.className = '';
      b.className = 'scelto';
      vibra();
      scegli(valore);
    });
    s.appendChild(b);
  });
  voce(gruppo, nome, s).classList.add('a-capo');
}

COSTRUISCI.impostazioni = (pagina) => {
  const T = window.Telefono;

  const aiuto = gruppo(pagina, 'Aiuto');
  voce(aiuto, 'Guide e domande frequenti', bottone('piccolo', 'Apri', () => { vibra(); foglioGuida(); }));

  const aspetto = gruppo(pagina, 'Aspetto');
  const campioni = crea('div', 'campioni');
  Object.keys(COLORI).forEach((nome) => {
    const c = bottone('campione' + (nome === opzioni.colore ? ' scelto' : ''), '', () => {
      for (const altro of campioni.children) altro.classList.remove('scelto');
      c.classList.add('scelto');
      cambia('colore', nome);
      vibra();
    });
    c.style.backgroundColor = COLORI[nome];
    c.setAttribute('aria-label', 'Colore ' + nome);
    campioni.appendChild(c);
  });
  voce(aspetto, 'Colore', campioni);
  levetta(aspetto, 'Sfondo nero', 'nero', 'Consuma meno sullo schermo AMOLED');
  levetta(aspetto, 'Vibrazione', 'vibrazione');

  const scorrimento = gruppo(pagina, 'Scorrimento');
  scelta(scorrimento, 'Lista dei pulsanti', [['continua', 'Continua'], ['schermate', 'A schermate'], ['infinita', 'Infinita']],
    opzioni.lista, (v) => { cambia('lista', v); preparaListe(); });
  levetta(scorrimento, 'Giro delle pagine', 'infinito', 'Con lo swipe, dall\'ultima si torna alla prima');

  const pulsanti = gruppo(pagina, 'Pulsanti');
  voce(pulsanti, 'Riordina, aggiungi, crea cartelle',
    bottone('piccolo', 'Modifica', () => apriModifica()), 'Oppure tieni premuto un pulsante');
  voce(pulsanti, 'Scegli le voci della barra',
    bottone('piccolo', 'Riordina', () => { vibra(); foglioOrdine(); }), 'Oppure tieni premuta una voce della barra');

  const mouse = gruppo(pagina, 'Mouse');
  cursore(mouse, 'Velocità del puntatore', 'velocita');
  cursore(mouse, 'Velocità di scorrimento', 'rotella');
  levetta(mouse, 'Scorrimento naturale', 'naturale', 'Il contenuto segue le dita');
  levetta(mouse, 'Tocca per fare clic', 'tocco');

  if (T) {
    levetta(aspetto, 'Avvisi di Claude con suono', 'avvisi');
    const schermo = gruppo(pagina, 'Schermo del telefono');
    cursore(schermo, 'Luminosità', 'luminosita', (v) => (v ? v + '%' : 'automatica'));
    scelta(schermo, 'Attenua se non lo usi', [[0, 'Mai'], [1, '1 min'], [5, '5 min'], [15, '15 min']],
      opzioni.attenua, (v) => cambia('attenua', v));
    scelta(schermo, 'Orientamento',
      [[2, 'Verticale'], [0, 'Orizzontale'], [3, 'Vert. capovolto'], [1, 'Orizz. capovolto'], [4, 'Automatico']],
      T.orientamento(), (v) => T.impostaOrientamento(v));

    const telefono = gruppo(pagina, 'Telefono');
    voce(telefono, 'Spegni lo schermo', bottone('piccolo', 'Spegni', () => T.spegniSchermo()));
    voce(telefono, 'Impostazioni di Android', bottone('piccolo', 'Apri', () => T.impostazioniAndroid()));
    voce(telefono, 'Schermata Home di Android', bottone('piccolo', 'Apri', () => T.homeAndroid()));
  }

  const altro = gruppo(pagina, 'Altro');
  voce(altro, 'Ricarica la pulsantiera', bottone('piccolo', 'Ricarica', () => location.reload()));
  voce(altro, 'Opzioni di partenza', bottone('piccolo', 'Ripristina', () => {
    chiedi('Ripristinare le opzioni?', 'Colore, mouse e schermo tornano come all\'inizio. I pulsanti non cambiano.',
      'Ripristina', () => { localStorage.removeItem('opzioni'); location.reload(); });
  }));
};

applicaOpzioni();
