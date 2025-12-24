import json
import os
import shlex
import readline
from typing import Dict, Optional, Union, List
from course import Course
from semester import Semester
from navigator import Navigator
from category import Category
from assignment import Assignment

DATA_FILE = 'grades/testing.json'
GRADES_DIR = 'grades'
CONFIG_FILE = os.path.join(GRADES_DIR, '.config.json')
DEFAULT_SEMESTER = 'FA2025'

# -----------------------------
# Data Persistence (New - Semester-based)
# -----------------------------
def get_semester_file(semester_name: str) -> str:
    """Get the file path for a semester."""
    return os.path.join(GRADES_DIR, f"{semester_name}.json")


def save_semester(semester: Semester):
    """Save a single semester to its file."""
    os.makedirs(GRADES_DIR, exist_ok=True)
    filepath = get_semester_file(semester.name)
    with open(filepath, 'w') as f:
        json.dump(semester.to_dict(), f, indent=2)


def load_semester(semester_name: str) -> Optional[Semester]:
    """Load a single semester from its file."""
    filepath = get_semester_file(semester_name)
    if not os.path.exists(filepath):
        return None
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
            return Semester.from_dict(data)
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        print(f"⚠️ Error loading semester {semester_name}: {e}")
        return None


def load_all_semesters() -> Dict[str, Semester]:
    """Load all semesters from the grades directory."""
    semesters = {}
    if not os.path.exists(GRADES_DIR):
        return semesters
    
    excluded_files = {'fall25_grades.json', 'testing.json', '.config.json'}
    
    for filename in os.listdir(GRADES_DIR):
        if filename.endswith('.json') and filename not in excluded_files:
            semester_name = filename[:-5]  # Remove .json extension
            semester = load_semester(semester_name)
            if semester:
                semesters[semester_name] = semester
    
    return semesters


def save_all_semesters(semesters: Dict[str, Semester]):
    """Save all semesters to their respective files."""
    for semester in semesters.values():
        save_semester(semester)


# -----------------------------
# Configuration Management
# -----------------------------
def load_config() -> Dict[str, str]:
    """Load configuration from file."""
    if not os.path.exists(CONFIG_FILE):
        return {'default_semester': DEFAULT_SEMESTER}
    
    try:
        with open(CONFIG_FILE, 'r') as f:
            config = json.load(f)
            if 'default_semester' not in config:
                config['default_semester'] = DEFAULT_SEMESTER
            return config
    except (json.JSONDecodeError, IOError):
        return {'default_semester': DEFAULT_SEMESTER}


def save_config(config: Dict[str, str]):
    """Save configuration to file."""
    os.makedirs(GRADES_DIR, exist_ok=True)
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)


def get_default_semester() -> str:
    """Get the default semester name."""
    config = load_config()
    return config.get('default_semester', DEFAULT_SEMESTER)


# -----------------------------
# Data Persistence (Old - for backwards compatibility during migration)
# -----------------------------
def save_data(courses: Dict[str, Course]):
    with open(DATA_FILE, 'w') as f:
        json.dump({name: c.to_dict() for name, c in courses.items()}, f, indent=2)


def load_data() -> Dict[str, Course]:
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, 'r') as f:
        data = json.load(f)
        return {name: Course.from_dict(c) for name, c in data.items()}


# -----------------------------
# Display Helpers (New - Context-aware)
# -----------------------------
def print_semester_summary(semester):
    """Print summary of all courses in a semester."""
    if not semester.courses:
        print(f"⚠️ No courses in semester {semester.name}.")
        return
    
    print(f"\n📅 Semester: {semester.name}\n")
    print("=" * 80)
    print(f"{'Course':<25} {'Current Grade':>15} {'Letter':>8} {'Max Possible':>15}")
    print("-" * 80)
    
    summary_data = []
    for course_name, course in sorted(semester.courses.items()):
        current_grade = course.calculate_current_grade()
        letter_grade = course.get_letter_grade(current_grade)
        max_possible = course.calculate_max_possible_grade()
        summary_data.append((course_name, current_grade, letter_grade, max_possible))
        print(f"{course_name:<25} {current_grade:>13.2f}% {letter_grade:>8} {max_possible:>13.2f}%")
    
    print("=" * 80 + "\n")


def print_course_summary(course):
    """Print detailed summary of a course with all categories and assignments."""
    print(f"\n📘 Course: {course.name}\n")
    
    total_weight = sum(cat.weight for cat in course.categories.values())
    if total_weight == 0:
        print("⚠️ No categories in this course.\n")
        return
    
    # Print categories with assignments, each assignment on its own line
    for cat_name, category in sorted(course.categories.items()):
        avg = category.calculate_average()
        contribution = category.calculate_contribution(total_weight)
        drop_info = f" (drop {category.drop_lowest})" if category.drop_lowest > 0 else ""
        
        # Show completion status if expected_assignments is set
        if category.expected_assignments is not None:
            completed = len(category.assignments)
            remaining = category.get_remaining_assignments()
            completion_info = f" [{completed}/{category.expected_assignments} assignments"
            if remaining > 0:
                completion_info += f", {remaining} remaining]"
            else:
                completion_info += ", complete]"
        else:
            completion_info = ""
        
        print(f"{cat_name} ({category.weight}%{drop_info}{completion_info})")
        print(f"  Average: {avg:.1f}% | Contribution: {contribution:.2f}%")
        
        if category.assignments:
            dropped_indices = category.get_dropped_indices()
            for i, assignment in enumerate(category.assignments):
                status = " [DROPPED]" if i in dropped_indices else ""
                pct = assignment.calculate_percentage()
                print(f"    {i}: {assignment.name} - {assignment.points_received:.1f}/{assignment.points_possible:.1f} points ({pct:.1f}%){status}")
        else:
            print("    No assignments")
        print()
    
    # Calculate and display course statistics
    current_grade = course.calculate_current_grade()
    letter_grade = course.get_letter_grade(current_grade)
    max_possible = course.calculate_max_possible_grade()
    grading_boundaries = course.calculate_effective_boundaries()
    graded_weight = course.get_graded_weight()
    
    print("-" * 60)
    if graded_weight < total_weight:
        print(f"Current Grade: {current_grade:.2f}% ({letter_grade}) [out of {graded_weight:.0f}% graded]")
    else:
        print(f"Current Grade: {current_grade:.2f}% ({letter_grade})")
    print(f"Max Possible: {max_possible:.2f}%")
    
    # Print grading boundaries (these are the actual boundaries used for letter grades)
    print(f"\nGrading Boundaries:")
    marker_a = "←" if current_grade >= grading_boundaries['A'] else " "
    marker_b = "←" if current_grade >= grading_boundaries['B'] else " "
    marker_c = "←" if current_grade >= grading_boundaries['C'] else " "
    print(f"  A: {grading_boundaries['A']:.1f}% {marker_a}")
    print(f"  B: {grading_boundaries['B']:.1f}% {marker_b}")
    print(f"  C: {grading_boundaries['C']:.1f}% {marker_c}")
    print()


