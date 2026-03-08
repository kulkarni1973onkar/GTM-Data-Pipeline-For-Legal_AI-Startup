"""
Lead routing logic based on ICP score.
"""
from typing import Dict, Any

class Router:
    """Routes leads into categories based on their score."""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
    def route(self, firm: Dict[str, Any], score: float) -> str:
        """
        Determine the route category for a firm based on its score.
        """
        if score >= 0.8:
            return "High Intent"
        elif score >= 0.5:
            return "Nurture"
        else:
            return "Disqualified"
