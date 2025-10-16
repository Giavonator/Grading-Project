import json
import os
import shlex
from typing import Dict, List

DATA_FILE = 'grades/fall25_grades.json'


# -----------------------------
# Course Class
# -----------------------------
class Course:
    def __init__(self, name: str, weightings: Dict[str, float], expected_assignments: Dict[str, int],
                 scores: Dict[str, List[float]] = None):
        self.name = name
        self.categories = list(weightings.keys())
        self.weightings = weightings
        self.expected = expected_assignments
        self.scores = scores or {cat: [] for cat in self.categories}

    def add_score(self, category: str, score: float):
        if category not in self.categories:
            raise ValueError(f"Invalid category '{category}'. Must be one of {self.categories}")
        self.scores[category].append(float(score))

    def update_score(self, category: str, index: int, score: float):
        if category not in self.categories:
            raise ValueError(f"Invalid category '{category}'. Must be one of {self.categories}")
        if index < 0 or index >= len(self.scores[category]):
            raise IndexError(f"Index {index} out of range for category '{category}'.")
        self.scores[category][index] = float(score)

    def calculate_current_grade(self) -> float:
        total_weight = sum(self.weightings.values())
        if total_weight == 0:
            return 0.0
        final_score = 0.0
        for cat in self.categories:
            cat_scores = self.scores.get(cat, [])
            if cat_scores:
                avg = sum(cat_scores) / len(cat_scores)
                final_score += avg * (self.weightings[cat] / total_weight)
        return round(final_score, 2)

    def calculate_completion_percentage(self) -> float:
        completed = 0.0
        total = 0.0
        for cat in self.categories:
            expected = self.expected[cat]
            completed_assignments = len(self.scores[cat])
            if expected > 0:
                completed += (completed_assignments / expected) * self.weightings[cat]
                total += self.weightings[cat]
        return round((completed / total) * 100, 2) if total > 0 else 0.0

    def calculate_max_possible_grade(self) -> float:
        total_weight = sum(self.weightings.values())
        if total_weight == 0:
            return 0.0

        grade = 0.0
        for cat in self.categories:
            weight = self.weightings[cat]
            expected = self.expected[cat]
            done = len(self.scores[cat])
            remaining = max(0, expected - done)
            if expected == 0:
                continue

            if done > 0:
                avg = sum(self.scores[cat]) / done
                current_contribution = avg * (done / expected)
            else:
                current_contribution = 0.0

            effective = current_contribution + (remaining / expected) * 100
            grade += effective * (weight / total_weight)

        return round(grade, 2)

    def to_dict(self):
        return {
            'name': self.name,
            'categories': self.categories,
            'weightings': self.weightings,
            'expected': self.expected,
            'scores': self.scores
        }

    @staticmethod
    def from_dict(data: dict):
        return Course(
            data['name'],
            data.get('weightings', {}),
            data.get('expected', {}),
            data.get('scores', {})
        )


# -----------------------------
# Data Persistence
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
# Display Helpers
# -----------------------------
def print_course_summary(course: Course):
    print(f"\n📘 Summary for course: {course.name}\n")
    header = f"{'Category':<13} {'Wgt':<5} {'Exp':<4} {'Scores':<28} {'Avg':<6} {'Contr':<8}"
    print(header)
    print("-" * len(header))

    total_weight = sum(course.weightings.values())
    if total_weight == 0:
        print("⚠️ No category weights set for this course.\n")
        return

    final_grade = 0.0      # Includes zeros for ungraded
    current_grade = 0.0    # Only graded categories
    current_weight = 0.0
    weighted_completion = 0.0
    weighted_total = 0.0

    for cat in course.categories:
        weight = course.weightings.get(cat, 0.0)
        expected = course.expected.get(cat, 0)
        scores = course.scores.get(cat, [])

        if weight == 0 and expected == 0 and not scores:
            continue

        # Compute averages and contributions
        if scores:
            avg = sum(scores) / len(scores)
            current_grade += avg * weight
            current_weight += weight
            contribution = avg * (weight / total_weight)
        else:
            avg = 0.0
            contribution = 0.0

        # Weighted completion
        if expected > 0:
            weighted_completion += (len(scores) / expected) * weight
            weighted_total += weight

        # Wrap scores, 3 per line
        if scores:
            score_lines = []
            for i in range(0, len(scores), 5):
                chunk = ", ".join(f"{s:.0f}" for s in scores[i:i+5])
                score_lines.append(chunk)
        else:
            score_lines = ["N/A"]

        avg_display = f"{avg:.1f}" if scores else "N/A"

        # First line (category label)
        print(f"{cat:<13} {weight:<5.1f} {expected:<4} {score_lines[0]:<28} {avg_display:<6} {contribution:<8.2f}")

        # Additional lines (wrapped scores)
        for line in score_lines[1:]:
            print(f"{'':<13} {'':<5} {'':<4} {line:<28}")

    completion = (weighted_completion / weighted_total * 100) if weighted_total > 0 else 0.0
    current_grade = (current_grade / current_weight) if current_weight > 0 else 0.0
    max_possible = course.calculate_max_possible_grade()

    print("-" * len(header))
    print(f"{'1. Current Grade':<52} → {current_grade:6.2f}%")
    print(f"{'2. Final Grade':<52} → {current_grade*completion*0.01:6.2f}%")
    print(f"{'3. Course Completion':<52} → {completion:6.2f}%")
    print(f"{'4. Max Possible Grade':<52} → {max_possible:6.2f}%\n")

