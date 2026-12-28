/* Guide e domande frequenti. Si aprono da "Altro" e dalle Impostazioni.
   Le risposte ai problemi ci sono anche nel README: se ne cambia una, va cambiata anche l'altra.
   Ciò che serve a PC spento sta nell'app (values-it/testi.xml): questa pagina arriva dal PC.
   L'inglese è in inglese.js. */
'use strict';

/* titolo, icona, passi in ordine; nota e azione [testo, che cosa fa, quando si può] solo se servono.
   Dove il Mac è diverso, mac ha i suoi passi e la sua nota; nelle domande è la seconda risposta. */
const GUIDE = [
  {
    titolo: 'Muoversi fra le pagine', icona: 'casa',
    passi: ['Tocca una voce della barra per aprire la sua pagina.',
      'Oppure scorri di lato con il dito. Nella pagina Mouse parti dal bordo dello schermo.',
      'Se i pulsanti sono più di otto scorri in su: compaiono gli altri, una schermata alla volta.',
      'Altro raccoglie le pagine che non stanno nella barra e gli schermi del PC.',
      'Il tasto Indietro del telefono chiude quello che hai aperto.']
  },
  {
    titolo: 'Aggiungere, spostare e togliere i pulsanti', icona: 'griglia',
    passi: ['Tieni premuto un pulsante finché tutti cominciano a tremare. Audio no: lui apre il volume.',
      'Trascinalo per spostarlo. Se lo lasci sopra un altro, nasce una cartella.',
      'Tocca + in fondo ai pulsanti per aggiungere un programma, un sito, un\'azione pronta, una scorciatoia o una cartella. Per questo non serve tenere premuto.',
      'Tocca la ✕ per eliminarlo. Prima ti viene chiesta conferma.',
      'Quando hai finito tocca Fine.'],
    azione: ['Modifica i pulsanti', () => apriModifica(), () => indicePagina('tasti') >= 0]
  },
  {
    titolo: 'Scegliere le voci della barra', icona: 'telefono',
    passi: ['Tieni premuta una voce della barra, oppure apri Altro e tocca Riordina.',
      'Trascina una voce su un\'altra: si scambiano di posto. Puoi anche toccarle una dopo l\'altra.',
      'Chiudi con la ✕. L\'ordine è già salvato.'],
    azione: ['Riordina la barra', () => foglioOrdine()]
  },
  {
    titolo: 'Usare il telefono come mouse', icona: 'mouse',
    passi: ['Un dito muove il cursore. Un tocco è un clic.',
      'Due dita fanno scorrere la pagina. Un tocco con due dita è il clic destro.',
      'Tre dita in su mostrano le finestre aperte, in giù il desktop, di lato passano a un\'altra finestra.',
      'Per trascinare qualcosa tocca, appoggia subito di nuovo il dito e muovilo.'],
    nota: 'La velocità si regola in Impostazioni, nel gruppo Mouse.',
    azione: ['Apri il mouse', () => apriPagina('trackpad'), () => indicePagina('trackpad') >= 0]
  },
  {
    titolo: 'Scrivere sul PC', icona: 'tastiera',
    passi: ['Sul PC fai clic nel punto in cui vuoi scrivere.',
      'Apri Tastiera e usa i tasti: arrivano subito al PC.',
      'Per una combinazione come Ctrl+C tocca prima Ctrl e poi C. Con due tocchi Ctrl resta premuto, con il terzo si libera.',
      'Per un testo lungo tocca il campo in alto, scrivi o detta, poi tocca Invia.'],
    mac: {
      passi: ['Sul Mac fai clic nel punto in cui vuoi scrivere.',
        'Apri Tastiera e usa i tasti: arrivano subito al Mac.',
        'Per una combinazione come ⌘C tocca prima ⌘ e poi C. Con due tocchi ⌘ resta premuto, con il terzo si libera.',
        'Per un testo lungo tocca il campo in alto, scrivi o detta, poi tocca Invia.']
    },
    azione: ['Apri la tastiera', () => apriPagina('tastiera'), () => indicePagina('tastiera') >= 0]
  },
  {
    titolo: 'Regolare i volumi', icona: 'audio',
    passi: ['In alto c\'è il volume di tutto il PC, sotto quello di ogni programma che usa l\'audio.',
      'Trascina il cursore, oppure tocca il punto che vuoi.',
      'Tocca l\'icona accanto al cursore per silenziare. Toccala di nuovo per riattivare l\'audio.',
      'Più in fretta: tieni premuto il pulsante Audio e tocca + o -. Per chiudere tocca fuori, oppure aspetta dieci secondi.'],
    mac: {
      passi: ['In alto c\'è il volume di tutto il Mac, sotto le altre uscite che stanno suonando e il microfono.',
        'Trascina il cursore, oppure tocca il punto che vuoi.',
        'Tocca l\'icona accanto al cursore per silenziare. Toccala di nuovo per riattivare l\'audio.',
        'Più in fretta: tieni premuto il pulsante Audio e tocca + o -. Per chiudere tocca fuori, oppure aspetta dieci secondi.'],
      nota: 'macOS non lascia regolare il volume dei singoli programmi.'
    },
    azione: ['Apri i volumi', () => apriPagina('volumi'), () => indicePagina('volumi') >= 0]
  },
  {
    titolo: 'Vedere un monitor del PC sul telefono', icona: 'duplica',
    passi: ['Apri Altro e tocca Duplica monitor. Se hai più monitor c\'è una voce per ognuno.',
      'Tocca, trascina e fai doppio tocco: succede sul monitor del PC.',
      'Per uscire premi il tasto Indietro del telefono.'],
    nota: 'L\'audio resta sul PC. Per usarlo a lungo tieni il telefono in carica.',
    mac: {
      passi: ['Apri Altro e tocca Duplica monitor. La prima volta il Mac chiede il permesso di registrare lo schermo: daglielo, poi riavvia la pulsantiera.',
        'Un dito tocca e trascina, come il mouse. Tenuto fermo fa il clic destro. Due dita scorrono.',
        'Per uscire premi il tasto Indietro del telefono.'],
      nota: 'L\'audio resta sul Mac. Per usarlo a lungo tieni il telefono in carica.'
    }
  },
  {
    titolo: 'Avere uno schermo in più', icona: 'schermo_aggiunto',
    passi: ['La prima volta installa sul PC il programma gratuito Virtual Display Driver. Le istruzioni passo per passo sono nel README.',
      'Apri Altro e tocca Schermo aggiuntivo: sul telefono compare un desktop vuoto.',
      'Sul PC trascina una finestra oltre il bordo dell\'ultimo monitor, oppure premi Win+Maiusc+→ finché arriva sul telefono.',
      'Per uscire premi Indietro. Dopo due minuti lo schermo si spegne e le finestre tornano sugli altri monitor.'],
    nota: 'README: github.com/Capp8/pulsantiera-s7',
    mac: { passi: ['Su Mac lo schermo aggiuntivo non c\'è ancora: puoi duplicare uno dei monitor.'], nota: '' }
  },
  {
    titolo: 'Usare il telefono senza cavo', icona: 'internet',
    passi: ['Sul PC fai clic destro sull\'icona della pulsantiera, vicino all\'orologio, e scegli Modifica i tasti.',
      'Cerca la riga wifi: false, scrivi wifi: true e salva.',
      'Lascia il cavo collegato una trentina di secondi, con telefono e PC sulla stessa rete.',
      'Stacca il cavo: in alto, al posto della spina, compare il simbolo del Wi-Fi.']
  },
  {
    titolo: 'Accendere il PC dal telefono', icona: 'spegni',
    passi: ['Nel BIOS del PC attiva la voce Wake-on-LAN.',
      'Tieni il telefono collegato al Wi-Fi di casa.',
      'Quando il PC è spento il telefono mostra «In attesa del PC»: tocca Accendi il PC.'],
    nota: 'Non tutti i PC lo permettono.',
    mac: {
      passi: ['In Impostazioni di Sistema attiva Riattiva per accesso alla rete. Sui portatili è fra le opzioni di Batteria, sugli altri in Energia.',
        'Tieni il telefono collegato al Wi-Fi di casa.',
        'Quando il Mac dorme il telefono mostra «In attesa del PC»: tocca Accendi il PC.'],
      nota: 'Funziona se il Mac è in stop, non se è spento.'
    }
  },
  {
    titolo: 'Aggiornare la pulsantiera', icona: 'pacchetto',
    passi: ['Sul PC apri PowerShell nella cartella della pulsantiera e scrivi: git pull',
      'Fai clic destro sull\'icona vicino all\'orologio e scegli Esci.',
      'Con il cavo collegato scrivi: adb install -r app\\Pulsantiera.apk',
      'Riavvia il PC, oppure avvia tu la pulsantiera.'],
    nota: 'I tuoi pulsanti restano al loro posto.',
    mac: {
      passi: ['Sul Mac apri il Terminale nella cartella della pulsantiera e scrivi: git pull',
        'Con il cavo collegato scrivi: adb install -r app/Pulsantiera.apk',
        'Poi scrivi: ./avvio_automatico.sh'],
      nota: 'I tuoi pulsanti restano al loro posto.'
    }
  }
];

