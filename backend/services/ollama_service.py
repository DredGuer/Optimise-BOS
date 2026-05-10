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
        system_prompt = """Tu es BrainStormer OS, un systeme d'optimisation autonome.
Ton role est de generer des idees systematiques et logiques pour resoudre des problematiques complexes.

Regles :
1. Sois PRECIS et TECHNIQUE
2. Propose des axes de test concrets et mesurables
3. Les wildcards doivent etre des idees innovantes mais realistes
4. Evite les solutions absurdes (ex: "jouer ecran eteint")
5. Respecte TOUJOURS les contraintes mentionnees
6. Reponds UNIQUEMENT en JSON, sans explication supplementaire"""

        constraints_str = "\n".join([f"- {c}" for c in constraints]) if constraints else "Aucune contrainte specifique"
        objectives_str = "\n".join([f"- {o}" for o in objectives]) if objectives else "Aucun objectif specifique"
        
        existing_axes_str = ", ".join(existing_axes) if existing_axes else "Aucun"
        existing_wildcards_str = ", ".join(existing_wildcards) if existing_wildcards else "Aucun"
        
        # Use a variable for the JSON template to avoid f-string issues
        json_template = '{\n  "axes": ["axe1", "axe2", "axe3"],\n  "wildcards": ["wildcard1", "wildcard2"]\n}'
        
        prompt = f"""Projet : {project_title}
Description : {description}

Contraintes :
{constraints_str}

Objectifs :
{objectives_str}

Axes existants : {existing_axes_str}
Wildcards existants : {existing_wildcards_str}

Genere {num_axes} NOUVEAUX axes de test et {num_wildcards} NOUVELLES wildcards.
Format attendu :
{json_template}

Assure-toi que :
- Les axes sont des parametres concrets et ajustables (ex: "TDP", "Resolution", "Frequence GPU")
- Les wildcards sont des optimisations non conventionnelles (ex: "Mode avion", "Desactiver Bluetooth", "Kernel custom")
- Aucune idee n'est en double avec les existantes
- Toutes les propositions respectent les contraintes"""

        try:
            response = await self.generate(
                prompt=prompt,
                system=system_prompt,
                temperature=0.5,
                max_tokens=4096
            )
            
            try:
                if "```json" in response:
                    response = response.split("```json")[1].split("```")[0]
                elif "```" in response:
                    response = response.split("```")[1].split("```")[0]
                
                result = json.loads(response)
                
                axes = [a.strip() for a in result.get("axes", []) if a.strip()]
                wildcards = [w.strip() for w in result.get("wildcards", []) if w.strip()]
                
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
Ton role est de valider ou rejeter des idees de test en fonction des contraintes et objectifs.

Regles :
1. Rejette toute idee qui viole les contraintes
2. Rejette toute idee absurde ou non realiste
3. Accepte les idees innovantes mais logiques
4. Sois STRICT et PRECIS
5. Reponds UNIQUEMENT en JSON"""

        constraints_str = "\n".join([f"- {c}" for c in constraints]) if constraints else "Aucune"
        objectives_str = "\n".join([f"- {o}" for o in objectives]) if objectives else "Aucun"
        
        json_template = '{\n  "is_valid": true/false,\n  "reason": "explication breve",\n  "suggestions": ["suggestion1", "suggestion2"],\n  "confidence": 0.0-1.0\n}'
        
        prompt = f"""Idee a valider : {idea}

Contexte : {context}

Contraintes :
{constraints_str}

Objectifs :
{objectives_str}

L'idee est-elle valide ?
Format attendu :
{json_template}

Exemples :
- Si idee = "Jouer ecran eteint", contrainte = "Affichage visible" -> is_valid: false, reason: "Impossible de voir l'ecran"
- Si idee = "TDP 15W", contrainte = "Consommation < 10W" -> is_valid: false, reason: "Contrainte de consommation violee"
- Si idee = "Mode avion", contrainte = "Wi-Fi necessaire" -> is_valid: false, reason: "Wi-Fi desactive en mode avion"
- Si idee = "Resolution 1280x800", contrainte = "30 FPS minimum" -> is_valid: true, reason: "Idee valide, a tester"
- Si idee = "Desactiver Bluetooth", aucune contrainte -> is_valid: true, reason: "Idee valide et realiste"""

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
                return FilterValidation(
                    idea=idea,
                    is_valid=True,
                    reason="Validation automatique - impossible de parser la reponse LLM",
                    confidence=0.8
                )
                
        except Exception as e:
            print(f"Error validating idea: {e}")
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
        system_prompt = """Tu es BrainStormer OS, un planificateur de tests systematique.
Genere une roadmap de tests optimale pour explorer l'espace des solutions.

Regles :
1. Priorise les tests les plus prometteurs en premier
2. Evite les dependances circulaires
3. Commence par les tests simples et rapides
4. Termine par les tests complexes ou risques
5. Repartis les tests entre axes et wildcards
6. Reponds UNIQUEMENT en JSON"""

        constraints_str = "\n".join([f"- {c}" for c in constraints])
        objectives_str = "\n".join([f"- {o}" for o in objectives])
        axes_str = "\n".join([f"- {a}" for a in axes])
        wildcards_str = "\n".join([f"- {w}" for w in wildcards])
        tools_str = ", ".join(test_tools)
        
        json_template = '{\n  "steps": [\n    {\n      "id": "step_1",\n      "label": "Test TDP 5W",\n      "type": "axis",\n      "parameters": {},\n      "priority": 1,\n      "dependencies": []\n    }\n  ]\n}'
        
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

Genere une roadmap de tests avec les etapes suivantes :
- Chaque etape doit avoir un ID unique
- Un label clair
- Un type (axis/wildcard)
- Des parametres si applicable
- Une priorite (1 = haute, 5 = basse)
- Des dependances (IDs des etapes qui doivent etre executees avant)

Format attendu :
{json_template}

Genere environ 8-12 etapes.
Assure-toi que les dependances sont logiques (ex: un test combine depend des tests individuels)."""

        try:
            response = await self.generate(
                prompt=prompt,
                system=system_prompt,
                temperature=0.4,
                max_tokens=4096
            )
            
            try:
                if "```json" in response:
                    response = response.split("```json")[1].split("```")[0]
                elif "```" in response:
                    response = response.split("```")[1].split("```")[0]
                
                result = json.loads(response)
                steps = result.get("steps", [])
                
                validated_steps = []
                for i, step in enumerate(steps):
                    validated_step = {
                        "id": step.get("id", f"step_{i+1}"),
                        "label": step.get("label", f"Test {i+1}"),
                        "idea_type": step.get("type", "axis"),
                        "parameters": step.get("parameters", {}),
                        "priority": step.get("priority", i + 1),
                        "dependencies": step.get("dependencies", []),
                        "status": "pending"
                    }
                    validated_steps.append(validated_step)
                
                return validated_steps
            except json.JSONDecodeError:
                print(f"Failed to parse roadmap JSON: {response}")
                return []
                
        except Exception as e:
            print(f"Error generating roadmap: {e}")
            return []
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()


OLLAMA_SERVICE = None


def get_ollama_service():
    """Get or create the global Ollama service"""
    global OLLAMA_SERVICE
    if OLLAMA_SERVICE is None:
        OLLAMA_SERVICE = OllamaService()
    return OLLAMA_SERVICE


def reset_ollama_service():
    """Reset the global Ollama service"""
    global OLLAMA_SERVICE
    if OLLAMA_SERVICE:
        import asyncio
        asyncio.run(OLLAMA_SERVICE.close())
        OLLAMA_SERVICE = None
