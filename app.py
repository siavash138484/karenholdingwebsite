from flask import Flask, render_template

app = Flask(__name__)

@app.route('/')
def home():
    # فلسک به طور خودکار دنبال فایلی به اسم main.html تو پوشه templates میگرده
    return render_template('main.html')

if __name__ == '__main__':
    print("سرور در آدرس http://127.0.0.1:5000 در حال اجراست...")
    app.run(debug=True, port=5000)