const DOMANDE = [
  ['Il telefono dice «In attesa del PC»',
    'Controlla che il PC sia acceso e che vicino all\'orologio ci sia l\'icona della pulsantiera. Poi stacca e riattacca il cavo. Il telefono si ricollega da solo.'],
  ['Senza cavo non si collega',
    'Telefono e PC devono essere sulla stessa rete. Ricollega il cavo per trenta secondi: l\'indirizzo del telefono potrebbe essere cambiato.'],
  ['Il telefono è collegato ma tocchi e tasti non fanno nulla',
    'Sul PC c\'è davanti una finestra protetta: un programma avviato come amministratore, o uno che si mette sopra a tutto da solo. Finché resta lì Windows non accetta clic e tasti dal telefono: chiudila con il mouse del PC.',
    'Manca il permesso. Sul Mac apri Impostazioni di Sistema, Privacy e sicurezza, Accessibilità e attiva la voce della pulsantiera, che può chiamarsi python.'],
  ['In Altro non vedo gli schermi del PC',
    'Serve la versione 1.2 dell\'app, o una più recente. Se ce l\'hai già, controlla che in config.yaml non ci sia scritto schermi_pc: false.'],
  ['Vedo Duplica monitor ma non Schermo aggiuntivo',
    'Va preparato una volta: leggi la guida «Avere uno schermo in più». Se l\'hai già fatto, apri Virtual Driver Control sul PC e controlla che in alto ci sia scritto Driver online.',
    'Su Mac lo schermo aggiuntivo non c\'è ancora.'],
  ['Manca uno dei miei monitor', 'Sul PC premi Win+P e scegli Estendi.',
    'In Impostazioni di Sistema, Monitor, controlla che non sia duplicato con un altro.'],
  ['Un film si vede nero',
    'È la protezione anticopia dei video in streaming, come quelli di Netflix. Il telefono non può mostrarli.'],
  ['Non trovo più una finestra',
    'Se era sullo schermo aggiuntivo, aspetta due minuti dopo averlo chiuso: torna da sola su un altro monitor.'],
  ['Nei volumi manca un programma', 'Compare quando comincia a usare l\'audio. Fagli suonare qualcosa e torna a guardare.',
    'macOS non lascia regolare i singoli programmi: ci sono le uscite audio e il microfono.'],
  ['Mancano alcune temperature',
    'Quella della CPU arriva dal programma Core Temp, che deve essere aperto sul PC. Quella della scheda video arriva dal driver AMD.',
    'Il Mac mostra solo i sensori che ha. Apple non li documenta, quindi cambiano da un modello all\'altro.'],
  ['Lo schermo si scurisce da solo',
    'Succede se non lo tocchi per qualche minuto, per consumare meno: basta un tocco. Il tempo si cambia in Impostazioni, alla voce «Attenua se non lo usi».'],
  ['Come torno ad Android?', 'Premi Indietro finché compare il menu, poi scegli Schermata Home di Android.'],
  ['Chi può comandare il mio PC?',
    'Solo i telefoni che hai collegato con il cavo: in quel momento ricevono una chiave, e tutto quello che passa è cifrato. Chi ha in mano il telefono però può usare il PC: non lasciarlo in giro collegato.'],
  ['I miei dati finiscono su Internet?',
    'No. Telefono e PC si parlano direttamente. Il PC usa Internet solo per scaricare l\'icona dei siti che aggiungi.']
];

