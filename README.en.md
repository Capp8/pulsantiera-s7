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
  <img alt="Windows 11 or macOS" src="https://img.shields.io/badge/PC-Windows%2011%20%7C%20macOS-4c8dff">
  <img alt="Android 8 or later" src="https://img.shields.io/badge/Phone-Android%208%2B-3ddc84">
  <img alt="Connects over cable or Wi-Fi" src="https://img.shields.io/badge/Connection-USB%20%7C%20Wi--Fi-8b5cf6">
  <img alt="Traffic encrypted with AES-256" src="https://img.shields.io/badge/Encryption-AES--256-22c55e">
  <a href="LICENSE.md"><img alt="PolyForm Noncommercial license" src="https://img.shields.io/badge/License-noncommercial%20use-f59e0b"></a>
</p>

<p align="center">
  <a href="https://capp8.github.io/pulsantiera-s7/en/"><b>Website</b></a> ·
  <a href="#-how-it-works">How it works</a> ·
  <a href="#-screenshots">Screenshots</a> ·
  <a href="#-installation">Installation</a> ·
  <a href="#-customizing">Customizing</a> ·
  <a href="#-whats-new-in-14">What's new</a> ·
  <a href="#-security-and-privacy">Security</a> ·
  <a href="#-troubleshooting">Troubleshooting</a> ·
  <a href="#-license">License</a>
</p>

> **The app is in English and Italian**: it asks which one on first start, and you can change it later in **Settings**. Only the names used in the configuration file are in Italian, and so are the screenshots below. *Pulsantiera* is Italian for "button panel".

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
| **Screens** | With more than eight buttons, swipe vertically: the others snap into place, one screen at a time |
| **Folders** | Drag one button onto another to create a folder, just like on a phone's home screen |
| **Mouse** | The screen becomes a trackpad: two fingers to scroll, three to switch windows |
| **Keyboard** | All the keys, plus a field for dictating or typing longer text |
| **Tabs** | See the tabs open in Chrome, switch between them and close them |
| **Volumes** | The PC's volume at the top, then one slider for each app that is playing sound. Tap the icon next to a slider to mute it, tap it again to unmute. Press and hold the **Audio** button for a full-screen + and -, which disappear after ten seconds without a touch |
| **Monitor** | CPU and graphics card load, free RAM, watts and temperatures, constantly updated |
| **System** | Lock, suspend, restart or shut down the PC, always with a confirmation |
| **PC screens** | The phone mirrors one of the PC's monitors, or becomes an additional screen, and you control it with your fingers ([how to use it](#pc-screens-on-the-phone)) |
| **Guide** | Eleven step-by-step guides and answers to common questions, on the phone: **More → Guide** |
| **Language** | English or Italian: you choose on first start, and can change it in **Settings** |
| **Bar** | You decide which entries stay within reach and which go under **More** |
| **Appearance** | Portrait, landscape (either way round) or automatic, a choice of colors, black background for AMOLED screens |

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