def print_category_summary(category):
    """Print summary of a category with all assignments."""
    print(f"\n📁 Category: {category.name}\n")
    print(f"Weight: {category.weight}%")
    print(f"Drop Lowest: {category.drop_lowest}")
    
    if category.expected_assignments is not None:
        completed = len(category.assignments)
        remaining = category.get_remaining_assignments()
        print(f"Expected Assignments: {category.expected_assignments}")
        print(f"Completed: {completed} | Remaining: {remaining}")
    else:
        print(f"Expected Assignments: Not set")
    
    if not category.assignments:
        print("No assignments yet.\n")
        return
    
    # Show which assignments are dropped
    dropped_indices = category.get_dropped_indices()
    
    print(f"\n{'Index':<6} {'Name':<20} {'Points':<12} {'Pct':<10} {'Curve':<15} {'Status':<8}")
    print("-" * 80)
    
    # Get course default curve for display (need to get from parent course)
    # For now, we'll show the curve if it's set, or indicate it's using default
    for i, assignment in enumerate(category.assignments):
        status = "DROPPED" if i in dropped_indices else "COUNTED"
        points_str = f"{assignment.points_received:.1f}/{assignment.points_possible:.1f}"
        pct = assignment.calculate_percentage()
        if assignment.curve_boundaries is None:
            curve_str = "[default]"
        else:
            curve_str = f"[{assignment.curve_boundaries[0]:.0f},{assignment.curve_boundaries[1]:.0f},{assignment.curve_boundaries[2]:.0f}]"
        
        # Truncate name if too long
        name = assignment.name[:20] if len(assignment.name) > 20 else assignment.name
        
        print(f"{i:<6} {name:<20} {points_str:<12} {pct:<9.1f}% {curve_str:<15} {status:<8}")
    
    avg = category.calculate_average()
    print("-" * 80)
    print(f"\nCategory Average: {avg:.2f}% (after dropping {category.drop_lowest} lowest)\n")


def print_assignment_summary(assignment, course_default_curve=None):
    """Print summary of a single assignment."""
    print(f"\n📄 Assignment: {assignment.name}\n")
    pct = assignment.calculate_percentage()
    print(f"Points: {assignment.points_received:.1f}/{assignment.points_possible:.1f}")
    print(f"Percentage: {pct:.1f}%")
    if assignment.curve_boundaries is None:
        if course_default_curve:
            print(f"Curve Boundaries: A={course_default_curve[0]:.1f}%, B={course_default_curve[1]:.1f}%, C={course_default_curve[2]:.1f}% (using course default)")
        else:
            print(f"Curve Boundaries: (using course default)")
    else:
        print(f"Curve Boundaries: A={assignment.curve_boundaries[0]:.1f}%, B={assignment.curve_boundaries[1]:.1f}%, C={assignment.curve_boundaries[2]:.1f}%")
    print()


# -----------------------------
# Context-Aware Help
# -----------------------------
def get_context_help(navigator: Navigator) -> str:
    """Generate context-specific help text based on current directory."""
    context = navigator.get_current_context()
    pwd = navigator.pwd()
    
    if context is None:
        # Root context
        default_sem = get_default_semester()
        return f"""
You are at the root directory ({pwd}).

Commands:
  create <semester>      Create a new semester
  summary [semester]      Show summary (all semesters or specific one)
  set default_semester <name>  Set default semester (current: {default_sem})

Other Commands:
  save                   Save all data
  exit / quit            Exit and save
"""
    
    elif isinstance(context, Semester):
        # Semester context
        return f"""
You are in semester: {context.name} ({pwd})

Commands:
  create [semester] <course>  Create a new course
  summary [course]       Show summary (all courses or specific one)
  add [semester] [course] [category] <points_received> <points_possible> [name]  Add assignment
  delete [semester] [course]  Delete a course
  set [semester] [course] [category] [index] <property> <value>  Set properties

Other Commands:
  save                   Save all data
  exit / quit            Exit and save
"""
    
    elif isinstance(context, Course):
        # Course context
        return f"""
You are in course: {context.name} ({pwd})

Commands:
  create [semester] [course] <category> <weight> [drop_lowest] [expected_assignments]  Create a new category
  summary [category]     Show summary (all categories or specific one)
  add [semester] [course] [category] <points_received> <points_possible> [name]  Add assignment to category
  delete [semester] [course] [category]  Delete a category
  set [semester] [course] curve <A> <B> <C>  Set default curve (updates all assignments using default)
  set [semester] [course] <category> <property> <value>  Set category properties (drop_lowest, expected_assignments)
  set [semester] [course] [category] [index] <property> <value>  Set assignment properties

Other Commands:
  save                   Save all data
  exit / quit            Exit and save
"""
    
    elif isinstance(context, Category):
        # Category context
        return f"""
You are in category: {context.name} ({pwd})

Commands:
  add [semester] [course] [category] <points_received> <points_possible> [name]  Add a new assignment
  update [semester] [course] [category] <index> <points_received> <points_possible> [name] [curve A B C]  Update assignment
  summary                Show category summary with all assignments
  delete [semester] [course] [category] [index]  Delete an assignment
  set drop_lowest <N>    Set number of lowest assignments to drop
  set expected_assignments <N>  Set expected total number of assignments (or 'none' to clear)

Other Commands:
  save                   Save all data
  exit / quit            Exit and save
"""
    
    elif isinstance(context, Assignment):
        # Assignment context
        return f"""
You are viewing assignment: {context.name} ({pwd})

Commands:
  summary                Show assignment details
  set curve <A> <B> <C> Set curve boundaries [A, B, C] (or 'none' to use course default)
  set points <value>     Set assignment points_possible
  set points_received <value>  Set points received
  set name <new_name>    Set assignment name
  (Note: All set commands can also use full paths: set [semester] [course] [category] [index] <property> <value>)

Other Commands:
  save                   Save all data
  exit / quit            Exit and save
"""
    
    else:
        return "Unknown context. Type 'help' for general help."


