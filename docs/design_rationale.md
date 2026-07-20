# Definizione del Target User e Scenario d'Uso

## Identikit dell'Utente Target (Target User Persona)
Per garantire l'efficacia dell'interfaccia di Visual Analytics, il design è calibrato sulle specifiche competenze del seguente utente:

* **Nome:** Clepper Jessen
* **Professione:** Giornalista investigativo per l'Hacklee Herald ed ex analista presso FishEye.
* **Competenze (Domain Knowledge):** Possiede una profonda conoscenza del contesto locale dell'isola di Oceanus (dinamiche politiche, movimenti navali, storici criminali). Tuttavia, **non è un esperto di teoria dei grafi**, data science o programmazione complessa.
* **Obiettivo Analitico Principale:** Estrarre conoscenza (sense-making) da un *Knowledge Graph* che mappa due settimane di comunicazioni radio intercettate. L'obiettivo è superare il rumore e l'incertezza dei dati per dimostrare l'esistenza di una rete logistica illecita operante sotto la copertura del turismo.

## Obiettivi Operativi (I 4 Task della MC3)
La dashboard deve permettere a Clepper di rispondere autonomamente a queste 4 domande:
1. **Analisi Temporale:** Identificare pattern giornalieri ricorrenti nelle comunicazioni e la loro evoluzione nel corso delle due settimane.
2. **Community Detection:** Riconoscere i gruppi/fazioni principali (Navi & Operazioni in Mare, Istituzioni & Permessi, Rete Pseudonimi, Ambiente & Conservazione, Giornalisti) e i topic di cui discutono.
3. **Entity Resolution:** Scoprire quali identità reali si nascondono dietro l'uso di pseudonimi ricorrenti (es. "Boss", "The Lookout") analizzando le sovrapposizioni comportamentali.
4. **Target Profiling:** Raccogliere prove visive inconfutabili per determinare se Nadia Conti è coinvolta o meno in attività illegali a Nemo Reef.

## Scenario d'Uso (Usage Scenario)
Il workflow tipico dell'utente all'interno della piattaforma seguirà i principi dell'*Information Foraging* e della navigazione Top-Down (Overview first, zoom and filter, then details-on-demand):

> Clepper accede al sistema avendo a disposizione l'intero dataset delle intercettazioni. La heatmap giorno×ora (*Overview*) gli mostra subito che il traffico è esclusivamente diurno (8–14, picco alle 10): l'operazione non si nasconde nella notte, si nasconde **dentro** il traffico ordinario. Seleziona allora il topic "Permessi & Clearance" e nota che si addensa nei giorni attorno al 5 ottobre; con «Chi influenza chi» scopre chi reagisce sistematicamente ai messaggi di Nadia Conti.
> Passa alla vista dei gruppi (*Community View*): le barre degli eventi di corruzione rivelano che la fazione "Rete Pseudonimi" primeggia per «Uso di intermediari». Nella Tab 3 verifica che i metadati radio contraddicono il testo nel 30% dei casi e che dietro «The Intern» c'è con ogni probabilità Sam; infine apre il dossier di Nadia Conti, dove la timeline annotata ricostruisce la catena: ordine di distruggere i documenti, denuncia del porto, bugia al Council, tangente a Thorne, operazione completata sotto «facciata turistica».

*(Nota metodologica: gli storyboard iniziali ipotizzavano attività notturne; i dati reali le hanno smentite — le comunicazioni coprono solo la fascia 8–14. Lo scenario è stato riscritto di conseguenza: è esso stesso un esempio del loop ipotesi→verifica→revisione di Keim.)*



## Studio dei Vincoli della Design Challenge (Design Rationale)

Per supportare l'attività investigativa di Clepper Jessen senza sovraccaricarlo con la complessità matematica della teoria dei grafi, l'interfaccia deve rispettare tre vincoli di design fondamentali:

### 1. Mitigazione della Complessità e dell'"Hairball Effect"
* **Vincolo:** Mostrare l'intero Knowledge Graph con centinaia di nodi e migliaia di intercettazioni contemporaneamente genera un groviglio visivo illeggibile, che causa un sovraccarico cognitivo distruggendo l'efficacia dell'analisi.
* **Soluzione:** Implementare il paradigma di Shneiderman (*Overview first, zoom and filter, then details-on-demand*) tramite **Viste Coordinate (Multiple Coordinated Views)**. L'interfaccia non mostrerà mai il grafo globale intero, ma permetterà di filtrare i dati tramite grafici temporali aggregati e di visualizzare solo sottografi locali incentrati su un nodo di interesse (*Ego-Network su richiesta*).