- a PC with **Windows 11** or a **Mac** ([instructions for Mac](#on-a-mac))
- a phone with **Android 8 or later**, of any brand
- a **USB cable** that carries data, not just power

Tested on Windows 11 with a Galaxy S7 (Android 8), and on an Apple Silicon Mac (macOS 27) with a Galaxy S10 (Android 12) and emulated phones (Android 14 and 16). It should work on Windows 10, but that has not been tested.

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

1. Open **Settings → About phone → Software information** and tap **Build number** seven times: *Developer options* will appear. On some brands the entry is directly in **About phone**, or is called **OS version**.
2. In **Settings → Developer options** turn on **USB debugging**. If you cannot find them, search for "developer" in Settings. On Xiaomi phones also turn on **Install via USB**.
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

The first time, the phone also asks which language you want, **Italiano** or **English**: tap one. To change it later open **Settings** and go to **Lingua · Language**.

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

### On a Mac

You need **macOS 14 or later**. Set up the phone as in [step 2](#2-set-up-the-phone); the rest is done from **Terminal**, with [Homebrew](https://brew.sh/) for the tools:

```sh
brew install uv
brew install --cask android-platform-tools
git clone https://github.com/Capp8/pulsantiera-s7.git ~/Pulsantiera
cd ~/Pulsantiera
```

With the phone connected to the cable, install the app and start Pulsantiera:

```sh
adb install -r app/Pulsantiera.apk
uv run python -m pulsantiera
```

To start it along with the Mac, close it with `Ctrl+C`, then:

```sh
./avvio_automatico.sh
```

You will find it in the menu bar. `./avvio_automatico.sh --togli` turns automatic start off. To update: `git pull`, then `adb install` and `./avvio_automatico.sh` again.

**Permissions.** macOS asks for them the first time they are needed. You grant them in **System Settings → Privacy & Security**, to Terminal if you start it from there, to **python** when it starts by itself. Restart Pulsantiera after granting them.

| Permission | What it is for |
|---|---|
| **Accessibility** | Mouse, keyboard and shortcuts |
| **Screen Recording** | Mirroring a monitor on the phone |
| **Automation** | Seeing Chrome's tabs, shutting down and restarting the Mac |

**What is different from Windows.**

- Shortcuts are written with `cmd`, `alt` (Option), `ctrl` and `shift`: `cmd+shift+4`. Apps are given by name: `programma: "Safari"`. There are examples in `config.esempio.mac.yaml`. On first start **Main** also has Claude, ChatGPT, Blender, Word, Visual Studio Code, WhatsApp and Telegram: the ones you do not have are left out.
- **Volumes** shows the audio outputs and the microphone: macOS does not allow adjusting individual apps.
- Temperatures come from the Mac's own sensors, with no other program. They vary from model to model.
- On a mirrored monitor one finger acts as the mouse, held still it right-clicks, two fingers scroll.
- **Additional screen** and the camera switch are not available.
- **Turn on the PC** wakes the Mac from sleep, not when it is shut down.

---

## 🎨 Customizing

### From the phone

**The buttons.** Press and hold a button, except Audio which opens the volume: they all start to wiggle, just like on a phone's home screen.

- **drag** to change the order
- **drop it onto another one** to create a folder
- **✕** to delete, with a confirmation
- **+** to add an app, a website, a ready-made action, a shortcut or a folder; it is always there after the last button, even without pressing and holding

**The entries in the bar.** The bar shows four entries, plus **More** with all the others. To choose which ones:

1. Press and hold an entry in the bar, or open **More** and tap **Rearrange**.
2. Drag one entry onto another: they swap places. If you prefer, tap one and then the other.
3. Close with the **✕**. The order is already saved.

For example, if you use the volumes more than the mouse, drag **Volumes** onto **Mouse**: Volumes moves to the bar and Mouse goes under **More**. The order also applies when you swipe from one page to the next. The PC screens always stay at the end of **More**.

### From the PC

Everything is in `config.yaml`, including the language (`lingua: en` or `lingua: it`) and the order of the entries: the first four pages in the file are the ones in the bar. The file is created on first start by copying `config.esempio.yaml` (`config.esempio.mac.yaml` on a Mac). You can also open it from the icon next to the clock, with **Edit the buttons**. As soon as you save, the phone updates.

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

On Windows (a [Mac](#on-a-mac) uses its own sensors):

| Reading | Where it comes from |
|---|---|
| CPU temperature and watts | [Core Temp](https://www.alcpu.com/CoreTemp/), which must be running |
| Graphics card | AMD driver |
| Drives | Windows |

Readings the PC cannot provide are flagged, and everything else still works.

### Claude Code notifications (optional)

If you use Claude Code on the PC, a page on the phone can show you when it has finished and let you answer its questions. Add a page with `tipo: claude` to `config.yaml`, then an `http` hook to `http://127.0.0.1:8765/claude` for the `Notification`, `Stop` and `PreToolUse` (`AskUserQuestion` only) events, with the `X-Pulsantiera` header set to the key written in `claude.json`. Permission requests are shown, but can only be approved on the PC.

When a notification arrives the phone stays on the screen you are on: the Claude page opens only if you tap the notification.

---

## 🆕 What's new in 1.4

The ready-made app in the `app` folder includes all of this. If you have an earlier version, follow [Updating](#updating): the new one installs over it and your buttons stay where they are.

- **In English too.** On first start the phone asks for the language, Italian or English. It applies to the phone, to the icon next to the PC's clock and to the messages. To change it: **Settings → Lingua · Language**. The names you gave your buttons stay as they are.

## What's new in 1.3

- **It works with a Mac too**, and with Android phones of other brands ([instructions for Mac](#on-a-mac)).
- **Buttons by screens.** With more than eight buttons, swipe vertically: the others snap into place, eight at a time. To get the previous list back choose **Continuous** in **Settings → Scrolling**.
- **Add is always there.** After the last button there is a **+** tile: you no longer need to press and hold.
- **Full-screen volume.** Press and hold **Audio** and tap + or -. The screen closes by itself after ten seconds without a touch.
- **Claude Code notifications no longer change the screen.** Its page opens only if you tap the notification.
- **Landscape either way round.** The picture turns by itself if you flip the phone.

## What's new in 1.2

### PC screens on the phone

The phone can show one of the PC's screens in full screen, cursor included. Your touches reach Windows as if they came from a real touchscreen: you can tap, drag and double-tap.

Tap **More** in the bar. Under **PC screens** you will find two kinds of entries:

<p align="center">
  <img src="docs/schermate/altro.png" width="70%" alt="The More sheet: pages at the top, below them the PC screens, with two mirrored monitors and the additional screen">
</p>

| Entry | What you see | When it helps | What you need |
|---|---|---|---|
| **Mirror monitor 1**, **Mirror monitor 2**… | A **copy** of a monitor you already have. What you touch on the phone happens on that monitor | Seeing and controlling the PC from another part of the room | Nothing else |
| **Additional screen** | A **new** screen, on top of your monitors, where you can move windows | Keeping a chat, music or a document in view without using up your monitors | A free program, installed once |

To leave, in both cases, press the phone's **Back** button.

#### Mirroring a monitor

Tap **More**, then **Mirror monitor 1** or **Mirror monitor 2**. There is one entry for each connected monitor: number 1 is the main one in Windows. If you have only one, the entry is called **Mirror monitor**.

#### Setting up the additional screen (only once)

Windows cannot create a screen that does not exist by itself. A free program by other authors does it: [Virtual Display Driver](https://github.com/VirtualDrivers/Virtual-Display-Driver).

1. Open the [download page](https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/latest) and, under **Assets**, download the file that starts with `VirtualDriverControl` and ends with `x64.exe`.
2. Open it and press **Dashboard** in the menu on the left.
3. In the **Display driver lifecycle** box press **Download & install** and answer **Yes** to the administrator prompt. The monitors may flicker for a few seconds.
4. Wait until **Driver online** appears at the top. Keep a single virtual screen, as suggested. You can then close the program.
5. On the phone open **More**: within a few seconds **Additional screen** appears.

> [!WARNING]
> This is a driver, a part of Windows that works with the graphics card. Its instructions warn that, in rare cases, a real monitor may stay black after an update, and ask you to remove it before a major graphics card update. See below for how to do that.

#### Using the additional screen

1. Tap **More**, then **Additional screen**. In a couple of seconds an empty desktop appears on the phone.
2. Bring a window over from the PC. Drag it with the mouse past the right edge of the last monitor, or select it and press `Win+Shift+→` until it reaches the phone.
3. Use it with your fingers or with the PC's mouse.
4. When you are done, press **Back**.

The additional screen exists only while you are looking at it. Two minutes after you close it, it turns off by itself, and any windows left there go back to the other monitors: you do not lose any. If you open it again before then, they are where you left them.

While it is open you can adjust it in Windows **Settings → System → Display**:

- **Position**: it usually appears to the right of the others. Drag its box to where you keep the phone, for example to the left. Pulsantiera remembers it.
- **Text too small**: select its box and set **Scale** to 150%.

#### Removing the additional screen

1. Right-click **Start** and open **Device Manager**.
2. Open **Display adapters**, right-click **Virtual Display Driver** and choose **Uninstall device**.
3. Restart the PC.

If a real monitor stayed black, start Windows in **Safe Mode** and follow the same steps. **Mirror monitor** keeps working without the driver.

#### Good to know

- On the Galaxy S7 it runs at about 30 frames per second, with a delay of 60 to 85 milliseconds.
- Sound stays on the PC.
- Protected movies, such as those on Netflix, look black.
- If two monitors are duplicated in Windows, they count as one.
- With moving images the phone works quite hard: keep it charging if you use this for long.

To remove all these entries from the phone, write this in `config.yaml` (*schermi pc* means "PC screens"):

```yaml
schermi_pc: false
```

### Lighter, better protected app

- **It uses less power.** It only receives the data for the page you are looking at. With the screen off it almost stops, but Claude Code notifications still arrive.
- **It responds sooner.** The click starts as soon as you touch the trackpad, and the page opens in less than half the time.
- **It recovers by itself** if the PC freezes or the page crashes.
- **It limits strangers.** Without the cable it accepts connections only over Wi-Fi and in limited numbers, and those from your PC come first.
- **It does not learn what you type.** The Android keyboard is asked not to remember the text.

### Guides and common questions in the app

Tap **More**, then **Guide** at the top. You will find step-by-step guides, with a button that takes you to the right page, and answers to the most common problems. They also open from **Settings**.

<p align="center">
  <img src="docs/schermate/guida.png" width="70%" alt="The guide on the phone: Guides and Common questions at the top, the list of guides below">
</p>

When the PC is off or does not answer, the phone shows “Waiting for the PC”: there you will find the **Not connecting?** button, with the checks to make.

### Building the app yourself

You do not have to: it is only needed if you want to change it. You need **JDK 17** and **Android SDK 34**, set in the `ANDROID_HOME` variable. With the cable connected, from the `android` folder:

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
  D --> E["Windows<br>or macOS"]
```

- **No open ports on the PC.** The program listens only on `127.0.0.1`. It is always the PC that calls the phone.
- **The key only travels over the cable.** 256 random bits, stored on the phone in the Android keystore. Pairing is impossible without the cable and authorized debugging.
- **Traffic is encrypted and verified** in both directions, with different keys for each connection. Anyone on the same network cannot read it, change it or pretend to be the phone.
- **Other apps on the phone are kept out**, because they do not have the page's pass.
- **For buttons, the phone only sends the name**, never a command. Every new button is checked by the PC. Mouse, keyboard and PC screens send movements, keys and touches.
- **No data leaves your home.** The PC uses the Internet only to download, once, the icons of the websites you add.

Good to know:

- Pulsantiera also works while the phone is locked: **whoever is holding it can use the PC**. Do not carry it around while connected.
- When you open a PC screen, anyone looking at the phone sees **everything on that screen**. If you do not need this, turn it off with `schermi_pc: false`.
- USB debugging stays on. Authorize only your own computers.
- Keep the folder somewhere only your own programs can write to, for example in `C:\`: what it contains starts along with Windows.
- `wifi.json`, `claude.json`, `schermo.json` and `config.yaml` are personal. Git ignores them: do not share them.

## 🩹 Troubleshooting

You can also find these on the [website](https://capp8.github.io/pulsantiera-s7/en/#faq), and on the phone, in **More → Guide**.

| What you see | What to do |
|---|---|
| “Waiting for the PC…” | Check that the icon is there next to the clock, then unplug the cable and plug it back in |
| “install the app” in the program | The app is missing or outdated: repeat step 3 |
| `unauthorized` in `adb devices` | Accept the question on the phone's screen |
| It does not connect over Wi-Fi | Connect the cable for thirty seconds: the phone's address may have changed |
| “A protected window is in front on the PC” | A program started as administrator, or one that puts itself on top of everything: while it is there, Windows does not accept simulated clicks and keys. Close it with the PC's mouse. The Nielsen Online popup is bypassed automatically; if you have a Windows scheduled task that closes it, put its name in `config.yaml` with `chiudi_popup: TaskName` (“close popup”): it runs only when you use the phone or the PC |
| On a Mac, clicks and keys that do nothing | Grant the **Accessibility** permission ([how to](#on-a-mac)) and restart Pulsantiera |
| On Windows, shortcuts that do nothing | Start it with `uv run --isolated`: on some drives Windows reduces the program's privileges |
| The PC screens are not in **More** | You need app 1.2 or later: follow [Updating](#updating). If you already have it, check that `config.yaml` does not contain `schermi_pc: false` |
| **More** shows **Mirror monitor** but not **Additional screen** | It must be [set up once](#setting-up-the-additional-screen-only-once). If you already did, open Virtual Driver Control and check that **Driver online** is shown at the top |
| One of your monitors is missing | Press `Win+P` and choose **Extend** |
| I cannot find a window that was on the additional screen | Wait two minutes after closing it: the window returns to another monitor by itself |
| Installing the driver mentions `VCRUNTIME140.dll` | Install **Visual C++ Redistributable** from the Microsoft website, then try again |
| “The PC screens have changed” | A monitor was moved, disconnected or resized: open the screen again from **More** |
| “The PC cannot turn on the additional screen” | Open Virtual Driver Control and check that **Driver online** is shown at the top |
| A Netflix movie looks black | It is the copy protection of streaming video: the phone cannot show it |
| “The PC cannot send the screen” | Unlock the PC and open the screen again |
| You want to leave the app | **Back** button → **Android home screen** or **Android settings** |

The automatic start log is in `registro.log`.

### Uninstalling

```powershell
powershell -ExecutionPolicy Bypass -File .\avvio_automatico.ps1 -Togli
```

If you allowed it to turn the screen off, look for **Device administrators** in the phone's Settings and disable **Pulsantiera**. Then:

```powershell
adb uninstall it.pulsantiera.s7
```

Finally, delete the `C:\Pulsantiera` folder. On a Mac the first command is `./avvio_automatico.sh --togli` and the folder is `~/Pulsantiera`. If you had set up the additional screen, [remove its driver too](#removing-the-additional-screen).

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
| `pulsantiera/` | The PC program, in Python (FastAPI, WebSocket). `piattaforma.py` chooses between the Windows part and the Mac one, in the `*_mac.py` files |
| `pulsantiera/pagina/` | The interface in HTML, CSS and JavaScript, with no framework |
| `app/` | The phone app, already built |
| `android/` | The app's Kotlin source: full screen, encrypted bridge, PC screens, turning the screen on and off |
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
