<p align="center">
  <img src="docs/copertina.jpg" alt="Una scrivania con il PC e, davanti, un Galaxy S7 sul suo supporto che mostra i pulsanti della Pulsantiera" width="100%">
</p>

<h1 align="center">Pulsantiera S7</h1>

<p align="center">
  <b>Italiano</b> · <a href="README.en.md">English</a>
</p>

<p align="center">
  <b>Il vecchio telefono nel cassetto diventa la pulsantiera touch del tuo PC.</b><br>
  Programmi, volumi, schede di Chrome, mouse, tastiera e temperature, a portata di dito.
</p>

<p align="center">
  <img alt="Windows 11" src="https://img.shields.io/badge/PC-Windows%2011-4c8dff">
  <img alt="Android 8 o successivo" src="https://img.shields.io/badge/Telefono-Android%208%2B-3ddc84">
  <img alt="Collegamento via cavo o Wi-Fi" src="https://img.shields.io/badge/Collegamento-USB%20%7C%20Wi--Fi-8b5cf6">
  <img alt="Traffico cifrato con AES-256" src="https://img.shields.io/badge/Cifratura-AES--256-22c55e">
  <a href="LICENSE.md"><img alt="Licenza PolyForm Noncommercial" src="https://img.shields.io/badge/Licenza-uso%20non%20commerciale-f59e0b"></a>
</p>

<p align="center">
  <a href="#-come-funziona">Come funziona</a> ·
  <a href="#-schermate">Schermate</a> ·
  <a href="#-installazione">Installazione</a> ·
  <a href="#-personalizzare">Personalizzare</a> ·
  <a href="#-in-prova">In prova</a> ·
  <a href="#-sicurezza-e-privacy">Sicurezza</a> ·
  <a href="#-problemi-frequenti">Problemi frequenti</a> ·
  <a href="#-licenza">Licenza</a>
</p>

---

## ✨ Come funziona

<p align="center">
  <img src="docs/come-funziona.webp" alt="Animazione: un tocco su Chrome apre la finestra sul PC, poi il dito sul telefono muove il cursore sul monitor" width="100%">
</p>

<p align="center">
  <img src="docs/tre-passi.jpg" alt="Tre passi: tocchi un pulsante, il comando arriva al PC cifrato, il PC lo esegue" width="100%">
</p>

Il telefono resta sulla scrivania, a schermo intero. Si accende quando accendi il PC e si spegne con lui.
Niente account, niente cloud e niente pubblicità: telefono e PC si parlano direttamente.

## 🎛️ Cosa puoi fare

