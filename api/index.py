from flask import Flask, render_template, request, jsonify
import requests
import csv
from io import StringIO
import os

# Get the directory of this file and construct absolute paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')
STATIC_DIR = os.path.join(BASE_DIR, 'static')

app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)

# Employee data
employees = {
    "E001": {"name": "E Vikram Kumar", "efficiency": 0.95, "trained_skills": "PAA,Paint_Booth"},
    "E002": {"name": "Yallaling", "efficiency": 0.9, "trained_skills": "Prefit,CCA"},
    "E003": {"name": "Chinni", "efficiency": 0.5, "trained_skills": "Autoclave,Debagging"},
    "E004": {"name": "M Imran", "efficiency": 0.8, "trained_skills": "PAA,Paint_Booth"},
    "E005": {"name": "Daharmendar", "efficiency": 0.75, "trained_skills": "Paint_Booth,"},
    "E006": {"name": "Satishkumar", "efficiency": 0.6, "trained_skills": "Autoclave,Debbaging"},
    "E007": {"name": "Kishor", "efficiency": 0.85, "trained_skills": "Prefit,CCA"},
    "E008": {"name": "Shiva Karan", "efficiency": 0.7, "trained_skills": "Paint_Booth,"},
    "E009": {"name": "Ganesh Patil", "efficiency": 0.65, "trained_skills": "PAA,Paint Booth"},
    "E010": {"name": "Malleshi", "efficiency": 0.9, "trained_skills": "Debbaging"},
    "E011": {"name": "Kanhu", "efficiency": 0.9, "trained_skills": "Prefit,CCA"},
    "E012": {"name": "Ajith Kumar", "efficiency": 0.7, "trained_skills": "Prefit,CCA"},
    "E013": {"name": "Manoj Kumar", "efficiency": 0.8, "trained_skills": "Paint Booth"},
    "E014": {"name": "R Raju", "efficiency": 0.8, "trained_skills": "Paint Booth"},
    "E015": {"name": "Arun Kumar", "efficiency": 0.4, "trained_skills": "Prefit,CCA"},
    "E016": {"name": "Harish", "efficiency": 0.8, "trained_skills": "Prefit,CCA"},
    "E017": {"name": "Adithya", "efficiency": 0.5, "trained_skills": "Debbaging"},
    "E018": {"name": "Jaswa", "efficiency": 0.7, "trained_skills": "Paint_Booth"},
    "E019": {"name": "Mende", "efficiency": 0.6, "trained_skills": "Paint_Booth"},
    "E020": {"name": "Jhanak", "efficiency": 0.9, "trained_skills": "Prefit,CCA"},
    "E021": {"name": "Prameela", "efficiency": 0.7, "trained_skills": "Prefit,CCA"},
    "E022": {"name": "Laxmii", "efficiency": 0.6, "trained_skills": "Prefit,CCA"},
    "E023": {"name": "Sumitra", "efficiency": 0.6, "trained_skills": "Prefit,CCA"},
}

parts = {
    "Piston-101": {"name": "352676A3R"},
    "Gear-205": {"name": "352676A3L"},
    "Shaft-301": {"name": "370057-1P"},
    "Bracket-X": {"name": "370047A500"},
}

# GitHub raw URL for CSV data
GITHUB_CSV_URL = "https://raw.githubusercontent.com/Vinishkrishna/management/main/wp_data.csv"

# Fallback WP data (no pandas needed)
FALLBACK_WP_DATA = {
    "header": ["parts", "prefit", "CCA", "PAA", "Paint_Booth", "Autoclave"],
    "data": {
        "Piston-101": {"prefit": 480, "CCA": 420, "PAA": 410, "Paint_Booth": 400, "Autoclave": 360},
        "Gear-205": {"prefit": 520, "CCA": 610, "PAA": 465, "Paint_Booth": 412, "Autoclave": 670},
        "Shaft-301": {"prefit": 475, "CCA": 420, "PAA": 370, "Paint_Booth": 400, "Autoclave": 513},
        "Bracket-X": {"prefit": 560, "CCA": 515, "PAA": 464, "Paint_Booth": 700, "Autoclave": 438},
    }
}

_wp_data_cache = None

