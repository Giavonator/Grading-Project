#!/usr/bin/env python3
"""
Migration script to convert FA2025.json from old format to new points-based format.

Old format:
- Assignments have: raw_score (percentage), weight
- Courses have: cutoffs, course_curve_boundaries

New format:
- Assignments have: points_received, points_possible
- Courses have: default_curve (no cutoffs)
"""

import json
import sys
from pathlib import Path


def migrate_assignment(old_assignment):
    """Convert old assignment format to new format, or pass through if already migrated."""
    # Check if already in new format
    if 'points_received' in old_assignment and 'points_possible' in old_assignment:
        # Already migrated, just return as-is
        return old_assignment.copy()
    
    # Old format: convert from raw_score/weight to points_received/points_possible
    raw_score = old_assignment['raw_score']
    weight = old_assignment.get('weight', 1.0)
    
    # Since raw_score was a percentage (0-100) and weight was 1.0 for all assignments,
    # we assume standard 100-point scale
    points_possible = 100.0
    points_received = raw_score  # raw_score was percentage, so it's also points out of 100
    
    new_assignment = {
        'points_received': points_received,
        'points_possible': points_possible,
        'name': old_assignment.get('name'),
        'curve_boundaries': old_assignment.get('curve_boundaries')
    }
    
    # Remove None values
    if new_assignment['name'] is None:
        del new_assignment['name']
    if new_assignment['curve_boundaries'] is None:
        del new_assignment['curve_boundaries']
    
    return new_assignment


def migrate_course(old_course):
    """Convert old course format to new format."""
    # Handle default_curve - check if already migrated or needs conversion
    if 'default_curve' in old_course:
        default_curve = old_course['default_curve']
    elif 'course_curve_boundaries' in old_course:
        default_curve = old_course['course_curve_boundaries']
    elif 'cutoffs' in old_course:
        cutoffs = old_course['cutoffs']
        default_curve = [cutoffs.get('A', 90.0), cutoffs.get('B', 80.0), cutoffs.get('C', 70.0)]
    else:
        default_curve = [90.0, 80.0, 70.0]
    
    new_course = {
        'name': old_course['name'],
        'default_curve': default_curve,
        'categories': {}
    }
    
    # Migrate categories
    for cat_name, old_category in old_course.get('categories', {}).items():
        assignments = [migrate_assignment(a) for a in old_category.get('assignments', [])]
        
        # Set expected_assignments if not already set
        # Use current count (user can update later if needed)
        if 'expected_assignments' not in old_category:
            expected_assignments = len(assignments)
        else:
            expected_assignments = old_category.get('expected_assignments')
        
        new_category = {
            'name': old_category['name'],
            'weight': old_category['weight'],
            'drop_lowest': old_category.get('drop_lowest', 0),
            'assignments': assignments
        }
        
        # Only add expected_assignments if it's set (not None)
        if expected_assignments is not None:
            new_category['expected_assignments'] = expected_assignments
        
        new_course['categories'][cat_name] = new_category
    
    return new_course


def migrate_semester(old_semester):
    """Convert old semester format to new format."""
    new_semester = {
        'name': old_semester['name'],
        'courses': {}
    }
    
    # Migrate courses
    for course_name, old_course in old_semester.get('courses', {}).items():
        new_semester['courses'][course_name] = migrate_course(old_course)
    
    return new_semester


def main():
    """Main migration function."""
    grades_dir = Path(__file__).parent / 'grades'
    input_file = grades_dir / 'FA2025.json'
    backup_file = grades_dir / 'FA2025.json.backup'
    
    if not input_file.exists():
        print(f"Error: {input_file} not found")
        sys.exit(1)
    
    # Read old format
    print(f"Reading {input_file}...")
    with open(input_file, 'r') as f:
        old_data = json.load(f)
    
    # Create backup
    print(f"Creating backup: {backup_file}...")
    with open(backup_file, 'w') as f:
        json.dump(old_data, f, indent=2)
    
    # Migrate
    print("Migrating data...")
    new_data = migrate_semester(old_data)
    
    # Write new format
    print(f"Writing migrated data to {input_file}...")
    with open(input_file, 'w') as f:
        json.dump(new_data, f, indent=2)
    
    print("✅ Migration complete!")
    print(f"   Original file backed up to: {backup_file}")
    print(f"   Migrated file: {input_file}")


if __name__ == '__main__':
    main()

