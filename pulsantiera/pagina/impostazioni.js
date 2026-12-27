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

/* --- Lingua: vale per telefono e PC, perciò la salva il PC --- */

const LINGUE = [['it', 'Italiano'], ['en', 'English']];
let linguaChiesta = false;

/* Il PC risponde mandando le pagine: se la lingua è un'altra, pagina.js ricarica tutto. */
function scegliLingua(lingua) {
  chiediModifica({ cosa: 'lingua', lingua: lingua });
}

/* Al primo avvio nessuno l'ha ancora scelta: prima la lingua del telefono. Chiuso senza scegliere, lo richiede la volta dopo. */
function chiediLingua() {
  if (linguaChiesta) return;
  linguaChiesta = true;
  const italiano = /^it/i.test(navigator.language);
  apriPopup(italiano ? 'Scegli la lingua' : 'Choose your language', (corpo) => {
    corpo.appendChild(crea('p', 'spiega', italiano ? 'Choose your language' : 'Scegli la lingua'));
    (italiano ? LINGUE : LINGUE.slice().reverse()).forEach(([lingua, nome], i) => {
      const b = bottone('grande lingua' + (i ? '' : ' primario'), nome, () => { vibra(); chiudiFoglio(); scegliLingua(lingua); });
      b.lang = lingua;
      corpo.appendChild(b);
    });
    corpo.appendChild(crea('p', 'spiega', italiano ? 'Puoi cambiarla in Impostazioni.' : 'You can change it in Settings.'));
  });
}

COSTRUISCI.impostazioni = (pagina) => {
  const T = window.Telefono;

  const aiuto = gruppo(pagina, tr('Aiuto'));
  voce(aiuto, tr('Guide e domande frequenti'), bottone('piccolo', tr('Apri'), () => { vibra(); foglioGuida(); }));

  // Con un programma del PC più vecchio la lingua non si sceglie.
  if (vista.lingua !== undefined) {
    scelta(gruppo(pagina, 'Lingua · Language'), tr('Lingua dell\'app'), LINGUE, LINGUA, scegliLingua);
  }

  const aspetto = gruppo(pagina, tr('Aspetto'));
  const campioni = crea('div', 'campioni');
  Object.keys(COLORI).forEach((nome) => {
    const c = bottone('campione' + (nome === opzioni.colore ? ' scelto' : ''), '', () => {
      for (const altro of campioni.children) altro.classList.remove('scelto');
      c.classList.add('scelto');
      cambia('colore', nome);
      vibra();
    });
    c.style.backgroundColor = COLORI[nome];
    c.setAttribute('aria-label', tr('Colore {nome}', { nome: tr(nome) }));
    campioni.appendChild(c);
  });
  voce(aspetto, tr('Colore'), campioni);
  levetta(aspetto, tr('Sfondo nero'), 'nero', tr('Consuma meno sullo schermo AMOLED'));
  levetta(aspetto, tr('Vibrazione'), 'vibrazione');

  const scorrimento = gruppo(pagina, tr('Scorrimento'));
  scelta(scorrimento, tr('Lista dei pulsanti'), [['schermate', tr('A schermate')], ['continua', tr('Continua')], ['infinita', tr('Infinita')]],
    opzioni.lista, (v) => { cambia('lista', v); preparaListe(); });
  levetta(scorrimento, tr('Giro delle pagine'), 'infinito', tr('Con lo swipe, dall\'ultima si torna alla prima'));

  const pulsanti = gruppo(pagina, tr('Pulsanti'));
  voce(pulsanti, tr('Riordina, aggiungi, crea cartelle'),
    bottone('piccolo', tr('Modifica'), () => apriModifica()), tr('Oppure tieni premuto un pulsante'));
  voce(pulsanti, tr('Scegli le voci della barra'),
    bottone('piccolo', tr('Riordina'), () => { vibra(); foglioOrdine(); }), tr('Oppure tieni premuta una voce della barra'));

  const mouse = gruppo(pagina, 'Mouse');
  cursore(mouse, tr('Velocità del puntatore'), 'velocita');
  cursore(mouse, tr('Velocità di scorrimento'), 'rotella');
  levetta(mouse, tr('Scorrimento naturale'), 'naturale', tr('Il contenuto segue le dita'));
  levetta(mouse, tr('Tocca per fare clic'), 'tocco');

  if (T) {
    levetta(aspetto, tr('Avvisi di Claude con suono'), 'avvisi');
    const schermo = gruppo(pagina, tr('Schermo del telefono'));
    cursore(schermo, tr('Luminosità'), 'luminosita', (v) => (v ? v + '%' : tr('automatica')));
    scelta(schermo, tr('Attenua se non lo usi'), [[0, tr('Mai')], [1, '1 min'], [5, '5 min'], [15, '15 min']],
      opzioni.attenua, (v) => cambia('attenua', v));
    scelta(schermo, tr('Orientamento'),
      [[2, tr('Verticale')], [0, tr('Orizzontale')], [3, tr('Vert. capovolto')], [1, tr('Orizz. capovolto')], [4, tr('Automatico')]],
      T.orientamento(), (v) => T.impostaOrientamento(v));

    const telefono = gruppo(pagina, tr('Telefono'));
    voce(telefono, tr('Spegni lo schermo'), bottone('piccolo', tr('Spegni'), () => T.spegniSchermo()));
    voce(telefono, tr('Impostazioni di Android'), bottone('piccolo', tr('Apri'), () => T.impostazioniAndroid()));
    voce(telefono, tr('Schermata Home di Android'), bottone('piccolo', tr('Apri'), () => T.homeAndroid()));
  }

  const altro = gruppo(pagina, tr('Altro'));
  voce(altro, tr('Ricarica la pulsantiera'), bottone('piccolo', tr('Ricarica'), () => location.reload()));
  voce(altro, tr('Opzioni di partenza'), bottone('piccolo', tr('Ripristina'), () => {
    chiedi(tr('Ripristinare le opzioni?'), tr('Colore, mouse e schermo tornano come all\'inizio. I pulsanti non cambiano.'),
      tr('Ripristina'), () => { localStorage.removeItem('opzioni'); location.reload(); });
  }));
};

applicaOpzioni();
