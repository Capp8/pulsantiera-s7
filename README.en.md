<p align="center">
  <img src="docs/cover.jpg" alt="A desk with a PC and, in front of it, a Galaxy S7 on its stand showing the Pulsantiera buttons" width="100%">
</p>

<h1 align="center">Pulsantiera S7</h1>

<p align="center">
  <a href="README.md">Italiano</a> · <b>English</b>
</p>

<p align="center">
  <b>The old phone in your drawer becomes a touch control panel for your PC.</b><br>
  Apps, volumes, Chrome tabs, mouse, keyboard and temperatures, all at your fingertips.
</p>

<p align="center">
  <img alt="Windows 11" src="https://img.shields.io/badge/PC-Windows%2011-4c8dff">
  <img alt="Android 8 or later" src="https://img.shields.io/badge/Phone-Android%208%2B-3ddc84">
  <img alt="Connects over cable or Wi-Fi" src="https://img.shields.io/badge/Connection-USB%20%7C%20Wi--Fi-8b5cf6">
  <img alt="Traffic encrypted with AES-256" src="https://img.shields.io/badge/Encryption-AES--256-22c55e">
  <a href="LICENSE.md"><img alt="PolyForm Noncommercial license" src="https://img.shields.io/badge/License-noncommercial%20use-f59e0b"></a>
</p>

<p align="center">
  <a href="#-how-it-works">How it works</a> ·
  <a href="#-screenshots">Screenshots</a> ·
  <a href="#-installation">Installation</a> ·
  <a href="#-customizing">Customizing</a> ·
  <a href="#-experimental">Experimental</a> ·
  <a href="#-security-and-privacy">Security</a> ·
  <a href="#-troubleshooting">Troubleshooting</a> ·
  <a href="#-license">License</a>
</p>

> **The app itself is in Italian only**, and so are the names used in the configuration file. *Pulsantiera* is Italian for "button panel". This guide gives the Italian labels you will see, with their meaning.

---

## ✨ How it works

<p align="center">
  <img src="docs/come-funziona.webp" alt="Animation: a tap on Chrome opens the window on the PC, then a finger on the phone moves the cursor on the monitor" width="100%">
</p>

<p align="center">
  <img src="docs/three-steps.jpg" alt="Three steps: you tap a button, the command reaches the PC encrypted, the PC runs it" width="100%">
</p>

The phone sits on your desk, in full screen. It turns on when you turn on the PC and off along with it.
No account, no cloud, no ads: phone and PC talk to each other directly.

## 🎛️ What you can do

| | |
|---|---|
| **Buttons** | Open apps and websites, run shortcuts, turn microphone, audio and camera on and off |
| **Folders** | Drag one button onto another to create a folder, just like on a phone's home screen |
| **Mouse** | The screen becomes a trackpad: two fingers to scroll, three to switch windows |
| **Keyboard** | All the keys, plus a field for dictating or typing longer text |
| **Tabs** | See the tabs open in Chrome, switch between them and close them |
| **Volumes** | One slider for each app that is playing sound |
| **Monitor** | CPU and graphics card load, free RAM, watts and temperatures, constantly updated |
| **System** | Lock, suspend, restart or shut down the PC, always with a confirmation |
| **Second screen** | The phone shows the PC's second monitor and you control it with your fingers ([experimental](#-experimental)) |
| **Appearance** | Portrait, landscape or automatic, a choice of colors, black background for AMOLED screens |

<table>
  <tr>
    <td width="50%"><img src="docs/mouse.jpg" alt="A finger on the phone draws a curve and the cursor follows it on the monitor"></td>
    <td width="50%"><img src="docs/wifi.jpg" alt="The phone in portrait, with no cable, shows the PC's load and temperatures"></td>
  </tr>
  <tr>
    <td align="center"><b>The phone as a trackpad</b><br>move your finger and the cursor moves</td>
    <td align="center"><b>No cable needed</b><br>in portrait, connected over Wi-Fi</td>
  </tr>
</table>

## 📱 Screenshots

Taken on a real Galaxy S7, with sample data.

