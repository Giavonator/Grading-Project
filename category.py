from typing import List, Optional
from assignment import Assignment


class Category:
    """Represents a category of assignments (e.g., "Homework", "Exams")."""
    
    def __init__(self, name: str, weight: float, drop_lowest: int = 0, expected_assignments: Optional[int] = None):
        """
        Initialize a category.
        
        Args:
            name: Category name
            weight: Weight within course (percentage)
            drop_lowest: Number of lowest assignments to drop (default 0)
            expected_assignments: Expected total number of assignments (default None)
        """
        self.name = name
        self.assignments: List[Assignment] = []
        self.weight = float(weight)
        self.drop_lowest = drop_lowest
        self.expected_assignments = expected_assignments
    
    def add_assignment(self, points_received: float, points_possible: float, 
                      name: Optional[str] = None, 
                      curve: Optional[List[float]] = None,
                      default_curve: Optional[List[float]] = None) -> int:
        """
        Add an assignment to this category.
        
        Args:
            points_received: Points the student received
            points_possible: Total points the assignment is worth
            name: Assignment name (defaults to "Category #N")
            curve: Curve boundaries [A, B, C] (if specified, overrides default)
            default_curve: Default curve boundaries [A, B, C] (used if curve not specified)
        
        Returns:
            Index of the newly added assignment
        """
        if name is None:
            name = f"{self.name} #{len(self.assignments) + 1}"
        
        # Use curve if specified, otherwise use default_curve, otherwise use Assignment default
        final_curve = curve if curve is not None else (default_curve if default_curve is not None else None)
        
        assignment = Assignment(
            points_received=points_received,
            points_possible=points_possible,
            name=name,
            curve_boundaries=final_curve
        )
        
        self.assignments.append(assignment)
        
        return len(self.assignments) - 1
    
    def update_assignment(self, index: int, points_received: Optional[float] = None,
                         points_possible: Optional[float] = None,
                         name: Optional[str] = None,
                         curve: Optional[List[float]] = None,
                         reset_curve: bool = False):
        """
        Update an assignment at the given index.
        
        Args:
            index: Assignment index
            points_received: New points received (if provided)
            points_possible: New points possible (if provided)
            name: New name (if provided)
            curve: New curve boundaries [A, B, C] (if provided)
            reset_curve: If True, reset curve to None (use course default)
        """
        if index < 0 or index >= len(self.assignments):
            raise IndexError(f"Index {index} out of range for category '{self.name}'.")
        
        assignment = self.assignments[index]
        
        if points_received is not None:
            assignment.points_received = float(points_received)
        if points_possible is not None:
            if points_possible <= 0:
                raise ValueError("points_possible must be greater than 0")
            assignment.points_possible = float(points_possible)
        if name is not None:
            assignment.name = name
        if reset_curve:
            assignment.curve_boundaries = None
        elif curve is not None:
            if len(curve) != 3:
                raise ValueError("curve must have exactly 3 values [A, B, C]")
            assignment.curve_boundaries = list(curve)
    
    def get_dropped_indices(self) -> set:
        """
        Get indices of assignments that would be dropped.
        
        Returns:
            Set of indices to drop
        """
        if self.drop_lowest == 0 or not self.assignments:
            return set()
        
        # Calculate weighted negative contribution: points_possible * (1 - percentage/100)
        # Higher value means worse for grade
        scored = []
        for i, assignment in enumerate(self.assignments):
            percentage = assignment.calculate_percentage()
            # Negative contribution = points_possible * (1 - percentage/100)
            # This represents how much this assignment hurts the grade
            negative_contribution = assignment.points_possible * (1 - percentage / 100.0)
            scored.append((negative_contribution, i, assignment))
        
        # Sort by negative contribution (highest first = worst for grade)
        scored.sort(reverse=True)
        
        # Get indices to drop
        return {i for _, i, _ in scored[:self.drop_lowest]}
    
    def _get_assignments_for_calculation(self) -> List[Assignment]:
        """
        Get assignments to use for grade calculation (after dropping lowest).
        
        Returns:
            List of assignments to use (excluding dropped ones)
        """
        if self.drop_lowest == 0 or not self.assignments:
            return self.assignments
        
        drop_indices = self.get_dropped_indices()
        
        # Return assignments not in drop_indices
        return [a for i, a in enumerate(self.assignments) if i not in drop_indices]
    
    def calculate_average(self) -> float:
        """
        Calculate the average score for this category (after dropping lowest).
        
        Returns:
            Average score, or 0.0 if no assignments
        """
        assignments = self._get_assignments_for_calculation()
        
        if not assignments:
            return 0.0
        
        # Weighted average based on points_possible
        total_weighted_score = 0.0
        total_points = 0.0
        
        for assignment in assignments:
            percentage = assignment.calculate_percentage()
            total_weighted_score += percentage * assignment.points_possible
            total_points += assignment.points_possible
        
        if total_points == 0:
            return 0.0
        
        return round(total_weighted_score / total_points, 2)
    
    def get_remaining_assignments(self) -> int:
        """
        Get the number of remaining assignments.
        
        Returns:
            Number of remaining assignments, or 0 if expected_assignments is not set
        """
        if self.expected_assignments is None:
            return 0
        remaining = self.expected_assignments - len(self.assignments)
        return max(0, remaining)
    
    def get_average_points_possible(self) -> float:
        """
        Get the average points_possible of existing assignments.
        
        Returns:
            Average points_possible, or 100.0 if no assignments exist
        """
        if not self.assignments:
            return 100.0
        
        total_points = sum(a.points_possible for a in self.assignments)
        return total_points / len(self.assignments)
    
    def calculate_max_possible_average(self) -> float:
        """
        Calculate what the category average would be if remaining assignments get 100%.
        
        Returns:
            Projected average percentage if remaining assignments score 100%
        """
        current_avg = self.calculate_average()
        
        if self.expected_assignments is None:
            return current_avg
        
        completed = len(self.assignments)
        remaining = self.get_remaining_assignments()
        
        if remaining == 0:
            return current_avg
        
        # Get average points_possible for future assignments
        avg_points_possible = self.get_average_points_possible()
        
        # Create hypothetical assignments that score 100%
        # We'll simulate adding them to calculate the average with drop_lowest
        hypothetical_assignments = []
        for i in range(remaining):
            # Create a hypothetical assignment with 100% score
            hypothetical = Assignment(
                points_received=avg_points_possible,
                points_possible=avg_points_possible,
                name=f"Future #{i+1}"
            )
            hypothetical_assignments.append(hypothetical)
        
        # Combine current and hypothetical assignments
        all_assignments = self.assignments + hypothetical_assignments
        
        # Calculate average with drop_lowest applied to all assignments
        if not all_assignments:
            return current_avg
        
        # Apply drop_lowest logic
        if self.drop_lowest == 0 or len(all_assignments) <= self.drop_lowest:
            counted_assignments = all_assignments
        else:
            # Calculate which assignments to drop based on negative contribution
            scored = []
            for i, assignment in enumerate(all_assignments):
                percentage = assignment.calculate_percentage()
                negative_contribution = assignment.points_possible * (1 - percentage / 100.0)
                scored.append((negative_contribution, i, assignment))
            scored.sort(reverse=True)
            drop_indices = {i for _, i, _ in scored[:self.drop_lowest]}
            counted_assignments = [a for i, a in enumerate(all_assignments) if i not in drop_indices]
        
        # Calculate weighted average
        total_weighted_score = 0.0
        total_points = 0.0
        
        for assignment in counted_assignments:
            percentage = assignment.calculate_percentage()
            total_weighted_score += percentage * assignment.points_possible
            total_points += assignment.points_possible
        
        if total_points == 0:
            return current_avg
        
        projected_avg = total_weighted_score / total_points
        return round(projected_avg, 2)
    
    def calculate_contribution(self, course_total_weight: float) -> float:
        """
        Calculate this category's contribution to the course grade.
        
        Args:
            course_total_weight: Total weight of all categories in the course
        
        Returns:
            Contribution percentage to course grade
        """
        if course_total_weight == 0:
            return 0.0
        
        avg = self.calculate_average()
        return round(avg * (self.weight / course_total_weight), 2)
    
    def to_dict(self) -> dict:
        """Serialize category to dictionary."""
        result = {
            'name': self.name,
            'weight': self.weight,
            'drop_lowest': self.drop_lowest,
            'assignments': [a.to_dict() for a in self.assignments]
        }
        if self.expected_assignments is not None:
            result['expected_assignments'] = self.expected_assignments
        return result
    
    @staticmethod
    def from_dict(data: dict) -> 'Category':
        """Deserialize category from dictionary."""
        category = Category(
            name=data['name'],
            weight=data['weight'],
            drop_lowest=data.get('drop_lowest', 0),
            expected_assignments=data.get('expected_assignments')
        )
        
        for assignment_data in data.get('assignments', []):
            category.assignments.append(Assignment.from_dict(assignment_data))
        
        return category

