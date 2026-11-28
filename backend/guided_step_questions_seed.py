"""Domande suggerite per gli step della chat guidata.

Seed idempotente in italiano: se un questionario/step/lingua ha gia' righe,
non viene sovrascritto. Lo step speciale ``questions`` rappresenta la fase
fissa "Domande e Approfondimenti" dei percorsi non-Savickas.
"""

from .prompt_config import STRATEGIES_STEP_IDS
from .questionnaire_description import (
    COMPREHENSION_SUGGESTIONS,
    DESCRIPTION_STEPS,
    is_description_phase,
)

FIXED_QUESTIONS_STEP_ID = "questions"

DEFAULT_GUIDED_STEP_QUESTIONS: dict[str, dict[str, list[str]]] = {
    "QSA": {
        "intro": [
            "Come funziona questo percorso?",
            "Cosa devo aspettarmi dall'analisi del mio profilo?",
            "Puoi spiegarmi come leggeremo i risultati?",
        ],
        "cognitive": [
            "Quali fattori cognitivi sono più importanti nel mio profilo?",
            "Qual è il mio punto di forza principale nello studio?",
            "Su quale strategia cognitiva dovrei lavorare per prima?",
        ],
        "affective": [
            "Quali aspetti emotivi influenzano di più il mio studio?",
            "C'è qualcosa nel mio profilo che può ostacolarmi?",
            "Come posso gestire meglio motivazione, ansia o perseveranza?",
        ],
        "sl-elaboration": [
            "Come posso organizzare meglio quello che studio?",
            "Che ruolo hanno mappe, schemi e autointerrogazione nel mio profilo?",
            "Puoi farmi un esempio pratico di metodo di studio adatto a me?",
        ],
        "sl-selfcontrol": [
            "Come posso migliorare concentrazione e autoregolazione?",
            "Cosa significa questo step per il mio modo di studiare?",
            "Quale piccola abitudine posso provare questa settimana?",
        ],
        "sl-motivation": [
            "Da cosa sembra dipendere la mia motivazione?",
            "Come posso rafforzare la fiducia nelle mie capacità?",
            "Cosa posso fare quando mi manca la perseveranza?",
        ],
        "sl-emotions": [
            "Come posso gestire meglio ansia o interferenze emotive?",
            "Quali situazioni potrebbero mettermi più in difficoltà?",
            "Puoi suggerirmi una strategia semplice da usare subito?",
        ],
        "sl-attribution": [
            "Come interpreto successi e difficoltà?",
            "Questo profilo mostra uno stile attributivo utile o da migliorare?",
            "Come posso leggere gli errori in modo più costruttivo?",
        ],
        "sl-social": [
            "Che ruolo ha la collaborazione nel mio profilo?",
            "Studiare con altri può aiutarmi?",
            "Come posso usare meglio il lavoro di gruppo?",
        ],
        FIXED_QUESTIONS_STEP_ID: [
            "Qual è la sintesi più importante del mio profilo?",
            "Da dove mi consigli di iniziare concretamente?",
            "Puoi propormi un piccolo piano d'azione?",
        ],
    },
    "QSAr": {
        "qsar-intro": [
            "Come funziona il percorso QSAr?",
            "In cosa il QSAr è diverso dal QSA completo?",
            "Come useremo i miei risultati in questa analisi?",
        ],
        "qsar-cognitive": [
            "Quali aspetti cognitivi emergono di più dal mio QSAr?",
            "Quale strategia di studio sembra già funzionare?",
            "Quale fattore cognitivo dovrei allenare per primo?",
        ],
        "qsar-affective": [
            "Quali aspetti emotivi o motivazionali emergono dal mio QSAr?",
            "Cosa può ostacolare di più il mio studio?",
            "Come posso usare questi risultati senza etichettarmi?",
        ],
        "qsar-processing": [
            "Come posso migliorare elaborazione e organizzazione?",
            "Che ruolo hanno schemi e collegamenti nel mio profilo?",
            "Puoi propormi un metodo semplice per ricordare meglio?",
        ],
        "qsar-selfcontrol": [
            "Come posso lavorare su autoregolazione e attenzione?",
            "Quale routine breve può aiutarmi a restare concentrato?",
            "Cosa posso fare quando mi distraggo facilmente?",
        ],
        "qsar-motivation": [
            "Come posso sostenere motivazione e fiducia?",
            "Quale segnale mi dice che sto perdendo continuità?",
            "Puoi suggerirmi un obiettivo realistico per questa settimana?",
        ],
        "qsar-emotions": [
            "Come posso gestire l'ansia durante lo studio o le prove?",
            "Quale strategia emotiva potrei provare subito?",
            "Come distinguo una difficoltà temporanea da un blocco?",
        ],
        "qsar-attributions": [
            "Come leggo le cause dei miei successi e insuccessi?",
            "Quale spiegazione dei miei errori mi aiuta a migliorare?",
            "Come posso trasformare un risultato negativo in un passo utile?",
        ],
        FIXED_QUESTIONS_STEP_ID: [
            "Qual è il messaggio principale del mio profilo QSAr?",
            "Quali due azioni pratiche mi consigli?",
            "Come posso monitorare i miglioramenti nelle prossime settimane?",
        ],
    },
    "ZTPI": {
        "ztpi-intro": [
            "Come funziona l'analisi della prospettiva temporale?",
            "Cosa significa leggere il mio rapporto con passato, presente e futuro?",
            "Come useremo i punteggi senza ridurli a etichette?",
        ],
        "ztpi-t1": [
            "Cosa significa per me il rapporto con il passato negativo?",
            "Come posso evitare che ricordi o rimpianti pesino sul presente?",
            "Quale piccolo passo può aiutarmi a rielaborare le difficoltà passate?",
        ],
        "ztpi-t2": [
            "Che risorsa può essere il passato positivo nel mio profilo?",
            "Come posso usare i ricordi positivi senza restare bloccato nel passato?",
            "Quale esperienza passata può sostenermi oggi?",
        ],
        "ztpi-t3": [
            "Cosa significa vivere bene il presente nel mio profilo?",
            "Come posso bilanciare piacere immediato e responsabilità?",
            "Quando il carpe diem mi aiuta e quando rischia di distrarmi?",
        ],
        "ztpi-t4": [
            "Cosa indica il presente fatalistico nel mio profilo?",
            "Come posso aumentare la sensazione di controllo sulle mie scelte?",
            "Quale azione piccola ma concreta può ridurre la rassegnazione?",
        ],
        "ztpi-t5": [
            "Come uso il futuro nella mia motivazione?",
            "Il mio orientamento al futuro mi aiuta o mi mette pressione?",
            "Come posso trasformare un obiettivo futuro in un passo di oggi?",
        ],
        "ztpi-btp": [
            "Quanto è equilibrata la mia prospettiva temporale?",
            "Quale dimensione temporale dovrei riequilibrare per prima?",
            "Puoi propormi una strategia per bilanciare passato, presente e futuro?",
        ],
        FIXED_QUESTIONS_STEP_ID: [
            "Qual è la lettura complessiva del mio profilo temporale?",
            "Quale abitudine quotidiana può aiutarmi a riequilibrarmi?",
            "Come collego questa analisi alle mie scelte di studio o orientamento?",
        ],
    },
    "SAVICKAS": {
        "savickas-intro": [
            "Come funziona l'intervista Savickas?",
            "Che cosa emergerà dalle cinque domande narrative?",
            "Come useremo le mie risposte per parlare di orientamento?",
        ],
        "savickas-patto": [
            "Perché serve un patto di collaborazione?",
            "Che tipo di risposte dovrei dare?",
            "Posso rispondere anche se non sono sicuro?",
        ],
        "savickas-q1": [
            "Come scelgo le tre persone che ammiravo?",
            "Posso indicare personaggi inventati?",
            "Quali qualità devo osservare nei miei modelli?",
        ],
        "savickas-q2": [
            "Che tipo di contenuti posso citare?",
            "Conta di più cosa seguo o perché mi interessa?",
            "Come collego i miei interessi alle scelte future?",
        ],
        "savickas-q3": [
            "E se non ho una storia preferita?",
            "Posso parlare di un film, una serie o un gioco?",
            "Che cosa dovrei notare nella storia che scelgo?",
        ],
        "savickas-q4": [
            "Come trovo il mio motto personale?",
            "Posso usare una frase che non ho inventato io?",
            "Come capisco se una frase guida davvero le mie scelte?",
        ],
        "savickas-q5": [
            "Che cosa si intende per ricordi precoci?",
            "Se non ricordo bene i dettagli, posso raccontare quello che so?",
            "Perché devo dare un titolo a ogni ricordo?",
        ],
        "savickas-final": [
            "Qual è il tema centrale che emerge dalla mia storia?",
            "Quali direzioni future sembrano coerenti con il mio racconto?",
            "Puoi aiutarmi a trasformare la sintesi in un piano 7/30/90 giorni?",
        ],
        FIXED_QUESTIONS_STEP_ID: [
            "Quale parte della mia storia mi fa riflettere di più?",
            "Quale risorsa personale emerge dal racconto e voglio usare meglio?",
            "Quale primo passo concreto posso fare nei prossimi giorni?",
        ],
    },
    "QPCS": {
        "qpcs-profilo": [
            "Come si leggono questi punteggi?",
            "Qual è il mio punto di forza in questo profilo?",
            "Da quale area conviene partire?",
        ],
        "qpcs-intro": [
            "Come funziona il percorso QPCS?",
            "Che cosa sono le competenze strategiche?",
            "Come leggeremo i miei punteggi?",
        ],
        "qpcs-welcome": [
            "Come funziona il percorso QPCS?",
            "Che cosa sono le competenze strategiche?",
            "Come leggeremo i miei punteggi?",
        ],
        "qpcs-factors": [
            "Quali competenze strategiche emergono di più dal mio profilo?",
            "Quale area dovrei rafforzare per prima?",
            "Puoi propormi un esercizio pratico sulle mie competenze?",
        ],
        "qpcs-emozioni": [
            "Come gestisco emozioni e ansia nelle situazioni difficili?",
            "Quale esempio concreto posso osservare per capire meglio quest'area?",
            "Che strategia posso provare quando sento tensione o paura di sbagliare?",
        ],
        "qpcs-comunicazione": [
            "Come posso migliorare la mia comunicazione con gli altri?",
            "In quali situazioni relazionali questa competenza mi serve di più?",
            "Puoi aiutarmi a capire come preparo e controllo quello che comunico?",
        ],
        "qpcs-volizione": [
            "Come posso sostenere volontà e perseveranza?",
            "Cosa posso fare quando un compito diventa noioso o faticoso?",
            "Quale abitudine mi aiuterebbe a portare a termine ciò che inizio?",
        ],
        "qpcs-apprendimento": [
            "Quali strategie di apprendimento emergono dal mio profilo?",
            "Come posso collegare meglio le nuove informazioni a quello che so già?",
            "Quando la collaborazione può aiutarmi a imparare meglio?",
        ],
        "qpcs-fiducia": [
            "Come posso rafforzare la fiducia nelle mie competenze?",
            "Che rapporto c'è tra questa area e il mio progetto di vita?",
            "Quale segnale concreto mi dice che sto diventando più sicuro?",
        ],
        "qpcs-sintesi": [
            "Quali risorse ricorrenti emergono dal percorso QPCS?",
            "Quali aree di crescita dovrei affrontare con priorità?",
            "Puoi trasformare la sintesi in un piano 7/30/90 giorni?",
        ],
        FIXED_QUESTIONS_STEP_ID: [
            "Qual è la sintesi del mio profilo QPCS?",
            "Come posso usare queste competenze nello studio o nel lavoro?",
            "Quale piccolo obiettivo posso darmi per la prossima settimana?",
        ],
    },
    "QPCC": {'qpcc-comunicazione': ['Come si manifesta Ansia di parlare in pubblico nella mia esperienza '
                        'professionale o di ricerca di lavoro?',
                        'Quale episodio concreto mi aiuta a riflettere su Ansia di parlare in '
                        'pubblico?',
                        'Quali collegamenti noto tra questi fattori e le altre dimensioni?'],
 'qpcc-controllo': ['Come si manifesta Senso di insicurezza nella mia esperienza professionale o '
                    'di ricerca di lavoro?',
                    'Quale episodio concreto mi aiuta a riflettere su Senso di inadeguatezza?',
                    'Quali collegamenti noto tra questi fattori e le altre dimensioni?'],
 'qpcc-convinzioni': ['Come si manifesta Percezione di competenza nella mia esperienza '
                      'professionale o di ricerca di lavoro?',
                      'Quale episodio concreto mi aiuta a riflettere su Attribuzioni causali '
                      '(locus of control interno)?',
                      'Quali collegamenti noto tra questi fattori e le altre dimensioni?'],
 'qpcc-elaborazione': ['Come si manifesta Competenze elaborative nella mia esperienza '
                       'professionale o di ricerca di lavoro?',
                       'Quale episodio concreto mi aiuta a riflettere su Competenza comunicativa?',
                       'Quali collegamenti noto tra questi fattori e le altre dimensioni?'],
 'qpcc-factors': ['Quali competenze o convinzioni emergono di più?',
                  'Quale area può sostenere meglio le mie scelte?',
                  'Quale convinzione su di me dovrei osservare con più attenzione?'],
 'qpcc-intro': ['Come funziona il percorso QPCC?',
                'Che cosa significa analizzare competenze e convinzioni?',
                'Come useremo i miei punteggi in modo pratico?'],
 'qpcc-profilo': ['Come si leggono questi punteggi?',
                  'Qual è il mio punto di forza in questo profilo?',
                  'Da quale area conviene partire?'],
 'qpcc-sintesi': ['Quali competenze e convinzioni emergono come risorse?',
                  'Quale convinzione dovrei monitorare nel tempo?',
                  'Puoi trasformare la sintesi in un piano 7/30/90 giorni?'],
 'qpcc-volizione': ['Come si manifesta Autoregolazione e perseveranza sul lavoro nella mia '
                    'esperienza professionale o di ricerca di lavoro?',
                    'Quale episodio concreto mi aiuta a riflettere su Far fronte a sfide personali '
                    '(coping)?',
                    'Quali collegamenti noto tra questi fattori e le altre dimensioni?'],
 'qpcc-welcome': ['Come funziona il percorso QPCC?',
                  'Che cosa significa analizzare competenze e convinzioni?',
                  'Come useremo i miei punteggi in modo pratico?'],
 'questions': ['Qual è la sintesi del mio profilo QPCC?',
               'Come collego competenze e convinzioni alle mie decisioni?',
               "Puoi propormi un piano breve per rafforzare un'area?"]},
    "QAP": {
        "qap-profilo": [
            "Come si leggono questi punteggi?",
            "Qual è la mia risorsa più solida in questo profilo?",
            "Da quale risorsa conviene partire?",
        ],
        "qap-intro": [
            "Come funziona il percorso QAP?",
            "Che cosa significa adattabilità professionale?",
            "Come leggeremo le quattro risorse del mio profilo?",
        ],
        "qap-welcome": [
            "Come funziona il percorso QAP?",
            "Che cosa significa adattabilità professionale?",
            "Come leggeremo le quattro risorse del mio profilo?",
        ],
        "qap-factors": [
            "Quale risorsa di adattabilità è più forte nel mio profilo?",
            "Quale risorsa dovrei sviluppare per affrontare meglio le scelte?",
            "Puoi farmi un esempio concreto legato al mio futuro professionale?",
        ],
        "qap-preoccupazione": [
            "Quanto sto pensando e preparando il mio futuro?",
            "Come posso collegare le scelte di oggi alle possibilità di domani?",
            "Quale azione concreta può aumentare il mio orientamento al futuro?",
        ],
        "qap-controllo": [
            "Quanto sento di poter controllare le mie scelte?",
            "Come posso aumentare autonomia e responsabilità decisionale?",
            "Quale decisione piccola posso prendere per allenare controllo?",
        ],
        "qap-curiosita": [
            "Quanto sto esplorando alternative e opportunità?",
            "Come posso diventare più curioso verso percorsi che conosco poco?",
            "Quale esplorazione concreta posso fare questa settimana?",
        ],
        "qap-fiducia": [
            "Quanto mi sento capace di affrontare problemi e ostacoli?",
            "Come posso rafforzare fiducia e problem solving?",
            "Quale esperienza passata mi mostra che so affrontare difficoltà?",
        ],
        "qap-sintesi": [
            "Quale risorsa di adattabilità sostiene di più il mio futuro?",
            "Quale risorsa dovrei allenare con priorità?",
            "Puoi trasformare la sintesi in un piano 7/30/90 giorni?",
        ],
        FIXED_QUESTIONS_STEP_ID: [
            "Qual è la sintesi del mio profilo QAP?",
            "Come posso esplorare meglio le opportunità future?",
            "Quale azione concreta posso fare nei prossimi sette giorni?",
        ],
    },
}


