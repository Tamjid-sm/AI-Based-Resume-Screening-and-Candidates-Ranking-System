from flask import Flask, render_template, request
from PyPDF2 import PdfReader
import os
import re

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ==================== DATABASES ====================

SKILL_DATABASE = [
    "python", "java", "javascript", "c++", "c", "html", "css", "sql",
    "machine learning", "deep learning", "nlp", "natural language processing",
    "data science", "data analysis", "flask", "django", "react", "node.js",
    "git", "github", "tensorflow", "pytorch", "opencv", "matlab", "excel"
]

EDUCATION_KEYWORDS = ["bsc", "b.sc", "bachelor", "msc", "m.sc", "master",
                      "mba", "bba", "diploma", "phd", "ph.d"]

UNIVERSITY_ALIASES = {
    "BUET": ["BUET", "Bangladesh University of Engineering and Technology"],
    "KUET": ["KUET", "Khulna University of Engineering and Technology"],
    "RUET": ["RUET", "Rajshahi University of Engineering and Technology"],
    "CUET": ["CUET", "Chittagong University of Engineering and Technology",
             "Chattogram University of Engineering and Technology"],
    "DU": ["DU", "Dhaka University", "University of Dhaka"],
    "RU": ["RU", "Rajshahi University", "University of Rajshahi"],
    "CU": ["CU", "Chittagong University", "Chattogram University", "University of Chittagong"],
}

EXPERIENCE_PATTERNS = [
    r"(\d+)\+?\s*years?\s*(?:of)?\s*experience",
    r"(\d+)\+?\s*years?\s*(?:of)?\s*work experience",
    r"experience\s*[:\-]?\s*(\d+)\+?\s*years?",
]


# ==================== HELPER FUNCTIONS ====================

def find_skills(text_lower):
    """Whole-word skill search, so 'c' does not match every word and 'git' does not match 'github'."""
    found = []
    for skill in SKILL_DATABASE:
        pattern = r"(?<![a-z0-9+#.])" + re.escape(skill) + r"(?![a-z0-9+#])"
        if re.search(pattern, text_lower):
            found.append(skill)
    return found


def find_universities(text_lower):
    found = []
    for university, aliases in UNIVERSITY_ALIASES.items():
        for alias in aliases:
            a = alias.lower()
            if len(alias) <= 4:
                if re.search(r"\b" + re.escape(a) + r"\b", text_lower):
                    found.append(university)
                    break
            elif a in text_lower:
                found.append(university)
                break
    return found


def screen_resume(filename, save_path, job_description, marking_weights=None):
    # Name extraction
    name = os.path.splitext(filename)[0]
    name = re.sub(r"[_-]+", " ", name)
    name = re.sub(r"\s+", " ", name).strip()

    # Text extraction
    reader = PdfReader(save_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"

    # Email & phone
    emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phones = re.findall(r"(?:\+880\s?1|01)[3-9]\d{2}[-\s]?\d{3}[-\s]?\d{3}", text)

    # Skills
    cv_skills = find_skills(text.lower())
    required_skills = find_skills(job_description.lower())
    matched_skills = [s for s in required_skills if s in cv_skills]
    missing_skills = [s for s in required_skills if s not in cv_skills]
    matched_pct = (len(matched_skills) / len(required_skills) * 100) if matched_skills else 0

    # Education
    education = []
    for line in text.split("\n"):
        line_clean = line.strip()
        if line_clean and any(k in line_clean.lower() for k in EDUCATION_KEYWORDS):
            education.append(line_clean)

    # University
    cv_universities = find_universities(text.lower())
    required_universities = find_universities(job_description.lower())
    if not required_universities:
        matched_university = "Not Specified"
    elif any(u in cv_universities for u in required_universities):
        matched_university = "Matched"
    else:
        matched_university = "Not Matched"

    # Experience
    experience = []
    for line in text.split("\n"):
        line_clean = line.strip()
        if line_clean and any(re.search(p, line_clean, re.IGNORECASE) for p in EXPERIENCE_PATTERNS):
            experience.append(line_clean)

    # Customizable marking system. The weights are validated in the analyzer route.
    marking_weights = marking_weights or {"skills": 50, "university": 15, "experience": 35}
    skill_weight = marking_weights["skills"]
    university_weight = marking_weights["university"]
    experience_weight = marking_weights["experience"]

    skill_score = (matched_pct / 100) * skill_weight
    university_score = university_weight if matched_university in ("Matched", "Not Specified") else 0
    experience_score = experience_weight if experience else 0
    overall = skill_score + university_score + experience_score

    return {
        "name": name,
        "filename": filename,
        "email": emails[0] if emails else "Not Found",
        "phone": phones[0] if phones else "Not Found",
        "cv_skills": cv_skills,
        "required_skills": required_skills,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "matched_skills_percentage": round(matched_pct, 2),
        "education": education,
        "cv_universities": cv_universities,
        "matched_university": matched_university,
        "experience": experience,
        "skill_score": round(skill_score, 2),
        "university_score": university_score,
        "experience_score": experience_score,
        "overall_score": round(overall, 2),
    }


# ==================== PAGES ====================

@app.route("/")
def home():
    return render_template("home.html", page="home")


@app.route("/analyzer", methods=["GET", "POST"])
def analyzer():
    results, skipped = [], []
    job_description = ""
    marking_weights = {"skills": 50, "university": 15, "experience": 35}
    if request.method == "POST":
        job_description = request.form.get("job_description", "")
        try:
            marking_weights = {
                "skills": int(request.form.get("skill_weight", 50)),
                "university": int(request.form.get("university_weight", 15)),
                "experience": int(request.form.get("experience_weight", 35)),
            }
            if any(value < 0 or value > 100 for value in marking_weights.values()):
                raise ValueError("Each marking weight must be between 0 and 100.")
            if sum(marking_weights.values()) != 100:
                raise ValueError("The total marking weight must equal 100.")
        except (TypeError, ValueError) as error:
            skipped.append(str(error) if str(error) else "Please enter valid whole-number marking weights.")
            marking_weights = {"skills": 50, "university": 15, "experience": 35}

        files = request.files.getlist("resume")
        for file in files:
            if file.filename == "":
                continue
            filename = os.path.basename(file.filename)
            if not filename.lower().endswith(".pdf"):
                skipped.append(f"{filename}: only PDF files are allowed.")
                continue
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(save_path)
            try:
                results.append(screen_resume(filename, save_path, job_description, marking_weights))
            except Exception as e:
                skipped.append(f"{filename}: could not be read ({e}).")

        results.sort(key=lambda c: c["overall_score"], reverse=True)
        print("\n========== FINAL CANDIDATE RANKING ==========")
        for rank, c in enumerate(results, start=1):
            print(f"Rank {rank}: {c['name']} - {c['overall_score']}%")
    return render_template("analyzer.html", page="analyzer", results=results,
                           skipped=skipped, job_description=job_description, marking_weights=marking_weights)


@app.route("/how-it-works")
def how_it_works():
    return render_template("how_it_works.html", page="how")


@app.route("/about")
def about():
    return render_template("about.html", page="about")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    return render_template("contact.html", page="contact", sent=request.method == "POST")


if __name__ == "__main__":
    app.run(debug=True)
