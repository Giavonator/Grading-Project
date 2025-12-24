from typing import Dict, Optional, List
from course import Course


class Semester:
    """Represents a semester containing multiple courses."""
    
    def __init__(self, name: str):
        """
        Initialize a semester.
        
        Args:
            name: Semester name (e.g., "FA2025", "SP2026")
        """
        self.name = name
        self.courses: Dict[str, Course] = {}
    
    def add_course(self, name: str, default_curve: Optional[List[float]] = None):
        """
        Add a course to this semester.
        
        Args:
            name: Course name
            default_curve: Default curve boundaries [A, B, C] for new assignments (defaults to [90, 80, 70])
        """
        if name in self.courses:
            raise ValueError(f"Course '{name}' already exists in semester '{self.name}'")
        
        self.courses[name] = Course(name, default_curve=default_curve)
    
    def get_summary(self) -> Dict[str, Dict[str, float]]:
        """
        Get summary of all courses in this semester.
        
        Returns:
            Dictionary mapping course names to their current and max possible grades
        """
        summary = {}
        for course_name, course in self.courses.items():
            summary[course_name] = {
                'current_grade': course.calculate_current_grade(),
                'max_possible': course.calculate_max_possible_grade()
            }
        return summary
    
    def to_dict(self) -> dict:
        """Serialize semester to dictionary."""
        return {
            'name': self.name,
            'courses': {name: course.to_dict() for name, course in self.courses.items()}
        }
    
    @staticmethod
    def from_dict(data: dict) -> 'Semester':
        """Deserialize semester from dictionary."""
        if 'name' not in data:
            raise ValueError(f"Missing 'name' field in semester data: {data}")
        semester = Semester(name=data['name'])
        
        for course_name, course_data in data.get('courses', {}).items():
            semester.courses[course_name] = Course.from_dict(course_data)
        
        return semester