# Evento significativo: stesse domande per i due strumenti, un id di passo per
# strumento. Frasi d'avvio nei passi di intervista, domande altrove.
_EVENTO_STEP_QUESTIONS: dict[str, list[str]] = {
    "intro": [
        "Come funziona questo percorso?",
        "Che tipo di evento posso scegliere?",
        "Cosa farò della sintesi finale?"
    ],
    "patto": [
        "Perché serve un patto di collaborazione?",
        "Posso scegliere un evento in cui ho solo osservato?",
        "Come parlo delle altre persone coinvolte?"
    ],
    "evento": [
        "L'evento che mi è rimasto in mente è…",
        "Mi è rimasto in mente perché…",
        "Non so quale evento scegliere: da dove parto?"
    ],
    "fatto": [
        "È successo che…",
        "In quel momento io ho…",
        "Mentre succedeva pensavo…"
    ],
    "funzionato": [
        "Ha funzionato quando…",
        "Mi ha aiutato che…",
        "Nel contesto ha aiutato…"
    ],
    "criticita": [
        "Non ha funzionato quando…",
        "Mi è mancato…",
        "Nel contesto ha ostacolato…"
    ],
    "rilettura": [
        "Guardandolo oggi, l'essenziale è…",
        "Puoi propormi una lente per rileggerlo?",
        "Lo collego a ciò che ho imparato su…"
    ],
    "prossima": [
        "In una situazione simile potrei…",
        "Vorrei provare a…",
        "Mi aiuti a trovare un'alternativa?"
    ],
    "final": [
        "Cosa faccio di questa sintesi?",
        "Come la salvo come tappa nella Linea del tempo?",
        "Quando ha senso tornare su questo evento?"
    ]
}
for _questionnaire_type, _prefix in (("EVENTO_STUDIO", "evstudio"), ("EVENTO_PROFESSIONALE", "evprof")):
    DEFAULT_GUIDED_STEP_QUESTIONS[_questionnaire_type] = {
        f"{_prefix}-{_suffix}": list(_questions) for _suffix, _questions in _EVENTO_STEP_QUESTIONS.items()
    }


