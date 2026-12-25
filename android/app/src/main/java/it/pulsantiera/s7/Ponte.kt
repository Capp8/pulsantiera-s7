package it.pulsantiera.s7

import android.content.Context
import android.net.LocalServerSocket
import android.net.LocalSocket
import android.os.PowerManager
import android.os.SystemClock
import java.io.DataInputStream
import java.io.IOException
import java.io.InputStream
import java.io.OutputStream
import java.net.InetAddress
import java.net.NetworkInterface
import java.net.ServerSocket
import java.net.Socket
import java.security.MessageDigest
import java.util.concurrent.LinkedBlockingDeque
import java.util.concurrent.Semaphore
import java.util.concurrent.TimeUnit
import kotlin.concurrent.thread

private const val SVEGLIA = 1
private const val PRONTO = 2
private const val UTENTE_SHELL = 2000
private const val PORTA_WIFI = 8766
private const val CAVO = "cavo"
private const val MASSIMO_CANALI = 24
private const val MASSIMO_PER_INDIRIZZO = 8
private const val MASSIMA_TESTA = 32 * 1024
private const val PAZIENZA_MS = 2_000 // un PC che tace così a lungo non c'è
private const val SILENZIO_MS = 15_000L // tre controlli saltati: il PC se n'era andato

/**
 * Porta le richieste della pagina (127.0.0.1:[porta]) al PC, cifrate, dentro i canali che il PC
 * tiene aperti: con il cavo attraverso `adb forward`, senza cavo dalla rete di casa.
 * Vedi tunnel.py sul PC.
 *
 * Svegliare un canale impegna il portachiavi di Android per un decimo di secondo, e più canali
 * insieme fanno la fila: conviene aprirne pochi e tenerli.
 */
class Ponte(contesto: Context, private val porta: Int) {

    /** Cookie che distingue la nostra pagina dalle altre app del telefono. Nuovo a ogni avvio. */
    val lasciapassare = "pulsantiera=" + (Cifra.casuale() + Cifra.casuale()).joinToString("") { "%02x".format(it) }

    /** Come il PC chiama sé stesso: lo pretende uguale in ogni richiesta. */
    val indirizzo = "127.0.0.1:$porta"

