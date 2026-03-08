"""
ICP scoring system for evaluating firm fit.
"""
from typing import Dict, Any

class ICPScorer:
    """Scores firms against ideal customer profile criteria."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config.get("icp_criteria", {})
        
        self.size_cfg = self.config.get("firm_size", {})
        self.size_weight = float(self.size_cfg.get("weight", 0.4))
        self.min_lawyers = self.size_cfg.get("min_lawyers", 50)
        self.max_lawyers = self.size_cfg.get("max_lawyers", 500)
        
        self.practice_cfg = self.config.get("practice_areas", {})
        self.practice_weight = float(self.practice_cfg.get("weight", 0.4))
        self.pref_practices = set(self.practice_cfg.get("preferred", []))
        
        self.geo_cfg = self.config.get("geography", {})
        self.geo_weight = float(self.geo_cfg.get("weight", 0.2))
        self.pref_regions = set(self.geo_cfg.get("preferred_regions", []))

    def score(self, firm: Dict[str, Any]) -> float:
        total_score = 0.0
        
        # 1. Firm Size Score
        employee_count = firm.get("employee_count", 0)
        if self.min_lawyers <= employee_count <= self.max_lawyers:
            total_score += self.size_weight
            
        # 2. Practice Area Score
        firm_practices = firm.get("practice_areas", [])
        if firm_practices:
            matches = sum(1 for p in firm_practices if p in self.pref_practices)
            if matches > 0:
                total_score += self.practice_weight
                
        # 3. Geography Score
        region = firm.get("region", "")
        country = firm.get("country", "")
        if region in self.pref_regions or country in self.pref_regions:
            total_score += self.geo_weight
            
        return min(total_score, 1.0)