### 2. Rappresentazione Visiva dell'Incertezza (Uncertainty Encoding)
* **Vincolo:** Il dataset contiene pseudonimi ("Boss", "The Lookout"). Associare visivamente uno pseudonimo a un'identità reale (es. Nadia Conti) sulla base di soli sospetti introduce un'incertezza che non può essere rappresentata come un dato certo, pena la falsificazione dell'inchiesta giornalistica.
* **Soluzione:** Utilizzare canali visivi specifici (*Visual Encodings*) dedicati all'incertezza. I nodi e gli archi certi manterranno una codifica visiva standard solida, mentre i collegamenti ipotetici o i nodi basati su pseudonimi verranno renderizzati con linee tratteggiate, texture dedicate o variazioni di opacità, esplicitando visivamente il grado di affidabilità a Clepper.

### 3. Loop di Feedback e Reattività (Cross-Filtering)
* **Vincolo:** Un giornalista investigativo procede per formulazione e verifica di ipotesi (es. *"Chi ha davvero inviato questo messaggio?"*). Se l'applicazione dei filtri non aggiorna istantaneamente l'intero sistema, il flusso del ragionamento analitico (*sense-making*) si interrompe.
* **Soluzione:** Coordinazione reattiva totale tramite **Cross-filtering**. La selezione di un intervallo di tempo o di un gruppo specifico in una vista (es. un istogramma) deve propagarsi istantaneamente, filtrando e rimodellando il grafo e le tabelle di dettaglio in tempo reale senza ricaricare la pagina.

---

# Allineamento al corso (VA 602AA — slide di riferimento)

Questa sezione àncora le scelte della dashboard ai concetti del corso, per la discussione d'esame.

## I tre task analitici del Design Challenge (slide 05, "Key Analytical Tasks")
Il brief richiede che il design supporti **Discover / Audit / Predict-Infer**. La copertura:

| Task del brief | Dove nella dashboard |
|---|---|
| **Discover** — trovare informazioni e relazioni nuove | Tab 1 (pattern temporali, «Chi influenza chi»), Tab 2 (5 fazioni Louvain, topic ed eventi di corruzione per gruppo) |
| **Audit** — trovare anomalie e inconsistenze nei dati | **Tab 3 è un audit per costruzione**: i metadati radio contraddicono il testo in 177/584 casi (30%), incl. 31 auto-anelli; le matrici «Alias delle Navi» e i badge di rettifica in Tab 4 dichiarano ogni correzione mostrando l'originale |
| **Predict/Infer** — inferire dati mancanti dal contesto | Similarity heatmap pseudonimo×entità, «Scioglimento» (ogni corrispondenza è una tesi con la sua evidenza), archi dedotti tratteggiati nell'ego-network |

Il brief avverte inoltre su **data imperfections** («conflicting, uncertain, or missing data») e sull'**hairball effect**: la regola di attribuzione canonica risponde alla prima, il paradigma a viste coordinate (mai il grafo intero) al secondo.

## Il modello di Keim (slide 01)
L'architettura implementa il loop *Data → Computational Processing → Visualization → Interaction → Knowledge*: le derivazioni pesanti girano offline in Python (BERTopic per i topic, Louvain per le community, regole+BERT QA per l'attribuzione) e vengono embeddate in `data.js`; il frontend le espone a Clepper tramite interazione (filtri, drill-down, cross-filtering), e l'esito dell'interazione è il modello mentale del caso (la catena di prove del dossier). Il flusso delle 4 tab ricalca il caso di studio Vastopolis del corso: *Explore → Analyze → Verify → Conclude*.

