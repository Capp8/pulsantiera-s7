package it.pulsantiera.s7

import android.app.Activity
import android.app.AlertDialog
import android.app.KeyguardManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.admin.DevicePolicyManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.ActivityInfo
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.os.BatteryManager
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import android.os.SystemClock
import android.provider.Settings
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView
import java.net.HttpURLConnection
import java.net.URL
import kotlin.concurrent.thread

private const val PORTA = 8765
private const val PC = "http://127.0.0.1:$PORTA"
private const val OGNI_MS = 2_000L
private const val SPEGNI_DOPO_MS = 15_000L
private const val CANALE_AVVISI = "avvisi"

/**
 * La pulsantiera a schermo intero. Controlla ogni due secondi se il PC risponde: quando torna
 * accende lo schermo e ricarica la pagina, quando manca da un po' lo spegne.
 */
class MainActivity : Activity() {

    private val principale = Handler(Looper.getMainLooper())
    private val preferenze by lazy { getSharedPreferences("pulsantiera", Context.MODE_PRIVATE) }
    private lateinit var pagina: WebView
    private lateinit var attesa: LinearLayout
    private lateinit var scritta: TextView
    private lateinit var accendi: Button
    private var finestraMenu: AlertDialog? = null

    @Volatile private var attiva = true
    private var lasciapassare = ""
    private var collegato = false
    private var paginaRotta = false
    private var ultimaRisposta = SystemClock.elapsedRealtime()
    private var giaSpento = false

    private companion object {
        // Uno per tutta l'app: le porte restano sue anche se Android ricrea la finestra.
        var ponte: Ponte? = null
    }

    private val orientamenti = listOf(
        "Orizzontale" to ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE,
        "Orizzontale capovolto" to ActivityInfo.SCREEN_ORIENTATION_REVERSE_LANDSCAPE,
        "Verticale" to ActivityInfo.SCREEN_ORIENTATION_PORTRAIT,
        "Verticale capovolto" to ActivityInfo.SCREEN_ORIENTATION_REVERSE_PORTRAIT,
        "Automatico (segue il telefono)" to ActivityInfo.SCREEN_ORIENTATION_FULL_SENSOR,
    )

    override fun onCreate(stato: Bundle?) {
        super.onCreate(stato)
        requestedOrientation = orientamenti[orientamentoScelto()].second
        // setShowWhenLocked e simili esistono solo da Android 8.1.
        @Suppress("DEPRECATION")
        window.addFlags(
            WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED or
                WindowManager.LayoutParams.FLAG_DISMISS_KEYGUARD or
                WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON,
        )

        pagina = WebView(this).apply {
            setBackgroundColor(getColor(R.color.sfondo))
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.allowFileAccess = false
            settings.allowContentAccess = false
            settings.textZoom = 100
            overScrollMode = View.OVER_SCROLL_NEVER
            isLongClickable = false
            setOnLongClickListener { true }
            addJavascriptInterface(Comandi(), "Telefono")
            webViewClient = Cliente()
        }
        attesa = creaAttesa()
        setContentView(FrameLayout(this).apply {
            addView(pagina)
            addView(attesa)
        })
        schermoIntero()
        val mio = ponte ?: Ponte(applicationContext, PORTA).also { ponte = it; it.avvia() }
        // Il ponte serve solo chi porta questo lasciapassare: la pagina e questa app.
        lasciapassare = mio.lasciapassare
        CookieManager.getInstance().setCookie(PC, "$lasciapassare; Path=/; HttpOnly")
        thread(name = "controllo-pc", isDaemon = true) { controllaPc() }
    }

