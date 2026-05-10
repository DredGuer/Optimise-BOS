"""
Ollama integration service for BrainStormer OS
Handles LLM-based idea generation and validation
"""

import os
import json
import httpx
from typing import Optional, List, Dict, Any
from datetime import datetime

from backend.models import IdeaType, FilterValidation


class OllamaService:
    """Service for interacting with Ollama LLM API"""
    
    def __init__(
        self,
        host: str = None,
        model: str = None,
        timeout: float = 120.0,
        max_retries: int = 3
    ):
        self.host = host or os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.model = model or os.getenv("OLLAMA_MODEL", "mistral:7b")
        self.timeout = timeout
        self.max_retries = max_retries
        self.client = httpx.AsyncClient(timeout=self.timeout)
        
    async def check_health(self) -> bool:
        """Check if Ollama is running and accessible"""
        try:
            async with httpx.AsyncClient(timeout=5.0) as test_client:
                response = await test_client.get(f"{self.host}/api/tags")
                return response.status_code == 200
        except Exception:
            return False
    
    async def list_models(self) -> List[str]:
        """List available models in Ollama"""
        try:
            response = await self.client.get(f"{self.host}/api/tags")
            if response.status_code == 200:
                data = response.json()
                return [model["name"] for model in data.get("models", [])]
            return []
        except Exception as e:
            print(f"Error listing models: {e}")
            return []
    
    async def generate(
        self,
        prompt: str,
        system: str = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        stop: List[str] = None
    ) -> str:
        """Generate text from Ollama"""
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        if system:
            payload["system"] = system
        
        if stop:
            payload["options"]["stop"] = stop
        
        for attempt in range(self.max_retries):
            try:
                response = await self.client.post(
                    f"{self.host}/api/generate",
                    json=payload
                )
                if response.status_code == 200:
                    data = response.json()
                    return data.get("response", "")
                elif response.status_code in [502, 503, 504]:
                    # Retry on server errors
                    import asyncio
                    await asyncio.sleep(1 * (attempt + 1))
                    continue
                else:
                    raise Exception(f"Ollama error: {response.status_code} - {response.text}")
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise Exception(f"Failed to generate after {self.max_retries} attempts: {e}")
                import asyncio
                await asyncio.sleep(1 * (attempt + 1))
        
        return ""
    
    async def generate_ideas(
        self,
        project_title: str,
        description: str,
        constraints: List[str],
        objectives: List[str],
        existing_axes: List[str] = None,
        existing_wildcards: List[str] = None,
        num_axes: int = 5,
        num_wildcards: int = 3
    ) -> Dict[str, Any]:
        """Generate axes and wildcard ideas for a project"""
        system_prompt = """Tu es BrainStormer OS, un système d'optimisation autonome.
Ton rôle est de générer des idées systématiques et logiques pour résoudre des problématiques complexes.

Règles :
1. Sois PRÉCIS et TECHNIQUE
2. Propose des axes de test concrets et mesurables
3. Les wildcards doivent être des idées innovantes mais réalistes
4. Évite les solutions absurdes (ex: "jouer écran éteint")
5. Respecte TOUJOURS les contraintes mentionnées
6. Réponds UNIQUEMENT en JSON, sans explication supplémentaire"""

        constraints_str = "\n".join([f"- {c}" for c in constraints]) if constraints else "Aucune contrainte spécifique"
        objectives_str = "\n".join([f"- {o}" for o in objectives]) if objectives else "Aucun objectif spécifique"
        
        existing_axes_str = ", ".join(existing_axes) if existing_axes else "Aucun"
        existing_wildcards_str = ", ".join(existing_wildcards) if existing_wildcards else "Aucun"
        
        prompt = f"""Projet : {project_title}
Description : {description}

Contraintes :
{constraints_str}

Objectifs :
{objectives_str}

Axes existants : {existing_axes_str}
Wildcards existants : {existing_wildcards_str}

Génère {num_axes} NOUVEAUX axes de test et {num_wildcards} NOUVELLES wildcards.
Format attendu :
{{{
  "axes": ["axe1", "axe2", "axe3"],
  "wildcards": ["wildcard1", "wildcard2"]
}}}}

Assure-toi que :
- Les axes sont des paramètres concrets et ajustables (ex: "TDP", "Résolution", "Fréquence GPU")
- Les wildcards sont des optimisations non conventionnelles (ex: "Mode avion", "Désactiver Bluetooth", "Kernel custom")
- Aucune idée n'est en double avec les existantes
- Toutes les propositions respectent les contraintes"""

        try:
            response = await self.generate(
                prompt=prompt,
                system=system_prompt,
                temperature=0.5,
                max_tokens=4096
            )
            
            # Parse JSON response
            try:
                # Try to extract JSON from response
                if "```json" in response:
                    response = response.split("```json")[1].split("```")[0]
                elif "```" in response:
                    response = response.split("```")[1].split("```")[0]
                
                result = json.loads(response)
                
                # Validate and clean results
                axes = [a.strip() for a in result.get("axes", []) if a.strip()]
                wildcards = [w.strip() for w in result.get("wildcards", []) if w.strip()]
                
                # Remove duplicates from existing
                if existing_axes:
                    axes = [a for a in axes if a.lower() not in [ea.lower() for ea in existing_axes]]
                if existing_wildcards:
                    wildcards = [w for w in wildcards if w.lower() not in [ew.lower() for ew in existing_wildcards]]
                
                return {
                    "axes": axes[:num_axes],
                    "wildcards": wildcards[:num_wildcards],
                    "generated_at": datetime.now().isoformat()
                }
            except json.JSONDecodeError:
                # Fallback: try to parse manually
                print(f"Failed to parse JSON: {response}")
                return {"axes": [], "wildcards": []}
                
        except Exception as e:
            print(f"Error generating ideas: {e}")
            return {"axes": [], "wildcards": []}
    
    async def validate_idea(
        self,
        idea: str,
        constraints: List[str],
        objectives: List[str],
        context: str = ""
    ) -> FilterValidation:
        """Validate if an idea is logically valid given constraints and objectives"""
        system_prompt = """Tu es BrainStormer OS, un filtre logique implacable.
Ton rôle est de valider ou rejeter des idées de test en fonction des contraintes et objectifs.

Règles :
1. Rejette toute idée qui viole les contraintes
2. Rejette toute idée absurde ou non réaliste
3. Accepte les idées innovantes mais logiques
4. Sois STRICT et PRÉCIS
5. Réponds UNIQUEMENT en JSON"""

        constraints_str = "\n".join([f"- {c}" for c in constraints]) if constraints else "Aucune"
        objectives_str = "\n".join([f"- {o}" for o in objectives]) if objectives else "Aucun"
        
        prompt = f"""Idée à valider : {idea}

Contexte : {context}

Contraintes :
{constraints_str}

Objectifs :
{objectives_str}

L'idée est-elle valide ?
Format attendu :
{{{
  "is_valid": true/false,
  "reason": "explication brève",
  "suggestions": ["suggestion1", "suggestion2"],
  "confidence": 0.0-1.0
}}}

Exemples :
- Si idée = "Jouer écran éteint", contrainte = "Affichage visible" → is_valid: false, reason: "Impossible de voir l'écran"
- Si idée = "TDP 15W", contrainte = "Consommation < 10W" → is_valid: false, reason: "Contrainte de consommation violée"
- Si idée = "Mode avion", contrainte = "Wi-Fi nécessaire" → is_valid: false, reason: "Wi-Fi désactivé en mode avion"
- Si idée = "Résolution 1280x800", contrainte = "30 FPS minimum" → is_valid: true, reason: "Idée valide, à tester"
- Si idée = "Désactiver Bluetooth", aucune contrainte → is_valid: true, reason: "Idée valide et réaliste""""

        try:
            response = await self.generate(
                prompt=prompt,
                system=system_prompt,
                temperature=0.3,
                max_tokens=1024
            )
            
            try:
                if "```json" in response:
                    response = response.split("```json")[1].split("```")[0]
                elif "```" in response:
                    response = response.split("```")[1].split("```")[0]
                
                result = json.loads(response)
                
                return FilterValidation(
                    idea=idea,
                    is_valid=result.get("is_valid", False),
                    reason=result.get("reason", ""),
                    suggestions=result.get("suggestions", []),
                    confidence=result.get("confidence", 0.5)
                )
            except json.JSONDecodeError:
                # Default to valid if we can't parse
                return FilterValidation(
                    idea=idea,
                    is_valid=True,
                    reason="Validation automatique - impossible de parser la réponse LLM",
                    confidence=0.8
                )
                
        except Exception as e:
            print(f"Error validating idea: {e}")
            # Default to valid on error
            return FilterValidation(
                idea=idea,
                is_valid=True,
                reason=f"Erreur de validation: {str(e)}",
                confidence=0.5
            )
    
    async def generate_roadmap(
        self,
        project_title: str,
        description: str,
        constraints: List[str],
        objectives: List[str],
        axes: List[str],
        wildcards: List[str],
        test_tools: List[str]
    ) -> List[Dict[str, Any]]:
        """Generate a test roadmap with steps"""
        system_prompt = """Tu es BrainStormer OS, un planificateur de tests systématique.
Génère une roadmap de tests optimale pour explorer l'espace des solutions.

Règles :
1. Priorise les tests les plus prometteurs en premier
2. Évite les dépendances circulaires
3. Commence par les tests simples et rapides
4. Termine par les tests complexes ou risqués
5. Répartis les tests entre axes et wildcards
6. Réponds UNIQUEMENT en JSON"""

        constraints_str = "\n".join([f"- {c}" for c in constraints])
        objectives_str = "\n".join([f"- {o}" for o in objectives])
        axes_str = "\n".join([f"- {a}" for a in axes])
        wildcards_str = "\n".join([f"- {w}" for w in wildcards])
        tools_str = ", ".join(test_tools)
        
        prompt = f"""Projet : {project_title}
Description : {description}

Contraintes :
{constraints_str}

Objectifs :
{objectives_str}

Axes :
{axes_str}

Wildcards :
{wildcards_str}

Outils de test : {tools_str}

Génère une roadmap de tests avec les étapes suivantes :
- Chaque étape doit avoir un ID unique
- Un label clair
- Un type (axis/wildcard)
- Des paramètres si applicable
- Une priorité (1 = haute, 5 = basse)
- Des dépendances (IDs des étapes qui doivent être exécutées avant)

Format attendu :
{{
  "steps": [
    {{
      "id": "step_1",
      "label": "Test TDP 5W",
      "type": "axis",
      "parameters": {{