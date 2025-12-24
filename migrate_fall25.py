"""
Migration script to convert fall25_grades.json to the new FA2025.json format.
This script reads the old format and creates a new semester file.
"""
import json
import os
from semester import Semester
from course import Course
from category import Category
from assignment import Assignment

OLD_FILE = 'grades/fall25_grades.json'
NEW_FILE = 'grades/FA2025.json'


def migrate():
    """Migrate fall25_grades.json to FA2025.json."""
    if not os.path.exists(OLD_FILE):
        print(f"⚠️ {OLD_FILE} not found. Nothing to migrate.")
        return
    
    print(f"📖 Reading {OLD_FILE}...")
    with open(OLD_FILE, 'r') as f:
        old_data = json.load(f)
    
    print("🔄 Converting to new format...")
    
    # Create new semester
    semester = Semester("FA2025")
    
    # Convert each course
    for course_name, course_data in old_data.items():
        print(f"  Converting course: {course_name}")
        course = Course(course_name)
        
        # Get categories, weightings, expected, and scores
        categories = course_data.get('categories', [])
        weightings = course_data.get('weightings', {})
        expected = course_data.get('expected', {})
        scores = course_data.get('scores', {})
        
        # Create categories
        for cat_name in categories:
            weight = weightings.get(cat_name, 0.0)
            course.add_category(cat_name, weight, drop_lowest=0)
            
            # Add assignments (scores) to category
            category = course.categories[cat_name]
            cat_scores = scores.get(cat_name, [])
            
            for i, score in enumerate(cat_scores):
                assignment_name = f"{cat_name} #{i + 1}"
                category.add_assignment(score, name=assignment_name)
        
        semester.courses[course_name] = course
    
    # Save new format
    print(f"💾 Saving to {NEW_FILE}...")
    os.makedirs('grades', exist_ok=True)
    with open(NEW_FILE, 'w') as f:
        json.dump(semester.to_dict(), f, indent=2)
    
    print(f"✅ Migration complete! New file: {NEW_FILE}")
    print(f"📝 Original file {OLD_FILE} preserved (not modified).")


if __name__ == "__main__":
    migrate()