<p align="center">
  <img src="docs/schermate/home.png" width="49%" alt="Main page with eight buttons">
  <img src="docs/schermate/monitor.png" width="49%" alt="Monitor with load, power draw and temperatures">
  <img src="docs/schermate/volumi.png" width="49%" alt="App volumes">
  <img src="docs/schermate/schede.png" width="49%" alt="Tabs open in Chrome">
  <img src="docs/schermate/tastiera.png" width="49%" alt="Full keyboard">
  <img src="docs/schermate/modifica.png" width="49%" alt="Edit mode, with crosses to delete buttons">
</p>

<p align="center">
  <img src="docs/schermate/verticale-home.png" width="24%" alt="Main page in portrait">
  <img src="docs/schermate/verticale-mouse.png" width="24%" alt="Trackpad in portrait">
  <img src="docs/schermate/verticale-tastiera.png" width="24%" alt="Keyboard in portrait">
  <img src="docs/schermate/verticale-monitor.png" width="24%" alt="Monitor in portrait">
</p>

---

## 🚀 Installation

### What you need

- a PC with **Windows 11**
- a phone with **Android 8 or later**
- a **USB cable** that carries data, not just power

Tested on Windows 11 with a Galaxy S7 (Android 8). It should work on other recent phones and on Windows 10, but that has not been tested.

### 1. Set up the PC

Open **PowerShell** from the Start menu and install the three tools you need:

```powershell
winget install --id Git.Git -e
```

```powershell
winget install --id astral-sh.uv -e
```

```powershell
winget install --id Google.PlatformTools -e
```

