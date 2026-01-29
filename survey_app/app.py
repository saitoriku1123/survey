from flask import Flask, render_template, request, redirect, url_for
from models import db, User, Survey, Question, Choice, Answer

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///survey.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# データベースの初期化
with app.app_context():
    db.create_all()

@app.route('/')
def index():
    surveys = Survey.query.all()
    return render_template('index.html', surveys=surveys)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        
        # すでに同じメールアドレスがあるかチェック
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            return "このメールアドレスはすでに登録されています。<a href='/register'>戻る</a>"

        user = User(username=username, email=email)
        db.session.add(user)
        db.session.commit()
        return redirect(url_for('index'))
    return render_template('register.html')

@app.route('/survey/create', methods=['GET', 'POST'])
def create_survey():
    if request.method == 'POST':
        user = User.query.first()
        if not user:
            return "エラー: 先にユーザ登録をしてください。", 400
        
        # アンケート本体の作成
        new_survey = Survey(title=request.form['title'], user_id=user.id)
        db.session.add(new_survey)
        db.session.commit()
        
        # 最初の質問と選択肢を追加
        new_q = Question(text=request.form['question'], survey_id=new_survey.id)
        db.session.add(new_q)
        db.session.commit()
        
        choices = request.form.get('choices').split(',')
        for c_text in choices:
            choice = Choice(text=c_text.strip(), question_id=new_q.id)
            db.session.add(choice)
        db.session.commit()
        
        return redirect(url_for('index'))
    return render_template('create.html')

# --- 質問追加機能 (今回追加) ---
@app.route('/survey/<int:survey_id>/add_question', methods=['GET', 'POST'])
def add_question(survey_id):
    survey = Survey.query.get_or_404(survey_id)
    if request.method == 'POST':
        new_q = Question(text=request.form['question'], survey_id=survey_id)
        db.session.add(new_q)
        db.session.commit()
        
        choices = request.form.get('choices').split(',')
        for c_text in choices:
            choice = Choice(text=c_text.strip(), question_id=new_q.id)
            db.session.add(choice)
        db.session.commit()
        return redirect(url_for('index'))
    return render_template('add_question.html', survey=survey)

@app.route('/survey/<int:survey_id>/answer', methods=['GET', 'POST'])
def answer_survey(survey_id):
    survey = Survey.query.get_or_404(survey_id)
    if request.method == 'POST':
        user = User.query.first()
        for question in survey.questions:
            choice_id = request.form.get(f'question_{question.id}')
            if choice_id:
                answer = Answer(user_id=user.id, question_id=question.id, choice_id=choice_id)
                db.session.add(answer)
        db.session.commit()
        return redirect(url_for('results', survey_id=survey.id))
    return render_template('answer.html', survey=survey)

@app.route('/survey/<int:survey_id>/results')
def results(survey_id):
    survey = Survey.query.get_or_404(survey_id)
    results_data = []
    for q in survey.questions:
        choice_counts = [{'text': c.text, 'count': Answer.query.filter_by(choice_id=c.id).count()} for c in q.choices]
        results_data.append({'question': q.text, 'counts': choice_counts})
    return render_template('results.html', survey=survey, results=results_data)

if __name__ == '__main__':
    app.run(debug=True)