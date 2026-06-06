# **📖 Documentation Complète - BrainStormer OS v0.2.0-alpha**

*Guide ultime pour installer, configurer, utiliser et dépanner BrainStormer OS*

---

## **📌 Table des Matières**

1. [🚀 Installation et Configuration](#-installation-et-configuration)
2. [🎮 Lancement du Logiciel](#-lancement-du-logiciel)
3. [📝 Utilisation de Base](#-utilisation-de-base)
4. [🔌 Gestion des Appareils Distants](#-gestion-des-appareils-distants)
5. [⚙️ Configuration Avancée](#-configuration-avancée)
6. [🔌 API REST Complète](#-api-rest-complète)
7. [🧹 Maintenance et Dépannage](#-maintenance-et-dépannage)
8. [🎯 Exemples Concrets](#-exemples-concrets)
9. [🔄 Mises à Jour](#-mises-à-jour)

---

## **🚀 Installation et Configuration**

### **Prérequis Système**

| Élément | Version Requise | Vérification |
|---------|----------------|--------------|
| Python | 3.11+ (3.14 supporté) | `python --version` |
| pip | Dernière version | `pip --version` |
| Git | Optionnel | `git --version` |
| Ollama | 0.3.0+ | `ollama --version` |
| Système | macOS/Linux/Windows | - |

---

### **📥 Installation Pas à Pas**

#### **1. Cloner le dépôt (optionnel)**
```bash
# Si tu utilises git
git clone https://github.com/ton-repo/brainstormer-os.git
cd brainstormer-os

# Sinon, télécharge simplement le dossier et extrais-le
```

#### **2. Créer l'environnement virtuel**
```bash
# Créer un environnement Python isolé
python -m venv venv

# Activer l'environnement
# Sur macOS/Linux:
source venv/bin/activate

# Sur Windows:
# .\venv\Scripts\activate
```

#### **3. Installer les dépendances**
```bash
# Installer toutes les dépendances
pip install -r requirements.txt

# Si tu as des erreurs avec asyncssh:
pip install asyncssh

# Pour les dépendances optionnelles:
pip install codecarbon  # Pour la mesure d'empreinte carbone
```

#### **4. Configurer Ollama et les modèles LLM**
```bash
# Installer Ollama (macOS/Linux)
curl -fsSL https://ollama.com/install.sh | sh

# Sur Windows: Télécharge depuis https://ollama.com

# Télécharger le modèle Mistral
ollama pull mistral:7b

# Vérifier l'installation
ollama list
# → mistral:7b
```

#### **5. Configurer l'environnement**
```bash
# Copier le fichier d'exemple
cp .env.example .env

# Éditer le fichier .env (optionnel)
nano .env  # ou code .env, vim .env, etc.
```

**Variables d'environnement disponibles :**
```ini
# Configuration de base
DATABASE_URL=sqlite:///./data/brainstormer.db
API_PORT=8000
API_HOST=0.0.0.0

# Configuration Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=mistral:7b

# Token API (généré automatiquement au premier lancement)
API_TOKEN=

# Log level (DEBUG, INFO, WARNING, ERROR)
LOG_LEVEL=INFO
```

---

## **🎮 Lancement du Logiciel**

### **Démarrer le serveur**
```bash
# Activer l'environnement si ce n'est pas déjà fait
source venv/bin/activate

# Lancer BrainStormer OS
python brainstormer.py start
```

**Sortie attendue :**
```
============================================================
BrainStormer OS v0.2.0-alpha
============================================================
API: http://0.0.0.0:8000/api/v1
UI:  http://0.0.0.0:8000/ui
Docs: http://0.0.0.0:8000/api/v1/docs
============================================================
✓ Database: sqlite:///./data/brainstormer.db
✓ API Token: XiKQk0crcEE2oX9O...
✓ Ollama: connected (5 models)
============================================================
Press Ctrl+C to stop the server
============================================================
```

### **Accéder à l'interface**

| Type | URL | Description |
|------|-----|-------------|
| **Interface Web** | http://localhost:8000/ui | UI principale |
| **API** | http://localhost:8000/api/v1 | Endpoints REST |
| **Documentation** | http://localhost:8000/api/v1/docs | Docs Swagger |
| **Health Check** | http://localhost:8000/api/v1/health | Statut du service |

---

## **📝 Utilisation de Base**

### **Créer un Nouveau Projet**

1. **Ouvrir l'interface** : http://localhost:8000/ui
2. **Cliquer sur** "➕ Nouveau projet" dans la sidebar
3. **Remplir les informations :**

#### **📋 Informations de Base**

| Champ | Description | Exemple |
|-------|-------------|---------|
| **Titre** | Nom du projet | "Optimisation Steam Deck" |
| **Description** | Contexte du projet | "Trouver le meilleur compromis autonomie/performance" |
| **Contraintes** | Limites à respecter (une par ligne) | `30 FPS minimum` `Luminosité ≥ 70%` |
| **Objectifs** | Ce que tu veux optimiser (une par ligne) | `Maximiser l'autonomie` `Stabilité des performances` |
| **Axes** | Variables à tester (séparés par virgule) | `TDP, Résolution, Fréquence GPU, Mode avion` |
| **Wildcards** | Idées originales à tester (séparés par virgule) | `Mode avion, Désactiver Bluetooth, FSR` |

#### **🔧 Outils de Test**

Coche les outils que tu veux utiliser :
- ✅ **MangoHud** : Mesure FPS, température, utilisation GPU/CPU
- ✅ **CodeCarbon** : Mesure l'empreinte carbone
- ☐ **Pytest** : Tests automatisés (si tu as des scripts Python)
- ☐ **Script custom** : Tes propres scripts de test

---

## **🔌 Gestion des Appareils Distants**

### **📡 Configuration de la Connexion**

Pour connecter BrainStormer OS à ton appareil (Steam Deck, PC, etc.) :

#### **💻 Types d'appareils supportés**

| Type | Système | Port SSH par défaut | Utilisateur par défaut |
|------|---------|-------------------|---------------------|
| Steam Deck | Linux (SteamOS) | 22 | deck |
| PC Linux | Linux | 22 | ton_utilisateur |
| PC Windows | Windows 10/11 | 22 | ton_utilisateur |
| Mac | macOS | 22 | ton_utilisateur |
| Raspberry Pi | Raspberry Pi OS | 22 | pi |
| Serveur | Linux | 22 | root/admin |
| Custom | Autre | 22 | - |

#### **🔑 Configuration SSH par Appareil**

##### **Steam Deck**
```bash
# 1. Passer en mode Desktop
# 2. Ouvrir un terminal (Konsole)

# Installer OpenSSH
sudo pacman -S openssh

# Démarrer et activer le service SSH
sudo systemctl enable --now sshd

# Définir un mot de passe pour l'utilisateur 'deck'
passwd deck
# → Entre ton mot de passe 2 fois

# Vérifier que SSH fonctionne
systemctl status sshd
```

##### **Windows 10/11**
```powershell
# 1. Ouvrir PowerShell en tant qu'administrateur

# Activer OpenSSH Server
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0

# Démarrer le service
Start-Service sshd

# Configurer le démarrage automatique
Set-Service -Name sshd -StartupType Automatic

# Vérifier
Get-Service sshd
```

##### **Mac**
```bash
# Activer le partage à distance
sudo systemsetup -setremotelogin on

# Vérifier
sudo systemsetup -getremotelogin
# → Remote Login: On
```

##### **Linux (Ubuntu/Debian)**
```bash
sudo apt update && sudo apt install openssh-server
sudo systemctl enable --now ssh
sudo systemctl status ssh
```

#### **🛡️ Authentification SSH**

**Option 1 : Mot de passe (simple mais moins sécurisé)**
- Sélectionne "Mot de passe" dans le menu
- Entre ton mot de passe

**Option 2 : Clé SSH (recommandé)**
- Sélectionne "Clé SSH" dans le menu
- Entre le chemin vers ta clé privée (ex: `~/.ssh/id_rsa`)

**Générer une paire de clés SSH :**
```bash
# Sur ta machine (pas sur l'appareil distant)
ssh-keygen -t ed25519 -C "brainstormer-os"

# Copier la clé publique sur l'appareil distant
ssh-copy-id deck@192.168.1.xxx
# ou manuellement :
cat ~/.ssh/id_rsa.pub | ssh deck@192.168.1.xxx "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
```

---

### **⚡ Commandes Personnalisées**

Tu peux définir des commandes à exécuter automatiquement :

| Type | Quand ? | Exemples |
|------|---------|----------|
| **Setup** | Avant chaque test | `sudo cpupower frequency-set -g performance` `mangohud --toggle` |
| **Mesure** | Pendant le test | `cat /tmp/mangohud.log \| grep fps` `vcgencmd measure_temp` |
| **Nettoyage** | Après chaque test | `sudo cpupower frequency-set -g powersave` `mangohud --toggle` |

**Exemples par appareil :**

#### **Steam Deck**
```bash
# Setup - Activer les performances
sudo cpupower frequency-set -g performance
gpu-cli set powercap 15W

# Mesure - Récupérer FPS et température
cat /tmp/mangohud.log | grep -E "(FPS|GPU Core|GPU Mem)" | tail -1
vcgencmd measure_temp

# Cleanup - Retour aux paramètres par défaut
sudo cpupower frequency-set -g powersave
gpu-cli set powercap default
```

#### **PC Windows**
```powershell
# Setup - Mode performance
powercfg /setactive SCHEME_MIN

# Mesure - Récupérer infos
wmic cpu get loadpercentage
Get-NetAdapter | Select-Object Name, Status, Speed

# Cleanup - Retour normal
powercfg /setactive SCHEME_BALANCED
```

#### **Mac**
```bash
# Setup
sudo pmset -a cpulimit 100

# Mesure
sysctl -n hw.cputemperature
pmset -g batt | grep -E "(InternalBattery|temperature)"

# Cleanup
sudo pmset -a cpulimit 80
```

---

## **⚙️ Configuration Avancée**

### **🗃️ Gestion de la Base de Données**

#### **Emplacement par défaut**
```
./data/brainstormer.db
```

#### **Changer l'emplacement**
Modifie `.env` :
```ini
DATABASE_URL=sqlite:////chemin/vers/ta/base.db
```

#### **Réinitialiser la base de données**
```bash
# ATTENTION : Cela supprimera TOUTES tes données !
rm -rf ./data/brainstormer.db

# Redémarrer le serveur pour recréer la base
python brainstormer.py start
```

#### **Sauvegarder la base de données**
```bash
# Créer une sauvegarde
cp ./data/brainstormer.db ./backups/brainstormer_$(date +%Y%m%d_%H%M%S).db

# Restaurer une sauvegarde
cp ./backups/brainstormer_20240515.db ./data/brainstormer.db
```

---

### **🌐 Configuration Réseau**

#### **Changer le port API**
Modifie `.env` :
```ini
API_PORT=8080
```

#### **Autoriser l'accès distant**
```ini
API_HOST=0.0.0.0  # Écoute sur toutes les interfaces
```

**⚠️ Sécurité :** Si tu exposes l'API sur ton réseau local ou internet :
- Utilise un reverse proxy (Nginx, Caddy)
- Active HTTPS
- Change le token API régulièrement

---

### **🤖 Configuration Ollama**

#### **Changer le modèle LLM**
```ini
OLLAMA_MODEL=llama3:8b  # ou phi3:mini, qwen:7b, etc.
```

#### **Utiliser un serveur Ollama distant**
```ini
OLLAMA_BASE_URL=http://192.168.1.100:11434
```

#### **Lister les modèles disponibles**
```bash
ollama list
```

#### **Télécharger un nouveau modèle**
```bash
ollama pull llama3:8b
ollama pull phi3:mini
```

---

## **🔌 API REST Complète**

### **📋 Endpoints de Base**

| Méthode | Endpoint | Description | Auth |
|---------|----------|-------------|------|
| `GET` | `/api/v1/health` | Santé de l'API | ❌ |
| `GET` | `/api/v1/token` | Obtenir le token API | ❌ |
| `POST` | `/api/v1/token/regenerate` | Régénérer le token | ✅ |

---

### **📁 Endpoints Projets**

| Méthode | Endpoint | Description | Auth |
|---------|----------|-------------|------|
| `POST` | `/api/v1/projects` | Créer un projet | ✅ |
| `GET` | `/api/v1/projects` | Lister tous les projets | ✅ |
| `GET` | `/api/v1/projects/{id}` | Détails d'un projet | ✅ |
| `PUT` | `/api/v1/projects/{id}` | Mettre à jour un projet | ✅ |
| `DELETE` | `/api/v1/projects/{id}` | Supprimer un projet | ✅ |
| `POST` | `/api/v1/projects/{id}/run` | Lancer les tests | ✅ |
| `POST` | `/api/v1/projects/{id}/stop` | Arrêter les tests | ✅ |
| `POST` | `/api/v1/projects/{id}/resume` | Reprendre les tests | ✅ |
| `GET` | `/api/v1/projects/{id}/results` | Récupérer les résultats | ✅ |
| `GET` | `/api/v1/projects/{id}/memory` | Mémoire du projet | ✅ |
| `POST` | `/api/v1/projects/{id}/roadmap` | Générer une roadmap | ✅ |
| `POST` | `/api/v1/projects/{id}/roadmap/validate` | Valider une roadmap | ✅ |
| `POST` | `/api/v1/projects/{id}/ideas` | Générer des idées | ✅ |
| `GET` | `/api/v1/projects/{id}/export` | Exporter les résultats | ✅ |

---

### **🔌 Endpoints Gestion Appareils**

| Méthode | Endpoint | Description | Auth |
|---------|----------|-------------|------|
| `POST` | `/api/v1/projects/{id}/test-connection` | Tester la connexion SSH | ✅ |
| `POST` | `/api/v1/projects/{id}/execute-setup` | Exécuter les commandes de setup | ✅ |
| `POST` | `/api/v1/projects/{id}/execute-measure` | Exécuter les commandes de mesure | ✅ |
| `POST` | `/api/v1/projects/{id}/execute-cleanup` | Exécuter les commandes de nettoyage | ✅ |

---

### **💻 Endpoints Système**

| Méthode | Endpoint | Description | Auth |
|---------|----------|-------------|------|
| `GET` | `/api/v1/ollama/health` | Santé d'Ollama | ✅ |
| `GET` | `/api/v1/system/info` | Infos système | ✅ |

---

### **📝 Exemples de Requêtes API**

#### **1. Obtenir le Token API**
```bash
curl http://localhost:8000/api/v1/token
# → {"token": "XiKQk0crcEE2oX9O..."}
```

#### **2. Créer un Projet (avec appareil)**
```bash
TOKEN="XiKQk0crcEE2oX9O..."

curl -X POST http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Optimisation Steam Deck",
    "description": "Test complet avec connexion SSH",
    "constraints": ["30 FPS minimum", "Température < 80°C"],
    "objectives": ["Maximiser l\'autonomie"],
    "axes": ["TDP", "Résolution"],
    "wildcards": ["Mode avion"],
    "test_tools": ["MangoHud", "CodeCarbon"],
    "device_type": "steam-deck",
    "device_host": "192.168.1.50",
    "device_port": 22,
    "device_user": "deck",
    "device_auth_type": "password",
    "device_password": "ton_mot_de_passe",
    "setup_commands": [
      "sudo cpupower frequency-set -g performance",
      "mangohud --toggle"
    ],
    "measure_commands": [
      "cat /tmp/mangohud.log | grep fps",
      "vcgencmd measure_temp"
    ],
    "cleanup_commands": [
      "sudo cpupower frequency-set -g powersave"
    ]
  }'
```

#### **3. Tester la Connexion SSH**
```bash
PROJECT_ID="ton_id_de_projet"

curl -X POST http://localhost:8000/api/v1/projects/$PROJECT_ID/test-connection \
  -H "Authorization: Bearer $TOKEN"
# → {"success": true, "message": "Connection successful", "output": "BrainStormer OS - Connection Test"}
```

#### **4. Exécuter les Commandes de Mesure**
```bash
curl -X POST http://localhost:8000/api/v1/projects/$PROJECT_ID/execute-measure \
  -H "Authorization: Bearer $TOKEN"
# → {"success": true, "results": [...], "parsed_metrics": {"fps": "52.5", ...}}
```

#### **5. Lister tous les Projets**
```bash
curl http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer $TOKEN"
```

#### **6. Récupérer les Résultats**
```bash
curl http://localhost:8000/api/v1/projects/$PROJECT_ID/results \
  -H "Authorization: Bearer $TOKEN"
```

---

## **🧹 Maintenance et Dépannage**

### **🚫 Problèmes Courants et Solutions**

#### **1. Le serveur ne démarre pas**

**Symptôme :**
```
ModuleNotFoundError: No module named 'fastapi'
```

**Solution :**
```bash
# Activer l'environnement
source venv/bin/activate

# Installer les dépendances
pip install -r requirements.txt
```

---

#### **2. Port déjà utilisé**

**Symptôme :**
```
ERROR: [Errno 48] error while attempting to bind on address ('0.0.0.0', 8000): address already in use
```

**Solution :**
```bash
# Trouver le processus qui bloque le port
lsof -i :8000

# Tuer le processus (remplacer PID par le numéro affiché)
kill -9 PID

# Ou changer de port dans .env
echo "API_PORT=8001" >> .env
```

---

#### **3. Ollama non connecté**

**Symptôme :**
```
✗ Ollama: not connected
```

**Solution :**
```bash
# Démarrer Ollama
ollama serve

# Dans un autre terminal, lancer BrainStormer
python brainstormer.py start
```

---

#### **4. Erreur de connexion SSH**

**Symptôme :**
```
Connection failed: SSH error: Connection refused
```

**Solutions :**
- Vérifie que SSH est installé et démarré sur l'appareil distant
- Vérifie l'adresse IP : `ping 192.168.1.xxx`
- Vérifie que le port est ouvert : `nc -zv 192.168.1.xxx 22`
- Vérifie le pare-feu

---

#### **5. asyncssh non disponible**

**Symptôme :**
```
SSH error: asyncssh library not installed
```

**Solution :**
```bash
pip install asyncssh
```

---

#### **6. Problème avec SQLAlchemy / Python 3.14**

**Symptôme :**
```
AttributeError: ForwardRef._evaluate() missing 1 required keyword-only argument: 'recursive_guard'
```

**Solution :**
```bash
# Upgrader SQLAlchemy
pip install --upgrade sqlalchemy

# Ou utiliser Python 3.13
python3.13 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

### **🧹 Vider le Cache**

#### **Cache du Navigateur**
- **Chrome/Edge :** `Ctrl+Shift+R` ou `Cmd+Shift+R` (Mac)
- **Firefox :** `Ctrl+Shift+R` ou `Cmd+Shift+R` (Mac)
- **Safari :** `Cmd+Option+R` (Mac)

#### **Cache Pip**
```bash
# Vider le cache pip
pip cache purge

# Ou supprimer manuellement
rm -rf ~/.cache/pip
```

#### **Cache Python**
```bash
# Supprimer les fichiers .pyc
find . -name "*.pyc" -delete
find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
```

---

### **📊 Vérifier les Logs**

**Activer le mode debug :**
```ini
# Dans .env
LOG_LEVEL=DEBUG
```

**Voir les logs en temps réel :**
```bash
python brainstormer.py start 2>&1 | tee brainstormer.log
```

---

### **🔄 Réinstaller Complètement**

Si rien ne fonctionne :

```bash
# Supprimer tout
rm -rf venv/
rm -rf __pycache__/
rm -rf *.pyc
rm -rf data/

# Réinstaller
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Relancer
python brainstormer.py start
```

---

## **🎯 Exemples Concrets**

### **🎮 Exemple 1 : Optimisation Steam Deck**

**Objectif :** Trouver la meilleure configuration entre autonomie et performance.

**Étapes :**

1. **Configurer le Steam Deck :**
```bash
sudo pacman -S openssh mangohud
sudo systemctl enable --now sshd
passwd deck
```

2. **Créer le projet dans BrainStormer OS :**
- Titre : `Optimisation Steam Deck`
- Description : `Trouver le meilleur compromis autonomie/performance`
- Contraintes :
  ```
  30 FPS minimum
  Température < 80°C
  Luminosité ≥ 70%
  ```
- Objectifs :
  ```
  Maximiser l'autonomie
  Stabilité des performances
  ```
- Axes : `TDP, Résolution, Fréquence GPU, Mode avion`
- Wildcards : `Mode avion, Désactiver Bluetooth, FSR`
- Outils : ✅ MangoHud, ✅ CodeCarbon

3. **Configurer la connexion :**
- Type : `Steam Deck`
- Adresse IP : `192.168.1.xxx` (trouver avec `ip a` sur le Steam Deck)
- Utilisateur : `deck`
- Authentification : `Mot de passe` ou `Clé SSH`
- Port : `22`

4. **Configurer les commandes :**
- Setup :
  ```bash
  sudo cpupower frequency-set -g performance
  mangohud --toggle
  ```
- Mesure :
  ```bash
  cat /tmp/mangohud.log | grep -E "(FPS|GPU Core|GPU Mem)" | tail -1
  vcgencmd measure_temp
  ```
- Cleanup :
  ```bash
  sudo cpupower frequency-set -g powersave
  ```

5. **Lancer les tests :**
```bash
# Tester la connexion
curl -X POST http://localhost:8000/api/v1/projects/PROJECT_ID/test-connection \
  -H "Authorization: Bearer TOKEN"

# Exécuter un test complet
curl -X POST http://localhost:8000/api/v1/projects/PROJECT_ID/execute-setup \
  -H "Authorization: Bearer TOKEN"
```

---

### **💻 Exemple 2 : Optimisation PC Windows**

**Objectif :** Optimiser les performances d'un jeu PC.

**Étapes :**

1. **Configurer Windows :**
```powershell
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
Start-Service sshd
Set-Service -Name sshd -StartupType Automatic
```

2. **Créer le projet :**
- Titre : `Optimisation PC Gaming`
- Contraintes : `60 FPS minimum`, `Température GPU < 85°C`
- Objectifs : `Maximiser les FPS`, `Réduire la latence`
- Axes : `Résolution, Qualité graphique, VSync, Refresh Rate`

3. **Configurer la connexion :**
- Type : `PC`
- Adresse IP : `192.168.1.xxx`
- Utilisateur : `ton_utilisateur`
- Authentification : `Mot de passe`

4. **Configurer les commandes :**
- Setup :
  ```powershell
  powercfg /setactive SCHEME_MIN
  ```
- Mesure :
  ```powershell
  wmic cpu get loadpercentage
  Get-NetAdapter | Select-Object Name, Speed | Format-Table -AutoSize
  ```
- Cleanup :
  ```powershell
  powercfg /setactive SCHEME_BALANCED
  ```

---

### **🖥️ Exemple 3 : Serveur Local (sans SSH)**

**Objectif :** Optimiser des scripts locaux sans connexion SSH.

**Étapes :**

1. **Créer le projet :**
- Titre : `Optimisation Scripts Python`
- Contraintes : `Temps d'exécution < 5s`, `Mémoire < 500MB`
- Objectifs : `Minimiser le temps d'exécution`
- Axes : `Algorithme, Batch Size, Parallelisation`

2. **Ne pas configurer la connexion** (laisser vide)

3. **Configurer les commandes locales :**
- Setup :
  ```bash
  echo "Début du test : $(date)"
  ```
- Mesure :
  ```bash
  time python mon_script.py
  ```
- Cleanup :
  ```bash
  rm -f /tmp/temp_*.log
  ```

---

## **🔄 Mises à Jour**

### **Mettre à jour le code**

```bash
# Si tu utilises git
git pull origin main

# Réinstaller les dépendances
source venv/bin/activate
pip install -r requirements.txt

# Redémarrer
python brainstormer.py start
```

### **Mettre à jour les dépendances**

```bash
# Mettre à jour pip
pip install --upgrade pip

# Mettre à jour toutes les dépendances
pip install --upgrade -r requirements.txt
```

---

### **Changelog**

**v0.2.0-alpha** (Current)
- ✅ Ajout de la gestion des appareils distants
- ✅ Connexion SSH intégrée
- ✅ Commandes personnalisées (setup, mesure, cleanup)
- ✅ Nouveaux endpoints API pour la gestion des appareils
- ✅ Documentation complète
- ✅ Fix SQLAlchemy metadata issue

**v0.1.0**
- ✅ Core optimization engine
- ✅ SQLite database
- ✅ Basic UI
- ✅ Ollama integration

---

## **📞 Support et Contribution**

### **Signaler un Bug**

Si tu rencontres un problème :

1. **Vérifie** que tu as suivi toutes les étapes d'installation
2. **Consulte** la section [Dépannage](#-maintenance-et-dépannage)
3. **Prépare** les informations suivantes :
   - Version de Python : `python --version`
   - Version de BrainStormer OS : `v0.2.0-alpha`
   - Système d'exploitation
   - Message d'erreur complet
   - Étapes pour reproduire

### **Contribuer**

1. **Fork** le projet
2. **Crée** une branche : `git checkout -b feature/ton-feature`
3. **Commit** tes changements : `git commit -m 'Description'`
4. **Push** : `git push origin feature/ton-feature`
5. **Ouvre** une Pull Request

---

## **📜 Licence**

BrainStormer OS est distribué sous licence **AGPL-3.0**.

- Tu peux utiliser, modifier et distribuer librement
- Si tu modifies et distribues le code, tu dois publier tes modifications
- Si tu utilises BrainStormer OS comme service (SaaS), tu dois publier ton code source

---

## **🎉 Conclusion**

Félicitations ! Tu as maintenant toutes les clés en main pour :

✅ **Installer** BrainStormer OS
✅ **Configurer** la connexion à tes appareils
✅ **Automatiser** tes tests
✅ **Optimiser** n'importe quel projet
✅ **Dépanner** les problèmes courants

**Bonnes optimisations !** 🚀

---

*Documentation générée par Mistral Vibe - v0.2.0-alpha*
