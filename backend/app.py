from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import bcrypt
from datetime import datetime

from flask_pymongo import PyMongo
from dotenv import load_dotenv


from recommendation_engine import (
    get_available_roles,
    get_full_recommendation,
)
from ml_models import load_models

load_dotenv()
app = Flask(__name__)

# Get MongoDB URI and disable SSL verification for development
mongo_uri = os.getenv("MONGO_URI")
if mongo_uri and "?" in mongo_uri:
    # Add SSL bypass parameters
    mongo_uri = mongo_uri + "&tlsAllowInvalidCertificates=true&retryWrites=true"
else:
    mongo_uri = mongo_uri + "?tlsAllowInvalidCertificates=true&retryWrites=true"

app.config["MONGO_URI"] = mongo_uri
mongo = PyMongo(app)
users_collection = mongo.cx["learning_platform"]["users"]

# Enable CORS with explicit configuration
CORS(app, resources={
    r"/*": {
        "origins": "*",
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"],
        "supports_credentials": True
    }
})

load_models()

@app.route("/register", methods=["POST"])
def register():

    data = request.get_json()

    name = data.get("name")
    email = data.get("email")
    phone = data.get("phone")
    password = data.get("password")

    if not all([name, email, phone, password]):
        return jsonify({
            "error": "All fields are required"
        }), 400

    existing_user = users_collection.find_one({
        "email": email
    })

    if existing_user:
        return jsonify({
            "error": "Email already registered"
        }), 400

    hashed_password = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    user = {
        "name": name,
        "email": email,
        "phone": phone,
        "password": hashed_password,
        "created_at": datetime.utcnow()
    }

    users_collection.insert_one(user)

    return jsonify({
        "message": "User registered successfully"
    }), 201
    
@app.route("/login", methods=["POST"])
def login():

    data = request.get_json()

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({
            "error": "Email and password are required"
        }), 400

    user = users_collection.find_one({
        "email": email
    })

    if user is None:
        return jsonify({
            "error": "Invalid email or password"
        }), 401

    if not bcrypt.checkpw(
        password.encode("utf-8"),
        user["password"].encode("utf-8")
    ):
        return jsonify({
            "error": "Invalid email or password"
        }), 401

    return jsonify({
        "message": "Login successful",
        "user": {
            "name": user["name"],
            "email": user["email"],
            "phone": user["phone"]
        }
    }), 200


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Personalized Learning Recommendation API is running."
    })


@app.route("/roles", methods=["GET"])
def roles():
    return jsonify({
        "roles": get_available_roles()
    })


@app.route("/recommend", methods=["POST"])
def recommend():
    try:
        data = request.get_json()

        required_fields = [
            "branch",
            "year",
            "semester",
            "cgpa",
            "programming_score",
            "math_score",
            "logical_reasoning_score",
            "study_hours_per_week",
            "learning_style",
            "learning_pace",
            "skill_level",
            "interest_area",
            "target_role",
            "assessment_score",
            "completion_rate"
        ]

        missing_fields = [
            field for field in required_fields
            if field not in data
        ]

        if missing_fields:
            return jsonify({
                "error": "Missing required fields",
                "missing_fields": missing_fields
            }), 400

        completed_skills = data.get("completed_skills", [])

        if not isinstance(completed_skills, list):
            return jsonify({
                "error": "completed_skills must be a list"
            }), 400

        student_data = {
            "branch": data["branch"],
            "year": data["year"],
            "semester": data["semester"],
            "cgpa": data["cgpa"],
            "programming_score": data["programming_score"],
            "math_score": data["math_score"],
            "logical_reasoning_score": data["logical_reasoning_score"],
            "study_hours_per_week": data["study_hours_per_week"],
            "learning_style": data["learning_style"],
            "learning_pace": data["learning_pace"],
            "skill_level": data["skill_level"],
            "interest_area": data["interest_area"],
            "target_role": data["target_role"],
            "assessment_score": data["assessment_score"],
            "completion_rate": data["completion_rate"],
        }

        result = get_full_recommendation(student_data, completed_skills)

        if not result:
            return jsonify({
                "error": "Target role not found in roadmap dataset",
                "available_roles": get_available_roles()
            }), 404

        return jsonify(result)

    except Exception as e:
        return jsonify({
            "error": str(e)
        }), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)