# -----------------------------
# Command Resolution
# -----------------------------
def resolve_command_args(navigator: Navigator, user_args: list, 
                        required_parts: list) -> Dict[str, Optional[str]]:
    """
    Resolve command arguments using current directory context.
    
    Args:
        navigator: Current navigator instance
        user_args: Arguments provided by user
        required_parts: List of required parts in order (e.g., ['semester', 'course', 'category', 'score'])
    
    Returns:
        Dictionary mapping part names to resolved values
    """
    context = navigator.get_current_context()
    resolved = {}
    
    # Fill from context
    if isinstance(context, Semester):
        resolved['semester'] = context.name
    elif isinstance(context, Course):
        semester = navigator.get_semester()
        if semester:
            resolved['semester'] = semester.name
        resolved['course'] = context.name
    elif isinstance(context, Category):
        semester = navigator.get_semester()
        course = navigator.get_course()
        if semester:
            resolved['semester'] = semester.name
        if course:
            resolved['course'] = course.name
        resolved['category'] = context.name
    
    # Fill from user args (only for parts not already resolved)
    arg_idx = 0
    for part in required_parts:
        if part not in resolved and arg_idx < len(user_args):
            resolved[part] = user_args[arg_idx]
            arg_idx += 1
    
    return resolved


# -----------------------------
# REPL (Main Interface)
# -----------------------------
def repl():
    semesters = load_all_semesters()
    navigator = Navigator(semesters)
    
    # Auto-navigate to default semester if it exists
    default_sem = get_default_semester()
    if default_sem in semesters:
        navigator.cd(default_sem)
    
    print("🎓 Grade Tracker REPL started. Type 'help' for commands.")
    print(f"Current directory: {navigator.pwd()}")

    while True:
        try:
            cmdline = input(">>> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n💾 Exiting and saving data...")
            save_all_semesters(navigator.semesters)
            break

        if not cmdline:
            continue

        parts = shlex.split(cmdline)
        cmd = parts[0].lower()

        # --- HELP ---
        if cmd == "help":
            print(get_context_help(navigator))

        # --- CD ---
        elif cmd == "cd":
            if len(parts) < 2:
                print("Usage: cd <path>")
                print("  You can cd into assignments by index (e.g., 'cd 0') or name (e.g., 'cd \"Midterm #1\"')")
                continue
            path = parts[1]
            
            if navigator.cd(path):
                print(f"Current directory: {navigator.pwd()}")
            else:
                print(f"⚠️ Invalid path: {path}")

        # --- PWD ---
        elif cmd == "pwd":
            print(navigator.pwd())

        # --- LS ---
        elif cmd == "ls":
            items = navigator.ls()
            if not items:
                print("(empty)")
            else:
                for item in items:
                    print(f"  {item}")

        # --- ADD ---
        elif cmd == "add":
            # Resolve arguments using partial path resolution
            user_args = parts[1:] if len(parts) > 1 else []
            resolved = resolve_command_args(navigator, user_args, ['semester', 'course', 'category', 'points_received', 'points_possible', 'name'])
            
            # Get default semester if not specified and at root
            if not resolved.get('semester') and navigator.get_current_context() is None:
                resolved['semester'] = get_default_semester()
            
            # Validate required fields
            if not resolved.get('semester'):
                print("⚠️ Semester required. Specify semester or navigate to one.")
                continue
            if not resolved.get('course'):
                print("⚠️ Course required. Specify course or navigate to one.")
                continue
            if not resolved.get('category'):
                print("⚠️ Category required. Specify category or navigate to one.")
                continue
            if not resolved.get('points_received'):
                print("Usage: add [semester] [course] [category] <points_received> <points_possible> [name]")
                continue
            if not resolved.get('points_possible'):
                print("Usage: add [semester] [course] [category] <points_received> <points_possible> [name]")
                continue
            
            # Get semester
            semester = navigator.semesters.get(resolved['semester'])
            if not semester:
                print(f"⚠️ Semester '{resolved['semester']}' not found.")
                continue
            
            # Get course
            course = semester.courses.get(resolved['course'])
            if not course:
                print(f"⚠️ Course '{resolved['course']}' not found.")
                continue
            
            # Get category
            category = course.categories.get(resolved['category'])
            if not category:
                print(f"⚠️ Category '{resolved['category']}' not found.")
                continue
            
            # Add assignment (use course default curve)
            try:
                points_received = float(resolved['points_received'])
                points_possible = float(resolved['points_possible'])
                name = resolved.get('name')
                # Pass None as default_curve so assignment uses course default (curve_boundaries=None)
                category.add_assignment(points_received, points_possible, name=name, default_curve=None)
                pct = (points_received / points_possible) * 100
                print(f"✅ Added {points_received:.1f}/{points_possible:.1f} points ({pct:.1f}%) to {resolved['category']} in {resolved['course']}")
            except (ValueError, Exception) as e:
                print(f"⚠️ {e}")

        # --- UPDATE ---
        elif cmd == "update":
            # Parse arguments - handle curve separately
            user_args = parts[1:] if len(parts) > 1 else []
            
            # Check if "curve" keyword is present
            curve_idx = -1
            if 'curve' in user_args:
                curve_idx = user_args.index('curve')
            
            # Split args: before curve and curve values
            if curve_idx >= 0:
                base_args = user_args[:curve_idx]
                curve_args = user_args[curve_idx+1:curve_idx+4] if len(user_args) > curve_idx+3 else []
            else:
                base_args = user_args
                curve_args = []
            
            # Resolve base arguments
            resolved = resolve_command_args(navigator, base_args, ['semester', 'course', 'category', 'index', 'points_received', 'points_possible', 'name'])
            
            # Get default semester if not specified and at root
            if not resolved.get('semester') and navigator.get_current_context() is None:
                resolved['semester'] = get_default_semester()
            
            # Validate required fields
            if not resolved.get('semester'):
                print("⚠️ Semester required. Specify semester or navigate to one.")
                continue
            if not resolved.get('course'):
                print("⚠️ Course required. Specify course or navigate to one.")
                continue
            if not resolved.get('category'):
                print("⚠️ Category required. Specify category or navigate to one.")
                continue
            if not resolved.get('index'):
                print("Usage: update [semester] [course] [category] <index> <points_received> <points_possible> [name] [curve A B C]")
                continue
            if not resolved.get('points_received'):
                print("Usage: update [semester] [course] [category] <index> <points_received> <points_possible> [name] [curve A B C]")
                continue
            if not resolved.get('points_possible'):
                print("Usage: update [semester] [course] [category] <index> <points_received> <points_possible> [name] [curve A B C]")
                continue
            
            # Get semester
            semester = navigator.semesters.get(resolved['semester'])
            if not semester:
                print(f"⚠️ Semester '{resolved['semester']}' not found.")
                continue
            
            # Get course
            course = semester.courses.get(resolved['course'])
            if not course:
                print(f"⚠️ Course '{resolved['course']}' not found.")
                continue
            
            # Get category
            category = course.categories.get(resolved['category'])
            if not category:
                print(f"⚠️ Category '{resolved['category']}' not found.")
                continue
            
            # Update assignment
            try:
                idx = int(resolved['index'])
                points_received = float(resolved['points_received'])
                points_possible = float(resolved['points_possible'])
                name = resolved.get('name')
                curve = None
                reset_curve = False
                if len(curve_args) == 3:
                    curve = [float(curve_args[0]), float(curve_args[1]), float(curve_args[2])]
                elif len(curve_args) == 1 and curve_args[0].lower() == 'none':
                    reset_curve = True
                category.update_assignment(idx, points_received=points_received, points_possible=points_possible, name=name, curve=curve, reset_curve=reset_curve)
                pct = (points_received / points_possible) * 100
                print(f"✅ Updated assignment {idx} in {resolved['category']} to {points_received:.1f}/{points_possible:.1f} points ({pct:.1f}%)")
            except (ValueError, IndexError, Exception) as e:
                print(f"⚠️ {e}")

        # --- CREATE ---
        elif cmd == "create":
            context = navigator.get_current_context()
            user_args = parts[1:] if len(parts) > 1 else []
            
            if not user_args:
                print("Usage: create <semester_name>")
                print("       create [semester] <course_name>")
                print("       create [semester] [course] <category_name> <weight> [drop_lowest] [expected_assignments]")
                continue
            
            # Determine what we're creating based on number of arguments and context
            # - 1 arg: semester (if at root) or course (if in semester)
            # - 2 args: course (if first is semester) or category (if in course and second is weight)
            # - 3+ args: category (if we can parse weight)
            
            # Check if we have enough args for a category (at least name + weight)
            if len(user_args) >= 2:
                # Try to parse as category: [semester] [course] <name> <weight> [drop_lowest] [expected_assignments]
                # Check if second-to-last or third arg can be parsed as float (weight)
                weight_idx = -1
                for i in range(1, min(4, len(user_args))):
                    try:
                        float(user_args[i])
                        weight_idx = i
                        break
                    except ValueError:
                        continue
                
                if weight_idx > 0:
                    # This looks like a category creation
                    # Args before weight_idx are path components (semester, course, category_name)
                    # Args at weight_idx is weight
                    # Args after might be drop_lowest and expected_assignments
                    path_args = user_args[:weight_idx]
                    cat_name = user_args[weight_idx-1]  # Last path arg is category name
                    weight_str = user_args[weight_idx]
                    
                    # Resolve semester and course from path (excluding category name)
                    resolved = resolve_command_args(navigator, path_args[:-1], ['semester', 'course'])
                    if not resolved.get('semester') and context is None:
                        resolved['semester'] = get_default_semester()
                    
                    if not resolved.get('semester'):
                        print("⚠️ Semester required. Specify semester or navigate to one.")
                        continue
                    if not resolved.get('course'):
                        print("⚠️ Course required. Specify course or navigate to one.")
                        continue
                    
                    semester = navigator.semesters.get(resolved['semester'])
                    if not semester:
                        print(f"⚠️ Semester '{resolved['semester']}' not found.")
                        continue
                    course = semester.courses.get(resolved['course'])
                    if not course:
                        print(f"⚠️ Course '{resolved['course']}' not found.")
                        continue
                    
                    if cat_name in course.categories:
                        print(f"⚠️ Category '{cat_name}' already exists.")
                        continue
                    
                    try:
                        weight = float(weight_str)
                        drop_lowest = int(user_args[weight_idx+1]) if len(user_args) > weight_idx+1 else 0
                        expected_assignments = int(user_args[weight_idx+2]) if len(user_args) > weight_idx+2 else None
                        course.add_category(cat_name, weight, drop_lowest, expected_assignments)
                        print(f"✅ Created category: {cat_name}")
                    except (ValueError, Exception) as e:
                        print(f"⚠️ {e}")
                    continue
            
            # Check if we're creating a course
            if len(user_args) >= 1:
                # Try to resolve semester and course
                resolved = resolve_command_args(navigator, user_args, ['semester', 'course'])
                if not resolved.get('semester') and context is None:
                    resolved['semester'] = get_default_semester()
                
                if resolved.get('course'):
                    # We have a course name - create course
                    if not resolved.get('semester'):
                        print("⚠️ Semester required. Specify semester or navigate to one.")
                        continue
                    
                    semester = navigator.semesters.get(resolved['semester'])
                    if not semester:
                        print(f"⚠️ Semester '{resolved['semester']}' not found.")
                        continue
                    
                    course_name = resolved['course']
                    if course_name in semester.courses:
                        print(f"⚠️ Course '{course_name}' already exists.")
                        continue
                    
                    # Prompt for curve boundaries first
                    print("Enter curve boundaries [A, B, C] (default 90 80 70):")
                    curve_input = input("  → ").strip()
                    course_curve = None
                    if curve_input:
                        try:
                            curve_parts = curve_input.split()
                            if len(curve_parts) == 3:
                                course_curve = [float(curve_parts[0]), float(curve_parts[1]), float(curve_parts[2])]
                            else:
                                print("  ⚠️ Invalid format. Using default [90, 80, 70]")
                        except ValueError:
                            print("  ⚠️ Invalid numbers. Using default [90, 80, 70]")
                    
                    # Create course with default curve
                    semester.add_course(course_name, default_curve=course_curve)
                    course = semester.courses[course_name]
                    
                    # Interactive category creation
                    print("Enter categories (press Enter on blank line when done):")
                    categories_created = False
                    while True:
                        cat_name = input("  Category name: ").strip()
                        if not cat_name:
                            break
                        if cat_name in course.categories:
                            print("  ⚠️ Category already exists, skipping.")
                            continue
                        try:
                            weight = float(input(f"  → {cat_name} weight (%): ").strip() or 0)
                            drop_lowest = int(input(f"  → {cat_name} drop lowest (default 0): ").strip() or 0)
                            expected_input = input(f"  → {cat_name} expected assignments (press Enter to skip): ").strip()
                            expected_assignments = int(expected_input) if expected_input else None
                            course.add_category(cat_name, weight, drop_lowest, expected_assignments)
                            categories_created = True
                        except ValueError:
                            print("  ⚠️ Invalid number, skipping.")
                    
                    if categories_created:
                        print(f"✅ Created course: {course_name}")
                    else:
                        del semester.courses[course_name]
                        print("⚠️ No categories created. Course not created.")
                    continue
                elif resolved.get('semester') or (context is None and len(user_args) == 1):
                    # Creating a semester
                    if resolved.get('semester'):
                        semester_name = resolved['semester']
                    else:
                        semester_name = user_args[0]
                    
                    if semester_name in navigator.semesters:
                        print(f"⚠️ Semester '{semester_name}' already exists.")
                        continue
                    navigator.semesters[semester_name] = Semester(semester_name)
                    print(f"✅ Created semester: {semester_name}")
                    continue
            
            # If we get here, couldn't determine what to create
            print("⚠️ Cannot determine what to create.")
            print("   Usage: create <semester_name>")
            print("          create [semester] <course_name>")
            print("          create [semester] [course] <category_name> <weight> [drop_lowest] [expected_assignments]")

        # --- DELETE ---
        elif cmd == "delete":
            # Resolve arguments using partial path resolution
            user_args = parts[1:] if len(parts) > 1 else []
            context = navigator.get_current_context()
            
            # If user provided arguments, try to resolve them
            if user_args:
                resolved = resolve_command_args(navigator, user_args, ['semester', 'course', 'category', 'index'])
                
                # Get default semester if not specified and at root
                if not resolved.get('semester') and context is None:
                    resolved['semester'] = get_default_semester()
                
                # Delete based on what's resolved
                if resolved.get('semester'):
                    semester = navigator.semesters.get(resolved['semester'])
                    if not semester:
                        print(f"⚠️ Semester '{resolved['semester']}' not found.")
                        continue
                    
                    if resolved.get('course'):
                        course = semester.courses.get(resolved['course'])
                        if not course:
                            print(f"⚠️ Course '{resolved['course']}' not found.")
                            continue
                        
                        if resolved.get('category'):
                            category = course.categories.get(resolved['category'])
                            if not category:
                                print(f"⚠️ Category '{resolved['category']}' not found.")
                                continue
                            
                            if resolved.get('index'):
                                # Delete assignment
                                try:
                                    idx = int(resolved['index'])
                                    if idx < 0 or idx >= len(category.assignments):
                                        print(f"⚠️ Invalid index: {idx}")
                                        continue
                                    assignment = category.assignments.pop(idx)
                                    print(f"✅ Deleted assignment: {assignment.name}")
                                except ValueError:
                                    print("⚠️ Invalid index.")
                            else:
                                # Delete category
                                del course.categories[resolved['category']]
                                print(f"✅ Deleted category: {resolved['category']}")
                        else:
                            # Delete course
                            del semester.courses[resolved['course']]
                            print(f"✅ Deleted course: {resolved['course']}")
                    else:
                        # Delete semester
                        del navigator.semesters[resolved['semester']]
                        print(f"✅ Deleted semester: {resolved['semester']}")
                continue
            
            # No arguments - use current context
            if isinstance(context, Semester):
                if len(parts) < 2:
                    print("Usage: delete <course_name>")
                    continue
                name = parts[1]
                if name not in context.courses:
                    print(f"⚠️ Course '{name}' not found.")
                    continue
                del context.courses[name]
                print(f"✅ Deleted course: {name}")
            
            elif isinstance(context, Course):
                if len(parts) < 2:
                    print("Usage: delete <category_name>")
                    continue
                name = parts[1]
                if name not in context.categories:
                    print(f"⚠️ Category '{name}' not found.")
                    continue
                del context.categories[name]
                print(f"✅ Deleted category: {name}")
            
            elif isinstance(context, Category):
                if len(parts) < 2:
                    print("Usage: delete <assignment_index>")
                    continue
                try:
                    idx = int(parts[1])
                    if idx < 0 or idx >= len(context.assignments):
                        print(f"⚠️ Invalid index: {idx}")
                        continue
                    assignment = context.assignments.pop(idx)
                    print(f"✅ Deleted assignment: {assignment.name}")
                except ValueError:
                    print("⚠️ Invalid index.")
            
            else:
                print("⚠️ Cannot delete here.")

        # --- SUMMARY ---
        elif cmd == "summary":
            context = navigator.get_current_context()
            user_args = parts[1:] if len(parts) > 1 else []
            
            # If user provided arguments, try to resolve them
            if user_args:
                resolved = resolve_command_args(navigator, user_args, ['semester', 'course', 'category'])
                
                # Get default semester if not specified and at root
                if not resolved.get('semester') and context is None:
                    resolved['semester'] = get_default_semester()
                
                # Try to resolve to specific object
                if resolved.get('semester'):
                    semester = navigator.semesters.get(resolved['semester'])
                    if not semester:
                        print(f"⚠️ Semester '{resolved['semester']}' not found.")
                        continue
                    
                    if resolved.get('course'):
                        course = semester.courses.get(resolved['course'])
                        if not course:
                            print(f"⚠️ Course '{resolved['course']}' not found.")
                            continue
                        
                        if resolved.get('category'):
                            category = course.categories.get(resolved['category'])
                            if not category:
                                print(f"⚠️ Category '{resolved['category']}' not found.")
                                continue
                            print_category_summary(category)
                        else:
                            print_course_summary(course)
                    else:
                        print_semester_summary(semester)
                    continue
            
            # No arguments - use current context
            if context is None:
                # Root: show all semesters
                if not navigator.semesters:
                    print("No semesters found.")
                else:
                    for semester in sorted(navigator.semesters.values(), key=lambda s: s.name):
                        print_semester_summary(semester)
            
            elif isinstance(context, Semester):
                print_semester_summary(context)
            
            elif isinstance(context, Course):
                print_course_summary(context)
            
            elif isinstance(context, Category):
                print_category_summary(context)
            
            elif isinstance(context, Assignment):
                print_assignment_summary(context)
            
            else:
                print("⚠️ Unknown context.")

        # --- SET ---
        elif cmd == "set":
            context = navigator.get_current_context()
            
            if len(parts) < 3:
                print("Usage: set <property> <value>")
                print("       set [semester] [course] [category] [index] <property> <value>  (curve, points, points_received, name)")
                print("\nSet Command Properties:")
                print("  Category properties:")
                print("    drop_lowest <N>      Number of lowest assignments to drop")
                print("    expected_assignments <N>  Expected total number of assignments (or 'none' to clear)")
                print("  Course properties:")
                print("    curve <A> <B> <C>    Set default curve (updates all assignments using default)")
                print("  Assignment properties:")
                print("    curve <A> <B> <C>    Set curve boundaries [A, B, C] (or 'none' to use course default)")
                print("    points <value>      Set assignment points_possible")
                print("    points_received <value>  Set points received")
                print("    name <new_name>     Set assignment name")
                continue
            
            # Known property names
            known_properties = {"drop_lowest", "expected_assignments", "curve", "points", "points_received", "name", "default_semester"}
            
            # Try to determine if first arg is a path component or property name
            first_arg = parts[1]
            prop = None
            path_args = []
            value_args = []
            
            # Check if first arg is a known property
            if first_arg.lower() in known_properties:
                # Property comes first - use current context
                prop = first_arg.lower()
                value_args = parts[2:]
            else:
                # First arg might be a path component - try to resolve
                # Check if it matches a category/course/semester in current context
                is_path_component = False
                
                if isinstance(context, Course) and first_arg in context.categories:
                    # First arg is a category name
                    is_path_component = True
                elif isinstance(context, Semester) and first_arg in context.courses:
                    # First arg is a course name
                    is_path_component = True
                elif context is None and first_arg in navigator.semesters:
                    # First arg is a semester name
                    is_path_component = True
                
                if is_path_component:
                    # Parse as path: [semester] [course] [category] [index] <property> <value>
                    # Find where property name starts
                    prop_idx = -1
                    for i, arg in enumerate(parts[1:], 1):
                        if arg.lower() in known_properties:
                            prop_idx = i
                            break
                    
                    if prop_idx == -1:
                        print("⚠️ Could not find property name in command.")
                        continue
                    
                    path_args = parts[1:prop_idx]
                    prop = parts[prop_idx].lower()
                    value_args = parts[prop_idx+1:]
                else:
                    # Assume it's a property name (backward compatibility)
                    prop = first_arg.lower()
                    value_args = parts[2:]
            
            # Handle default_semester (special case - only at root)
            if prop == "default_semester":
                if context is not None:
                    print("⚠️ set default_semester can only be used at root directory.")
                    continue
                if len(value_args) < 1:
                    print("Usage: set default_semester <semester_name>")
                    continue
                try:
                    new_default = value_args[0]
                    config = load_config()
                    config['default_semester'] = new_default
                    save_config(config)
                    print(f"✅ Set default semester to {new_default}")
                except Exception as e:
                    print(f"⚠️ {e}")
                continue
            
            # Handle category properties (drop_lowest, expected_assignments)
            if prop in ["drop_lowest", "expected_assignments"]:
                # Resolve category path
                if path_args:
                    # Full path provided
                    resolved = resolve_command_args(navigator, path_args, ['semester', 'course', 'category'])
                    if not resolved.get('semester') and context is None:
                        resolved['semester'] = get_default_semester()
                    
                    if not resolved.get('semester'):
                        print("⚠️ Semester required.")
                        continue
                    if not resolved.get('course'):
                        print("⚠️ Course required.")
                        continue
                    if not resolved.get('category'):
                        print("⚠️ Category required.")
                        continue
                    
                    semester = navigator.semesters.get(resolved['semester'])
                    if not semester:
                        print(f"⚠️ Semester '{resolved['semester']}' not found.")
                        continue
                    course = semester.courses.get(resolved['course'])
                    if not course:
                        print(f"⚠️ Course '{resolved['course']}' not found.")
                        continue
                    category = course.categories.get(resolved['category'])
                    if not category:
                        print(f"⚠️ Category '{resolved['category']}' not found.")
                        continue
                elif isinstance(context, Category):
                    # Use current context
                    category = context
                else:
                    print(f"⚠️ Category required. Specify category or navigate to one.")
                    print(f"   Usage: set [semester] [course] <category> {prop} <value>")
                    continue
                
                # Set the property
                if prop == "drop_lowest":
                    try:
                        n = int(value_args[0]) if value_args else None
                        if n is None:
                            print("Usage: set [semester] [course] [category] drop_lowest <N>")
                            continue
                        category.drop_lowest = n
                        print(f"✅ Set drop_lowest to {n}")
                    except ValueError:
                        print("⚠️ Invalid number.")
                elif prop == "expected_assignments":
                    try:
                        if not value_args:
                            print("Usage: set [semester] [course] [category] expected_assignments <N>")
                            print("       set [semester] [course] [category] expected_assignments none  (to clear)")
                            continue
                        if value_args[0].lower() == "none":
                            category.expected_assignments = None
                            print("✅ Cleared expected_assignments")
                        else:
                            n = int(value_args[0])
                            category.expected_assignments = n
                            print(f"✅ Set expected_assignments to {n}")
                    except ValueError:
                        print("⚠️ Invalid number.")
                continue
            
            # Handle course curve property
            if prop == "curve":
                # Check if this is for a course or assignment
                # If path_args has category and index, it's an assignment
                # Otherwise, it's a course
                
                if path_args:
                    # Try to resolve full path
                    resolved = resolve_command_args(navigator, path_args, ['semester', 'course', 'category', 'index'])
                    if not resolved.get('semester') and context is None:
                        resolved['semester'] = get_default_semester()
                    
                    if resolved.get('index') is not None:
                        # This is an assignment curve
                        if not resolved.get('semester'):
                            print("⚠️ Semester required.")
                            continue
                        if not resolved.get('course'):
                            print("⚠️ Course required.")
                            continue
                        if not resolved.get('category'):
                            print("⚠️ Category required.")
                            continue
                        
                        semester = navigator.semesters.get(resolved['semester'])
                        if not semester:
                            print(f"⚠️ Semester '{resolved['semester']}' not found.")
                            continue
                        course = semester.courses.get(resolved['course'])
                        if not course:
                            print(f"⚠️ Course '{resolved['course']}' not found.")
                            continue
                        category = course.categories.get(resolved['category'])
                        if not category:
                            print(f"⚠️ Category '{resolved['category']}' not found.")
                            continue
                        
                        try:
                            idx = int(resolved['index'])
                            if idx < 0 or idx >= len(category.assignments):
                                print(f"⚠️ Invalid index: {idx}")
                                continue
                            
                            if len(value_args) == 1 and value_args[0].lower() == "none":
                                category.update_assignment(idx, reset_curve=True)
                                print("✅ Reset curve to use course default")
                            elif len(value_args) == 3:
                                curve = [float(value_args[0]), float(value_args[1]), float(value_args[2])]
                                category.update_assignment(idx, curve=curve)
                                print(f"✅ Set curve to [{curve[0]}, {curve[1]}, {curve[2]}]")
                            else:
                                print("Usage: set [semester] [course] [category] [index] curve <A> <B> <C>")
                                print("       set [semester] [course] [category] [index] curve none")
                                continue
                        except (ValueError, IndexError, Exception) as e:
                            print(f"⚠️ {e}")
                        continue
                    else:
                        # This is a course curve
                        if not resolved.get('semester'):
                            print("⚠️ Semester required.")
                            continue
                        if not resolved.get('course'):
                            print("⚠️ Course required.")
                            continue
                        
                        semester = navigator.semesters.get(resolved['semester'])
                        if not semester:
                            print(f"⚠️ Semester '{resolved['semester']}' not found.")
                            continue
                        course = semester.courses.get(resolved['course'])
                        if not course:
                            print(f"⚠️ Course '{resolved['course']}' not found.")
                            continue
                        
                        try:
                            if len(value_args) != 3:
                                print("Usage: set [semester] [course] curve <A> <B> <C>")
                                continue
                            curve = [float(value_args[0]), float(value_args[1]), float(value_args[2])]
                            count_using_default = 0
                            for cat in course.categories.values():
                                for assignment in cat.assignments:
                                    if assignment.curve_boundaries is None:
                                        count_using_default += 1
                            
                            course.update_default_curve(curve)
                            print(f"✅ Set course default curve to [{curve[0]}, {curve[1]}, {curve[2]}]")
                            if count_using_default > 0:
                                print(f"   Updated {count_using_default} assignment(s) that were using the default.")
                            print("   This will be used as default for all new assignments.")
                        except ValueError as e:
                            print(f"⚠️ {e}")
                        continue
                elif isinstance(context, Course):
                    # Course curve from Course context
                    try:
                        if len(value_args) != 3:
                            print("Usage: set curve <A> <B> <C>")
                            continue
                        curve = [float(value_args[0]), float(value_args[1]), float(value_args[2])]
                        count_using_default = 0
                        for category in context.categories.values():
                            for assignment in category.assignments:
                                if assignment.curve_boundaries is None:
                                    count_using_default += 1
                        
                        context.update_default_curve(curve)
                        print(f"✅ Set course default curve to [{curve[0]}, {curve[1]}, {curve[2]}]")
                        if count_using_default > 0:
                            print(f"   Updated {count_using_default} assignment(s) that were using the default.")
                        print("   This will be used as default for all new assignments.")
                    except ValueError as e:
                        print(f"⚠️ {e}")
                    continue
                elif isinstance(context, Assignment):
                    # Assignment curve from Assignment context
                    category = navigator.get_category()
                    if not category:
                        print("⚠️ Could not find category context.")
                        continue
                    
                    try:
                        if len(value_args) == 1 and value_args[0].lower() == "none":
                            idx = category.assignments.index(context)
                            category.update_assignment(idx, reset_curve=True)
                            print("✅ Reset curve to use course default")
                        elif len(value_args) == 3:
                            curve = [float(value_args[0]), float(value_args[1]), float(value_args[2])]
                            idx = category.assignments.index(context)
                            category.update_assignment(idx, curve=curve)
                            print(f"✅ Set curve to [{curve[0]}, {curve[1]}, {curve[2]}]")
                        else:
                            print("Usage: set curve <A> <B> <C>")
                            print("       set curve none  (to use course default)")
                            continue
                    except (ValueError, IndexError, Exception) as e:
                        print(f"⚠️ {e}")
                    continue
                else:
                    print("⚠️ Invalid context for set curve.")
                    continue
            
            # Handle assignment properties (points, points_received, name)
            if prop in ["points", "points_received", "name"]:
                if path_args:
                    # Full path provided
                    resolved = resolve_command_args(navigator, path_args, ['semester', 'course', 'category', 'index'])
                    if not resolved.get('semester') and context is None:
                        resolved['semester'] = get_default_semester()
                    
                    if not resolved.get('semester'):
                        print("⚠️ Semester required.")
                        continue
                    if not resolved.get('course'):
                        print("⚠️ Course required.")
                        continue
                    if not resolved.get('category'):
                        print("⚠️ Category required.")
                        continue
                    if not resolved.get('index'):
                        print(f"⚠️ Assignment index required.")
                        print(f"   Usage: set [semester] [course] [category] [index] {prop} <value>")
                        continue
                    
                    semester = navigator.semesters.get(resolved['semester'])
                    if not semester:
                        print(f"⚠️ Semester '{resolved['semester']}' not found.")
                        continue
                    course = semester.courses.get(resolved['course'])
                    if not course:
                        print(f"⚠️ Course '{resolved['course']}' not found.")
                        continue
                    category = course.categories.get(resolved['category'])
                    if not category:
                        print(f"⚠️ Category '{resolved['category']}' not found.")
                        continue
                    
                    try:
                        idx = int(resolved['index'])
                        if idx < 0 or idx >= len(category.assignments):
                            print(f"⚠️ Invalid index: {idx}")
                            continue
                        
                        if prop == "points":
                            if not value_args:
                                print("Usage: set [semester] [course] [category] [index] points <value>")
                                continue
                            points_possible = float(value_args[0])
                            category.update_assignment(idx, points_possible=points_possible)
                            print(f"✅ Set points_possible to {points_possible}")
                        elif prop == "points_received":
                            if not value_args:
                                print("Usage: set [semester] [course] [category] [index] points_received <value>")
                                continue
                            points_received = float(value_args[0])
                            assignment = category.assignments[idx]
                            category.update_assignment(idx, points_received=points_received)
                            pct = (points_received / assignment.points_possible) * 100
                            print(f"✅ Set points_received to {points_received} ({pct:.1f}%)")
                        elif prop == "name":
                            if not value_args:
                                print("Usage: set [semester] [course] [category] [index] name <new_name>")
                                continue
                            new_name = " ".join(value_args)
                            category.update_assignment(idx, name=new_name)
                            print(f"✅ Set name to '{new_name}'")
                    except (ValueError, IndexError, Exception) as e:
                        print(f"⚠️ {e}")
                    continue
                elif isinstance(context, Assignment):
                    # Use current context
                    category = navigator.get_category()
                    if not category:
                        print("⚠️ Could not find category context.")
                        continue
                    
                    try:
                        idx = category.assignments.index(context)
                        
                        if prop == "points":
                            if not value_args:
                                print("Usage: set points <value>")
                                continue
                            points_possible = float(value_args[0])
                            category.update_assignment(idx, points_possible=points_possible)
                            print(f"✅ Set points_possible to {points_possible}")
                        elif prop == "points_received":
                            if not value_args:
                                print("Usage: set points_received <value>")
                                continue
                            points_received = float(value_args[0])
                            category.update_assignment(idx, points_received=points_received)
                            pct = (points_received / context.points_possible) * 100
                            print(f"✅ Set points_received to {points_received} ({pct:.1f}%)")
                        elif prop == "name":
                            if not value_args:
                                print("Usage: set name <new_name>")
                                continue
                            new_name = " ".join(value_args)
                            category.update_assignment(idx, name=new_name)
                            print(f"✅ Set name to '{new_name}'")
                    except (ValueError, IndexError, Exception) as e:
                        print(f"⚠️ {e}")
                    continue
                else:
                    print(f"⚠️ Assignment required. Specify assignment index or navigate to one.")
                    print(f"   Usage: set [semester] [course] [category] [index] {prop} <value>")
                    continue
            
            # If we get here, property wasn't handled
            print("⚠️ Invalid property or context.")
            print("   Use 'help' to see available set commands for your current context.")

        # --- SAVE / EXIT ---
        elif cmd in ["save", "exit", "quit"]:
            save_all_semesters(navigator.semesters)
            print("💾 Data saved. Goodbye!")
            break

        else:
            print(f"⚠️ Unknown command: {cmd}. Type 'help' for options.")


# -----------------------------
# Program Entry Point
# -----------------------------
if __name__ == "__main__":
    repl()
