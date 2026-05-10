# Installation et Utilisation de BrainStormer OS

## Prérequis

- **macOS** Ventura ou Sonoma (Linux prévu en v1.0)
- **Python 3.11+** (recommandé via pyenv)
- **Ollama** : [ollama.ai](https://ollama.ai/) - pour les LLMs locaux
- **Modèle Mistral** : `ollama pull mistral:7b`

## Installation

```bash
# 1. Cloner ou naviguer vers le dossier
cd brainstormer-os

# 2. Créer l'environnement virtuel
python -m venv venv
source venv/bin/activate  # Sur Windows: venv\Scripts\activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Configurer Ollama et télécharger Mistral
ollama pull mistral:7b
```

## Démarrage

### Option 1: Utiliser le script principal

```bash
# Démarrer le serveur (port 8000 par défaut)
python brainstormer.py start

# Démarrer sur un port différent
python brainstormer.py start --port 8080

# Voir les autres commandes
python brainstormer.py --help
```

### Option 2: Démarrer directement le backend

```bash
# Démarrer le serveur FastAPI
python -m backend.main
```

## Accès à l'interface

- **UI Web** : http://localhost:8000/ui
- **API Docs** : http://localhost:8000/api/v1/docs
- **Santé API** : http://localhost:8000/api/v1/health

## Commandes CLI

| Commande | Description |
|----------|-------------|
| `python brainstormer.py start` | Démarrer le serveur |
| `python brainstormer.py test <project_id>` | Exécuter les tests pour un projet |
| `python brainstormer.py generate <project_id>` | Générer des idées/roadmap |
| `python brainstormer.py export <project_id>` | Exporter les résultats |
| `python brainstormer.py token` | Afficher le token API |
| `python brainstormer.py token --new` | Générer un nouveau token |
| `python brainstormer.py health` | Vérifier la santé du système |
| `python brainstormer.py version` | Afficher la version |

## Utilisation de l'API REST

### Authentification

Toutes les requêtes API nécessitent un token Bearer :

```bash
# Récupérer le token
curl http://localhost:8000/api/token

# Utiliser le token
curl -H "Authorization: Bearer <VOTRE_TOKEN>" http://localhost:8000/api/v1/projects
```

### Endpoints principaux

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/projects` | Créer un nouveau projet |
| GET | `/projects` | Lister tous les projets |
| GET | `/projects/{id}` | Détails d'un projet |
| POST | `/projects/{id}/run` | Lancer les tests |
| POST | `/projects/{id}/stop` | Stopper les tests |
| GET | `/projects/{id}/results` | Récupérer les résultats |
| GET | `/projects/{id}/memory` | Consulter la mémoire |
| POST | `/projects/{id}/ideas` | Générer des idées |
| POST | `/projects/{id}/roadmap` | Générer une roadmap |
| DELETE | `/projects/{id}` | Supprimer un projet |
| GET | `/health` | Santé de l'API |
| GET | `/token` | Obtenir le token API |

### Exemple: Créer un projet

```bash
curl -X POST http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer <VOTRE_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Optimisation Steam Deck",
    "description": "Trouver le paramétrage optimal entre autonomie et performance",
    "constraints": ["30 FPS minimum", "Luminosité ≥ 70%"],
    "objectives": ["Maximiser l\'autonomie", "Stabilité des performances"],
    "axes": ["TDP", "Résolution", "Fréquence GPU"],
    "wildcards": ["Mode avion", "Désactiver Bluetooth", "FSR"]
  }'
```

### Exemple: Lancer les tests

```bash
curl -X POST http://localhost:8000/api/v1/projects/<PROJECT_ID>/run \
  -H "Authorization: Bearer <VOTRE_TOKEN>"
```

### Exemple: Récupérer les résultats

```bash
curl http://localhost:8000/api/v1/projects/<PROJECT_ID>/results \
  -H "Authorization: Bearer <VOTRE_TOKEN>"
```

## Configuration

Créer un fichier `.env` à la racine du projet :

```env
# API Configuration
BRAINSTORMER_API_TOKEN=votre_token_aleatoire
BRAINSTORMER_PORT=8000
BRAINSTORMER_HOST=0.0.0.0

# Ollama Configuration
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=mistral:7b

# Database Configuration
DATABASE_URL=sqlite:///./data/brainstormer.db

# Obsidian Configuration
OBSIDIAN_VAULT_PATH=~/Documents/Obsidian/NVNC

# Background Agent
BACKGROUND_AGENT_ENABLED=true

# Logging
LOG_LEVEL=INFO
```

## Structure des données

Les projets sont stockés dans SQLite avec la structure suivante :

```json
{
  "id": "uuid",
  "title": "Nom du projet",
  "description": "Description",
  "constraints": ["contrainte1", "contrainte2"],
  "objectives": ["objectif1", "objectif2"],
  "axes": ["axe1", "axe2"],
  "wildcards": ["wildcard1", "wildcard2"],
  "test_tools": ["MangoHud", "CodeCarbon"],
  "status": "pending|running|paused|completed|failed",
  "created_at": "ISO8601",
  "updated_at": "ISO8601"
}
```

## Dépannage

### Ollama ne répond pas
- Vérifiez que Ollama est démarré : `ollama serve`
- Vérifiez le modèle : `ollama list`
- Essayez de télécharger le modèle : `ollama pull mistral:7b`

### Problème de token API
- Supprimez le fichier `.env` et redémarrez le serveur
- Un nouveau token sera généré automatiquement

### Base de données corrompue
- Supprimez le fichier `data/brainstormer.db`
- Un nouveau fichier sera créé au prochain démarrage

## Licence

BrainStormer OS est distribué sous licence **AGPL-3.0**.
Toute utilisation, modification ou redistribution doit respecter les termes de cette licence.
