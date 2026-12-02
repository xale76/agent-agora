# AgentAgora v0.8.4

## v0.8.4 — Affidabilità e recupero

In automatico, i follow-up operativi (ad es. `finito`, `fatto`, `dammi comando C`) restano all’ultimo agente se la risposta indica una procedura. Menzioni e modalità esplicite prevalgono. Le soglie `idle_thresholds_seconds` (60, 180, 300) modificano solo lo stato visivo: nessuna interruzione per silenzio. Restano scadenze e timeout tecnici. Un checkpoint persistente in SQLite permette il recupero esplicito o il trasferimento dopo Stop, errore o riavvio. Il recupero avviene in sola lettura: verifica il contesto e propone il prossimo passo, senza rieseguire automaticamente comandi. Nessuna chiamata CLI aggiuntiva per il monitoraggio. Restano i limiti delle sandbox e dei tool esterni. Per il parallelo il checkpoint conserva l’ultimo agente avviato, non uno stato distinto per ogni agente.

## v0.8.3 — Copia e istanza esclusiva

I blocchi di codice Markdown completati mostrano linguaggio e pulsante Copia. Le risposte degli agenti sono copiabili come testo semplice visualizzato. Il server acquisisce la porta in esclusiva prima di aprire i progetti: una seconda istanza sulla stessa porta termina senza modificare i dati dei progetti.


## v0.8.2 — Correzione del polling

La scansione dei file avviene in background, fuori dal lock; lettura SQLite e rendering non trattengono il lock dell’orchestratore. L’indice si aggiorna ogni cinque secondi su richiesta e ignora dipendenze e cache. Se il lock è occupato, il server restituisce 503 rapidamente e il browser riprova. Conservare projects e config.json; arrestare il vecchio server prima di sostituire i file. Il riavvio può interrompere attività CLI in corso.


Chat locale multi-progetto con Claude Code e Codex CLI. Python 3.10+ e markdown-it-py. Windows: `start.bat` crea il venv se manca e installa la dipendenza. Linux/macOS: `bash start.sh`. Server locale: http://127.0.0.1:10765.

## Prima installazione
Eseguire `setup.bat` (Windows) o `bash setup.sh` per rilevare le CLI e installare quelle mancanti su conferma. Accedere separatamente nei client ufficiali con `claude auth login` e `codex login`, se consentito dai provider. Verificare account e piano con `/status`. La voce Setup CLI nell'interfaccia verifica le versioni e il metodo di autenticazione, senza leggere token. Non vengono chiamate direttamente API di inferenza, ma i client comunicano con servizi remoti; quote, condizioni e possibili addebiti dipendono dai provider. Anthropic limita alcuni usi delle credenziali di abbonamento da applicazioni terze: verificare [le condizioni](https://code.claude.com/docs/en/legal-and-compliance) prima dell'utilizzo o della distribuzione. Nessuna garanzia di gratuità.

## Aggiornamento
Arrestare la versione precedente, fare un backup e sovrascrivere i file applicativi. Conservare projects/, data/, workspace/ e .venv/. Il pacchetto contiene config.json con porta 10765, mock=false, development=true, web=true. Se il proprio JSON è personalizzato, conservarlo e aggiungere `"default_message_mode": "auto"` (il default vale anche se assente). La v0.8 aggiorna automaticamente il database; vedere la sezione finale. Verificare che entrambe le CLI siano installate e autenticate. Le variabili API standard vengono rimosse dall'ambiente delle CLI; eventuali addebiti extra dipendono anche dalle impostazioni dei provider. Impostare mock=true per prove senza chiamate reali.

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

## Progetti e sicurezza (per i nuovi permessi v0.8 vedere la sezione finale)
La sidebar consente creazione e recupero dei progetti. Un progetto attivo alla volta; il cambio è disabilitato durante una discussione. Ogni progetto contiene chat.sqlite, chat.jsonl, attachments/, workspace/, outputs/, logs/. Le sessioni CLI sono separate per progetto. Il riavvio recupera l'ultimo progetto. La vecchia cronologia viene copiata in default solo se manca il progetto default. Verificare il backup prima di eliminare dati precedenti.

La CLI parte nella radice del progetto. Development permette modifiche secondo i permessi CLI; in modalità Discussion o nella fase parallela iniziale vengono richiesti permessi di sola lettura. Non costituiscono un confine assoluto: tool/MCP, sandbox e sistema operativo possono avere permessi ulteriori. Non usare contenuti non fidati in development. Non pubblicare dati riservati, credenziali o progetti; .gitignore esclude i dati locali. La configurazione è globale. 

