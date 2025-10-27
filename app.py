import random
import string
import os
from flask import Flask , render_template, request, redirect, url_for
import psycopg2
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql+psycopg2://shortener_user:123funbi@/url_shortener_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class URL(db.Model):
    __tablename__='urls'
    id = db.Column(db.Integer, primary_key=True)
    original_url = db.Column(db.Text,nullable=False)
    short_code = db.Column(db.String(10), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.now())

    def __repr__(self):
        return f'<URL {self.short_code}>'

def get_db_connection():
    conn = psycopg2.connect(

        host='localhost',
        database='url_shortener_db',
        user='shortener_user',
        password='123funbi',
    )
     
    return conn
def generate_short_code(length=8):
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for i in range(length))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/shorten', methods=['POST'])
def shorten_url():
    original_url = request.form['original_url']
    short_code = generate_short_code()

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO urls (original_url, short_code) VALUES (%s, %s)", (original_url, short_code))
        conn.commit()
    except psycopg2.errors.UniqueViolation:
        # Handle potential short code collisions (very rare with good generation)
        conn.rollback()
        short_code = generate_short_code() # Try again with a new code
        cur.execute("INSERT INTO urls (original_url, short_code) VALUES (%s, %s)", (original_url, short_code))
        conn.commit()
    finally:
        cur.close()
        conn.close()

    return render_template('shortened.html', short_url=f"{request.host_url}{short_code}")

@app.route('/<short_code>')
def redirect_to_original(short_code):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT original_url FROM urls WHERE short_code = %s", (short_code,))
    result = cur.fetchone()
    cur.close()
    conn.close()

    if result:
        original_url = result[0]
        return redirect(original_url)
    else:
        return "URL not found", 404

if __name__ == '__main__':
    app.run(debug=True)