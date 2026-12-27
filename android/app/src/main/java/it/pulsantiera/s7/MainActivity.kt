package it.pulsantiera.s7

import android.Manifest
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
import android.content.pm.PackageManager
import android.content.res.Configuration
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.os.BatteryManager
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import android.os.SystemClock
import android.provider.Settings
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.InputConnection
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.RenderProcessGoneDetail
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import java.util.Locale
import kotlin.concurrent.thread

private const val PORTA = 8765
private const val PC = "http://127.0.0.1:$PORTA"
private const val OGNI_MS = 5_000L
private const val OGNI_MS_DIETRO = 30_000L
private const val SPEGNI_DOPO_MS = 15_000L
private const val CANALE_AVVISI = "avvisi"
private val LINGUE = listOf("it", "en")
private const val APRI_CLAUDE = "apri_claude"

/**
 * La pulsantiera a schermo intero. Controlla ogni tanto, e appena qualcosa cambia, se il PC
 * risponde: quando torna accende lo schermo e ricarica la pagina, quando manca da un po' lo spegne.
 */
class MainActivity : Activity() {

    private val principale = Handler(Looper.getMainLooper())
    private val preferenze by lazy { getSharedPreferences("pulsantiera", Context.MODE_PRIVATE) }
    private lateinit var radice: FrameLayout
    private lateinit var pagina: WebView
    private var schermo: Schermo? = null
    private lateinit var attesa: LinearLayout
    private lateinit var scritta: TextView
    private lateinit var accendi: Button
    private var finestraMenu: AlertDialog? = null

    @Volatile private var attiva = true
    @Volatile private var davanti = false
    private var collegato = false
    private var paginaRotta = false
    private var ultimaRisposta = SystemClock.elapsedRealtime()
    private var giaSpento = false
    private var avvisoInAttesa: Pair<String, String>? = null
    private var claudeDaAprire = false

    private companion object {
        // Uno per tutta l'app: le porte restano sue anche se Android ricrea la finestra.
        var ponte: Ponte? = null
    }

    private val orientamenti = listOf(
        // Nei due versi, seguendo il telefono; i capovolti restano fermi.
        R.string.orizzontale to ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE,
        R.string.orizzontale_capovolto to ActivityInfo.SCREEN_ORIENTATION_REVERSE_LANDSCAPE,
        R.string.verticale to ActivityInfo.SCREEN_ORIENTATION_PORTRAIT,
        R.string.verticale_capovolto to ActivityInfo.SCREEN_ORIENTATION_REVERSE_PORTRAIT,
        R.string.automatico to ActivityInfo.SCREEN_ORIENTATION_FULL_SENSOR,
    )

    /** I testi dell'app nella lingua scelta sulla pagina; finché non si sceglie, in quella del telefono. */
    override fun attachBaseContext(base: Context) {
        super.attachBaseContext(base)
        val scelta = base.getSharedPreferences("pulsantiera", Context.MODE_PRIVATE).getString("lingua", null) ?: return
        applyOverrideConfiguration(Configuration().apply { setLocale(Locale.forLanguageTag(scelta)) })
    }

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

