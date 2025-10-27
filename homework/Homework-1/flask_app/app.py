# app.py -- minimal Flask app to serve the three pages
from flask import Flask, render_template

app = Flask(__name__, static_folder='static', template_folder='templates')

@app.route('/home.html')
def home():
    return render_template('home.html')

@app.route('/projects.html')
def projects():
    return render_template('projects.html')

@app.route('/piano.html')
def piano():
    return render_template('piano.html')

@app.route('/')
def index():
    return render_template('home.html')

if __name__ == '__main__':
    # host 127.0.0.1 and port 8080 match the assignment instructions
    app.run(host='127.0.0.1', port=8080, debug=True)