# --- Obiettivo di apprendimento: domande suggerite per step ---
_OBIETTIVO_STEP_QUESTIONS = {
    "intro": [
        "Come funziona questo percorso?",
        "Quanto tempo mi serve?",
        "Dove finirà il mio obiettivo?",
    ],
    "patto": [
        "Accetto, cominciamo",
        "Cosa mi chiederai in pratica?",
        "Posso cambiare obiettivo a metà percorso?",
    ],
    "partenza": [
        "L'area che mi sta più a cuore è…",
        "Mi aiuti a capire da dove partire?",
        "Da quale contesto conviene partire?",
    ],
    "livello": [
        "Voglio saper fare…",
        "Qual è il livello giusto per me?",
        "Vorrei arrivare ad applicare, non solo ricordare",
    ],
    "smart": [
        "Il mio obiettivo finora è…",
        "Come lo rendo misurabile?",
        "Entro quando è realistico?",
    ],
    "sfida": [
        "È troppo facile o troppo ambizioso?",
        "È un obiettivo di apprendimento o di prestazione?",
        "Mi aiuti a renderlo più sfidante?",
    ],
    "piano": [
        "I primi passi potrebbero essere…",
        "Se poi mi blocco, allora…",
        "Cosa di solito mi fa deviare?",
    ],
    "verifica": [
        "Come saprò di esserci riuscito?",
        "Quale prova concreta posso mostrare?",
        "Quando ci ritorniamo insieme?",
    ],
    "final": [
        "Cosa faccio di questo obiettivo?",
        "Come lo salvo tra gli obiettivi?",
        "Quando ha senso rivederlo?",
    ],
}
for _questionnaire_type, _prefix in (("OBIETTIVO_STUDIO", "obbstudio"), ("OBIETTIVO_DOCENZA", "obbdocenza")):
    DEFAULT_GUIDED_STEP_QUESTIONS[_questionnaire_type] = {
        f"{_prefix}-{_suffix}": list(_questions) for _suffix, _questions in _OBIETTIVO_STEP_QUESTIONS.items()
    }


