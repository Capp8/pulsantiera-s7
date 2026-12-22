package it.pulsantiera.s7

import java.io.IOException
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.InetAddress
import java.net.NetworkInterface

/** Accende il PC dalla rete di casa (Wake-on-LAN). Serve che il BIOS lo permetta. */
object Sveglia {

    private val formato = Regex("^([0-9A-Fa-f]{2}[-:]){5}[0-9A-Fa-f]{2}$")

    fun valido(mac: String) = formato.matches(mac)

    /** Da chiamare fuori dal thread principale. Vero se il segnale è partito. */
    fun accendi(mac: String): Boolean {
        val indirizzo = mac.split('-', ':').map { it.toInt(16).toByte() }.toByteArray()
        var dati = ByteArray(6) { -1 }
        repeat(16) { dati += indirizzo }
        val reti = NetworkInterface.getNetworkInterfaces().toList()
            .flatMap { it.interfaceAddresses }
            .mapNotNull { it.broadcast } + InetAddress.getByName("255.255.255.255")
        var partito = false
        DatagramSocket().use { presa ->
            presa.broadcast = true
            repeat(3) {
                for (rete in reti.distinct()) {
                    try {
                        presa.send(DatagramPacket(dati, dati.size, rete, 9))
                        partito = true
                    } catch (_: IOException) {
                        // rete non raggiungibile: si prova con le altre
                    }
                }
                Thread.sleep(150)
            }
        }
        return partito
    }
}
