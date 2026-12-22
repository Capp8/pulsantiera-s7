package it.pulsantiera.s7

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/** Riceve la chiave dal PC. Nel manifest solo adb, cioè il PC sul cavo, può chiamarlo. */
class Abbinamento : BroadcastReceiver() {
    override fun onReceive(contesto: Context, messaggio: Intent) {
        val testo = messaggio.getStringExtra("chiave") ?: return
        if (!Regex("[0-9a-f]{64}").matches(testo)) return
        Cifra.salva(testo.chunked(2).map { it.toInt(16).toByte() }.toByteArray())
        resultCode = 1
    }
}