# --- Pensare il futuro: domande suggerite per i sette passi ---
_FUTURO_STEP_QUESTIONS = {
    "patto": [
        "Come funziona questo percorso?",
        "Accetto, cominciamo",
        "Cosa faremo e cosa no?",
    ],
    "accende": [
        "Mi perdo il tempo quando…",
        "Lo faccio anche senza un voto…",
        "Quello che imparo lì è…",
    ],
    "sguardo": [
        "Il futuro mi fa sentire…",
        "Più che altro spero che…",
        "Mi preoccupa che…",
    ],
    "riconosco": [
        "Mi riconosco in…",
        "Questa non sono io…",
        "Perché mi proponi questa?",
    ],
    "mondo": [
        "Ci sta a cuore che…",
        "Chi potrebbe fare qualcosa è…",
        "Una piccola azione sarebbe…",
    ],
    "scenari": [
        "Lo scenario che scelgo è…",
        "Vorrei cambiare il finale…",
        "Come lo rendo più mio?",
    ],
    "passo": [
        "Potrei provare a…",
        "Entro due settimane farò…",
        "Lo salvo come obiettivo?",
    ],
}
DEFAULT_GUIDED_STEP_QUESTIONS["FUTURO"] = {
    f"futuro-{suffix}": list(questions) for suffix, questions in _FUTURO_STEP_QUESTIONS.items()
}

