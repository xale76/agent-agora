# AgentAgora v0.6

Chat locale multi-progetto con Claude Code e Codex CLI. Python 3.10+ e markdown-it-py. Windows: `start.bat` crea il venv se manca e installa la dipendenza. Linux/macOS: `bash start.sh`. Server locale: http://127.0.0.1:10765.

## Aggiornamento
Arrestare la versione precedente, fare un backup e sovrascrivere i file applicativi. Conservare projects/, data/, workspace/ e .venv/. Il pacchetto contiene config.json con porta 10765, mock=false, development=true, web=true. Se il proprio JSON è personalizzato, conservarlo e aggiungere `"default_message_mode": "auto"` (il default vale anche se assente). Non occorrono migrazioni del database. Verificare che entrambe le CLI siano installate e autenticate. Le variabili API standard vengono rimosse dall'ambiente delle CLI; eventuali addebiti extra dipendono anche dalle impostazioni dei provider. Impostare mock=true per prove senza chiamate reali.

## Routing per messaggio
Il selettore del composer vale per il singolo invio e torna alla modalità predefinita dopo l'invio. `default_message_mode` può essere `auto`, `codex`, `claude`, `sequential`, `parallel`, `manual`.

- Automatico: primo agente casuale se non esistono interventi precedenti, poi parte quello diverso dall'ultimo che ha risposto. Se un agente ha chiesto un chiarimento, parte invece quello. Il secondo agente interviene quando è utile o quando il moderatore ha chiesto il contributo di entrambi.
- Solo GPT / Solo Claude: una sola CLI invocata. Un marcatore dell'agente non può autonomamente attivare l'altro.
- Confronto sequenziale: primo agente casuale, poi alternanza, senza sovrapposizioni.
- Analisi parallela: stesso snapshot iniziale, analisi indipendenti in sola lettura, barriera prima di qualunque replica, poi eventuale confronto sequenziale.
- Solo annotazione: salva il messaggio senza invocare agenti, anche se contiene menzioni.

Menzioni esplicite @gpt, @codex, @claude, @all, @tutti, @entrambi e nomi configurati prevalgono sul destinatario della modalità selezionata (eccetto Solo annotazione). Con entrambi i destinatari, la modalità parallela resta disponibile. Le menzioni in blocchi di codice e indirizzi email non vengono interpretate. In Automatico alcune espressioni esplicite come 'in parallelo', 'contemporaneamente', 'analisi indipendenti' e gli indirizzi iniziali 'GPT,' o 'Claude:' sono riconosciuti da regole, non da una chiamata AI. Non è comprensione semantica generale: usare il selettore o i tag nei casi ambigui. Una richiesta esplicita come '@gpt chiedi a Claude di verificare' autorizza una singola verifica del collega se GPT emette ASK_PEER. Altrimenti la menzione singola resta esclusiva.

Gli agenti usano un marcatore finale interno: DONE (conclusione), ASK_USER (pausa per il moderatore), ASK_PEER (richiesta al collega autorizzato), AGREE (accordo), CONTINUE (replica utile). Senza marcatore si assume DONE. I marcatori non sono mostrati in chat ma rimangono nella cronologia grezza. Un semplice saluto rivolto a entrambi genera al massimo un intervento per agente. Il consenso è una dichiarazione degli agenti, non una verifica di correttezza. Le domande formulate nel testo ma non marcate ASK_USER possono non sospendere il confronto. I parametri precedenti turn_strategy e first_agent restano per compatibilità con il vecchio formato API, non governano il nuovo selettore.

## Tempo, streaming e file
Durata e scadenza sono alternative; ora locale e offset vengono trasmessi a ogni invocazione. In modalità durata una richiesta testuale 'entro le HH:MM' può fissare l'orario. Nessun limite numerico dei turni. La scadenza nominale permette al turno corrente di completarsi; il successivo è conclusivo. Il limite assoluto dopo 300 secondi di tolleranza interrompe i processi e conserva il testo parziale disponibile. Il margine di conclusione predefinito è 90 secondi. Il timeout CLI per singola invocazione resta indipendente. Non è presente un tool MCP orologio dedicato.

Streaming tramite eventi JSON CLI e polling locale. Codex potrebbe non esporre token per token. L'inattività di 60 secondi è segnalata ma non prova un blocco. Gli eventi terminali chiudono il turno. Gli agenti ricevono istruzioni per pubblicare risultati in outputs/ mediante link Markdown relativi. I link esistenti in outputs/ e attachments/ vengono convertiti in download autenticati; Markdown con HTML grezzo e immagini remote disabilitati. Caricamento tramite selettore, drag & drop o incolla; massimo 10 allegati e 20 MB complessivi nell'interfaccia. Enter invia, Shift+Enter va a capo.

## Progetti e sicurezza
La sidebar consente creazione e recupero dei progetti. Un progetto attivo alla volta; il cambio è disabilitato durante una discussione. Ogni progetto contiene chat.sqlite, chat.jsonl, attachments/, workspace/, outputs/, logs/. Le sessioni CLI sono separate per progetto. Il riavvio recupera l'ultimo progetto. La vecchia cronologia viene copiata in default solo se manca il progetto default. Verificare il backup prima di eliminare dati precedenti.

La CLI parte nella radice del progetto. Development permette modifiche secondo i permessi CLI; in modalità Discussion o nella fase parallela iniziale vengono richiesti permessi di sola lettura. Non costituiscono un confine assoluto: tool/MCP, sandbox e sistema operativo possono avere permessi ulteriori. Non usare contenuti non fidati in development. Non pubblicare dati riservati, credenziali o progetti; .gitignore esclude i dati locali. La configurazione è globale. 

## Verifiche
`python -m unittest -v` verifica routing, menzioni, selezione per messaggio, pause, delega, barriera parallela, deadline, consenso, persistenza, allegati, rendering e completamento CLI simulato. Le CLI reali e la terminazione dei processi Windows devono essere collaudate sul PC. Sono ancora presenti warning Python sulla chiusura di due stream nel test del processo terminale simulato.
