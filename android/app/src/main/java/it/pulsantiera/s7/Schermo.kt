package it.pulsantiera.s7

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Color
import android.media.MediaCodec
import android.media.MediaFormat
import android.util.Base64
import android.view.MotionEvent
import android.view.Surface
import android.view.SurfaceHolder
import android.view.SurfaceView
import android.widget.FrameLayout
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.DataInputStream
import java.io.IOException
import java.io.InputStream
import java.nio.ByteBuffer
import java.util.concurrent.LinkedBlockingQueue
import kotlin.concurrent.thread

private const val TESTO = 1
private const val BINARIO = 2
private const val CHIUDI = 8
private const val PING = 9
private const val PONG = 10
private const val MASSIMO_MESSAGGIO = 4 * 1024 * 1024
private const val SCALA = 65535 // la stessa è in tocco.py
private val NESSUNA_MASCHERA = ByteArray(4)
private const val ATTESA_US = 200_000L // se c'è un fotogramma arriva subito: è solo il limite dell'attesa

/**
 * Un monitor del PC a tutto schermo: mostra il video e rimanda i tocchi.
 * Parla con schermo.py attraverso un WebSocket, in un canale tutto suo del [Ponte].
 */
@SuppressLint("ViewConstructor", "ClickableViewAccessibility")
class Schermo(
    contesto: Context,
    private val ponte: Ponte,
    private val token: String,
    private val quale: Int,
    private val finito: (String?) -> Unit,
) : FrameLayout(contesto), SurfaceHolder.Callback {

    private val video = SurfaceView(contesto)
    private var larghezza = 16
    private var altezza = 9
    private var collegamento: Collegamento? = null

    init {
        setBackgroundColor(Color.BLACK)
        addView(video)
        video.holder.addCallback(this)
        video.setOnTouchListener { _, evento ->
            tocca(evento)
            true
        }
    }

    override fun surfaceCreated(holder: SurfaceHolder) {
        collegamento = Collegamento(holder.surface).also { it.avvia() }
    }

    override fun surfaceChanged(holder: SurfaceHolder, formato: Int, larga: Int, alta: Int) {}

    override fun surfaceDestroyed(holder: SurfaceHolder) = chiudi()

    fun chiudi() {
        collegamento?.chiudi()
        collegamento = null
    }

    // Il video tiene le proporzioni del monitor, con le bande nere dove avanza spazio.
    override fun onLayout(cambiato: Boolean, sinistra: Int, sopra: Int, destra: Int, sotto: Int) {
        val largo = destra - sinistra
        val alto = sotto - sopra
        var w = largo
        var h = largo * altezza / larghezza
        if (h > alto) {
            h = alto
            w = alto * larghezza / altezza
        }
        video.layout((largo - w) / 2, (alto - h) / 2, (largo + w) / 2, (alto + h) / 2)
    }

    private fun tocca(e: MotionEvent) {
        val fase = when (e.actionMasked) {
            MotionEvent.ACTION_DOWN, MotionEvent.ACTION_POINTER_DOWN -> 0
            MotionEvent.ACTION_MOVE -> 1
            MotionEvent.ACTION_UP, MotionEvent.ACTION_POINTER_UP -> 2
            MotionEvent.ACTION_CANCEL -> 3
            else -> return
        }
        val quali = if (fase == 1 || fase == 3) 0 until e.pointerCount else e.actionIndex..e.actionIndex
        val dita = quali.joinToString(",") { i ->
            val x = (e.getX(i) / video.width * SCALA).toInt().coerceIn(0, SCALA)
            val y = (e.getY(i) / video.height * SCALA).toInt().coerceIn(0, SCALA)
            "[${e.getPointerId(i)},$fase,$x,$y]"
        }
        collegamento?.manda(TESTO, """{"tocchi":[$dita]}""".toByteArray())
    }

    private inner class Collegamento(private val superficie: Surface) {
        @Volatile private var pc: Ponte.Flusso? = null
        private val uscenti = LinkedBlockingQueue<Pair<Int, ByteArray>>()
        @Volatile private var chiuso = false
        private var decodificatore: MediaCodec? = null
        private var mostra: Thread? = null
        private var motivo: String? = null

        fun manda(tipo: Int, dati: ByteArray) = uscenti.put(tipo to dati)

        fun chiudi() {
            chiuso = true
            manda(CHIUDI, ByteArray(0)) // sveglia chi scrive
            pc?.chiudi()
        }

        fun avvia() = thread(name = "schermo-video", isDaemon = true) {
            try {
                leggi()
            } catch (errore: Exception) { // rete caduta o decodificatore in errore
                if (motivo == null) motivo = "Il collegamento con lo schermo del PC si è interrotto"
            } finally {
                val perScelta = chiuso
                chiuso = true
                mostra?.join()
                decodificatore?.release()
                pc?.chiudi()
                manda(CHIUDI, ByteArray(0))
                if (!perScelta) post { finito(motivo) }
            }
        }

        private fun leggi() {
            val flusso = ponte.apri() ?: throw IOException("il PC non risponde")
            pc = flusso
            if (chiuso) return
            val chiave = Base64.encodeToString(Cifra.casuale(), Base64.NO_WRAP)
            flusso.scrivi(
                ("GET /schermo?quale=$quale HTTP/1.1\r\nHost: ${ponte.indirizzo}\r\nOrigin: http://${ponte.indirizzo}\r\n" +
                    "Upgrade: websocket\r\nConnection: Upgrade\r\n" +
                    "Sec-WebSocket-Version: 13\r\nSec-WebSocket-Key: $chiave\r\n" +
                    "Sec-WebSocket-Protocol: pulsantiera, $token\r\n\r\n").toByteArray(),
            )
            val entrata = DataInputStream(Entrata(flusso))
            val testa = StringBuilder()
            while (!testa.endsWith("\r\n\r\n")) {
                testa.append(entrata.readUnsignedByte().toChar())
                if (testa.length > 8_192) throw IOException("risposta troppo lunga")
            }
            if (!testa.startsWith("HTTP/1.1 101")) throw IOException("il PC ha rifiutato")
            thread(name = "schermo-scrivi", isDaemon = true) { scrivi(flusso) }

            while (!chiuso) {
                val primo = entrata.readUnsignedByte()
                val secondo = entrata.readUnsignedByte()
                var quanti = (secondo and 0x7F).toLong()
                if (quanti == 126L) quanti = entrata.readUnsignedShort().toLong()
                else if (quanti == 127L) quanti = entrata.readLong()
                // Il server non spezza i messaggi e non li maschera.
                if (primo and 0x80 == 0 || secondo and 0x80 != 0 || quanti < 0 || quanti > MASSIMO_MESSAGGIO) {
                    throw IOException("messaggio inatteso")
                }
                val dati = ByteArray(quanti.toInt())
                entrata.readFully(dati)
                when (primo and 0x0F) {
                    TESTO -> istruzioni(JSONObject(String(dati)))
                    BINARIO -> decodifica(dati)
                    PING -> manda(PONG, dati)
                    CHIUDI -> return
                }
            }
        }

        private fun istruzioni(messaggio: JSONObject) {
            messaggio.optString("avviso").takeIf { it.isNotEmpty() }?.let { motivo = it }
            val misura = messaggio.optJSONArray("schermo") ?: return
            val w = misura.getInt(0)
            val h = misura.getInt(1)
            post {
                larghezza = w
                altezza = h
                requestLayout()
            }
            val codec = MediaCodec.createDecoderByType(MediaFormat.MIMETYPE_VIDEO_AVC)
            codec.configure(MediaFormat.createVideoFormat(MediaFormat.MIMETYPE_VIDEO_AVC, w, h), superficie, null, 0)
            codec.start()
            decodificatore = codec
            mostra = thread(name = "schermo-mostra", isDaemon = true) { mostra(codec) }
        }

        private fun decodifica(dati: ByteArray) {
            val codec = decodificatore ?: return
            val numero = ByteBuffer.wrap(dati, 0, 4).int
            while (!chiuso) {
                val posto = codec.dequeueInputBuffer(ATTESA_US)
                if (posto < 0) continue
                codec.getInputBuffer(posto)!!.apply {
                    clear()
                    put(dati, 4, dati.size - 4)
                }
                codec.queueInputBuffer(posto, 0, dati.size - 4, numero.toLong(), 0)
                manda(TESTO, """{"preso":$numero}""".toByteArray())
                return
            }
        }

        private fun mostra(codec: MediaCodec) {
            val info = MediaCodec.BufferInfo()
            try {
                while (!chiuso) {
                    val posto = codec.dequeueOutputBuffer(info, ATTESA_US)
                    if (posto < 0) continue
                    codec.releaseOutputBuffer(posto, true)
                    manda(TESTO, """{"visto":${info.presentationTimeUs}}""".toByteArray())
                }
            } catch (_: IllegalStateException) { // lo schermo è sparito sotto i piedi
                pc?.chiudi()
            }
        }

        private fun scrivi(flusso: Ponte.Flusso) {
            try {
                val insieme = ArrayList<Pair<Int, ByteArray>>()
                val pezzo = ByteArrayOutputStream()
                while (true) {
                    // Ciò che si è accumulato parte in un colpo solo.
                    insieme.add(uscenti.take())
                    uscenti.drainTo(insieme, 50)
                    if (chiuso) return
                    for ((tipo, dati) in insieme) {
                        pezzo.write(0x80 or tipo)
                        if (dati.size < 126) {
                            pezzo.write(0x80 or dati.size)
                        } else {
                            pezzo.write(0x80 or 126)
                            pezzo.write(dati.size shr 8)
                            pezzo.write(dati.size and 0xFF)
                        }
                        // La maschera è obbligatoria ma può essere zero: a nascondere pensa la cifratura.
                        pezzo.write(NESSUNA_MASCHERA)
                        pezzo.write(dati)
                    }
                    flusso.scrivi(pezzo.toByteArray())
                    insieme.clear()
                    pezzo.reset()
                }
            } catch (_: IOException) {
                flusso.chiudi()
            }
        }
    }

    /** I pezzi che arrivano dal PC, uno dopo l'altro, come se fossero un unico flusso di byte. */
    private class Entrata(private val flusso: Ponte.Flusso) : InputStream() {
        private var pezzo = ByteArray(0)
        private var letti = 0

        override fun read(): Int {
            while (letti == pezzo.size) ricarica()
            return pezzo[letti++].toInt() and 0xFF
        }

        override fun read(dati: ByteArray, da: Int, quanti: Int): Int {
            if (quanti == 0) return 0
            while (letti == pezzo.size) ricarica()
            val presi = minOf(quanti, pezzo.size - letti)
            pezzo.copyInto(dati, da, letti, letti + presi)
            letti += presi
            return presi
        }

        private fun ricarica() {
            pezzo = flusso.leggi()
            letti = 0
        }
    }
}
