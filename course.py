from typing import Dict, Optional, List
from category import Category


class Course:
    """Represents a course with categories and grade calculations."""
    
    DEFAULT_CURVE = [90.0, 80.0, 70.0]  # [A, B, C] boundaries
    
    def __init__(self, name: str, default_curve: Optional[List[float]] = None):
        """
        Initialize a course.
        
        Args:
            name: Course name
            default_curve: Default curve boundaries [A, B, C] for new assignments (defaults to [90, 80, 70])
        """
        self.name = name
        self.categories: Dict[str, Category] = {}
        self.default_curve = default_curve if default_curve is not None else list(self.DEFAULT_CURVE)
    
    def add_category(self, name: str, weight: float, drop_lowest: int = 0, expected_assignments: Optional[int] = None):
        """
        Add a category to this course.
        
        Args:
            name: Category name
            weight: Weight within course (percentage)
            drop_lowest: Number of lowest assignments to drop (default 0)
            expected_assignments: Expected total number of assignments (default None)
        """
        if name in self.categories:
            raise ValueError(f"Category '{name}' already exists in course '{self.name}'")
        
        self.categories[name] = Category(name, weight, drop_lowest, expected_assignments)
    
    def calculate_current_grade(self) -> float:
        """
        Calculate current grade as weighted average of categories that have assignments.
        Only categories with at least one assignment are included in the calculation.
        
        Returns:
            Current grade percentage (out of graded weight, not total weight)
        """
        # Only consider categories that have at least one assignment
        graded_categories = [cat for cat in self.categories.values() if cat.assignments]
        
        if not graded_categories:
            return 0.0
        
        graded_weight = sum(cat.weight for cat in graded_categories)
        if graded_weight == 0:
            return 0.0
        
        total_score = 0.0
        for category in graded_categories:
            avg = category.calculate_average()
            total_score += avg * category.weight
        
        return round(total_score / graded_weight, 2) if graded_weight > 0 else 0.0
    
    def get_graded_weight(self) -> float:
        """
        Get the total weight of categories that have at least one assignment.
        
        Returns:
            Sum of weights of categories with assignments
        """
        graded_categories = [cat for cat in self.categories.values() if cat.assignments]
        return sum(cat.weight for cat in graded_categories)
    
    def calculate_effective_boundaries(self) -> Dict[str, float]:
        """
        Calculate effective course boundaries as weighted average of assignment curves.
        These are the actual grading boundaries used for letter grades.
        
        Each assignment's curve is weighted by (category.weight / num_assignments_in_category),
        ensuring all assignments within a category contribute equally to the category's curve.
        
        Returns:
            Dictionary with "A", "B", "C" boundaries
        """
        boundaries = {"A": 0.0, "B": 0.0, "C": 0.0}
        total_category_weight = 0.0
        
        for category in self.categories.values():
            if not category.assignments:
                continue
            
            # Each assignment in the category gets equal share of the category weight
            assignment_weight = category.weight / len(category.assignments)
            total_category_weight += category.weight
            
            for assignment in category.assignments:
                # Get effective curve (uses course default if assignment curve is None)
                effective_curve = assignment.get_effective_curve(self.default_curve)
                
                # Add weighted contribution to boundaries
                boundaries["A"] += effective_curve[0] * assignment_weight
                boundaries["B"] += effective_curve[1] * assignment_weight
                boundaries["C"] += effective_curve[2] * assignment_weight
        
        if total_category_weight > 0:
            boundaries["A"] /= total_category_weight
            boundaries["B"] /= total_category_weight
            boundaries["C"] /= total_category_weight
        else:
            # No categories with assignments, return course default
            return {"A": self.default_curve[0], "B": self.default_curve[1], "C": self.default_curve[2]}
        
        return {k: round(v, 2) for k, v in boundaries.items()}
    
    def get_letter_grade(self, score: float) -> str:
        """
        Get letter grade for a given score based on effective boundaries.
        
        Args:
            score: Score percentage
        
        Returns:
            Letter grade (e.g., "A", "B", "C", "F")
        """
        # Use effective boundaries (weighted average of assignment curves)
        boundaries = self.calculate_effective_boundaries()
        
        # Check in descending order (A, B, C)
        if score >= boundaries["A"]:
            return "A"
        elif score >= boundaries["B"]:
            return "B"
        elif score >= boundaries["C"]:
            return "C"
        else:
            return "F"
    
    def calculate_max_possible_grade(self) -> float:
        """
        Calculate maximum possible grade assuming 100% on all remaining assignments.
        
        Returns:
            Maximum possible grade percentage
        """
        total_weight = sum(cat.weight for cat in self.categories.values())
        if total_weight == 0:
            return 0.0
        
        total_score = 0.0
        
        for category in self.categories.values():
            if category.expected_assignments is not None:
                # Has expected count - project remaining assignments at 100%
                projected_avg = category.calculate_max_possible_average()
            elif category.assignments:
                # Has assignments but no expected count - use current average
                projected_avg = category.calculate_average()
            else:
                # No assignments and no expected count - assume 100% for max possible
                projected_avg = 100.0
            
            # Calculate contribution
            total_score += projected_avg * category.weight
        
        return round(total_score / total_weight, 2) if total_weight > 0 else 0.0
    
    def calculate_completion_percentage(self) -> float:
        """
        Calculate completion percentage based on expected vs actual assignments.
        
        Returns:
            Completion percentage
        """
        total_weight = sum(cat.weight for cat in self.categories.values())
        if total_weight == 0:
            return 0.0
        
        weighted_completion = 0.0
        
        for category in self.categories.values():
            # For now, we don't track "expected" assignments in the new structure
            # This could be added later if needed
            # For now, return based on whether categories have assignments
            if category.assignments:
                weighted_completion += category.weight
        
        return round((weighted_completion / total_weight) * 100, 2) if total_weight > 0 else 0.0
    
    def update_default_curve(self, new_curve: List[float]):
        """
        Update the course default curve and update all assignments using the default.
        
        Args:
            new_curve: New default curve boundaries [A, B, C]
        """
        if len(new_curve) != 3:
            raise ValueError("curve must have exactly 3 values [A, B, C]")
        
        self.default_curve = list(new_curve)
        # Assignments with curve_boundaries=None will automatically use the new default
    
    def to_dict(self) -> dict:
        """Serialize course to dictionary."""
        return {
            'name': self.name,
            'default_curve': self.default_curve,
            'categories': {name: cat.to_dict() for name, cat in self.categories.items()}
        }
    
    @staticmethod
    def from_dict(data: dict) -> 'Course':
        """Deserialize course from dictionary."""
        # Migration: Convert old formats to new format (one-time conversion)
        if 'default_curve' in data:
            default_curve = data['default_curve']
        elif 'course_curve_boundaries' in data:
            default_curve = data['course_curve_boundaries']
        elif 'cutoffs' in data:
            # Convert old cutoffs dict to curve list
            cutoffs = data['cutoffs']
            default_curve = [cutoffs.get('A', 90.0), cutoffs.get('B', 80.0), cutoffs.get('C', 70.0)]
        else:
            default_curve = None  # Will use Course.DEFAULT_CURVE
        
        course = Course(name=data['name'], default_curve=default_curve)
        
        # Load categories and assignments
        old_default = default_curve if default_curve else Course.DEFAULT_CURVE
        for cat_name, cat_data in data.get('categories', {}).items():
            category = Category.from_dict(cat_data)
            # Migration: If assignment curve matches course default, set to None
            for assignment in category.assignments:
                if assignment.curve_boundaries is not None:
                    if (abs(assignment.curve_boundaries[0] - old_default[0]) < 0.01 and
                        abs(assignment.curve_boundaries[1] - old_default[1]) < 0.01 and
                        abs(assignment.curve_boundaries[2] - old_default[2]) < 0.01):
                        assignment.curve_boundaries = None
            course.categories[cat_name] = category
        
        return course