# Fresh Italian defaults agree with the phase-safe public projection.
for _instrument, _steps in DEFAULT_GUIDED_STEP_QUESTIONS.items():
    for _step_id in _steps:
        if _step_id in DESCRIPTION_STEPS.get(_instrument.upper(), ()):
            _steps[_step_id] = list(COMPREHENSION_SUGGESTIONS['it'])


# Passo «Strategie e consigli» (#749): le stesse domande in ogni percorso a
# fattori, nelle sei lingue. La seconda e' la richiesta di strategia che il
# classificatore deve riconoscere (C02).
STRATEGIES_STEP_QUESTIONS: dict[str, list[str]] = {
    "it": ["Da quale fattore conviene partire?",
           "Puoi suggerirmi una strategia semplice da usare subito?",
           "C'è un libro che mi può aiutare?"],
    "en": ["Which factor should I start from?",
           "Can you suggest a simple strategy I can use right away?",
           "Is there a book that could help me?"],
    "es": ["¿Por qué factor conviene empezar?",
           "¿Puedes sugerirme una estrategia sencilla para usar ya?",
           "¿Hay algún libro que me pueda ayudar?"],
    "fr": ["Par quel facteur vaut-il mieux commencer ?",
           "Peux-tu me suggérer une stratégie simple à utiliser tout de suite ?",
           "Y a-t-il un livre qui pourrait m'aider ?"],
    "de": ["Mit welchem Faktor fange ich am besten an?",
           "Kannst du mir eine einfache Strategie vorschlagen, die ich sofort nutzen kann?",
           "Gibt es ein Buch, das mir helfen kann?"],
    "sv": ["Vilken faktor är bäst att börja med?",
           "Kan du föreslå en enkel strategi som jag kan använda direkt?",
           "Finns det en bok som kan hjälpa mig?"],
}
for _questionnaire_type, _step_id in STRATEGIES_STEP_IDS.items():
    DEFAULT_GUIDED_STEP_QUESTIONS[_questionnaire_type][_step_id] = list(STRATEGIES_STEP_QUESTIONS["it"])