def fetch_wp_data():
    """Fetch CSV data from GitHub and parse without pandas"""
    try:
        response = requests.get(GITHUB_CSV_URL, timeout=15)
        response.raise_for_status()
        
        reader = csv.DictReader(StringIO(response.text))
        header = reader.fieldnames
        if not header:
            print("Warning: Empty CSV header, using fallback data")
            return FALLBACK_WP_DATA
            
        data = {}
        
        for row in reader:
            part_id = row.get(header[0], "")
            if not part_id:
                continue
            data[part_id] = {}
            for col in header[1:]:
                try:
                    data[part_id][col] = float(row.get(col, 0))
                except (ValueError, KeyError, TypeError):
                    data[part_id][col] = 0
        
        if not data:
            print("Warning: No data parsed from CSV, using fallback data")
            return FALLBACK_WP_DATA
            
        return {"header": header, "data": data}
    except requests.exceptions.Timeout:
        print("Timeout fetching CSV from GitHub, using fallback data")
        return FALLBACK_WP_DATA
    except requests.exceptions.RequestException as e:
        print(f"Request error fetching CSV from GitHub: {e}")
        return FALLBACK_WP_DATA
    except Exception as e:
        print(f"Error fetching CSV from GitHub: {e}")
        return FALLBACK_WP_DATA

def get_wp_data():
    global _wp_data_cache
    if _wp_data_cache is None:
        _wp_data_cache = fetch_wp_data()
    return _wp_data_cache

def get_time_for_part(part_id, area):
    """Get time per unit for a part and work area"""
    wp_data = get_wp_data()
    try:
        return wp_data["data"].get(part_id, {}).get(area, 0)
    except:
        return 0

attendance = {}  # key: "date_shift" value: {emp_id: bool}

@app.route("/")
def index():
    try:
        wp_data = get_wp_data()
        header = wp_data["header"][1:]  # Skip 'parts' column
        return render_template("index.html", employees=employees, parts=parts, header=header)
    except Exception as e:
        print(f"Error in index route: {e}")
        # Use fallback header if everything fails
        return render_template("index.html", employees=employees, parts=parts, header=["prefit", "CCA", "PAA", "Paint_Booth", "Autoclave"])

@app.route("/mark_attendance", methods=["POST"])
def mark_attendance():
    data = request.get_json()
    date = data.pop('date')
    shift = data.pop('shift')
    key = f"{date}_{shift}"
    attendance[key] = {}
    for emp_id, present in data.items():
        attendance[key][emp_id] = present
    return jsonify({"status": "success", "attendance": attendance[key]})

@app.route("/plan_production", methods=["POST"])
def plan_production():
    data = request.get_json()
    selected_parts = data["parts"]
    date = data['date']
    shift = data['shift']
    key = f"{date}_{shift}"
    present_dict = attendance.get(key, {})
    present_employees = [
        {"id": eid, "name": emp["name"], "efficiency": emp["efficiency"], "trained_skills": emp["trained_skills"]}
        for eid, emp in employees.items() if present_dict.get(eid, False)
    ]
    present_employees.sort(key=lambda x: x["efficiency"], reverse=True)

    total_tasks = []
    for item in selected_parts:
        part_id = item["part_id"]
        qty = int(item["quantity"])
        area = item["work_area"]
        time_per_unit = get_time_for_part(part_id, area)
        part = parts[part_id]
        total_minutes = time_per_unit * qty
        total_tasks.append({
            "part_name": part["name"],
            "part_id": part_id,
            "quantity": qty,
            "work_area": area,
            "total_minutes": total_minutes,
            "time_per_unit": time_per_unit
        })

    assignments = []
    total_tasks.sort(key=lambda x: x["total_minutes"], reverse=True)
    assignment_employees = present_employees.copy()

    for task in total_tasks:
        task_assignments = []
        best_operator = None
        support_operator = None
        last_best_efficiency = -float('inf')
        last_support_efficiency = float('inf')
        
        for emp_assign in assignment_employees[:]:
            skills = [s.strip() for s in emp_assign["trained_skills"].split(",")]
            if task['work_area'] in skills and emp_assign["efficiency"] > last_best_efficiency:
                best_operator = emp_assign
                last_best_efficiency = emp_assign["efficiency"]

        if best_operator:
            assignment_employees.remove(best_operator)

        for emp_assign in assignment_employees[:]:
            skills = [s.strip() for s in emp_assign["trained_skills"].split(",")]
            if task['work_area'] in skills and emp_assign["efficiency"] < last_support_efficiency:
                support_operator = emp_assign
                last_support_efficiency = emp_assign["efficiency"]

        if support_operator:
            assignment_employees.remove(support_operator)

        if best_operator:
            task_assignments.append({
                "best_operator": best_operator["name"],
                "support_operator": support_operator["name"] if support_operator else "None"
            })

        assignments.append({
            "part": task["part_name"],
            "quantity": task["quantity"],
            "work_area": task["work_area"],
            "operators": task_assignments
        })

    return jsonify({"assignments": assignments, "present_count": len(present_employees)})

# Health check endpoint
@app.route("/health")
def health():
    return jsonify({"status": "ok"})

# Error handlers
@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error", "message": str(error)}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Not found"}), 404

# Vercel serverless handler - expose app for WSGI
# The app variable is used by Vercel
if __name__ == "__main__":
    app.run(debug=True)
