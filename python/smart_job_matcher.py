# smart_job_matcher.py (Flask version for online deployment)
from flask import Flask, request, jsonify
import mysql.connector
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from fuzzywuzzy import fuzz
from config import DB_CONFIG  # ✅ Import secure DB credentials

app = Flask(__name__)

@app.route('/')
def home():
    return jsonify({"message": "AI Job Matcher API is running 🚀"})

@app.route('/match', methods=['POST'])
def match_workers():
    try:
        data = request.get_json()
        job_description = data.get("job_description", "").lower().strip()

        if not job_description:
            return jsonify({"error": "Job description is missing"}), 400

        # --- Connect to MySQL ---
        db = mysql.connector.connect(**DB_CONFIG)
        cursor = db.cursor(dictionary=True)

        # --- Fetch workers ---
        cursor.execute("SELECT id, full_name, skills, other_skills FROM workers")
        workers = cursor.fetchall()

        results = []
        for worker in workers:
            skills_text = f"{worker['skills']} {worker['other_skills']}".lower().strip()
            if not skills_text:
                continue

            # --- TF-IDF similarity ---
            vectorizer = TfidfVectorizer().fit([job_description, skills_text])
            vectors = vectorizer.transform([job_description, skills_text])
            tfidf_score = cosine_similarity(vectors[0:1], vectors[1:2])[0][0]

            # --- Fuzzy matching ---
            fuzzy_score = fuzz.partial_ratio(job_description, skills_text) / 100

            # --- Weighted final score (TF-IDF 60%, Fuzzy 40%) ---
            match_score = round((tfidf_score * 0.6 + fuzzy_score * 0.4), 2)

            results.append({
                "worker_id": worker["id"],
                "name": worker["full_name"],
                "skills": skills_text,
                "match_score": match_score
            })

        # --- Sort and filter results ---
        results = sorted(results, key=lambda x: x["match_score"], reverse=True)
        filtered_results = [r for r in results if r["match_score"] > 0.2]

        # --- Close DB ---
        cursor.close()
        db.close()

        return jsonify(filtered_results)

    except mysql.connector.Error as err:
        return jsonify({"error": f"MySQL error: {err}"}), 500
    except Exception as e:
        return jsonify({"error": f"Server error: {str(e)}"}), 500


# --- Run Flask app ---
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