    private val sveglia = contesto.getSystemService(PowerManager::class.java)
        .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "pulsantiera:pc").apply { setReferenceCounted(false) }

    /** Un canale aperto dal PC, o da chi si finge tale: finché non si sveglia non si sa. */
    class Canale(
        val da: String, val entrata: InputStream, val uscita: OutputStream,
        val pazienza: (Int) -> Unit, private val chiusura: () -> Unit,
    ) {
        fun chiudi() = try {
            chiusura()
        } catch (_: IOException) {
        }
    }

    /** Un canale riconosciuto: qui si legge e si scrive in chiaro, sulla linea passa solo cifrato. */
    class Flusso(val canale: Canale, private val andata: Cifra.Verso, private val ritorno: Cifra.Verso) {
        fun scrivi(dati: ByteArray, quanti: Int = dati.size) = andata.scrivi(canale.uscita, dati, quanti)
        fun leggi(): ByteArray = ritorno.leggi(canale.entrata)
        fun chiudi() = canale.chiudi()
    }

    private val canali = LinkedBlockingDeque<Canale>()
    private val campanello = Semaphore(0)

    @Volatile private var paginaAperta = false // la porta della pagina è nostra e non di un'altra app
    @Volatile private var fidato = CAVO // da dove è arrivato l'ultimo canale con la chiave giusta
    @Volatile private var ultimoVivo = -SILENZIO_MS
    private var ultimaSveglia = -SILENZIO_MS
    private var controllo: Flusso? = null

    fun avvia() {
        servizio("ponte-cavo") {
            // Su Android 8 LocalServerSocket non è Closeable: niente use {}.
            val attesa = LocalServerSocket("pulsantiera")
            try {
                while (true) {
                    val presa = attesa.accept()
                    // Solo adb (utente shell o root) può presentarsi come PC, non altre app.
                    val utente = presa.peerCredentials.uid
                    if (utente == UTENTE_SHELL || utente == 0) tieni(canale(presa)) else presa.close()
                }
            } finally {
                attesa.close()
            }
        }
        servizio("ponte-rete") {
            // Chiunque sia in rete può bussare, ma senza la chiave il canale si scarta.
            ServerSocket(PORTA_WIFI).use { attesa ->
                while (true) {
                    val presa = attesa.accept()
                    if (dalWifi(presa)) accogli(presa) else presa.close()
                }
            }
        }
        servizio("ponte-pagina") {
            ServerSocket(porta, 50, InetAddress.getByName("127.0.0.1")).use { attesa ->
                paginaAperta = true
                try {
                    while (true) {
                        val pagina = attesa.accept()
                        thread(name = "ponte-andata", isDaemon = true) { collega(pagina) }
                    }
                } finally {
                    paginaAperta = false
                }
            }
        }
    }

    private fun servizio(nome: String, lavoro: () -> Unit) = thread(name = nome, isDaemon = true) {
        while (true) {
            try {
                lavoro()
            } catch (_: IOException) {
                Thread.sleep(1_000) // indirizzo ancora occupato: si riprova
            }
        }
    }

    /** Dalla rete cellulare non deve bussare nessuno: il PC è sempre sul Wi-Fi. */
    private fun dalWifi(presa: Socket) =
        NetworkInterface.getByInetAddress(presa.localAddress)?.name?.startsWith("wlan") == true

    private fun accogli(presa: Socket) {
        presa.keepAlive = true
        presa.tcpNoDelay = true
        // Se il PC è appena tornato serve il tempo di accendere lo schermo. Mentre è già collegato
        // no: ogni canale nuovo impedirebbe al telefono di dormire.
        val ora = SystemClock.elapsedRealtime()
        if (ora - ultimoVivo > SILENZIO_MS && ora - ultimaSveglia > SILENZIO_MS) {
            ultimaSveglia = ora
            sveglia.acquire(10_000)
        }
        tieni(
            Canale(
                presa.inetAddress.hostAddress.orEmpty(), presa.getInputStream(), presa.getOutputStream(),
                { presa.soTimeout = it }, { presa.close() },
            ),
        )
    }

    private fun canale(presa: LocalSocket) =
        Canale(CAVO, presa.inputStream, presa.outputStream, { presa.soTimeout = it }) {
            // shutdown sblocca chi sta leggendo; close da solo, sui LocalSocket, no.
            try {
                presa.shutdownInput()
                presa.shutdownOutput()
            } catch (_: IOException) {
            }
            presa.close()
        }

    /**
     * I più recenti si usano per primi; se sono troppi si buttano i più vecchi. Il limite per
     * indirizzo evita che un altro apparecchio in rete, bussando di continuo, spinga fuori il PC.
     */
    @Synchronized private fun tieni(nuovo: Canale) {
        canali.putLast(nuovo)
        butta(canali.filter { it.da == nuovo.da }.dropLast(MASSIMO_PER_INDIRIZZO))
        butta(canali.sortedBy { it.da == fidato }.take(maxOf(0, canali.size - MASSIMO_CANALI)))
        if (SystemClock.elapsedRealtime() - ultimoVivo > SILENZIO_MS) suona()
    }

    private fun butta(quali: List<Canale>) = quali.forEach { if (canali.remove(it)) it.chiudi() }

    // --- Il PC c'è? ---

    /** Fa ripetere subito il controllo a chi sta aspettando. */
    fun suona() = campanello.release()

    /** Aspetta fino al prossimo controllo, o finché succede qualcosa: un canale che cade o arriva. */
    fun aspetta(ms: Long) {
        campanello.tryAcquire(ms, TimeUnit.MILLISECONDS)
        campanello.drainPermits()
    }

    /** Vero se il PC risponde. Usa sempre lo stesso canale, che resta aperto. */
    @Synchronized fun vivo(): Boolean {
        if (!paginaAperta) return false
        repeat(2) { // il canale di prima può essere caduto: allora se ne prova uno nuovo
            val aperto = controllo ?: apri() ?: return false
            controllo = aperto
            val inizio = SystemClock.elapsedRealtime()
            try {
                aperto.canale.pazienza(PAZIENZA_MS)
                aperto.scrivi("GET /vivo HTTP/1.1\r\nHost: $indirizzo\r\n\r\n".toByteArray())
                var risposta = ""
                while ("\r\n\r\n" !in risposta) risposta += String(aperto.leggi())
                if (!risposta.startsWith("HTTP/1.1 204")) return false
                ultimoVivo = SystemClock.elapsedRealtime()
                return true
            } catch (_: IOException) {
                aperto.chiudi()
                controllo = null
                if (SystemClock.elapsedRealtime() - inizio >= PAZIENZA_MS) return false // non è caduto: tace
            }
        }
        return false
    }

    // --- Dalla pagina al PC ---

    private fun collega(pagina: Socket) {
        try {
            pagina.tcpNoDelay = true
            pagina.soTimeout = 10_000
            val inizio = leggiInizio(pagina.getInputStream())
            if (inizio == null || !autorizzata(inizio)) {
                pagina.getOutputStream()
                    .write("HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".toByteArray())
                pagina.close()
                return
            }
            pagina.soTimeout = 0
            val pc = apri() ?: return pagina.close()
            thread(name = "ponte-ritorno", isDaemon = true) {
                finche(pagina, pc) { pagina.getOutputStream().write(pc.leggi()) }
            }
            val dati = ByteArray(MASSIMA_TESTA)
            var primo: ByteArray? = inizio
            finche(pagina, pc) {
                primo?.let {
                    primo = null
                    pc.scrivi(it)
                }
                val quanti = pagina.getInputStream().read(dati)
                if (quanti < 0) throw IOException("pagina chiusa")
                pc.scrivi(dati, quanti)
            }
        } catch (_: IOException) {
            pagina.close()
        }
    }

    /** Ripete finché uno dei due lati chiude, poi chiude entrambi. */
    private fun finche(pagina: Socket, pc: Flusso, passo: () -> Unit) {
        try {
            while (true) passo()
        } catch (_: IOException) {
        }
        try {
            pagina.close()
        } catch (_: IOException) {
        }
        pc.chiudi()
        suona() // forse è caduto perché il PC non c'è più: meglio saperlo subito
    }

    /** L'inizio della richiesta HTTP, almeno fino alla riga vuota che chiude le intestazioni. */
    private fun leggiInizio(da: InputStream): ByteArray? {
        val dati = ByteArray(MASSIMA_TESTA)
        var letti = 0
        while (letti < dati.size) {
            val altri = da.read(dati, letti, dati.size - letti)
            if (altri < 0) return null
            letti += altri
            if ("\r\n\r\n" in String(dati, 0, letti, Charsets.ISO_8859_1)) return dati.copyOf(letti)
        }
        return null
    }

    private fun autorizzata(inizio: ByteArray): Boolean = String(inizio, Charsets.ISO_8859_1)
        .substringBefore("\r\n\r\n").split("\r\n")
        .filter { it.startsWith("cookie:", ignoreCase = true) }
        .flatMap { it.substringAfter(':').split(';') }
        .any { MessageDigest.isEqual(it.trim().toByteArray(), lasciapassare.toByteArray()) }

    /**
     * Un canale vivo e con la chiave giusta: gli altri non rispondono come devono e si scartano.
     * Non oltre un paio di secondi: se il PC è bloccato tacciono tutti.
     */
    fun apri(): Flusso? {
        val fine = SystemClock.elapsedRealtime() + PAZIENZA_MS
        while (SystemClock.elapsedRealtime() < fine) {
            // Prima quelli che arrivano da dove il PC si è già fatto riconoscere.
            val canale = canali.descendingIterator().asSequence().firstOrNull { it.da == fidato }?.takeIf(canali::remove)
                ?: canali.pollLast(1, TimeUnit.SECONDS) ?: return null
            try {
                canale.pazienza(1_500)
                val mio = Cifra.casuale()
                canale.uscita.write(byteArrayOf(SVEGLIA.toByte()) + mio)
                if (canale.entrata.read() == PRONTO) {
                    val suo = ByteArray(Cifra.CASUALE)
                    DataInputStream(canale.entrata).readFully(suo)
                    val versi = Cifra.versi(mio, suo)
                    if (versi != null) {
                        val flusso = Flusso(canale, versi.first, versi.second)
                        flusso.leggi() // il primo pezzo prova che è il nostro PC
                        canale.pazienza(0)
                        fidato = canale.da
                        return flusso
                    }
                }
            } catch (_: IOException) {
            }
            canale.chiudi()
        }
        return null
    }
}
