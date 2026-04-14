from flask import Flask
from flask_cors import CORS
from Controllers.ai_controller import handle_ai_request

app = Flask(__name__)
CORS(app) 


@app.route("/generate-brief", methods=["POST"])
def generate():
    return handle_ai_request()

@app.route("/test", methods=["GET"])
def test():
    return {"status": "Budapest Backend is running"}

if __name__ == "__main__":
    app.run(debug=True, port=5000)