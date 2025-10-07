# importing required libraries

from tensorflow.keras.preprocessing.text import one_hot
from nltk.corpus import stopwords
import re
import nltk
from tensorflow.keras.models import load_model
from bs4 import BeautifulSoup
import requests
from tensorflow.keras.preprocessing.sequence import pad_sequences
from feature import FeatureExtraction
from flask import *
import numpy as np
import sqlite3
import warnings
import pickle
warnings.filterwarnings('ignore')
app = Flask(__name__)
app.secret_key = "secret key"


# Load the saved model
with open('pickle/model.pkl', 'rb') as file:
    gbc = pickle.load(file)
file.close()

def connect():
    return sqlite3.connect("nft.db")

@app.route("/home")
def first():
    return render_template("first.html")


@app.route("/")
def login():
    return render_template("index.html")


@app.route('/logon')
def logon():
    return render_template('reg.html')


@app.route("/signin", methods=["POST"])
def signin():
    mail1 = request.form['user']
    password1 = request.form['password']
    
    con = connect()

    data = con.execute(
        "SELECT * FROM users WHERE `username` = ? AND `password` = ?",
        (mail1, password1)
    ).fetchone()

    print(data)
    
    if data is not None:
        return redirect("/url")
    else:
        return render_template("index.html")


def check(url):
    vocab_size = 10000
    sentence_len = 200

    models = load_model("bi_lstm_gru.h5")
    # The function take model and message as parameter

    def classify_message(model, message):
        try:
            # We will treat message as a paragraphs containing multiple sentences(lines)
            # we will extract individual lines
            for sentences in message:
                sentences = nltk.sent_tokenize(message)

                # Iterate over individual sentences
                for sentence in sentences:
                    # replace all special characters
                    words = re.sub("[^a-zA-Z]", " ", sentence)

                    # perform word tokenization of all non-english-stopwords
                    if words not in set(stopwords.words('english')):
                        word = nltk.word_tokenize(words)
                        word = " ".join(word)

            # perform one_hot on tokenized word
            oneHot = [one_hot(word, n=vocab_size)]

            # create an embedded documnet using pad_sequences
            # this can be fed to our model
            text = pad_sequences(oneHot, maxlen=sentence_len, padding="pre")

            # predict the text using model
            predict = models.predict(text)

            # if predict value is greater than 0.5 its a spam
            # if predict > 0.5:
            #     print("It is a spam")
            # # else the message is not a spam
            # else:
            #     print("It is not a spam")
            return predict
        except:
            return 0.2

    def scrape_website_text(url):
        # Send a GET request to the URL
        response = requests.get(url)

        # Check if the request was successful (status code 200)
        if response.status_code == 200:
            # Parse the HTML content of the page
            soup = BeautifulSoup(response.content, 'html.parser')

            # Find all text elements in the HTML
            text_elements = soup.get_text()

            return text_elements
        else:
            print(
                f"Failed to retrieve content from {url}. Status code: {response.status_code}")
            return None

    try:
        # Example usage
        url = url  # Replace with the URL of the website you want to scrape
        website_text = scrape_website_text(url)
        if website_text:
            print(website_text)
        else:
            print("Failed to scrape website text.")

        pa = website_text.split(". ")
        spam = 0
        notspam = 0
        total = 0
        for k in pa:
            print(k)
            try:
                v = classify_message(models, k)[0][0]
            except:
                v = 0.2
                pass
            if v > 0.5:

                spam += 1
            # else the message is not a spam
            else:
                notspam += 1

            total += 1
        to = notspam/total
        val = to*100
        return "Content wise Website"+str(val)+"% safe to use"
    except:
        return "unable to crab data"





@app.route('/reg1', methods=['POST'])
def reg1():
    # Extract data from the form
    username = request.form['username']
    password = request.form['password']
    mobile = request.form['mobile']
    email = request.form['email']
    approved = 0

    # Connect to SQLite database (or create it if it doesn't exist)
    conn = connect()
    cursor = conn.cursor()
    try:
        cursor.execute('select uid from users order by uid desc limit 1')
        uid = cursor.fetchone()[0]+1
    except:
        uid = 1

    # Insert data into the users table
    try:
        cursor.execute('''INSERT INTO users (uid,username,password,mobile,email,approved)values(?,?,?,?,?,?)''',
                       (uid, username, password, mobile, email, approved))
        # Commit the transaction
        conn.commit()
        cursor.close()
        conn.close()

        return redirect("/")
    except Exception as e:
        return jsonify({'error': str(e)}), 400


@app.route("/url", methods=["GET", "POST"])
def url():
    if request.method == "POST":

        url = request.form["url"]
        obj = FeatureExtraction(url)
        x = np.array(obj.getFeaturesList()).reshape(1, 30)

        y_pred = gbc.predict(x)[0]
        # 1 is safe
        # -1 is unsafe
        y_pro_phishing = gbc.predict_proba(x)[0, 0]
        y_pro_non_phishing = gbc.predict_proba(x)[0, 1]
        # if(y_pred ==1 ):
        pred = "It is {0:.2f} % safe to go ".format(y_pro_phishing*100)
        # data = check(url)
        
        return render_template('url.html', xx=round(y_pro_non_phishing, 2), url=url, data=y_pred)
    return render_template("url.html", xx=-1)


if __name__ == "__main__":
    app.run(debug=True)
