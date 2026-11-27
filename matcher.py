import re
from sentence_transformers import SentenceTransformer, util

class ResumeMatcher:
    def __init__(self):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
        self.skills = [
            "python", "java", "c++", "sql", "mysql", "postgresql", "mongodb",
            "flask", "django", "fastapi", "streamlit", "html", "css", "javascript",
            "react", "git", "github", "docker", "aws", "azure",
            "machine learning", "deep learning", "nlp", "natural language processing",
            "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch",
            "data analysis", "communication", "teamwork", "problem solving",
            "leadership", "excel", "power bi", "tableau", "matplotlib", "seaborn",
            "rest api", "api", "data structures", "algorithms", "oop",
            "object oriented programming", "system design", "linux", "ubuntu",
            "postgres", "mysql", "nosql", "restful", "testing", "unit testing"
        ]
        self.soft_skills = {
            "communication", "teamwork", "leadership", "problem solving", "problem-solving"
        }

    def preprocess_text(self, text):
        text = text.lower()
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    def extract_skills(self, text):
        clean = self.preprocess_text(text)
        found = []
        for skill in self.skills:
            if re.search(rf"\b{re.escape(skill)}\b", clean):
                found.append(skill)
        return sorted(set(found))

    def highlight_resume_text(self, text, matched_skills):
        highlighted = text
        for skill in sorted(matched_skills, key=len, reverse=True):
            pattern = re.compile(rf"\b({re.escape(skill)})\b", re.IGNORECASE)
            highlighted = pattern.sub(r'<mark class="skill-mark">\1</mark>', highlighted)
        return highlighted.replace("\n", "<br>")

    def semantic_score(self, resume_text, job_text):
        resume_emb = self.model.encode(self.preprocess_text(resume_text), convert_to_tensor=True)
        job_emb = self.model.encode(self.preprocess_text(job_text), convert_to_tensor=True)
        score = util.cos_sim(resume_emb, job_emb).item() * 100
        return round(score, 2)

    def generate_suggestions(self, resume_text, job_text, matched_skills, missing_skills, final_score):
        suggestions = []

        if missing_skills:
            top_missing = missing_skills[:3]
            suggestions.append(
                f"Add or highlight these missing skills if you have them: {', '.join(top_missing)}."
            )

        job_found_skills = self.extract_skills(job_text)
        if any(skill in self.soft_skills for skill in job_found_skills):
            suggestions.append(
                "Show communication, teamwork, or problem-solving through projects, internships, or team work."
            )

        if final_score < 50:
            suggestions.append(
                "Improve your summary and projects section so they better match the target role."
            )
        elif final_score < 70:
            suggestions.append(
                "Strengthen your resume wording and align it more closely with the job description."
            )
        else:
            suggestions.append(
                "Your resume matches well, but you can still improve by emphasizing impact and measurable results."
            )

        resume_text_clean = self.preprocess_text(resume_text)
        if "project" not in resume_text_clean:
            suggestions.append(
                "Add a projects section to show practical use of your skills."
            )

        if matched_skills:
            suggestions.append(
                f"Keep your strongest matched skills visible in the summary or skills section: {', '.join(matched_skills[:5])}."
            )

        return suggestions[:4]

    def calculate_match(self, resume_text, job_text):
        resume_skills = set(self.extract_skills(resume_text))
        job_skills = set(self.extract_skills(job_text))

        matched_skills = sorted(resume_skills & job_skills)
        missing_skills = sorted(job_skills - resume_skills)

        skill_score = round((len(matched_skills) / len(job_skills) * 100) if job_skills else 0, 2)
        semantic_score = self.semantic_score(resume_text, job_text)
        final_score = round((0.7 * semantic_score) + (0.3 * skill_score), 2)

        if final_score >= 85:
            category = "Excellent Match"
        elif final_score >= 70:
            category = "Strong Match"
        elif final_score >= 50:
            category = "Potential Match"
        else:
            category = "Low Match"

        highlighted_resume = self.highlight_resume_text(resume_text, matched_skills)
        suggestions = self.generate_suggestions(
            resume_text, job_text, matched_skills, missing_skills, final_score
        )

        return {
            "final_score": final_score,
            "category": category,
            "skill_score": skill_score,
            "semantic_score": semantic_score,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "job_skills": sorted(job_skills),
            "highlighted_resume": highlighted_resume,
            "suggestions": suggestions
        }