        pagina = Finestra(this).apply {
            setBackgroundColor(getColor(R.color.sfondo))
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.allowFileAccess = false
            settings.allowContentAccess = false
            settings.textZoom = 100
            overScrollMode = View.OVER_SCROLL_NEVER
            isLongClickable = false
            setOnLongClickListener { true }
            // Ciò che si scrive va al PC: il riempimento automatico non deve offrirsi di salvarlo.
            importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS
            addJavascriptInterface(Comandi(), "Telefono")
            webViewClient = Cliente()
        }
        attesa = creaAttesa()
        radice = FrameLayout(this).apply {
            addView(pagina)
            addView(attesa)
        }
        setContentView(radice)
        schermoIntero()
        val mio = ponte ?: Ponte(applicationContext, PORTA).also { ponte = it; it.avvia() }
        // Il ponte serve solo chi porta questo lasciapassare: la pagina e questa app.
        CookieManager.getInstance().setCookie(PC, "${mio.lasciapassare}; Path=/; HttpOnly")
        thread(name = "controllo-pc", isDaemon = true) { controllaPc(mio) }
        if (stato == null) guardaSeNotifica(intent) // ricreata da Android, la notifica è già stata aperta
    }

    override fun onNewIntent(nuovo: Intent) {
        super.onNewIntent(nuovo)
        guardaSeNotifica(nuovo)
    }

    /** Un avviso di Claude non cambia schermata: alla sua pagina porta solo il tocco sulla notifica. */
    private fun guardaSeNotifica(intento: Intent) {
        if (!intento.getBooleanExtra(APRI_CLAUDE, false)) return
        chiudiSchermo()
        claudeDaAprire = true
        apriClaude()
    }

    /** Se la pagina non è ancora pronta ci riprova onPageFinished. */
    private fun apriClaude() {
        if (!claudeDaAprire || attesa.visibility == View.VISIBLE) return
        claudeDaAprire = false
        pagina.evaluateJavascript("window.apriClaude && window.apriClaude()", null)
    }

    /** La tastiera di Android non impara le parole scritte qui: possono essere password del PC. */
    private class Finestra(contesto: Context) : WebView(contesto) {
        override fun onCreateInputConnection(campo: EditorInfo): InputConnection? =
            super.onCreateInputConnection(campo).also {
                campo.imeOptions = campo.imeOptions or EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING
            }
    }

    private fun creaAttesa(): LinearLayout {
        val dp = resources.displayMetrics.density
        scritta = TextView(this).apply {
            text = getString(R.string.attesa)
            textSize = 18f
            gravity = Gravity.CENTER
            setTextColor(getColor(R.color.tenue))
        }
        fun pulsante(nome: Int, azione: () -> Unit) = Button(this).apply {
            text = getString(nome)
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
            setOnClickListener { azione() }
        }
        accendi = pulsante(R.string.accendi, ::accendiPc)
        return LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setBackgroundColor(getColor(R.color.sfondo))
            addView(scritta)
            for ((posto, tasto) in listOf(accendi, pulsante(R.string.aiuto_titolo, ::mostraAiuto)).withIndex()) {
                addView(tasto, LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT, (54 * dp).toInt(),
                ).apply { topMargin = ((if (posto == 0) 28 else 12) * dp).toInt() })
            }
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

    // A schermo spento, o dietro un'altra app, la pagina non si disegna: restano solo gli avvisi.
    override fun onStart() {
        super.onStart()
        davanti = true
        if (schermo == null) pagina.onResume()
        ponte?.suona()
    }

    override fun onStop() {
        davanti = false
        pagina.onPause()
        super.onStop()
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
        schermo?.chiudi()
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
        if (schermo != null) return chiudiSchermo()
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

    private fun controllaPc(ponte: Ponte) {
        while (attiva) {
            val risponde = ponte.vivo()
            principale.post { if (attiva) aggiorna(risponde) }
            // Un PC con un'altra chiave riapre subito i canali: senza pausa sarebbe una rincorsa.
            if (!risponde) Thread.sleep(1_000)
            ponte.aspetta(if (davanti) OGNI_MS else OGNI_MS_DIETRO)
        }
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
                    finestraMenu?.dismiss() // l'aiuto non serve più
                    accendiSchermo()
                    togliBlocco()
                }
            }
            return
        }
        if (collegato) {
            collegato = false
            chiudiSchermo()
            attesa.visibility = View.VISIBLE
            pagina.loadUrl("about:blank") // la pagina smette di cercare il PC: lo fa già l'app
        }
        // Se si sta usando un'altra app lo schermo non è affar nostro.
        if (!giaSpento && davanti && ora - ultimaRisposta > SPEGNI_DOPO_MS) {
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

        /** Android ha chiuso il processo che disegna la pagina (poca memoria): si riparte da capo. */
        override fun onRenderProcessGone(vista: WebView, perche: RenderProcessGoneDetail): Boolean {
            if (attiva) recreate()
            return true
        }

        override fun onPageFinished(vista: WebView, indirizzo: String) {
            if (!paginaRotta && collegato && indirizzo.startsWith(PC)) {
                attesa.visibility = View.GONE
                apriClaude()
            }
        }
    }

    // --- Schermi del PC ---

    /** Uno dei monitor del PC: 1 è il principale. */
    private fun apriSchermo(quale: Int) {
        if (!collegato || schermo != null) return
        // Lo stesso token della pagina: senza, il PC non apre il canale.
        pagina.evaluateJavascript("typeof TOKEN === 'string' ? TOKEN : ''") {
            val token = it.trim('"')
            if (attiva && collegato && schermo == null) {
                if (token.isEmpty()) avvisa(getString(R.string.pc_non_risponde)) else mostraSchermo(token, quale)
            }
        }
    }

    private fun mostraSchermo(token: String, quale: Int) {
        val nuovo = Schermo(this, ponte ?: return, token, quale) { motivo ->
            chiudiSchermo()
            motivo?.let(::avvisa)
        }
        schermo = nuovo
        pagina.visibility = View.INVISIBLE
        pagina.onPause() // nascosta continuerebbe a ridisegnarsi; il collegamento col PC resta
        radice.addView(nuovo)
        // Il monitor è orizzontale: in verticale resterebbe un francobollo.
        val scelto = orientamenti[orientamentoScelto()].second
        if (scelto == ActivityInfo.SCREEN_ORIENTATION_PORTRAIT ||
            scelto == ActivityInfo.SCREEN_ORIENTATION_REVERSE_PORTRAIT
        ) {
            requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
        }
    }

    private fun chiudiSchermo() {
        val aperto = schermo ?: return
        schermo = null
        aperto.chiudi()
        radice.removeView(aperto)
        if (davanti) pagina.onResume()
        pagina.visibility = View.VISIBLE
        requestedOrientation = orientamenti[orientamentoScelto()].second
        schermoIntero()
    }

    private fun avvisa(testo: String) = Toast.makeText(this, testo, Toast.LENGTH_LONG).show()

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
        fun schermo(quale: Int) {
            fai { apriSchermo(quale) }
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

        /** Quella scelta sulla pagina: "it" o "en". Android ricrea la finestra per cambiare i testi. */
        @JavascriptInterface
        fun lingua(quale: String) {
            if (quale !in LINGUE || quale == preferenze.getString("lingua", null)) return
            preferenze.edit().putString("lingua", quale).apply()
            fai { if (resources.configuration.locales[0].language != quale) recreate() }
        }

        @JavascriptInterface
        fun notifica(titolo: String, testo: String) {
            fai { mostraNotifica(titolo, testo) }
        }
    }

    /** Da Android 13 serve il permesso: si chiede al primo avviso, che poi compare. */
    private fun mostraNotifica(titolo: String, testo: String) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            if (davanti) {
                avvisoInAttesa = titolo to testo
                requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 0)
            }
            return
        }
        val centro = getSystemService(NotificationManager::class.java)
        centro.createNotificationChannel(
            NotificationChannel(CANALE_AVVISI, getString(R.string.canale_avvisi), NotificationManager.IMPORTANCE_HIGH),
        )
        val torna = PendingIntent.getActivity(
            this, 0, Intent(this, MainActivity::class.java).putExtra(APRI_CLAUDE, true),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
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

    override fun onRequestPermissionsResult(quale: Int, permessi: Array<out String>, esiti: IntArray) {
        super.onRequestPermissionsResult(quale, permessi, esiti)
        val (titolo, testo) = avvisoInAttesa ?: return
        avvisoInAttesa = null
        if (esiti.firstOrNull() == PackageManager.PERMISSION_GRANTED) mostraNotifica(titolo, testo)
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

    /** A PC spento la guida non c'è, perché le pagine arrivano da lì: queste righe stanno nell'app. */
    private fun mostraAiuto() = finestra(getString(R.string.aiuto_titolo)) {
        setMessage(R.string.aiuto)
        setPositiveButton(R.string.chiudi, null)
    }

    private fun mostraMenu() = finestra(getString(R.string.nome)) {
        val voci = listOf(
            R.string.orientamento to ::scegliOrientamento,
            R.string.ricarica to { pagina.loadUrl(PC) },
            R.string.spegni_schermo to ::spegniSchermo,
            R.string.impostazioni_android to { apri(Intent(Settings.ACTION_SETTINGS)) },
            R.string.home_android to ::apriHome,
        )
        setItems(voci.map { getString(it.first) }.toTypedArray()) { _, quale -> voci[quale].second() }
    }

    private fun scegliOrientamento() = finestra(getString(R.string.orientamento)) {
        val nomi = orientamenti.map { getString(it.first) }.toTypedArray()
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