[uv](https://docs.astral.sh/uv/) downloads Python and the libraries by itself. Platform Tools contains `adb`, which talks to the phone over the cable.

**Close and reopen PowerShell**, then download Pulsantiera:

```powershell
git clone https://github.com/Capp8/pulsantiera-s7.git C:\Pulsantiera
```

```powershell
cd C:\Pulsantiera
```

### 2. Set up the phone

1. Open **Settings → About phone → Software information** and tap **Build number** seven times: *Developer options* will appear.
2. In **Settings → Developer options** turn on **USB debugging**.
3. Connect the cable to the PC and, on the phone, accept **Allow USB debugging?**, ticking *Always allow from this computer*.

Check that the PC can see it:

```powershell
adb devices
```

You should see a line ending in `device`. If it says `unauthorized`, the question is still open on the phone's screen.

### 3. Install the app on the phone

The app is ready in the `app` folder:

```powershell
adb install -r app\Pulsantiera.apk
```

If you want the phone to turn its screen off when you shut down the PC (optional):

```powershell
adb shell dpm set-active-admin it.pulsantiera.s7/.Amministratore
```

### 4. First start

With the phone still connected to the cable:

```powershell
uv run --isolated python -m pulsantiera
```

The first time, it downloads the libraries. Then the app opens on the phone and the buttons appear: at that point PC and phone have also exchanged the key they use to encrypt everything.

If you press the phone's **Home** button, Android asks which home screen to use: choose **Pulsantiera** if you want the phone to do only this.

### 5. Start automatically with Windows

Close Pulsantiera with `Ctrl+C`, then:

```powershell
powershell -ExecutionPolicy Bypass -File .\avvio_automatico.ps1
```

From now on it starts by itself, hidden: you will find it among the icons next to the clock. To turn automatic start off (*togli* means "remove"):

```powershell
powershell -ExecutionPolicy Bypass -File .\avvio_automatico.ps1 -Togli
```

### 6. Going wireless (optional)

1. Open `config.yaml` and write `wifi: true`. Saving the file is enough.
2. Leave the cable connected for about thirty seconds, with the phone on the same Wi-Fi network as the PC.
3. Unplug the cable: at the top, the plug symbol is replaced by the Wi-Fi one.

### Updating

```powershell
git pull
```

Then close Pulsantiera from the icon next to the clock, repeat the `adb install` command from step 3 with the cable connected, and restart it with the command from step 5. Your buttons stay where they are.

---

## 🎨 Customizing

### From the phone

Press and hold a button: they all start to wiggle, just like on a phone's home screen.

- **drag** to change the order
- **drop it onto another one** to create a folder
- **✕** to delete, with a confirmation
- **+** to add an app, a website, a ready-made action, a shortcut or a folder

### From the PC

Everything is in `config.yaml`, which is created on first start by copying `config.esempio.yaml`. You can also open it from the icon next to the clock, with **Modifica i tasti** ("Edit the buttons"). As soon as you save, the phone updates.

```yaml
- id: music
  nome: Music                         # name shown on the button
  sito: https://www.youtube.com/      # website

- id: capture
  nome: Capture
  icona: cattura                      # icon
  scorciatoia: win+shift+s            # shortcut

- id: tests
  nome: Tests
  icona: test
  comando: npm test                   # command
  cartella: C:/projects/site          # folder to run it in
  mostra_esito: true                  # stays green if it succeeded
```

Buttons with a free `comando` can be written **only here**: they cannot be created from the phone.

### Temperatures and watts

| Reading | Where it comes from |
|---|---|
| CPU temperature and watts | [Core Temp](https://www.alcpu.com/CoreTemp/), which must be running |
| Graphics card | AMD driver |
| Drives | Windows |

Readings the PC cannot provide are flagged, and everything else still works.

### Claude Code notifications (optional)

If you use Claude Code on the PC, a page on the phone can show you when it has finished and let you answer its questions. Add a page with `tipo: claude` to `config.yaml`, then an `http` hook to `http://127.0.0.1:8765/claude` for the `Notification`, `Stop` and `PreToolUse` (`AskUserQuestion` only) events, with the `X-Pulsantiera` header set to the key written in `claude.json`. Permission requests are shown, but can only be approved on the PC.

---

## 🧪 Experimental

These additions work, but they are recent. The ready-made app in the `app` folder is still version 1.1 and **does not include them**: to get them you need to build the app, as explained at the end of this section.

### Touch second screen

The phone shows the PC's second monitor in full screen, cursor included, and your touches reach Windows as if they came from a real touchscreen.

1. Connect a second monitor to the PC, with the display **extended**, not duplicated.
2. On the phone press **Back** → **Secondo schermo (prova)** ("Second screen (trial)").
3. To leave, press **Back** again.

On the Galaxy S7 it runs at 30 frames per second, with a delay of just over 60 milliseconds, both over cable and over Wi-Fi. Sound stays on the PC.

It shows a monitor you already have: it does not add a new one to Windows. With moving images the phone works quite hard, so keep it charging if you use this for long.

To turn it off, write this in `config.yaml` (*secondo schermo* means "second screen"):

```yaml
secondo_schermo: false
```

### Lighter, better protected app

- **It uses less power.** It only receives the data for the page you are looking at. With the screen off it almost stops, but Claude Code notifications still arrive.
- **It responds sooner.** The click starts as soon as you touch the trackpad, and the page opens in less than half the time.
- **It recovers by itself** if the PC freezes or the page crashes.
- **It limits strangers.** Without the cable it accepts connections only over Wi-Fi and in limited numbers, and those from your PC come first.
- **It does not learn what you type.** The Android keyboard is asked not to remember the text.

### How to get it

You need **JDK 17** and **Android SDK 34**. With the cable connected, from the `android` folder:

```powershell
.\gradlew assembleDebug
```

```powershell
adb install -r app\build\outputs\apk\debug\app-debug.apk
```

If it answers `INSTALL_FAILED_UPDATE_INCOMPATIBLE`, the signature differs from that of the app already installed: [uninstall it](#uninstalling) from the phone and repeat the command. Then close and restart Pulsantiera with the cable connected: the key is exchanged again.

---

## 🔒 Security and privacy

Whoever controls Pulsantiera controls the PC, so the door is closed to everyone else.

```mermaid
flowchart TB
  A["App page"] -- "secret pass,<br>new at every start" --> B["Bridge<br>in the app"]
  B == "AES-256-GCM<br>cable or Wi-Fi" ==> C["Tunnel<br>on the PC"]
  C -- "inside the PC only<br>127.0.0.1" --> D["Pulsantiera"]
  D --> E["Windows"]
```

- **No open ports on the PC.** The program listens only on `127.0.0.1`. It is always the PC that calls the phone.
- **The key only travels over the cable.** 256 random bits, stored on the phone in the Android keystore. Pairing is impossible without the cable and authorized debugging.
- **Traffic is encrypted and verified** in both directions, with different keys for each connection. Anyone on the same network cannot read it, change it or pretend to be the phone.
- **Other apps on the phone are kept out**, because they do not have the page's pass.
- **For buttons, the phone only sends the name**, never a command. Every new button is checked by the PC. Mouse, keyboard and second screen send movements, keys and touches.
- **No data leaves your home.** The PC uses the Internet only to download, once, the icons of the websites you add.

Good to know:

- Pulsantiera also works while the phone is locked: **whoever is holding it can use the PC**. Do not carry it around while connected.
- While the second screen is open, anyone looking at the phone sees **everything on the second monitor**. If you do not need it, turn it off with `secondo_schermo: false`.
- USB debugging stays on. Authorize only your own computers.
- Keep the folder somewhere only your own programs can write to, for example in `C:\`: what it contains starts along with Windows.
- `wifi.json`, `claude.json` and `config.yaml` are personal. Git ignores them: do not share them.

## 🩹 Troubleshooting

| What you see | What to do |
|---|---|
| «In attesa del PC…» ("Waiting for the PC…") | Check that the icon is there next to the clock, then unplug the cable and plug it back in |
| «installa l'app» ("install the app") in the program | The app is missing or outdated: repeat step 3 |
| `unauthorized` in `adb devices` | Accept the question on the phone's screen |
| It does not connect over Wi-Fi | Connect the cable for thirty seconds: the phone's address may have changed |
| «Finestra di amministratore» ("Administrator window") | Windows does not accept simulated clicks and keys in windows running as administrator |
| Shortcuts that do nothing | Start it with `uv run --isolated`: on some drives Windows reduces the program's privileges |
| **Secondo schermo** ("Second screen") is not in the menu | The ready-made app does not include it yet: see [Experimental](#-experimental) |
| «Al PC non è collegato un secondo monitor» ("No second monitor is connected to the PC") | Connect one, then press `Win+P` and choose **Extend** |
| «Il PC non riesce a mandare lo schermo» ("The PC cannot send the screen") | Unlock the PC and open the second screen again |
| You want to leave the app | **Back** button → **Schermata Home di Android** ("Android home screen") or **Impostazioni di Android** ("Android settings") |

The automatic start log is in `registro.log`.

### Uninstalling

```powershell
powershell -ExecutionPolicy Bypass -File .\avvio_automatico.ps1 -Togli
```

If you allowed it to turn the screen off, look for **Device administrators** in the phone's Settings and disable **Pulsantiera**. Then:

```powershell
adb uninstall it.pulsantiera.s7
```

Finally, delete the `C:\Pulsantiera` folder.

---

## 🛠️ For developers

The tests:

```powershell
uv run --isolated pytest
```

The app, with **JDK 17** and **Android SDK 34**, from the `android` folder:

```powershell
.\gradlew assembleDebug
```

| Folder | Contents |
|---|---|
| `pulsantiera/` | The PC program, in Python (FastAPI, WebSocket) |
| `pulsantiera/pagina/` | The interface in HTML, CSS and JavaScript, with no framework |
| `app/` | The phone app, already built |
| `android/` | The app's Kotlin source: full screen, encrypted bridge, second screen, turning the screen on and off |
| `test/` | Automated tests |

## 📄 License

Copyright © 2026 [Capp8](https://github.com/Capp8). The code is public, but it is not "open source" in the classic sense: it is covered by the [PolyForm Noncommercial 1.0.0](LICENSE.md) license.

| | |
|---|---|
| ✅ **Using and modifying it** | Free for personal use, study, hobbies, schools and nonprofit organizations |
| ✅ **Sharing it, even modified** | Free, as long as there is no commercial purpose |
| ✍️ **Crediting the author** | Required when you share it: keep the license and the `Required Notice` line with the project's name and address |
| 💶 **Making money from it** | Selling it, including it in a product or using it in a company requires a paid agreement first |

For a commercial license, [open an issue](https://github.com/Capp8/pulsantiera-s7/issues/new) and let's talk.

This is only a summary: the text of the [license](LICENSE.md) is what counts. Some icons and a few other elements [belong to other authors](licenze/README.md). Want to suggest a change? Read [how to contribute](CONTRIBUTING.md#contributing).

---

<sub>The desk images are 3D renders showing the app's real screens. Wood, light and landscapes: <a href="https://polyhaven.com">Poly Haven</a> (CC0). Personal project, not affiliated with Samsung, Google, Microsoft or the owners of the trademarks shown in the screenshots.</sub>
