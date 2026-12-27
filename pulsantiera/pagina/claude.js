/* Avvisi di Claude Code e risposte alle sue domande. */
'use strict';

const claude = { avvisi: [], domanda: null, attesa: 60, visto: null, domandaVista: 0, daAprire: false };
const SEGNO_AVVISO = { permesso: 'blocca', finito: 'controllo', avviso: 'chat' };

COSTRUISCI.claude = (pagina) => {
  const capo = crea('div', 'comandi');
  capo.appendChild(bottone('largo', tr('Apri Claude sul PC'), () => { vibra(); manda({ claude: 'apri' }); }));
  pagina.appendChild(capo);
  pagina.appendChild(crea('div', 'domanda-claude'));
  pagina.appendChild(crea('div', 'avvisi-claude'));
  const attesa = gruppo(pagina, tr('Domande di Claude'));
  scelta(attesa, tr('Restano sul telefono per'), [[0, tr('Mai')], [30, '30 s'], [60, '1 min'], [300, '5 min']],
    claude.attesa, (v) => manda({ claude: 'attesa', secondi: v }));
  attesa.appendChild(crea('p', 'spiega coda',
    tr('Poi compaiono sul PC. I permessi si vedono qui ma si approvano solo in Claude.')));
  disegnaClaude(pagina);
};

function disegnaDomanda(zona) {
  const d = claude.domanda;
  // Mentre si sta rispondendo non si ridisegna, o si perderebbero le scelte.
  if (zona.dataset.id === String(d ? d.id : '')) return;
  zona.dataset.id = d ? d.id : '';
  zona.textContent = '';
  if (!d) return;
  const risposte = d.domande.map(() => new Set());
  const scritte = d.domande.map(() => '');
  zona.appendChild(crea('p', 'spiega', [d.titolo, d.progetto, d.ora].filter(Boolean).join(' · ')));
  const manda1 = () => {
    const testi = d.domande.map((q, i) => scritte[i].trim() || Array.from(risposte[i]).join(', '));
    if (testi.some((t) => !t)) { avvisa(tr('Rispondi a tutte le domande')); return; }
    manda({ claude: 'rispondi', id: d.id, risposte: testi });
    vibra(30);
  };
  d.domande.forEach((q, i) => {
    zona.appendChild(crea('h2', '', q.testo));
    const scelte = [];
    const campo = crea('input', 'campo');
    q.scelte.forEach((s) => {
      const b = crea('button', 'scelta-claude');
      b.appendChild(crea('span', 'nome-voce', s.nome));
      if (s.spiega) b.appendChild(crea('span', 'spiega', s.spiega));
      b.addEventListener('click', () => {
        const c = risposte[i];
        const aveva = c.has(s.nome);
        if (!q.piu) c.clear();
        if (aveva) c.delete(s.nome); else c.add(s.nome);
        scritte[i] = campo.value = '';
        scelte.forEach((altra) => altra.b.classList.toggle('scelto', c.has(altra.nome)));
        vibra();
      });
      scelte.push({ b: b, nome: s.nome });
      zona.appendChild(b);
    });
    campo.type = 'text';
    campo.maxLength = 1000;
    campo.placeholder = tr('Oppure scrivi la risposta…');
    campo.setAttribute('aria-label', tr('Risposta libera'));
    campo.addEventListener('input', () => {
      scritte[i] = campo.value;
      if (campo.value) { risposte[i].clear(); scelte.forEach((s) => s.b.classList.remove('scelto')); }
    });
    zona.appendChild(campo);
  });
  const riga = crea('div', 'bottoni');
  riga.appendChild(bottone('grande', tr('Rispondo dal PC'), () => manda({ claude: 'rispondi', id: d.id })));
  riga.appendChild(bottone('grande primario', tr('Invia'), manda1));
  zona.appendChild(riga);
}

function disegnaClaude(pagina) {
  disegnaDomanda(pagina.querySelector('.domanda-claude'));
  const zona = pagina.querySelector('.avvisi-claude');
  zona.textContent = '';
  claude.avvisi.forEach((a) => {
    const riga1 = crea('section', 'avviso-claude ' + a.tipo);
    riga1.appendChild(creaIcona(SEGNO_AVVISO[a.tipo]));
    const testi = crea('div', 'testi');
    testi.appendChild(crea('span', 'nome-voce', a.titolo));
    testi.appendChild(crea('span', 'spiega', [a.progetto, a.ora].filter(Boolean).join(' · ')));
    if (a.testo) testi.appendChild(crea('p', '', pulito(a.testo)));
    riga1.appendChild(testi);
    // Chiuso mostra tre righe, un tocco lo apre.
    riga1.addEventListener('click', () => riga1.classList.toggle('aperto'));
    zona.appendChild(riga1);
  });
  if (!claude.avvisi.length && !claude.domanda) {
    zona.appendChild(vuoto('chat', tr('Nessun avviso. Qui arrivano quando Claude finisce, ti aspetta o ti fa una domanda.')));
  }
}

/* Claude scrive in Markdown: qui servono solo le parole. */
function pulito(testo) {
  return testo.replace(/```\w*/g, '').replace(/\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/^#+\s*/gm, '')
    .replace(/^\s*[-*]\s+/gm, '• ').replace(/\*\*|__|`/g, '').replace(/\n{2,}/g, '\n').trim();
}

/* m è lo stato mandato dal PC; alla prima lettura non si suona per avvisi vecchi. */
function arrivaClaude(m) {
  const ultimo = m.avvisi.length ? m.avvisi[0].id : 0;
  const nuovo = claude.visto !== null && ultimo > claude.visto ? m.avvisi[0] : null;
  const domanda = m.domanda && m.domanda.id > claude.domandaVista ? m.domanda : null;
  claude.avvisi = m.avvisi;
  claude.domanda = m.domanda;
  claude.attesa = m.attesa;
  claude.visto = ultimo;
  if (domanda) claude.domandaVista = domanda.id;
  document.querySelectorAll('.pagina.claude').forEach(disegnaClaude);

  const indice = vista.pagine.findIndex((p) => p.tipo === 'claude');
  if (indice < 0 || !(nuovo || domanda)) return;
  if (window.Telefono && opzioni.avvisi) {
    const v = domanda || nuovo;
    window.Telefono.notifica(v.titolo, pulito(domanda ? domanda.domande[0].testo : nuovo.testo));
  }
  vibra(domanda ? [60, 80, 60] : 60);
  luceNormale();
  // La schermata non cambia mai da sola: resta un segno, e la pagina si apre toccando la notifica.
  if (vista.attuale !== indice) { vista.novita = indice; segnaBarra(); }
}

/* Toccata la notifica: lo chiede l'app. Se le pagine non sono ancora arrivate dal PC, si apre appena arrivano. */
window.apriClaude = () => {
  claude.daAprire = !vista.pagine.length;
  if (claude.daAprire) return;
  if (!contoAperto) chiudiFoglio(); // chiudere il conto alla rovescia annullerebbe lo spegnimento
  apriPagina('claude');
};
