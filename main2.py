#hapus entri dengan hapus instance dan buat ulang db
#hapus rekaman dengan restart di VsCode dan jalankan lagi
#rekaman bagus setelah loading 1 kali
# main2.py, speech.py, templates/create_card.html, templates/card.html, edit_card.html
# Import
from flask import Flask, render_template, request, redirect, jsonify, url_for
from speech import suara, recognize_wav_file, recognize_wav_bytes # type: ignore
# Menghubungkan perpustakaan database
from flask_sqlalchemy import SQLAlchemy
from speech import translate_by_text


app = Flask(__name__)
# Menghubungkan SQLite
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///diary.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
# Membuat sebuah DB
db = SQLAlchemy(app)

# Membuat sebuah tabel card
class Card(db.Model): # awal kelas perlu kapital
    # Membuat kolom-kolom
    # id(kolom #1)
    id = db.Column(db.Integer, primary_key=True)# uniques
    # Judul
    title = db.Column(db.String(100), nullable=False)
    # Deskripsi
    subtitle = db.Column(db.String(300), nullable=False)
    # Teks up to 30 000 char
    text = db.Column(db.Text, nullable=False)

    #Parameterized Constructor accepts additional arguments
    def __init__(self, title, subtitle, text):
        self.title = title
        self.subtitle = subtitle
        self.text = text

    # Menampilkan objek dan id
    # The __repr__ method is a special method in Python that defines how an object 
    # should be represented as a string. 
    # It is used to provide a human-readable representation of the object, typically 
    # for debugging purposes.
    def __repr__(self):
        return f'<Card {self.id}>'
    
# Tugas #1. Membuat tabel Pengguna
class User(db.Model):
    # Membuat kolom
    # id
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    # Login
    login = db.Column(db.String(100),  nullable=False)
    # Kata sandi
    password = db.Column(db.String(30), nullable=False)

    #Parameterized Constructor accepts additional arguments
    def __init__(self, login, password):
        self.login = login
        self.password = password
    
# Menjalankan halaman konten
# @app.route('/', methods=['GET','POST'])
# def login():
#     error = ''
#     if request.method == 'POST':
#         form_login = request.form['email']
#         form_password = request.form['password']
        
#         # Tugas #2. Menerapkan otorisasi
#         users_db = User.query.all()
#         user_found = False
#         for user in users_db:
#             if form_login == user.login and form_password == user.password:
#                 user_found = True
#                 return redirect('/index')
#             elif user_found==False and (form_login != user.login or form_password != user.password):
#                 error = 'Belum terdaftar silakan Daftar atau periksa Email dan kata Sandi tidak tepat'
#                 return render_template('login.html', error=error)
            
#     return render_template('login.html', error=error)
    
@app.route('/', methods=['GET', 'POST'])
def login():
    error = ''

    if request.method == 'POST':
        form_login = request.form['email'].strip()
        form_password = request.form['password']

        user = User.query.filter_by(
            login=form_login,
            password=form_password
        ).first()

        if user:
            return redirect('/index')

        error = 'Belum terdaftar silakan Daftar atau periksa Email dan kata Sandi tidak tepat'

    return render_template('login.html', error=error)

@app.route('/reg', methods=['GET','POST'])
def reg():
    if request.method == 'POST':
        login= request.form['email']
        password = request.form['password']
        
        #Tugas #3. Buat agar data pengguna direkam ke dalam database
        user = User(login=login, password=password)
        db.session.add(user)
        db.session.commit()

        
        return redirect('/')
    
    else:    
        return render_template('registration.html')

@app.route('/translation', methods=['GET'])
def translation():
    return render_template('translation.html')

@app.route('/translation', methods=['GET', 'POST'])
def processTranslation():
    translatedOutput = None

    if request.method == 'POST':
        user_input = request.form.get('text_to_translate')
        source_lang = request.form.get('source_language', 'auto')
        target_lang = request.form.get('target_language', 'ja')

        translatedOutput = translate_by_text(user_input, src_language=source_lang, dest_language=target_lang)

    return render_template('translation.html', output=translatedOutput)

    