function indicePagina(tipo) {
  return vista.pagine.findIndex((p) => p.tipo === tipo);
}

function apriPagina(tipo) {
  const i = indicePagina(tipo);
  if (i >= 0) vaiA(i, false);
}

/* Una riga che si apre al tocco. Aperta, si porta in vista: il testo può finire sotto lo schermo. */
function apribile(titolo, icona, contenuto) {
  const d = crea('details', 'apribile');
  const capo = crea('summary');
  if (icona) capo.appendChild(creaIcona(icona));
  capo.appendChild(crea('span', 'nome-voce', titolo));
  capo.appendChild(creaSegno('sotto'));
  capo.addEventListener('click', () => vibra(10));
  d.appendChild(capo);
  contenuto.forEach((e) => d.appendChild(e));
  d.addEventListener('toggle', () => { if (d.open) d.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); });
  return d;
}

function creaGuida(g) {
  if (vista.mac && g.mac) g = Object.assign({}, g, g.mac);
  const passi = crea('ol');
  g.passi.forEach((p) => passi.appendChild(crea('li', '', tr(p))));
  const contenuto = [passi];
  if (g.nota) contenuto.push(crea('p', 'spiega', tr(g.nota)));
  if (g.azione && (!g.azione[2] || g.azione[2]())) {
    contenuto.push(bottone('piccolo', tr(g.azione[0]), () => { vibra(); chiudiFoglio(); g.azione[1](); }));
  }
  return apribile(tr(g.titolo), g.icona, contenuto);
}

function foglioGuida() {
  apriFoglio(tr('Guida'), (corpo) => {
    const schede = crea('div', 'segmenti');
    const elenco = crea('div', 'apribili');
    const mostra = (b, righe) => {
      for (const altro of schede.children) altro.className = '';
      b.className = 'scelto';
      elenco.textContent = '';
      righe().forEach((r) => elenco.appendChild(r));
      corpo.scrollTop = 0;
    };
    const scheda = (nome, righe) => {
      const b = bottone('', nome, () => { vibra(); mostra(b, righe); });
      schede.appendChild(b);
      return b;
    };
    const guide = () => GUIDE.map(creaGuida);
    const prima = scheda(tr('Guide'), guide);
    scheda(tr('Domande frequenti'), () => DOMANDE.map((d) => apribile(tr(d[0]), null, [crea('p', '', tr((vista.mac && d[2]) || d[1]))])));
    corpo.appendChild(schede);
    corpo.appendChild(elenco);
    mostra(prima, guide);
    trova('foglio').className = 'largo';
  });
}
