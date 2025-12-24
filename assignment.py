from typing import List, Optional


class Assignment:
    """Represents a single assignment with points received, points possible, and curve boundaries."""
    
    DEFAULT_CURVE = [90.0, 80.0, 70.0]  # [A, B, C] boundaries
    
    def __init__(self, points_received: float, points_possible: float, 
                 name: Optional[str] = None, 
                 curve_boundaries: Optional[List[float]] = None):
        """
        Initialize an assignment.
        
        Args:
            points_received: Points the student received
            points_possible: Total points the assignment is worth
            name: Assignment name (defaults to None, will be set by category)
            curve_boundaries: [A, B, C] boundaries, or None to use course default
        """
        self.points_received = float(points_received)
        self.points_possible = float(points_possible)
        if self.points_possible <= 0:
            raise ValueError("points_possible must be greater than 0")
        self.name = name
        # Allow None to represent "use course default"
        if curve_boundaries is not None and len(curve_boundaries) != 3:
            raise ValueError("curve_boundaries must have exactly 3 values [A, B, C] or be None")
        self.curve_boundaries = curve_boundaries  # Can be None
    
    def calculate_percentage(self) -> float:
        """
        Calculate the percentage score for this assignment.
        
        Returns:
            Percentage score (points_received / points_possible * 100)
        """
        return round((self.points_received / self.points_possible) * 100, 2)
    
    def __str__(self) -> str:
        """String representation of the assignment."""
        pct = self.calculate_percentage()
        return f"{self.name or 'Unnamed'}: {self.points_received:.1f}/{self.points_possible:.1f} ({pct:.1f}%)"
    
    def get_effective_curve(self, course_default: List[float]) -> List[float]:
        """
        Get the effective curve for this assignment.
        
        Args:
            course_default: The course's default curve to use if this assignment uses default
        
        Returns:
            The curve boundaries [A, B, C] to use for this assignment
        """
        return self.curve_boundaries if self.curve_boundaries is not None else course_default
    
    def to_dict(self) -> dict:
        """Serialize assignment to dictionary."""
        return {
            'points_received': self.points_received,
            'points_possible': self.points_possible,
            'name': self.name,
            'curve_boundaries': self.curve_boundaries  # Can be None
        }
    
    @staticmethod
    def from_dict(data: dict) -> 'Assignment':
        """Deserialize assignment from dictionary."""
        return Assignment(
            points_received=data['points_received'],
            points_possible=data['points_possible'],
            name=data.get('name'),
            curve_boundaries=data.get('curve_boundaries')
        )