| | |
|---|---|
| **Pulsanti** | Apri programmi e siti, lancia scorciatoie, accendi e spegni microfono, audio e telecamera |
| **Cartelle** | Trascina un pulsante sopra un altro e nasce una cartella, come sulla Home di un telefono |
| **Mouse** | Lo schermo diventa un trackpad: due dita per scorrere, tre per cambiare finestra |
| **Tastiera** | Tasti completi, più un campo per dettare o scrivere testi lunghi |
| **Schede** | Vedi le schede aperte in Chrome, passi da una all'altra e le chiudi |
| **Volumi** | Un cursore per ogni programma che sta suonando |
| **Monitor** | Carico di CPU e scheda video, RAM libera, watt e temperature, aggiornati di continuo |
| **Sistema** | Blocca, sospendi, riavvia o spegni il PC, sempre con conferma |
| **Secondo schermo** | Il telefono mostra il secondo monitor del PC e lo comandi con le dita ([in prova](#-in-prova)) |
| **Aspetto** | Verticale, orizzontale o automatico, colore a scelta, sfondo nero per schermi AMOLED |

<table>
  <tr>
    <td width="50%"><img src="docs/mouse.jpg" alt="Il dito sul telefono traccia una curva e il cursore la segue sul monitor"></td>
    <td width="50%"><img src="docs/wifi.jpg" alt="Il telefono in verticale, senza cavo, mostra carichi e temperature del PC"></td>
  </tr>
  <tr>
    <td align="center"><b>Il telefono come trackpad</b><br>muovi il dito, si muove il cursore</td>
    <td align="center"><b>Anche senza cavo</b><br>in verticale, collegato via Wi-Fi</td>
  </tr>
</table>

## 📱 Schermate

Prese da un Galaxy S7 vero, con dati di esempio.

<p align="center">
  <img src="docs/schermate/home.png" width="49%" alt="Pagina principale con otto pulsanti">
  <img src="docs/schermate/monitor.png" width="49%" alt="Monitor con carichi, consumi e temperature">
  <img src="docs/schermate/volumi.png" width="49%" alt="Volumi dei programmi">
  <img src="docs/schermate/schede.png" width="49%" alt="Schede aperte in Chrome">
  <img src="docs/schermate/tastiera.png" width="49%" alt="Tastiera completa">
  <img src="docs/schermate/modifica.png" width="49%" alt="Modalità modifica, con le croci per eliminare i pulsanti">
</p>

<p align="center">
  <img src="docs/schermate/verticale-home.png" width="24%" alt="Pagina principale in verticale">
  <img src="docs/schermate/verticale-mouse.png" width="24%" alt="Trackpad in verticale">
  <img src="docs/schermate/verticale-tastiera.png" width="24%" alt="Tastiera in verticale">
  <img src="docs/schermate/verticale-monitor.png" width="24%" alt="Monitor in verticale">
</p>

---

## 🚀 Installazione

### Cosa serve

- un PC con **Windows 11**
- un telefono con **Android 8 o successivo**
- un **cavo USB** che trasmetta anche i dati, non solo la corrente

È provata su Windows 11 con un Galaxy S7 (Android 8). Su altri telefoni recenti e su Windows 10 dovrebbe andare, ma non è stata provata.

### 1. Prepara il PC

Apri **PowerShell** dal menu Start e installa i tre strumenti necessari:

```powershell
winget install --id Git.Git -e
```

```powershell
winget install --id astral-sh.uv -e
```

```powershell
winget install --id Google.PlatformTools -e
```

[uv](https://docs.astral.sh/uv/) scarica da solo Python e le librerie. Platform Tools contiene `adb`, che parla con il telefono attraverso il cavo.

**Chiudi e riapri PowerShell**, poi scarica la pulsantiera:

```powershell
git clone https://github.com/Capp8/pulsantiera-s7.git C:\Pulsantiera
```

```powershell
cd C:\Pulsantiera
```

### 2. Prepara il telefono

1. Apri **Impostazioni → Info sul telefono → Informazioni software** e tocca sette volte **Numero build**: compaiono le *Opzioni sviluppatore*.
2. In **Impostazioni → Opzioni sviluppatore** accendi **Debug USB**.
3. Collega il cavo al PC e sul telefono accetta **Consentire debug USB?**, spuntando *Consenti sempre da questo computer*.

Controlla che il PC lo veda:

```powershell
adb devices
```

Deve comparire una riga che finisce con `device`. Se dice `unauthorized`, la domanda è ancora aperta sullo schermo del telefono.

### 3. Installa l'app sul telefono

L'app è già pronta nella cartella `app`:

```powershell
adb install -r app\Pulsantiera.apk
```

Se vuoi che il telefono spenga lo schermo quando spegni il PC (facoltativo):

```powershell
adb shell dpm set-active-admin it.pulsantiera.s7/.Amministratore
```

### 4. Primo avvio

Con il telefono ancora collegato al cavo:

```powershell
uv run --isolated python -m pulsantiera
```

La prima volta scarica le librerie. Poi sul telefono si apre l'app e compaiono i pulsanti: in quel momento PC e telefono si sono anche scambiati la chiave con cui cifrano tutto.

Se premi il tasto **Home** del telefono, Android chiede quale schermata iniziale usare: scegli **Pulsantiera** se vuoi che il telefono faccia solo questo.

### 5. Avvio automatico con Windows

Chiudi la pulsantiera con `Ctrl+C`, poi:

```powershell
powershell -ExecutionPolicy Bypass -File .\avvio_automatico.ps1
```

Da adesso parte da sola, nascosta: la trovi fra le icone vicino all'orologio. Per togliere l'avvio automatico:

```powershell
powershell -ExecutionPolicy Bypass -File .\avvio_automatico.ps1 -Togli
```

### 6. Senza cavo (facoltativo)

1. Apri `config.yaml` e scrivi `wifi: true`. Basta salvare.
2. Lascia il cavo collegato una trentina di secondi, con il telefono sulla stessa rete Wi-Fi del PC.
3. Stacca il cavo: in alto, al posto della spina, compare il simbolo del Wi-Fi.

### Aggiornare

```powershell
git pull
```

Poi chiudi la pulsantiera dall'icona vicino all'orologio, ripeti il comando `adb install` del punto 3 con il cavo collegato e riavviala con quello del punto 5. I tuoi pulsanti restano al loro posto.

---

## 🎨 Personalizzare

### Dal telefono

Tieni premuto un pulsante: tutti cominciano a tremare, come sulla Home di un telefono.

- **trascina** per cambiare l'ordine
- **lascialo sopra un altro** per creare una cartella
- **✕** per eliminare, con conferma
- **+** per aggiungere un programma, un sito, un'azione pronta, una scorciatoia o una cartella

### Dal PC

Tutto sta in `config.yaml`, che nasce al primo avvio copiando `config.esempio.yaml`. Si apre anche dall'icona vicino all'orologio, con **Modifica i tasti**. Appena salvi, il telefono si aggiorna.

```yaml
- id: musica
  nome: Musica
  sito: https://www.youtube.com/

- id: cattura
  nome: Cattura
  icona: cattura
  scorciatoia: win+shift+s

- id: prove
  nome: Prove
  icona: test
  comando: npm test
  cartella: C:/progetti/sito
  mostra_esito: true      # resta verde se è andata bene
```

I pulsanti con un `comando` libero si possono scrivere **solo qui**: dal telefono non si possono creare.

### Temperature e watt

| Dato | Da dove arriva |
|---|---|
| Temperatura e watt della CPU | [Core Temp](https://www.alcpu.com/CoreTemp/), che deve essere aperto |
| Scheda video | driver AMD |
| Dischi | Windows |

Le voci che il PC non sa leggere vengono segnalate, il resto funziona lo stesso.

### Avvisi di Claude Code (facoltativo)

Se usi Claude Code sul PC, una pagina del telefono può mostrarti quando ha finito e lasciarti rispondere alle sue domande. Aggiungi in `config.yaml` una pagina con `tipo: claude`, poi un hook di tipo `http` verso `http://127.0.0.1:8765/claude` per gli eventi `Notification`, `Stop` e `PreToolUse` (solo `AskUserQuestion`), con l'intestazione `X-Pulsantiera` uguale alla chiave scritta in `claude.json`. I permessi si vedono ma si approvano solo sul PC.

---

## 🧪 In prova

Queste novità funzionano, ma sono recenti. L'app già pronta nella cartella `app` è ancora la versione 1.1 e **non le contiene**: per averle va compilata, come spiegato in fondo a questa sezione.

### Secondo schermo touch

Il telefono mostra a tutto schermo il secondo monitor del PC, cursore compreso, e i tuoi tocchi arrivano a Windows come da un vero schermo touch.

1. Collega al PC un secondo monitor, con lo schermo **esteso** e non duplicato.
2. Sul telefono premi il tasto **Indietro** → **Secondo schermo (prova)**.
3. Per uscire premi di nuovo **Indietro**.

Sul Galaxy S7 va a 30 immagini al secondo, con poco più di 60 millesimi di secondo di ritardo, via cavo e via Wi-Fi. L'audio resta sul PC.

Mostra un monitor che c'è già: non ne aggiunge uno nuovo a Windows. Con immagini in movimento il telefono lavora parecchio, quindi per usarlo a lungo tienilo in carica.

Per disattivarlo scrivi in `config.yaml`:

```yaml
secondo_schermo: false
```

### App più leggera e più protetta

- **Consuma meno.** Riceve solo i dati della pagina che stai guardando. A schermo spento si ferma quasi del tutto, ma gli avvisi di Claude Code arrivano lo stesso.
- **Risponde prima.** Il clic parte appena tocchi il trackpad e la pagina si apre in meno di metà tempo.
- **Si riprende da sola** se il PC si blocca o se la pagina va in errore.
- **Limita gli estranei.** Accetta collegamenti senza cavo solo dal Wi-Fi, in numero limitato, e quelli del tuo PC hanno la precedenza.
- **Non impara quello che scrivi.** Alla tastiera di Android viene chiesto di non memorizzare il testo.

### Come averla

Servono **JDK 17** e **Android SDK 34**. Con il cavo collegato, dalla cartella `android`:

```powershell
.\gradlew assembleDebug
```

```powershell
adb install -r app\build\outputs\apk\debug\app-debug.apk
```

Se risponde `INSTALL_FAILED_UPDATE_INCOMPATIBLE`, la firma è diversa da quella dell'app già installata: [disinstallala](#disinstallare) dal telefono e ripeti il comando. Poi chiudi e riavvia la pulsantiera con il cavo collegato: la chiave viene scambiata di nuovo.

---

## 🔒 Sicurezza e privacy

Chi controlla la pulsantiera controlla il PC, quindi la porta è chiusa per tutti gli altri.

```mermaid
flowchart TB
  A["Pagina dell'app"] -- "lasciapassare segreto,<br>nuovo a ogni avvio" --> B["Ponte<br>nell'app"]
  B == "AES-256-GCM<br>cavo o Wi-Fi" ==> C["Tunnel<br>sul PC"]
  C -- "solo dentro il PC<br>127.0.0.1" --> D["Pulsantiera"]
  D --> E["Windows"]
```

- **Nessuna porta aperta sul PC.** Il programma ascolta solo su `127.0.0.1`. È sempre il PC a chiamare il telefono.
- **La chiave passa solo dal cavo.** 256 bit casuali, conservati sul telefono nel portachiavi di Android. Senza cavo e debug autorizzato non ci si abbina.
- **Traffico cifrato e verificato** in entrambe le direzioni, con chiavi diverse per ogni collegamento. Chi è sulla stessa rete non legge, non modifica e non può fingersi il telefono.
- **Le altre app del telefono restano fuori**, perché non hanno il lasciapassare della pagina.
- **Per i pulsanti il telefono manda solo il nome**, mai un comando. Ogni pulsante nuovo viene controllato dal PC. Mouse, tastiera e secondo schermo mandano movimenti, tasti e tocchi.
- **Nessun dato esce di casa.** Il PC usa Internet solo per scaricare una volta l'icona dei siti che aggiungi.

Da sapere:

- La pulsantiera funziona anche con il telefono bloccato: **chi lo ha in mano può usare il PC**. Non portarlo in giro collegato.
- Con il secondo schermo aperto, chi guarda il telefono vede **tutto quello che c'è sul secondo monitor**. Se non ti serve, disattivalo con `secondo_schermo: false`.
- Il debug USB resta acceso. Autorizza solo i tuoi computer.
- Tieni la cartella in un posto dove possono scrivere solo i tuoi programmi, per esempio in `C:\`: quello che contiene parte insieme a Windows.
- `wifi.json`, `claude.json` e `config.yaml` sono personali. Git li ignora: non condividerli.

## 🩹 Problemi frequenti

| Cosa vedi | Cosa fare |
|---|---|
| «In attesa del PC…» | Controlla che ci sia l'icona vicino all'orologio, poi stacca e riattacca il cavo |
| «installa l'app» nel programma | L'app manca o è vecchia: ripeti il punto 3 |
| `unauthorized` in `adb devices` | Accetta la domanda sullo schermo del telefono |
| Via Wi-Fi non si collega | Ricollega il cavo per trenta secondi: l'indirizzo del telefono potrebbe essere cambiato |
| «Finestra di amministratore» | Windows non accetta clic e tasti simulati nelle finestre avviate come amministratore |
| Scorciatoie che non fanno nulla | Avvia con `uv run --isolated`: da certi dischi Windows riduce i privilegi del programma |
| **Secondo schermo** non c'è nel menu | L'app pronta non lo contiene ancora: vedi [In prova](#-in-prova) |
| «Al PC non è collegato un secondo monitor» | Collegane uno, poi premi `Win+P` e scegli **Estendi** |
| «Il PC non riesce a mandare lo schermo» | Sblocca il PC e riapri il secondo schermo |
| Vuoi uscire dall'app | Tasto **Indietro** → **Schermata Home di Android** oppure **Impostazioni di Android** |

Il registro dell'avvio automatico è in `registro.log`.

### Disinstallare

```powershell
powershell -ExecutionPolicy Bypass -File .\avvio_automatico.ps1 -Togli
```

Se le avevi permesso di spegnere lo schermo, sul telefono cerca **Amministratori dispositivo** nelle Impostazioni e disattiva **Pulsantiera**. Poi:

```powershell
adb uninstall it.pulsantiera.s7
```

Poi cancella la cartella `C:\Pulsantiera`.

---

## 🛠️ Per chi sviluppa

I test:

```powershell
uv run --isolated pytest
```

L'app, con **JDK 17** e **Android SDK 34**, dalla cartella `android`:

```powershell
.\gradlew assembleDebug
```

| Cartella | Contenuto |
|---|---|
| `pulsantiera/` | Programma per il PC, in Python (FastAPI, WebSocket) |
| `pulsantiera/pagina/` | Interfaccia in HTML, CSS e JavaScript, senza framework |
| `app/` | App per il telefono, già compilata |
| `android/` | Sorgenti dell'app in Kotlin: schermo intero, ponte cifrato, secondo schermo, accensione e spegnimento dello schermo |
| `test/` | Test automatici |

## 📄 Licenza

Copyright © 2026 [Capp8](https://github.com/Capp8). Il codice è pubblico, ma non è «open source» nel senso classico: vale la [PolyForm Noncommercial 1.0.0](LICENSE.md).

| | |
|---|---|
| ✅ **Usarla e modificarla** | Libero per uso personale, studio, hobby, scuole ed enti senza scopo di lucro |
| ✅ **Condividerla, anche modificata** | Libero, se non c'è uno scopo commerciale |
| ✍️ **Citare l'autore** | Obbligatorio quando la condividi: lascia la licenza e la riga `Required Notice` con il nome e l'indirizzo del progetto |
| 💶 **Guadagnarci** | Venderla, inserirla in un prodotto o usarla in azienda richiede prima un accordo a pagamento |

Per una licenza commerciale [apri una segnalazione](https://github.com/Capp8/pulsantiera-s7/issues/new) e ne parliamo.

Questo è solo un riassunto: fa fede il testo della [licenza](LICENSE.md). Alcune icone e pochi altri elementi [sono di altri autori](licenze/README.md). Vuoi proporre una modifica? Leggi [come contribuire](CONTRIBUTING.md).

---

<sub>Le immagini della scrivania sono render 3D con dentro le schermate vere dell'app. Legno, luce e paesaggi: <a href="https://polyhaven.com">Poly Haven</a> (CC0). Progetto personale, non affiliato a Samsung, Google, Microsoft né ai proprietari dei marchi che compaiono nelle schermate.</sub>
