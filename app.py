from flask import Flask

app = Flask(__name__)


@app.route("/")
def domov():
    return "Ahoj, toto je AtletCoach!"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