## Verifiche
`python -m unittest -v` verifica routing, menzioni, selezione per messaggio, pause, delega, barriera parallela, deadline, consenso, persistenza, allegati, rendering e completamento CLI simulato. Le CLI reali e la terminazione dei processi Windows devono essere collaudate sul PC. Sono ancora presenti warning Python sulla chiusura di due stream nel test del processo terminale simulato.

## Correzione v0.7.1

Il setup usa lo stesso helper HTTP autenticato della chat. Un token di sessione non valido restituisce 401 invece di 404. La versione del backend è visibile nell’intestazione e nel terminale. La finestra di configurazione si apre automaticamente solo per una chat vuota con CLI non configurate; non interrompe le conversazioni esistenti. Il controllo manuale resta disponibile. Dopo un riavvio, ricaricare eventuali schede con token precedente. Le disconnessioni HTTP del browser non generano più traceback inutili.

## v0.8 — Decision Graph e memoria condivisa

Aprire **Decision Graph** nell'intestazione. Il pannello mostra affermazioni, ipotesi, obiezioni, evidenze, revisioni e decisioni proposte con relazioni e riferimenti ai messaggi. Selezionare un nodo per leggere i dettagli, consultare la fonte dichiarata, raggiungere il messaggio originale e approvare o respingere le decisioni. Lo storico delle approvazioni è persistente; le evidenze dichiarate dagli agenti restano da verificare. Esportazione JSON disponibile. Se si abilita l’estrazione durante la chat (`graph_auto: true`), i blocchi strutturati vengono nascosti e validati localmente senza ulteriori chiamate AI. Una memoria limitata dei nodi e delle relazioni, con priorità alle decisioni approvate, viene inclusa nei prompt successivi. La cronologia precedente non viene riclassificata automaticamente. Per provare il grafo senza inferenza reale impostare mock=true, creare un progetto di prova e inviare `demo decision graph` a un solo agente.

### Permessi v0.8

Le CLI partono ora in `projects/<progetto>/outputs/`, non nella radice del progetto. Gli artefatti vanno scritti direttamente nella directory corrente. I link nella chat restano `outputs/nomefile`. Gli allegati e i file del workspace restano nelle directory originali, leggibili tramite `../attachments/` e `../workspace/`. Il database viene aggiornato automaticamente al primo accesso al progetto, senza cancellare messaggi o file; vengono però azzerati una sola volta gli ID delle sessioni CLI precedenti, perché cambia la directory di lavoro.

`guarded_tools: true` (default anche con il vecchio JSON) limita Claude ai tool di lettura, scrittura controllata e web, se abilitato. Un hook PreToolUse controlla i percorsi effettivi e nega scritture fuori outputs, terminale e altri tool. Codex richiede sandbox workspace-write o read-only, nessuna approvazione e nessuna radice scrivibile aggiuntiva configurata. Il controllo hash dei principali file applicativi rileva modifiche a fine turno e interrompe la discussione. Queste misure non sono un isolamento OS assoluto. MCP, configurazioni globali, hook e sandbox native possono avere altri permessi. Non sono state modificate ACL Windows o credenziali: per isolamento forte usare un account OS dedicato o una VM con accessi verificati. Il collaudo delle CLI e dell'hook su Windows resta necessario. `guarded_tools: false` riabilita la selezione estesa dei tool Claude in Development, con maggiore rischio. In caso di modifica sospetta dei sorgenti, verificare `git diff` prima di riavviare.

## v0.8.1 — Decision Graph su richiesta
Aprire Decision Graph, scegliere GPT o Claude e premere Genera / aggiorna. La prima estrazione legge tutta la cronologia SQLite, non solo il contesto recente. Le successive analizzano i nuovi messaggi; Rianalizza tutto unisce i risultati senza cancellare le approvazioni. I duplicati esatti per titolo, tipo e messaggio vengono riutilizzati; possono rimanere duplicati semantici. Ogni estrazione usa una sessione CLI separata in sola lettura, senza alterare la sessione della chat. Consuma le quote dell'abbonamento. Stop interrompe l'estrazione, mantenendo i blocchi già salvati. In alternativa inviare `@gpt genera il decision graph` oppure `@claude genera il decision graph`. Estrazione automatica nella chat disattivata per default (`graph_auto: false`). La modalità mock restituisce un'estrazione vuota. Le evidenze restano da verificare.