    private fun creaAttesa(): LinearLayout {
        val dp = resources.displayMetrics.density
        scritta = TextView(this).apply {
            text = getString(R.string.attesa)
            textSize = 18f
            gravity = Gravity.CENTER
            setTextColor(getColor(R.color.tenue))
        }
        accendi = Button(this).apply {
            text = getString(R.string.accendi)
            textSize = 16f
            isAllCaps = false
            stateListAnimator = null
            setTextColor(Color.WHITE)
            background = GradientDrawable().apply {
                cornerRadius = 18 * dp
                setColor(getColor(R.color.piano))
                setStroke(dp.toInt(), getColor(R.color.bordo))
            }
            setPadding((28 * dp).toInt(), 0, (28 * dp).toInt(), 0)
            setOnClickListener { accendiPc() }
        }
        return LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setBackgroundColor(getColor(R.color.sfondo))
            addView(scritta)
            addView(accendi, LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, (54 * dp).toInt(),
            ).apply { topMargin = (28 * dp).toInt() })
            setOnClickListener { mostraMenu() }
            mostraAccendi()
        }
    }

    private fun mostraAccendi() {
        accendi.visibility = if (preferenze.getString("mac", null) == null) View.GONE else View.VISIBLE
    }

    private fun accendiPc() {
        val mac = preferenze.getString("mac", null) ?: return
        thread(isDaemon = true) {
            val partito = Sveglia.accendi(mac)
            principale.post {
                scritta.setText(if (partito) R.string.accensione else R.string.senza_rete)
                principale.postDelayed({ scritta.setText(R.string.attesa) }, 60_000)
            }
        }
    }

    override fun onResume() {
        super.onResume()
        togliBlocco()
    }

    /** Toglie "scorri per sbloccare". Con un PIN Android lo chiede comunque. */
    private fun togliBlocco() {
        val blocco = getSystemService(KeyguardManager::class.java)
        if (blocco.isKeyguardLocked && !blocco.isKeyguardSecure) blocco.requestDismissKeyguard(this, null)
    }

    override fun onDestroy() {
        attiva = false
        finestraMenu?.dismiss()
        pagina.destroy()
        super.onDestroy()
    }

    override fun onWindowFocusChanged(davanti: Boolean) {
        super.onWindowFocusChanged(davanti)
        if (davanti) schermoIntero()
    }

    // Indietro apre il menu: è anche la via d'uscita verso Android.
    @Deprecated("Serve ad Android 8")
    override fun onBackPressed() {
        if (!collegato) return mostraMenu()
        // Prima chiude ciò che è aperto nella pagina: un foglio, una cartella, la modifica.
        pagina.evaluateJavascript("window.indietro ? window.indietro() : false") {
            if (it != "true" && attiva) mostraMenu()
        }
    }

    @Suppress("DEPRECATION")
    private fun schermoIntero() {
        window.decorView.systemUiVisibility = View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or
            View.SYSTEM_UI_FLAG_FULLSCREEN or
            View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or
            View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or
            View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION or
            View.SYSTEM_UI_FLAG_LAYOUT_STABLE
    }

    // --- Collegamento con il PC ---

    private fun controllaPc() {
        while (attiva) {
            val risponde = pcRisponde()
            principale.post { if (attiva) aggiorna(risponde) }
            Thread.sleep(OGNI_MS)
        }
    }

    private fun pcRisponde(): Boolean = try {
        val richiesta = URL("$PC/vivo").openConnection() as HttpURLConnection
        richiesta.setRequestProperty("Cookie", lasciapassare)
        richiesta.connectTimeout = 1_500
        richiesta.readTimeout = 1_500
        try {
            richiesta.responseCode == HttpURLConnection.HTTP_NO_CONTENT
        } finally {
            richiesta.disconnect()
        }
    } catch (_: Exception) {
        false
    }

    private fun aggiorna(risponde: Boolean) {
        val ora = SystemClock.elapsedRealtime()
        if (risponde) {
            ultimaRisposta = ora
            if (!collegato || paginaRotta) {
                val ritorno = !collegato
                collegato = true
                paginaRotta = false
                giaSpento = false
                window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                pagina.loadUrl(PC)
                if (ritorno) {
                    accendiSchermo()
                    togliBlocco()
                }
            }
            return
        }
        if (collegato) {
            collegato = false
            attesa.visibility = View.VISIBLE
            pagina.loadUrl("about:blank") // la pagina smette di cercare il PC: lo fa già l'app
        }
        if (!giaSpento && ora - ultimaRisposta > SPEGNI_DOPO_MS) {
            // Una volta sola: se poi riaccendi lo schermo a mano, resta acceso.
            giaSpento = true
            window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
            spegniSchermo()
        }
    }

    private fun accendiSchermo() {
        val energia = getSystemService(PowerManager::class.java)
        if (energia.isInteractive) return
        @Suppress("DEPRECATION")
        energia.newWakeLock(
            PowerManager.SCREEN_BRIGHT_WAKE_LOCK or PowerManager.ACQUIRE_CAUSES_WAKEUP,
            "pulsantiera:accendi",
        ).acquire(3_000)
    }

    private fun spegniSchermo() {
        val politiche = getSystemService(DevicePolicyManager::class.java)
        if (politiche.isAdminActive(ComponentName(this, Amministratore::class.java))) {
            politiche.lockNow()
        }
    }

    private inner class Cliente : WebViewClient() {
        // Solo la pulsantiera: nessun altro indirizzo può usare questa finestra.
        override fun shouldOverrideUrlLoading(vista: WebView, richiesta: WebResourceRequest) =
            !richiesta.url.toString().startsWith("$PC/")

        override fun onReceivedError(
            vista: WebView, richiesta: WebResourceRequest, errore: WebResourceError,
        ) {
            if (richiesta.isForMainFrame) {
                paginaRotta = true
                attesa.visibility = View.VISIBLE
            }
        }

        override fun onPageFinished(vista: WebView, indirizzo: String) {
            if (!paginaRotta && collegato && indirizzo.startsWith(PC)) attesa.visibility = View.GONE
        }
    }

    // --- Menu ---

    /** Ciò che la pagina può chiedere al telefono, dalla sezione Impostazioni. */
    private inner class Comandi {
        private fun fai(lavoro: () -> Unit) = principale.post { if (attiva) lavoro() }

        /** Da 1 a 100, oppure -1 per quella scelta da Android. */
        @JavascriptInterface
        fun luminosita(percento: Int) {
            fai {
                window.attributes = window.attributes.apply {
                    screenBrightness = if (percento < 0) -1f else percento.coerceIn(1, 100) / 100f
                }
            }
        }

        @JavascriptInterface
        fun orientamento() = orientamentoScelto()

        @JavascriptInterface
        fun impostaOrientamento(quale: Int) {
            fai { if (quale in orientamenti.indices) cambiaOrientamento(quale) }
        }

        @JavascriptInterface
        fun spegniSchermo() {
            fai { this@MainActivity.spegniSchermo() }
        }

        @JavascriptInterface
        fun impostazioniAndroid() {
            fai { apri(Intent(Settings.ACTION_SETTINGS)) }
        }

        @JavascriptInterface
        fun homeAndroid() {
            fai { apriHome() }
        }

        /** Gradi e percentuale, separati da uno spazio. */
        @JavascriptInterface
        fun batteria(): String {
            val stato = registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
            val gradi = (stato?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) ?: 0) / 10.0
            return "$gradi ${stato?.getIntExtra(BatteryManager.EXTRA_LEVEL, 0) ?: 0}"
        }

        /** L'indirizzo di rete del PC, per poterlo accendere quando non risponde più. */
        @JavascriptInterface
        fun ricordaPc(mac: String) {
            if (!Sveglia.valido(mac)) return
            preferenze.edit().putString("mac", mac).apply()
            fai { mostraAccendi() }
        }

        @JavascriptInterface
        fun notifica(titolo: String, testo: String) {
            fai { mostraNotifica(titolo, testo) }
        }
    }

    private fun mostraNotifica(titolo: String, testo: String) {
        val centro = getSystemService(NotificationManager::class.java)
        centro.createNotificationChannel(
            NotificationChannel(CANALE_AVVISI, "Avvisi di Claude", NotificationManager.IMPORTANCE_HIGH),
        )
        val torna = PendingIntent.getActivity(
            this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE,
        )
        centro.notify(
            1,
            Notification.Builder(this, CANALE_AVVISI)
                .setSmallIcon(R.drawable.avviso)
                .setContentTitle(titolo)
                .setContentText(testo)
                .setStyle(Notification.BigTextStyle().bigText(testo))
                .setContentIntent(torna)
                .setAutoCancel(true)
                .setTimeoutAfter(30 * 60_000L)
                .build(),
        )
    }

    private fun orientamentoScelto() =
        preferenze.getInt("orientamento", 0).coerceIn(orientamenti.indices)

    private fun finestra(titolo: String, prepara: AlertDialog.Builder.() -> Unit) {
        finestraMenu?.dismiss()
        finestraMenu = AlertDialog.Builder(this).setTitle(titolo).apply(prepara).create().apply {
            setOnDismissListener { schermoIntero() }
            show()
        }
    }

    private fun mostraMenu() = finestra("Pulsantiera") {
        val voci = listOf(
            "Orientamento" to ::scegliOrientamento,
            "Ricarica" to { pagina.loadUrl(PC) },
            "Spegni lo schermo" to ::spegniSchermo,
            "Impostazioni di Android" to { apri(Intent(Settings.ACTION_SETTINGS)) },
            "Schermata Home di Android" to ::apriHome,
        )
        setItems(voci.map { it.first }.toTypedArray()) { _, quale -> voci[quale].second() }
    }

    private fun scegliOrientamento() = finestra("Orientamento") {
        val nomi = orientamenti.map { it.first }.toTypedArray()
        setSingleChoiceItems(nomi, orientamentoScelto()) { dialogo, quale ->
            cambiaOrientamento(quale)
            dialogo.dismiss()
        }
    }

    private fun cambiaOrientamento(quale: Int) {
        preferenze.edit().putInt("orientamento", quale).apply()
        requestedOrientation = orientamenti[quale].second
    }

    /** Apre l'altra schermata Home installata: questa app può essere quella predefinita. */
    private fun apriHome() {
        val home = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME)
        val altra = packageManager.queryIntentActivities(home, 0)
            .map { it.activityInfo }
            .firstOrNull { it.packageName != packageName && it.packageName != "com.android.settings" }
        apri(altra?.let { home.setComponent(ComponentName(it.packageName, it.name)) }
            ?: Intent(Settings.ACTION_SETTINGS))
    }

    private fun apri(intento: Intent) =
        startActivity(intento.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
}