def print_all_courses_summary(courses: Dict[str, Course]):
    if not courses:
        print("⚠️ No courses to summarize.")
        return

    print("\n📚 FULL SUMMARY OF ALL COURSES 📚")
    print("=" * 69)

    summary_data = []

    for name, course in courses.items():
        print_course_summary(course)

        # --- Calculate current grade (weighted avg of graded categories) ---
        current_weight = 0.0
        current_total = 0.0
        for cat in course.categories:
            weight = course.weightings.get(cat, 0.0)
            scores = course.scores.get(cat, [])
            if scores:
                avg = sum(scores) / len(scores)
                current_total += avg * weight
                current_weight += weight
        current_grade = (current_total / current_weight) if current_weight > 0 else 0.0

        # --- Max possible grade ---
        max_possible = course.calculate_max_possible_grade()
        summary_data.append((name, current_grade, max_possible))

    # --- Compact summary table ---
    print("=" * 69)
    print(f"{'Course':<25} {'Current Grade':>15} {'Max Possible':>15}")
    print("-" * 69)
    for name, current, max_possible in summary_data:
        print(f"{name:<25} {current:>13.2f}% {max_possible:>13.2f}%")
    print("=" * 69 + "\n")


# -----------------------------
# REPL (Main Interface)
# -----------------------------
def repl():
    courses = load_data()
    print("🎓 Grade Tracker REPL started. Type 'help' for commands.")

    while True:
        try:
            cmdline = input(">>> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n💾 Exiting and saving data...")
            save_data(courses)
            break

        if not cmdline:
            continue

        parts = shlex.split(cmdline)
        cmd = parts[0].lower()

        # --- HELP ---
        if cmd == "help":
            print("""
Commands:
  create <course>             Create a new course
  add <course> <category> <score>    Add a new score
  update <course> <category> <index> <new_score>  Update an existing score
  summary <course>            Show summary for a course
  summary all                 Show full summary of all courses
  list                        List all courses
  delete <course>             Delete a course
  save                        Save all data
  exit                        Exit and save
""")

        # --- CREATE ---
        elif cmd == "create":
            if len(parts) < 2:
                print("Usage: create <course_name>")
                continue
            name = parts[1]
            if name in courses:
                print(f"Course '{name}' already exists.")
                continue

            print("Enter categories for this course (press Enter on a blank line when done).")
            weightings = {}
            expected = {}
            while True:
                cat = input("  Category name: ").strip()
                if not cat:
                    break
                if cat in weightings:
                    print("  ⚠️ Category already exists, skipping.")
                    continue
                try:
                    w = float(input(f"  → {cat} weight (%): ").strip() or 0)
                    e = int(input(f"  → {cat} expected assignments: ").strip() or 0)
                except ValueError:
                    print("  ⚠️ Invalid number, skipping category.")
                    continue
                weightings[cat] = w
                expected[cat] = e

            if not weightings:
                print("⚠️ No categories entered. Course not created.")
                continue

            courses[name] = Course(name, weightings, expected)
            print(f"✅ Course '{name}' created with categories: {list(weightings.keys())}")

        # --- ADD SCORE ---
        elif cmd == "add":
            if len(parts) < 4:
                print("Usage: add <course> <category> <score>")
                continue
            course_name, cat, score = parts[1], parts[2], parts[3]
            if course_name not in courses:
                print(f"Course '{course_name}' not found.")
                continue
            try:
                courses[course_name].add_score(cat, float(score))
                print(f"✅ Added {score} to {cat} in {course_name}")
            except Exception as e:
                print(f"⚠️ {e}")

        # --- UPDATE SCORE ---
        elif cmd == "update":
            if len(parts) < 5:
                print("Usage: update <course> <category> <index> <new_score>")
                continue
            course_name, cat, idx, score = parts[1], parts[2], int(parts[3]), float(parts[4])
            if course_name not in courses:
                print(f"Course '{course_name}' not found.")
                continue
            try:
                courses[course_name].update_score(cat, idx, score)
                print(f"✅ Updated {cat}[{idx}] to {score} in {course_name}")
            except Exception as e:
                print(f"⚠️ {e}")

        # --- SUMMARY ---
        elif cmd == "summary":
            if len(parts) < 2:
                print("Usage: summary <course_name>|all")
                continue
            target = parts[1]
            if target == "all":
                print_all_courses_summary(courses)
            elif target in courses:
                print_course_summary(courses[target])
            else:
                print(f"Course '{target}' not found.")

        # --- LIST ---
        elif cmd == "list":
            if not courses:
                print("No courses created yet.")
            else:
                for c in courses.values():
                    print(f"- {c.name} ({len(c.categories)} categories)")

        # --- DELETE ---
        elif cmd == "delete":
            if len(parts) < 2:
                print("Usage: delete <course_name>")
                continue
            name = parts[1]
            if name not in courses:
                print(f"Course '{name}' not found.")
                continue
            del courses[name]
            print(f"🗑️ Deleted course '{name}'.")

        # --- SAVE / EXIT ---
        elif cmd in ["save", "exit", "quit"]:
            save_data(courses)
            print("💾 Data saved. Goodbye!")
            break

        else:
            print(f"⚠️ Unknown command: {cmd}. Type 'help' for options.")


# -----------------------------
# Program Entry Point
# -----------------------------
if __name__ == "__main__":
    repl()