# Menjalankan halaman konten
@app.route('/index')
def index():
    # Menampilkan catatan-catatan dari database
    cards = Card.query.order_by(Card.id).all()
    return render_template('index.html', cards=cards)

# Menjalankan halaman dengan entri tersebut
@app.route('/card/<int:id>')
def card(id):
    card = Card.query.get(id)
    return render_template('card.html', card=card)

# Menjalankan halaman pembuatan entri
@app.route('/create')
def create():
    translated = request.args.get('translated_text', '')
    return render_template('create_card.html', text=translated)

# Formulir entri
@app.route('/form_create', methods=['GET','POST'])
def form_create():
    if request.method == 'POST':
        title =  request.form['title']
        subtitle =  request.form['subtitle']
        text =  request.form['text']

        # Membuat objek yang akan dikirim ke DB
        card = Card(title=title, subtitle=subtitle, text=text)
        db.session.add(card)
        db.session.commit()
        return redirect('/index')
    else:
        return render_template('create_card.html')



#old record
# @app.route('/voice')
# def voices():
#     try:
#         text = speech()
#     except:
#         text = "Ada yang salah"
#     return render_template('create_card.html', text=text)

# NEW: accumulate all recorded texts in a list
recorded_texts = []
@app.route('/voice')
def voices():
    try:
        text = suara()
        recorded_texts.append(text)
    except:
        recorded_texts.append("There is something wrong")
    
    combined_text = " ".join(recorded_texts)
    return render_template('create_card.html', text=combined_text)

# NEW: return just the latest recorded chunk as JSON so client can insert at cursor
@app.route('/voice/record', methods=['POST'])
def voice_record():
    try:
        text = suara()
        recorded_texts.append(text)
        combined_text = " ".join(recorded_texts)
        return jsonify({'ok': True, 'chunk': text, 'combined': combined_text})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500


# Endpoint for receiving audio uploads from remote clients on LAN
@app.route('/remote_audio', methods=['POST'])
def remote_audio():
    # Accept multipart file upload with key 'audio' (WAV)
    if 'audio' not in request.files:
        return jsonify({'ok': False, 'error': 'no audio file provided'}), 400

    f = request.files['audio']
    import tempfile, os
    tmp = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
    try:
        # Save uploaded file to disk
        f.save(tmp.name)
        # Recognize speech from saved WAV
        text = recognize_wav_file(tmp.name)
        recorded_texts.append(text)
        return jsonify({'ok': True, 'text': text})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500
    finally:
        try:
            os.unlink(tmp.name)
        except Exception:
            pass

# remove one character (backspace) from the last recorded chunk
@app.route('/voice/backspace', methods=['POST'])
def voice_backspace():
    if not recorded_texts:
        return jsonify({'text': ''})
    last = recorded_texts[-1]
    # remove last character from last chunk
    last = last[:-1]
    if last:
        recorded_texts[-1] = last
    else:
        recorded_texts.pop()
    combined_text = " ".join(recorded_texts)
    return jsonify({'text': combined_text})

# clear all recorded text
@app.route('/voice/clear', methods=['POST'])
def voice_clear():
    recorded_texts.clear()
    return jsonify({'text': ''})

# Edit card (GET shows form, POST saves)
@app.route('/card/<int:id>/edit', methods=['GET', 'POST'])
def edit_card(id):
    card = Card.query.get_or_404(id)
    if request.method == 'POST':
        card.title = request.form.get('title', card.title)
        card.subtitle = request.form.get('subtitle', card.subtitle)
        card.text = request.form.get('text', card.text)
        db.session.commit()
        return redirect(url_for('card', id=card.id))
    return render_template('edit_card.html', card=card)

# Delete card (POST)
@app.route('/card/<int:id>/delete', methods=['POST'])
def delete_card(id):
    card = Card.query.get_or_404(id)
    db.session.delete(card)
    db.session.commit()
    # if called via AJAX, return JSON; otherwise redirect
    if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'ok': True})
    return redirect(url_for('index'))

# no use if we run on pythonanywhere
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
