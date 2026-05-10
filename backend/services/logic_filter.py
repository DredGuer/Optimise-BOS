"""
Logic Filter Service for BrainStormer OS
Filters out invalid, absurd, or constraint-violating ideas
"""

import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from backend.models import TestStatus, FailureReason, IdeaType, FilterValidation
from backend.services.ollama_service import get_ollama_service


@dataclass
class FilterRule:
    """A single filter rule"""
    name: str
    pattern: str
    reason: str
    failure_reason: FailureReason
    severity: int  # 1-10, higher = more critical


class LogicFilter:
    """Filters ideas based on logical consistency and constraints"""
    
    # Built-in filter rules
    BUILTIN_RULES = [
        # Absurd ideas
        FilterRule(
            name="absurd_no_display",
            pattern=r"(?:jouer.*écran.*éteint|éteindre.*l['’]écran|sans.*affichage|no.*display)",
            reason="Impossible de tester sans affichage visible",
            failure_reason=FailureReason.LOGIC,
            severity=10
        ),
        FilterRule(
            name="absurd_no_power",
            pattern=r"(?:sans.*alimentation|déconnecter.*batterie|couper.*le.*courant)",
            reason="L'appareil ne peut pas fonctionner sans alimentation",
            failure_reason=FailureReason.LOGIC,
            severity=10
        ),
        FilterRule(
            name="absurd_physical_impossible",
            pattern=r"(?:téléporter|voyager.*dans.*le.*temps|changer.*la.*loi.*de.*la.*physique)",
            reason="Idée physiquement impossible",
            failure_reason=FailureReason.LOGIC,
            severity=10
        ),
        
        # Constraint patterns
        FilterRule(
            name="constraint_fps",
            pattern=r"(?:\b(\d+)\s*FPS\b|\b(\d+)\s*fps\b)",
            reason="Valeur FPS à vérifier contre la contrainte minimum",
            failure_reason=FailureReason.CONSTRAINT,
            severity=8
        ),
        FilterRule(
            name="constraint_resolution",
            pattern=r"(?:\b(\d+)x(\d+)\b|résolution.*\b(\d+)x(\d+)\b)",
            reason="Résolution à vérifier contre les contraintes",
            failure_reason=FailureReason.CONSTRAINT,
            severity=7
        ),
        
        # Technical impossibilities
        FilterRule(
            name="tech_overclock_unsafe",
            pattern=r"(?:overclock.*à.*\b(\d+)\s*GHz\b|pousser.*CPU.*à.*\b(\d+)\s*GHz\b)",
            reason="Overclocking excessif peut endommager le matériel",
            failure_reason=FailureReason.TECHNICAL,
            severity=9
        ),
    ]
    
    def __init__(self, use_llm: bool = True):
        self.use_llm = use_llm
        self.ollama = get_ollama_service() if use_llm else None
        
    def extract_numeric_value(self, text: str, pattern: str) -> Optional[float]:
        """Extract numeric value from text using pattern"""
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            # Find the first numeric group
            for group in match.groups():
                if group and group.isdigit():
                    return float(group)
        return None
    
    def check_constraint_violation(
        self,
        idea: str,
        constraints: List[str]
    ) -> Optional[FilterValidation]:
        """Check if idea violates any explicit constraints"""
        idea_lower = idea.lower()
        
        for constraint in constraints:
            constraint_lower = constraint.lower()
            
            # Check for minimum FPS constraint
            fps_match = re.search(r"(\d+)\s*fps.*minimum|minimum.*(\d+)\s*fps", constraint_lower)
            if fps_match:
                min_fps = float(fps_match.group(1) or fps_match.group(2))
                idea_fps = self.extract_numeric_value(idea_lower, r"(\d+)\s*fps")
                if idea_fps is not None and idea_fps < min_fps:
                    return FilterValidation(
                        idea=idea,
                        is_valid=False,
                        reason=f"FPS {idea_fps} < {min_fps} minimum - contrainte violée",
                        failure_reason=FailureReason.CONSTRAINT,
                        confidence=1.0
                    )
            
            # Check for brightness constraint
            brightness_match = re.search(r"luminosité.*(>=?|>|≤|<|==?)\s*(\d+)%", constraint_lower)
            if brightness_match:
                operator = brightness_match.group(1)
                value = float(brightness_match.group(2))
                idea_brightness = self.extract_numeric_value(idea_lower, r"luminosité.*(\d+)%")
                if idea_brightness is not None:
                    if operator in ['>=', '>'] and idea_brightness < value:
                        return FilterValidation(
                            idea=idea,
                            is_valid=False,
                            reason=f"Luminosité {idea_brightness}% < {value}% - contrainte violée",
                            failure_reason=FailureReason.CONSTRAINT,
                            confidence=1.0
                        )
                    elif operator in ['<=', '<'] and idea_brightness > value:
                        return FilterValidation(
                            idea=idea,
                            is_valid=False,
                            reason=f"Luminosité {idea_brightness}% > {value}% - contrainte violée",
                            failure_reason=FailureReason.CONSTRAINT,
                            confidence=1.0
                        )
            
            # Check for explicit forbidden patterns
            if re.search(r"sans.*wi[\-]?fi|désactiver.*wi[\-]?fi|mode.*avion", idea_lower):
                if re.search(r"wi[\-]?fi.*obligatoire|connexion.*réseau.*requise", constraint_lower):
                    return FilterValidation(
                        idea=idea,
                        is_valid=False,
                        reason="Mode avion désactive le Wi-Fi qui est requis",
                        failure_reason=FailureReason.CONSTRAINT,
                        confidence=1.0
                    )
        
        return None
    
    def check_builtin_rules(self, idea: str) -> Optional[FilterValidation]:
        """Check idea against built-in filter rules"""
        idea_lower = idea.lower()
        
        for rule in self.BUILTIN_RULES:
            if re.search(rule.pattern, idea_lower, re.IGNORECASE):
                return FilterValidation(
                    idea=idea,
                    is_valid=False,
                    reason=rule.reason,
                    failure_reason=rule.failure_reason,
                    confidence=min(1.0, rule.severity / 5.0)  # Normalize severity to 0-1
                )
        
        return None
    
    def check_semantic_validity(
        self,
        idea: str,
        constraints: List[str],
        objectives: List[str]
    ) -> FilterValidation:
        """Use LLM to check semantic validity"""
        if not self.use_llm or not self.ollama:
            # Fallback: assume valid
            return FilterValidation(
                idea=idea,
                is_valid=True,
                reason="Validation LLM désactivée - idée acceptée par défaut",
                confidence=0.7
            )
        
        try:
            import asyncio
            validation = asyncio.run(
                self.ollama.validate_idea(
                    idea=idea,
                    constraints=constraints,
                    objectives=objectives
                )
            )
            return validation
        except Exception as e:
            return FilterValidation(
                idea=idea,
                is_valid=True,
                reason=f"Erreur de validation LLM: {str(e)}",
                confidence=0.5
            )
    
    def filter_idea(
        self,
        idea: str,
        constraints: List[str],
        objectives: List[str],
        context: str = "",
        use_llm: bool = True
    ) -> FilterValidation:
        """
        Filter an idea through all filter stages
        
        Returns FilterValidation with:
        - is_valid: bool
        - reason: str
        - failure_reason: FailureReason (if rejected)
        - confidence: float (0-1)
        """
        # Stage 1: Built-in pattern matching (fast)
        builtin_result = self.check_builtin_rules(idea)
        if builtin_result and not builtin_result.is_valid:
            return builtin_result
        
        # Stage 2: Constraint violation check
        constraint_result = self.check_constraint_violation(idea, constraints)
        if constraint_result and not constraint_result.is_valid:
            return constraint_result
        
        # Stage 3: LLM-based semantic validation (if enabled)
        if use_llm:
            semantic_result = self.check_semantic_validity(idea, constraints, objectives)
            if not semantic_result.is_valid:
                return semantic_result
        
        # Idea passed all filters
        return FilterValidation(
            idea=idea,
            is_valid=True,
            reason="Idée valide - passe tous les filtres",
            confidence=1.0
        )
    
    def filter_ideas(
        self,
        ideas: List[str],
        constraints: List[str],
        objectives: List[str],
        idea_type: IdeaType = IdeaType.CUSTOM,
        use_llm: bool = True
    ) -> Dict[str, Any]:
        """
        Filter a list of ideas
        
        Returns:
        {
            "valid": [list of valid ideas],
            "rejected": [list of (idea, reason) tuples],
            "statistics": {"total": int, "valid": int, "rejected": int}
        }
        """
        valid_ideas = []
        rejected_ideas = []
        
        for idea in ideas:
            validation = self.filter_idea(
                idea=idea,
                constraints=constraints,
                objectives=objectives,
                use_llm=use_llm
            )
            
            if validation.is_valid:
                valid_ideas.append({
                    "idea": idea,
                    "type": idea_type,
                    "validation": validation
                })
            else:
                rejected_ideas.append({
                    "idea": idea,
                    "type": idea_type,
                    "reason": validation.reason,
                    "failure_reason": validation.failure_reason,
                    "confidence": validation.confidence
                })
        
        return {
            "valid": valid_ideas,
            "rejected": rejected_ideas,
            "statistics": {
                "total": len(ideas),
                "valid": len(valid_ideas),
                "rejected": len(rejected_ideas)
            }
        }
    
    def classify_failure(
        self,
        test_result: Dict[str, Any],
        constraints: List[str]
    ) -> FailureReason:
        """Classify a test failure based on the results and constraints"""
        failure_reason = test_result.get("failure_reason")
        failure_details = test_result.get("failure_details", "")
        
        if failure_reason:
            return failure_reason
        
        # Check for constraint violations in metrics
        metrics = test_result.get("metrics", {})
        
        # Check FPS constraint
        if "fps" in metrics:
            fps = metrics["fps"]
            for constraint in constraints:
                if "fps" in constraint.lower() and "minimum" in constraint.lower():
                    min_fps = self.extract_numeric_value(constraint, r"(\d+)\s*fps")
                    if min_fps and fps < min_fps:
                        return FailureReason.CONSTRAINT
        
        # Check for logical failures
        if any(keyword in failure_details.lower() for keyword in [
            "impossible", "absurde", "illogique", "invalide", "erreur logique"
        ]):
            return FailureReason.LOGIC
        
        # Check for technical failures
        if any(keyword in failure_details.lower() for keyword in [
            "erreur technique", "exception", "crash", "segmentation fault",
            "timeout", "délai dépassé", "connection refused", "not found"
        ]):
            return FailureReason.TECHNICAL
        
        # Check for performance failures
        if any(keyword in failure_details.lower() for keyword in [
            "trop lent", "slow", "performance", "lag", "latence", "fps trop bas"
        ]):
            return FailureReason.PERFORMANCE
        
        # Default to technical
        return FailureReason.TECHNICAL


# Global filter instance
FILTER = None


def get_filter(use_llm: bool = True):
    """Get or create the global logic filter"""
    global FILTER
    if FILTER is None:
        FILTER = LogicFilter(use_llm=use_llm)
    return FILTER


def reset_filter():
    """Reset the global filter"""
    global FILTER
    FILTER = None


if __name__ == "__main__":
    # Test the filter
    filter_service = get_filter(use_llm=False)
    
    # Test cases
    test_cases = [
        ("Jouer écran éteint", [], []),
        ("TDP 5W", ["30 FPS minimum"], ["Maximiser l'autonomie"]),
        ("Mode avion", ["Wi-Fi obligatoire"], []),
        ("Résolution 1280x800 + Mode avion", ["30 FPS minimum", "Wi-Fi obligatoire"], []),
        ("Overclock CPU à 5.0GHz", [], []),
        ("15 FPS", ["30 FPS minimum"], []),
    ]
    
    for idea, constraints, objectives in test_cases:
        result = filter_service.filter_idea(idea, constraints, objectives, use_llm=False)
        print(f"{idea}: {'✓ VALID' if result.is_valid else '✗ REJECTED'} - {result.reason}")
