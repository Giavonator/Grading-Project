from typing import List, Dict, Optional, Union
from semester import Semester
from course import Course
from category import Category
from assignment import Assignment


class Navigator:
    """Manages directory-based navigation through the grade hierarchy."""
    
    def __init__(self, semesters: Dict[str, Semester]):
        """
        Initialize navigator with all semesters.
        
        Args:
            semesters: Dictionary mapping semester names to Semester objects
        """
        self.semesters = semesters
        self.current_path: List[str] = []  # e.g., ["FA2025", "6.104", "FProject"]
    
    def cd(self, path: str) -> bool:
        """
        Change directory to the specified path.
        
        Args:
            path: Path to navigate to (supports "..", absolute paths starting with "/", relative paths)
        
        Returns:
            True if navigation successful, False otherwise
        """
        if path == "..":
            if self.current_path:
                self.current_path.pop()
            return True
        
        if path.startswith("/"):
            # Absolute path
            parts = [p for p in path[1:].split("/") if p]
        else:
            # Relative path
            parts = [p for p in path.split("/") if p]
        
        # Try to navigate
        new_path = self.current_path.copy()
        for part in parts:
            if part == "..":
                if new_path:
                    new_path.pop()
                else:
                    return False
            else:
                new_path.append(part)
        
        # Validate path
        if self._validate_path(new_path):
            self.current_path = new_path
            return True
        
        return False
    
    def _validate_path(self, path: List[str]) -> bool:
        """Validate that a path exists in the hierarchy."""
        if not path:
            return True  # Root is always valid
        
        if len(path) == 1:
            # Should be a semester
            return path[0] in self.semesters
        
        if len(path) == 2:
            # Should be semester/course
            semester = self.semesters.get(path[0])
            if not semester:
                return False
            return path[1] in semester.courses
        
        if len(path) == 3:
            # Should be semester/course/category
            semester = self.semesters.get(path[0])
            if not semester:
                return False
            course = semester.courses.get(path[1])
            if not course:
                return False
            return path[2] in course.categories
        
        if len(path) == 4:
            # Should be semester/course/category/assignment
            semester = self.semesters.get(path[0])
            if not semester:
                return False
            course = semester.courses.get(path[1])
            if not course:
                return False
            category = course.categories.get(path[2])
            if not category:
                return False
            # Try to match by index or name
            try:
                idx = int(path[3])
                return 0 <= idx < len(category.assignments)
            except ValueError:
                # Try to match by name
                return any(a.name == path[3] for a in category.assignments)
        
        # Path too deep
        return False
    
    def pwd(self) -> str:
        """
        Get current working directory as a string.
        
        Returns:
            Current path (e.g., "/FA2025/6.104/FProject" or "/" for root)
        """
        if not self.current_path:
            return "/"
        return "/" + "/".join(self.current_path)
    
    def ls(self) -> List[str]:
        """
        List contents of current directory.
        
        Returns:
            List of names in current directory
        """
        context = self.get_current_context()
        
        if context is None:
            # Root: list semesters
            return sorted(self.semesters.keys())
        
        if isinstance(context, Semester):
            # Semester: list courses
            return sorted(context.courses.keys())
        
        if isinstance(context, Course):
            # Course: list categories
            return sorted(context.categories.keys())
        
        if isinstance(context, Category):
            # Category: list assignments
            return [f"{i}: {a.name}" for i, a in enumerate(context.assignments)]
        
        if isinstance(context, Assignment):
            # Assignment: show details (return empty, details shown via summary)
            return []
        
        return []
    
    def get_current_context(self) -> Optional[Union[Semester, Course, Category, Assignment]]:
        """
        Get the current context object (Semester, Course, Category, Assignment, or None for root).
        
        Returns:
            Current context object or None if at root
        """
        if not self.current_path:
            return None
        
        if len(self.current_path) == 1:
            return self.semesters.get(self.current_path[0])
        
        if len(self.current_path) == 2:
            semester = self.semesters.get(self.current_path[0])
            if not semester:
                return None
            return semester.courses.get(self.current_path[1])
        
        if len(self.current_path) == 3:
            semester = self.semesters.get(self.current_path[0])
            if not semester:
                return None
            course = semester.courses.get(self.current_path[1])
            if not course:
                return None
            return course.categories.get(self.current_path[2])
        
        if len(self.current_path) == 4:
            semester = self.semesters.get(self.current_path[0])
            if not semester:
                return None
            course = semester.courses.get(self.current_path[1])
            if not course:
                return None
            category = course.categories.get(self.current_path[2])
            if not category:
                return None
            # Try to match by index or name
            try:
                idx = int(self.current_path[3])
                if 0 <= idx < len(category.assignments):
                    return category.assignments[idx]
            except ValueError:
                # Try to match by name
                for assignment in category.assignments:
                    if assignment.name == self.current_path[3]:
                        return assignment
        
        return None
    
    def get_semester(self) -> Optional[Semester]:
        """Get current semester if in a semester context."""
        if not self.current_path:
            return None
        return self.semesters.get(self.current_path[0])
    
    def get_course(self) -> Optional[Course]:
        """Get current course if in a course context."""
        if len(self.current_path) < 2:
            return None
        semester = self.semesters.get(self.current_path[0])
        if not semester:
            return None
        return semester.courses.get(self.current_path[1])
    
    def get_category(self) -> Optional[Category]:
        """Get current category if in a category context."""
        if len(self.current_path) < 3:
            return None
        semester = self.semesters.get(self.current_path[0])
        if not semester:
            return None
        course = semester.courses.get(self.current_path[1])
        if not course:
            return None
        return course.categories.get(self.current_path[2])
    
    def get_assignment(self) -> Optional[Assignment]:
        """Get current assignment if in an assignment context."""
        if len(self.current_path) < 4:
            return None
        category = self.get_category()
        if not category:
            return None
        # Try to match by index or name
        try:
            idx = int(self.current_path[3])
            if 0 <= idx < len(category.assignments):
                return category.assignments[idx]
        except ValueError:
            # Try to match by name
            for assignment in category.assignments:
                if assignment.name == self.current_path[3]:
                    return assignment
        return None
    
    def resolve_path(self, path: str) -> Optional[Union[Semester, Course, Category, Assignment]]:
        """
        Resolve a path to an object.
        
        Args:
            path: Path to resolve (absolute or relative)
        
        Returns:
            Object at path or None if invalid
        """
        if path.startswith("/"):
            parts = [p for p in path[1:].split("/") if p]
        else:
            parts = self.current_path + [p for p in path.split("/") if p and p != "."]
        
        # Resolve ".." in parts
        resolved = []
        for part in parts:
            if part == "..":
                if resolved:
                    resolved.pop()
            else:
                resolved.append(part)
        
        # Navigate to resolved path
        if not resolved:
            return None
        
        if len(resolved) == 1:
            return self.semesters.get(resolved[0])
        
        if len(resolved) == 2:
            semester = self.semesters.get(resolved[0])
            if not semester:
                return None
            return semester.courses.get(resolved[1])
        
        if len(resolved) == 3:
            semester = self.semesters.get(resolved[0])
            if not semester:
                return None
            course = semester.courses.get(resolved[1])
            if not course:
                return None
            return course.categories.get(resolved[2])
        
        if len(resolved) == 4:
            semester = self.semesters.get(resolved[0])
            if not semester:
                return None
            course = semester.courses.get(resolved[1])
            if not course:
                return None
            category = course.categories.get(resolved[2])
            if not category:
                return None
            # Try to match by index or name
            try:
                idx = int(resolved[3])
                if 0 <= idx < len(category.assignments):
                    return category.assignments[idx]
            except ValueError:
                # Try to match by name
                for assignment in category.assignments:
                    if assignment.name == resolved[3]:
                        return assignment
        
        return None

