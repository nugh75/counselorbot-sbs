# Deploy CounselorBot — Istanza PRIN 2022 (`prin-orientamento.uniroma3.it`)

Questa cartella contiene la configurazione di deploy dedicata alla VM PRIN Roma Tre, pensata per girare **sullo stesso branch `main`** delle altre istanze (`Mac Mini`, `ai4educ`) senza divergere nel codice applicativo.

## Profilo dell'istanza
* **Profilo**: `school-server` + `AUTH_PROVIDER=institute` (autenticazione autonoma con istituti e codici accesso, senza dipendenza da `ai4auth`).
* **AI backend**: Ollama in rete locale (`OLLAMA_BASE_URL`) + selezione pesata dei modelli configurabile da pannello admin tramite chiave DB `ai_weighted_random_models` (inattiva sulle altre istanze dove la chiave non è impostata).
* **Reverse proxy**: Nginx Proxy Manager su `proxy-network` espone la home del portale su `/` e instrada `/counselorbot` e tutte le route applicative al container `counselorbot_frontend`.

## Aggiornamento dell'istanza
Dalla root del repository:

```bash
git pull origin main
docker compose -f deploy/prin-roma3/docker-compose.yml --env-file .env up -d --build
```
