# 🚀 Guide de Lancement BrainStormer OS

## Étape par Étape pour Démarrer

---

## **Étape 0 : Prérequis**

✅ **Vérifiez que vous avez :**
- macOS Ventura ou Sonoma
- Python 3.11+ (vous avez Python 3.14 ✓)
- Ollama installé et fonctionnel ✓

---

## **Étape 1 : Naviguer vers le projet**

```bash
cd "/Users/dredguer/Documents/1. Dossier personnel important/1. Adrien/1. Entreprise Adrien/1. NVNC/12. BrainStorm"
```

---

## **Étape 2 : Créer l'environnement virtuel**

```bash
# Créer l'environnement (déjà fait ✓)
python3 -m venv venv

# Activer l'environnement
source venv/bin/activate
```

**Vous devriez voir `(venv)` devant votre prompt**

---

## **Étape 3 : Installer les dépendances (version corrigée)**

```bash
# Installer avec la version corrigée de httpx
pip install -r requirements.txt
```

**Si vous avez encore des conflits :**
```bash
# Installer manuellement les dépendances
pip install fastapi==0.109.0 uvicorn[standard]==0.27.0 python-multipart==0.0.6
pip install sqlalchemy==2.0.25 pydantic==2.5.3 pydantic-settings==2.1.0
pip install httpx==0.25.2  # Version compatible avec ollama
pip install ollama==0.1.6
pip install pytest==7.4.4 pytest-asyncio==0.23.3
pip install codecarbon==2.5.1 networkx==3.2.1
pip install python-dotenv==1.0.0 anyio==4.2.0 h11==0.14.0
pip install pyyaml==6.0.1 markdown==3.5.1
```

---

## **Étape 4 : Télécharger le modèle Mistral**

```bash
# Vérifier si mistral:7b est déjà présent
ollama list

# Si mistral:7b n'est pas dans la liste, le télécharger
ollama pull mistral:7b
```

**Votre configuration actuelle :**
- ✅ gemma4:26b
- ✅ nomic-embed-text-v2-moe:latest
- ✅ nomic-embed-text:latest
- ✅ qwen3.5:9b
- ❌ mistral:7b (à télécharger)

---

## **Étape 5 : Démarrer BrainStormer OS**

```bash
python brainstormer.py start
```

---

## **✅ Succès !**

Vous devriez voir :

```
============================================================
BrainStormer OS v0.2.0-alpha
============================================================
API: http://localhost:8000/api/v1
UI:  http://localhost:8000/ui
Docs: http://localhost:8000/api/v1/docs
============================================================
✓ Database: sqlite:///./data/brainstormer.db
✓ API Token: xxxxxx...
✓ Ollama: connected (X models)
============================================================
Press Ctrl+C to stop the server
============================================================
```

---

## **Étape 6 : Accéder à l'interface**

Ouvrez votre navigateur et allez sur :

- **🌐 Interface Utilisateur** : http://localhost:8000/ui
- **📖 Documentation API** : http://localhost:8000/api/v1/docs
- **❤️ Santé** : http://localhost:8000/api/v1/health

---

## **🎯 Premier Projet : Optimisation Steam Deck**

### Via l'UI (recommandé) :

1. Ouvrir http://localhost:8000/ui
2. Cliquer sur "➕ Nouveau projet"
3. Remplir :
   - **Titre** : Optimisation Steam Deck
   - **Description** : Trouver le paramétrage optimal entre autonomie et performance
   - **Contraintes** (une par ligne) :
     ```
     30 FPS minimum
     Luminosité ≥ 70%
     ```
   - **Objectifs** (une par ligne) :
     ```
     Maximiser l'autonomie
     Stabilité des performances
     ```
   - **Axes initiaux** : `TDP, Résolution, Fréquence GPU`
   - **Wildcards initiaux** : `Mode avion, Désactiver Bluetooth, FSR`
   - **Outils de test** : ✅ MangoHud, ✅ CodeCarbon
4. Cliquer sur "Créer le projet"
5. Aller dans "Génération" → Sélectionner votre projet → "Générer des idées"
6. Puis "Générer roadmap"
7. Enfin "Valider et lancer" pour démarrer les tests

### Via l'API (curl) :

