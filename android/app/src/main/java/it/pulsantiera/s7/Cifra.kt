package it.pulsantiera.s7

import android.security.keystore.KeyProperties
import android.security.keystore.KeyProtection
import java.io.DataInputStream
import java.io.IOException
import java.io.InputStream
import java.io.OutputStream
import java.nio.ByteBuffer
import java.security.GeneralSecurityException
import java.security.KeyStore
import java.security.SecureRandom
import javax.crypto.Cipher
import javax.crypto.Mac
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.SecretKeySpec

/**
 * Cifratura fra telefono e PC: AES-256-GCM con la chiave ricevuta attraverso il cavo.
 * Stesso formato di cifra.py. La chiave sta nel portachiavi di Android, da cui non si può leggere.
 */
object Cifra {

    const val CASUALE = 16
    private const val PEZZO = 65_536
    private const val SIGILLO = 16
    private const val NOME = "pc"
    private const val FIRMA = "HmacSHA256"

    private val portachiavi by lazy { KeyStore.getInstance("AndroidKeyStore").apply { load(null) } }

    // Solo il riferimento alla chiave: chiederlo ogni volta al portachiavi è lento.
    @Volatile private var segreto: SecretKey? = null

    fun salva(chiave: ByteArray) {
        portachiavi.setEntry(
            NOME,
            KeyStore.SecretKeyEntry(SecretKeySpec(chiave, FIRMA)),
            KeyProtection.Builder(KeyProperties.PURPOSE_SIGN).build(),
        )
        segreto = null
    }

    private val sorte = SecureRandom()

    fun casuale() = ByteArray(CASUALE).also { sorte.nextBytes(it) }

    /** (verso il PC, dal PC) per un canale, o null se il telefono non è ancora abbinato. */
    fun versi(mio: ByteArray, suo: ByteArray): Pair<Verso, Verso>? {
        val chiaveComune = segreto ?: portachiavi.getKey(NOME, null) as? SecretKey ?: return null
        segreto = chiaveComune
        val firma = Mac.getInstance(FIRMA).apply { init(chiaveComune) }
        fun chiave(nome: String) = firma.doFinal(nome.toByteArray() + mio + suo)
        return Verso(chiave("telefono")) to Verso(chiave("pc"))
    }

    /** Una direzione del canale: ogni pezzo ha il suo numero, quindi l'ordine non si altera. */
    class Verso(chiave: ByteArray) {
        private val aes = SecretKeySpec(chiave, "AES")
        private val cifra = Cipher.getInstance("AES/GCM/NoPadding")
        private var numero = 0L

        private fun prepara(modo: Int) {
            val nonce = ByteBuffer.allocate(12).putInt(0).putLong(++numero).array()
            cifra.init(modo, aes, GCMParameterSpec(SIGILLO * 8, nonce))
        }

        fun scrivi(a: OutputStream, dati: ByteArray, quanti: Int = dati.size) {
            prepara(Cipher.ENCRYPT_MODE)
            val cifrati = cifra.doFinal(dati, 0, quanti)
            a.write(ByteBuffer.allocate(4 + cifrati.size).putInt(cifrati.size).put(cifrati).array())
        }

        fun leggi(da: InputStream): ByteArray {
            val lettore = DataInputStream(da)
            val quanti = lettore.readInt()
            if (quanti !in SIGILLO..PEZZO + SIGILLO) throw IOException("pezzo di misura sbagliata")
            val cifrati = ByteArray(quanti).also { lettore.readFully(it) }
            prepara(Cipher.DECRYPT_MODE)
            try {
                return cifra.doFinal(cifrati)
            } catch (_: GeneralSecurityException) {
                throw IOException("chiave diversa o dati alterati")
            }
        }
    }
}
