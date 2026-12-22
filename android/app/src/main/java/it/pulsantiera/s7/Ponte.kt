package it.pulsantiera.s7

import android.content.Context
import android.net.LocalServerSocket
import android.net.LocalSocket
import android.os.PowerManager
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.io.InputStream
import java.io.OutputStream
import java.net.InetAddress
import java.net.ServerSocket
import java.net.Socket
import java.security.MessageDigest
import java.util.concurrent.LinkedBlockingDeque
import java.util.concurrent.TimeUnit
import kotlin.concurrent.thread

private const val SVEGLIA = 1
private const val PRONTO = 2
private const val UTENTE_SHELL = 2000
private const val PORTA_WIFI = 8766
private const val MASSIMO_CANALI = 24
private const val MASSIMA_TESTA = 32 * 1024

/**
 * Porta le richieste della pagina (127.0.0.1:[porta]) al PC, cifrate, dentro i canali che il PC
 * tiene aperti: con il cavo attraverso `adb forward`, senza cavo dalla rete di casa.
 * Vedi tunnel.py sul PC.
 */
class Ponte(contesto: Context, private val porta: Int) {

    /** Cookie che distingue la nostra pagina dalle altre app del telefono. Nuovo a ogni avvio. */
    val lasciapassare = "pulsantiera=" + (Cifra.casuale() + Cifra.casuale()).joinToString("") { "%02x".format(it) }

    private val sveglia = contesto.getSystemService(PowerManager::class.java)
        .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "pulsantiera:pc").apply { setReferenceCounted(false) }

    private class Canale(
        val entrata: InputStream, val uscita: OutputStream, val pazienza: (Int) -> Unit, val chiudi: () -> Unit,
    )

    /** Un canale riconosciuto: scrive e legge solo pezzi cifrati. */
    private class Sicuro(val canale: Canale, val andata: Cifra.Verso, val ritorno: Cifra.Verso)

    private val canali = LinkedBlockingDeque<Canale>()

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
                    presa.keepAlive = true
                    presa.tcpNoDelay = true
                    sveglia.acquire(10_000) // il PC è tornato: il tempo di accendere lo schermo
                    tieni(Canale(presa.getInputStream(), presa.getOutputStream(), { presa.soTimeout = it }) { presa.close() })
                }
            }
        }
        servizio("ponte-pagina") {
            ServerSocket(porta, 50, InetAddress.getByName("127.0.0.1")).use { attesa ->
                while (true) {
                    val pagina = attesa.accept()
                    thread(isDaemon = true) { collega(pagina) }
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

    private fun canale(presa: LocalSocket) = Canale(presa.inputStream, presa.outputStream, { presa.soTimeout = it }) {
        // shutdown sblocca chi sta leggendo; close da solo, sui LocalSocket, no.
        try {
            presa.shutdownInput()
            presa.shutdownOutput()
        } catch (_: IOException) {
        }
        presa.close()
    }

    /** I più recenti si usano per primi; se sono troppi si buttano i più vecchi. */
    private fun tieni(nuovo: Canale) {
        canali.putLast(nuovo)
        while (canali.size > MASSIMO_CANALI) canali.pollFirst()?.let(::chiudi)
    }

    private fun collega(pagina: Socket) {
        try {
            pagina.tcpNoDelay = true
            pagina.soTimeout = 10_000
            val testa = leggiTesta(pagina.getInputStream())
            if (testa == null || !autorizzata(testa)) {
                pagina.getOutputStream()
                    .write("HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".toByteArray())
                pagina.close()
                return
            }
            pagina.soTimeout = 0
            val pc = svegliaCanale() ?: return pagina.close()
            thread(isDaemon = true) {
                finche(pagina, pc) { pagina.getOutputStream().write(pc.ritorno.leggi(pc.canale.entrata)) }
            }
            val dati = ByteArray(32 * 1024)
            var primo: ByteArray? = testa
            finche(pagina, pc) {
                val inizio = primo
                if (inizio != null) {
                    pc.andata.scrivi(pc.canale.uscita, inizio)
                    primo = null
                } else {
                    val quanti = pagina.getInputStream().read(dati)
                    if (quanti < 0) throw IOException("pagina chiusa")
                    pc.andata.scrivi(pc.canale.uscita, dati, quanti)
                }
            }
        } catch (_: IOException) {
            pagina.close()
        }
    }

    /** Ripete finché uno dei due lati chiude, poi chiude entrambi. */
    private fun finche(pagina: Socket, pc: Sicuro, passo: () -> Unit) {
        try {
            while (true) passo()
        } catch (_: IOException) {
        }
        try {
            pagina.close()
        } catch (_: IOException) {
        }
        chiudi(pc.canale)
    }

    /** Le prime righe della richiesta HTTP, fino alla riga vuota. */
    private fun leggiTesta(da: InputStream): ByteArray? {
        val letti = ByteArrayOutputStream()
        var fine = 0 // quanti caratteri di \r\n\r\n si sono già visti
        while (fine < 4) {
            val c = da.read()
            if (c < 0 || letti.size() >= MASSIMA_TESTA) return null
            letti.write(c)
            fine = if (c == (if (fine % 2 == 0) 13 else 10)) fine + 1 else if (c == 13) 1 else 0
        }
        return letti.toByteArray()
    }

    private fun autorizzata(testa: ByteArray): Boolean = String(testa, Charsets.ISO_8859_1).split("\r\n")
        .filter { it.startsWith("cookie:", ignoreCase = true) }
        .flatMap { it.substringAfter(':').split(';') }
        .any { MessageDigest.isEqual(it.trim().toByteArray(), lasciapassare.toByteArray()) }

    /** Un canale vivo e con la chiave giusta: gli altri non rispondono come devono e si scartano. */
    private fun svegliaCanale(): Sicuro? {
        while (true) {
            val canale = canali.pollLast(1, TimeUnit.SECONDS) ?: return null
            try {
                canale.pazienza(1_500)
                val mio = Cifra.casuale()
                canale.uscita.write(byteArrayOf(SVEGLIA.toByte()) + mio)
                if (canale.entrata.read() == PRONTO) {
                    val suo = ByteArray(Cifra.CASUALE)
                    java.io.DataInputStream(canale.entrata).readFully(suo)
                    val versi = Cifra.versi(mio, suo)
                    if (versi != null) {
                        versi.second.leggi(canale.entrata) // il primo pezzo prova che è il nostro PC
                        canale.pazienza(0)
                        return Sicuro(canale, versi.first, versi.second)
                    }
                }
            } catch (_: IOException) {
            }
            chiudi(canale)
        }
    }

    private fun chiudi(canale: Canale) = try {
        canale.chiudi()
    } catch (_: IOException) {
    }
}