```bash
# 1. Récupérer le token API
TOKEN=$(curl -s http://localhost:8000/api/token | jq -r '.token')

# 2. Créer un projet
curl -X POST http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Optimisation Steam Deck",
    "description": "Trouver le paramétrage optimal entre autonomie et performance",
    "constraints": ["30 FPS minimum", "Luminosité ≥ 70%"],
    "objectives": ["Maximiser l\'autonomie", "Stabilité des performances"],
    "axes": ["TDP", "Résolution", "Fréquence GPU"],
    "wildcards": ["Mode avion", "Désactiver Bluetooth", "FSR"],
    "test_tools": ["MangoHud", "CodeCarbon"]
  }'

# 3. Générer des idées (remplacer <PROJECT_ID>)
curl -X POST http://localhost:8000/api/v1/projects/<PROJECT_ID>/ideas \
  -H "Authorization: Bearer $TOKEN"

# 4. Générer une roadmap
curl -X POST http://localhost:8000/api/v1/projects/<PROJECT_ID>/roadmap \
  -H "Authorization: Bearer $TOKEN"

# 5. Lancer les tests
curl -X POST http://localhost:8000/api/v1/projects/<PROJECT_ID>/run \
  -H "Authorization: Bearer $TOKEN"

# 6. Voir les résultats
curl http://localhost:8000/api/v1/projects/<PROJECT_ID>/results \
  -H "Authorization: Bearer $TOKEN" | jq '.'
```

---

## **🛠️ Dépannage**

### Problème : `ModuleNotFoundError: No module named 'fastapi'`

**Solution :**
```bash
# Vérifiez que l'environnement virtuel est activé
which python  # Doit afficher .../venv/bin/python

# Si non, réactivez-le
source venv/bin/activate

# Puis réinstallez
pip install -r requirements.txt
```

### Problème : `ollama: command not found`

**Solution :**
```bash
# Vérifiez l'installation Ollama
which ollama  # Doit afficher /usr/local/bin/ollama

# Si non installé
curl -fsSL https://ollama.com/install.sh | sh
```

### Problème : Conflit de dépendances

**Solution :**
```bash
# Désactiver l'environnement
deactivate

# Supprimer l'environnement
rm -rf venv

# Recommencer
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Problème : Port 8000 déjà utilisé

**Solution :**
```bash
# Démarrer sur un autre port
python brainstormer.py start --port 8080

# Ou tuer le processus existant
lsof -ti:8000 | xargs kill -9
```

---

## **📚 Commandes CLI Utiles**

| Commande | Description |
|----------|-------------|
| `python brainstormer.py start` | Démarrer le serveur |
| `python brainstormer.py start --port 8080` | Démarrer sur port 8080 |
| `python brainstormer.py test <id>` | Lancer tests pour un projet |
| `python brainstormer.py generate <id>` | Générer idées/roadmap |
| `python brainstormer.py export <id>` | Exporter en Markdown |
| `python brainstormer.py token` | Afficher le token API |
| `python brainstormer.py token --new` | Nouveau token API |
| `python brainstormer.py health` | Vérifier la santé |
| `python brainstormer.py version` | Version |

---

## **🎉 Vous êtes prêt !**

Une fois démarré, vous avez accès à :

- **✨ Génération d'idées** via LLM (Mistral 7B)
- **🔍 Filtrage logique** des solutions invalides
- **🧪 Exécution de tests** avec métriques simulées
- **📊 Visualisation** des résultats
- **💾 Mémoire persistante** (aucune répétition)
- **📝 Export Markdown** pour Obsidian

---

## **📖 Prochaines Étapes**

1. ✅ Créer votre premier projet
2. ✅ Générer des idées avec Mistral
3. ✅ Valider la roadmap
4. ✅ Lancer les tests
5. ✅ Analyser les résultats
6. ✅ Exporter vers Obsidian

---

## **🔗 Liens Utiles**

- **Documentation** : Lisez `readme.md` et `INSTALL.md`
- **Ollama** : https://ollama.ai/
- **FastAPI** : https://fastapi.tiangolo.com/
- **SQLite** : https://www.sqlite.org/

---

**Bon usage de BrainStormer OS !** 🎊

> *"Un système d'optimisation autonome et logique pour résoudre n'importe quelle problématique"*
> — BrainStormer OS v0.2.0-alpha