## Storytelling (lezione 17, Segel & Heer)
Genere: **interactive slideshow + drill-down story** (4 tab = capitoli; dentro ogni tab l'utente esplora). Tattiche di *messaging* adottate:
* **Guida di lettura** in testa alle Tab 1–3 (il "gambo" author-driven del martini glass prima dell'esplorazione libera);
* **Annotazioni autoriali** sulla timeline delle prove (Tab 4): battiti narrativi numerati ①②③ ancorati a frasi reali del dataset (5/10 distruzione documenti + denuncia + bugia al Council; 8/10 «Council suspects nothing»; 14/10 «tourism facade maintained») con didascalia sotto il grafico;
* **Linked displays / brushing**: clic su ego-network → filtra prove ed eventi; clic su timeline → scrolla alla prova; clic su barra evento → messaggi con keyword evidenziate.

## Variabili visive (slide 03, Bertin · Cleveland & McGill · Stevens)
* I conteggi confrontabili usano i canali in cima alla gerarchia di Cleveland & McGill: **position** (heatmap, timeline) e **length** (barre topic/eventi, ordinate per valore decrescente con baseline a zero, cfr. slide 08/Wong).
* Il **color hue** è riservato al nominale (tipi entità in Okabe-Ito, fazioni, categorie evento); l'intensità (`interpolateBlues`/`Reds`, percettivamente uniformi — slide 07) al quantitativo.
* L'**area** dei nodi dell'ego-network codifica il volume di messaggi consapevoli del limite percettivo (Stevens: β≈0,7 per le aree → sottostima delle differenze); il valore esatto è sempre nel tooltip. Scelta deliberata: per l'ego-network serve un colpo d'occhio ordinale ("chi pesa di più"), non una lettura quantitativa.
* Le ~10 categorie di eventi di corruzione sono al limite del hue nominale (Bertin: «limited number of classes»): la legenda del grafico temporale evidenzia una categoria al passaggio del mouse e la blocca al clic, sbiadendo le altre in alpha (soluzione anti-cluttering, slide 08).

## Note tecniche richieste dal corso
* **Moduli riusabili** (lezione 16): i renderer di `D3Charts` sono componenti a closure legati a un container e ai dati, nello spirito del pattern `chart()` del corso; la scelta single-file (CDN, nessuna build) privilegia la portabilità della consegna (doppio-click su `index.html`).
* **Cartografia** (lezioni 15/19): non applicabile — le 29 Location del knowledge graph MC3 non hanno coordinate; la geografia è resa come struttura di rete, non come mappa.

---

# Corrispondenza col design collettivo della classe (meeting 1)

Il repository di classe ha fissato tre pilastri: **Filter Feedback Loop**, **Visualization Grid**, **dimensioni T/P del knowledge graph**. Questa dashboard li istanzia così:

## Visualization Grid → le 4 tab
Delle sei viste candidate nel meeting, cinque sono implementate; la sesta è dichiarata *optional* dalla classe stessa:

| Vista del design collettivo | Qui | Note |
|---|---|---|
| Node-Link Diagram | Tab 2, force graph "Gruppi & Topic" | anti-hairball: layout sincrono, aloni per fazione, mai il grafo grezzo intero |
| Sankey Diagram | Tab 3, flussi per `comm_group` | usato dove ha senso: volumi tra pochi attori/fazioni, non sull'intero grafo (il limite "cluttered" segnalato nel meeting) |
| Connected Components / Community detection | Tab 2, fazioni Louvain (res=1.3) | integra la variante "community detection" suggerita in alternativa |
| Ego Network | Tab 4, rete della compromissione | ego selezionabile (selettore target); archi dedotti tratteggiati |
| Temporal Dimension | Tab 1 heatmap; Tab 4 timeline prove + eventi nel tempo | il tempo è la dimensione d'ingresso dell'intera narrazione |
| Spatial View | — | *optional* nel design di classe; qui non applicabile (Location senza coordinate) |

## Filter Feedback Loop
Ogni filtro aggiorna all'istante tutte le viste della tab e **quantifica l'impatto**, come richiesto dal meeting: la nota sotto la heatmap dichiara «N comunicazioni · filtro M utenti · topic X»; i bottoni dei capi d'accusa portano il conteggio (`Corruzione & favori · 12`) e si disabilitano a zero; il riepilogo del dossier riporta «X incriminanti su Y» e il numero di rettifiche radio. La selezione di un topic in vista panoramica non nasconde i dati ma li *spegne* (le celle non pertinenti restano visibili in grigio): il feedback mostra la selezione **dentro** la distribuzione, non al posto della distribuzione.

**Deviazione dichiarata — niente sidebar globale:** il design di classe prevede un pannello filtri persistente (top o left). Qui i filtri vivono nella tab a cui appartengono, perché ogni tab risponde a una domanda analitica diversa e i filtri sensati cambiano con la domanda (gli utenti/topic hanno senso sulla heatmap, i capi d'accusa solo sul dossier). Un pannello globale imporrebbe a Clepper filtri fuori contesto — un costo di complessità che il target user non deve pagare. Il prezzo della scelta: i filtri non si propagano tra tab (v. Limiti).

## Dimensioni T/P del knowledge graph
* **T-Nodes** (tipo entità: Person, Vessel, Organization, Group, Location) → canale colore dedicato (palette Okabe-Ito), costante in tutte le tab; è anche dimensione di filtro implicita (legende, dropdown utenti).
* **T-Links** (tipo relazione) → la vista "Esplorazione Rete" separa i due grafi per tipo di arco: **Communication** (chi parla con chi) e **Relationship** (chi è legato a chi); il modo with/about aggiunge la distinzione semantica "parlare CON" vs "parlare DI".
* **P-Nodes / P-Links** (proprietà) → `timestamp`, `content`, `topic`, `is_inferred`, `sub_type` alimentano heatmap, filtri, ricerca full-text e la codifica dell'incertezza (tratteggio per gli archi dedotti). L'estrazione delle proprietà avviene nella pipeline di ingestione offline (Python → `data.js`), come indicato nel meeting ("directly linked to the data ingestion process").

## Generalizzabilità (più scenari di dominio)
Il brief di classe chiede un design «capable of supporting multiple domain scenarios». La separazione è netta:
* **Macchina generica da knowledge graph** (riusabile su altri dataset): heatmap temporale giorno×ora, force graph + Louvain, grafi circolari per tipo di arco, ego-network con selettore del centro, Sankey per gruppi, similarity matrix comportamentale, ricerca full-text, pipeline di ingestione con estrazione di T/P.
* **Taratura di dominio MC3** (sostituibile): le liste keyword (`ACCUSE`, `CORRUPTION_EVENTS`, `STORY_BEATS`), le formule canoniche del protocollo radio, i topic BERTopic curati. Sono *configurazione*, non architettura: regole dichiarative in testa al `DataModel`, sostituibili senza toccare i renderer.
Il selettore target della Tab 4 è la prova interna di generalizzabilità: puntato su "Boss" invece che su Nadia, lo strumento continua a funzionare e il crollo del rapporto incriminanti/totale è esso stesso un risultato.

---

# Limiti e assunzioni (Limitations & Assumptions)

Richiesti esplicitamente dai deliverable finali («document limitations and assumptions»).

## Assunzioni
1. **La formula d'apertura del protocollo radio è affidabile.** L'intera attribuzione rettificata poggia sull'assunzione che un preambolo canonico («Dest, Mitt here», «this is Mitt», …) identifichi i ruoli senza ambiguità. Se un attore falsificasse il preambolo, la regola erediterebbe l'inganno — ma i metadati radio originali restano conservati (`radioFrom`/`radioTo`) e confrontabili in Tab 3.
2. **Le regole keyword presuppongono l'inglese del dataset.** Capi d'accusa, eventi di corruzione e battiti narrativi sono regex calibrate sui `content` reali; su un altro corpus vanno ricalibrate (contando i match prima di fissare le keyword, come fatto qui).
3. **Le corrispondenze pseudonimo→identità sono tesi, non fatti.** Il grafo non contiene una relazione "è-alias-di": lo "Scioglimento" presenta ogni corrispondenza con la sua evidenza (score di similarità + relazione operatore) e l'anello Boss/Middleman/Accountant/Mrs. Money resta volutamente irrisolto ("Rete Pseudonimi").
4. **I topic BERTopic sono una curatela**, non una proprietà del dato: 9 etichette riviste manualmente; `random_state` fissato per riproducibilità.

## Limiti per vista (nello stile del meeting 1)
* **Heatmap temporale (Tab 1):** con molti più giorni o una fascia oraria piena le celle diventerebbero illeggibili; la vista dettaglio (1 marcatore per messaggio) regge fino a poche decine di messaggi per cella.
* **Force graph (Tab 2):** leggibile perché il grafo delle entità è piccolo (72 nodi); su KG più grandi servirebbero clustering gerarchico o edge bundling (limite già segnalato nel meeting di classe).
* **Sankey (Tab 3):** adatto ai flussi tra poche fazioni; degenererebbe con molte categorie fortemente interconnesse.
* **Ego-network (Tab 4):** mostra solo il vicinato diretto; i percorsi indiretti (es. Nadia→Middleman→Boss) si ricostruiscono dalla catena delle prove, non dal grafo.
* **Similarity heatmap (Tab 3):** i pesi (contatti 50% · topic 30% · orario 20%) sono euristici e dichiarati nell'interfaccia; pesi diversi producono ranking diversi (l'utente vede lo score, non solo il colore).
* **Filtri per-tab:** non si propagano tra tab (v. deviazione sidebar): selezionare un utente in Tab 1 non filtra la Tab 2. Scelta deliberata per mantenere ogni tab auto-contenuta; il "ponte" cross-tab (nodo → dossier) è un'estensione candidata.
* **Scala:** l'intero dataset vive in memoria nel browser (584 comunicazioni). L'approccio single-file non scala a KG di milioni di archi: lì servirebbe il backend con filtri lato server previsto dal design di classe.