def seed_guided_step_questions(db, models) -> None:
    """Inserisce le domande di default mancanti per questionario/step/lingua."""

    import json
    import os
    translations = {}
    json_path = os.path.join(os.path.dirname(__file__), "translations_seed.json")
    if os.path.exists(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                translations = json.load(f).get("guided_step_questions", {})
        except Exception:
            pass
    for questionnaire_type, step_id in STRATEGIES_STEP_IDS.items():
        translations.setdefault(questionnaire_type, {})[step_id] = {
            lang: list(texts) for lang, texts in STRATEGIES_STEP_QUESTIONS.items() if lang != "it"
        }

    changed = False
    for questionnaire_type, step_questions in DEFAULT_GUIDED_STEP_QUESTIONS.items():
        for step_id, questions in step_questions.items():
            # 1. Seed Italiano
            existing = (
                db.query(models.GuidedStepQuestion.id)
                .filter(
                    models.GuidedStepQuestion.questionnaire_type == questionnaire_type,
                    models.GuidedStepQuestion.step_id == step_id,
                    models.GuidedStepQuestion.language == "it",
                )
                .first()
            )
            if not existing:
                for order, text in enumerate(questions):
                    db.add(
                        models.GuidedStepQuestion(
                            questionnaire_type=questionnaire_type,
                            step_id=step_id,
                            language="it",
                            text=text,
                            sort_order=order,
                            is_active=True,
                        )
                    )
                    changed = True

            # 2. Seed Traduzioni
            lang_dict = translations.get(questionnaire_type, {}).get(step_id, {})
            if step_id in DESCRIPTION_STEPS.get(questionnaire_type.upper(), ()):
                lang_dict = {lang: texts for lang, texts in COMPREHENSION_SUGGESTIONS.items() if lang != 'it'}
            for lang, trans_questions in lang_dict.items():
                existing_trans = (
                    db.query(models.GuidedStepQuestion.id)
                    .filter(
                        models.GuidedStepQuestion.questionnaire_type == questionnaire_type,
                        models.GuidedStepQuestion.step_id == step_id,
                        models.GuidedStepQuestion.language == lang,
                    )
                    .first()
                )
                if existing_trans:
                    continue
                for order, text in enumerate(trans_questions):
                    db.add(
                        models.GuidedStepQuestion(
                            questionnaire_type=questionnaire_type,
                            step_id=step_id,
                            language=lang,
                            text=text,
                            sort_order=order,
                            is_active=True,
                        )
                    )
                    changed = True

    if changed:
        db.commit()


# Sentence starters are inserted once per installation, including populated steps.
# The marker also preserves subsequent admin deletions and edits.
RESPONSE_OPENINGS = {
    "it": ["Mi riconosco soprattutto in…", "Un episodio concreto che mi viene in mente è…"],
    "en": ["What I recognise most in myself is…", "A specific experience that comes to mind is…"],
    "es": ["Me reconozco sobre todo en…", "Una experiencia concreta que me viene a la mente es…"],
    "fr": ["Je me reconnais surtout dans…", "Une expérience concrète qui me vient à l’esprit est…"],
    "de": ["Ich erkenne mich besonders darin wieder, dass…", "Ein konkretes Erlebnis, das mir einfällt, ist…"],
    "sv": ["Det jag känner igen mest hos mig själv är…", "En konkret händelse jag kommer att tänka på är…"],
}


def seed_response_openings(db, models) -> int:
    key = "response_openings_v1_applied"
    if db.query(models.Config).filter(models.Config.key == key).first():
        return 0
    inserted = 0
    for step in db.query(models.GuidedStep).all():
        if step.questionnaire_type not in ("QSA", "QSAr", "QPCC", "QAP", "QPCS", "ZTPI"):
            continue
        if is_description_phase(step.questionnaire_type, step.id, step.system_prompt_mode):
            continue
        if step.sort_order == 0 or "summary" in step.system_prompt_mode or "sintesi" in step.id or "synthesis" in step.id \
                or step.system_prompt_mode == "strategies":
            continue
        existing = db.query(models.GuidedStepQuestion).filter(
            models.GuidedStepQuestion.questionnaire_type == step.questionnaire_type,
            models.GuidedStepQuestion.step_id == step.id,
        ).all()
        order = max((row.sort_order for row in existing), default=-1) + 1
        for lang, texts in RESPONSE_OPENINGS.items():
            for offset, text in enumerate(texts):
                if any(row.language == lang and row.text == text for row in existing):
                    continue
                db.add(models.GuidedStepQuestion(questionnaire_type=step.questionnaire_type,
                    step_id=step.id, language=lang, text=text, sort_order=order + offset, is_active=True))
                inserted += 1
    db.add(models.Config(key=key, value="true"))
    db.commit()
    return inserted
