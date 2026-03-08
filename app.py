from flask import Flask, render_template, request, redirect, url_for
import secrets
import uuid

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

# User-created quizzes
user_quizzes = []
quiz_scores = {}

@app.route('/')
def home():
    return render_template('quiz_list.html', user_quizzes=user_quizzes)

@app.route('/quiz/create', methods=['GET', 'POST'])
def create_quiz():
    if request.method == 'POST':
        quiz_title = request.form.get('quiz_title')
        num_questions = int(request.form.get('num_questions', 3))
        
        if quiz_title:
            questions = []
            for i in range(1, num_questions + 1):
                question_text = request.form.get(f'question_{i}')
                if question_text:
                    options = []
                    correct_answer = int(request.form.get(f'correct_{i}', 0))
                    
                    for j in range(1, 5):
                        option = request.form.get(f'option_{i}_{j}')
                        if option:
                            options.append(option)
                    
                    if len(options) >= 2:
                        questions.append({
                            'id': i,
                            'question': question_text,
                            'options': options,
                            'correct': correct_answer
                        })
            
            if questions:
                quiz_id = str(uuid.uuid4())
                user_quizzes.append({
                    'id': quiz_id,
                    'title': quiz_title,
                    'questions': questions,
                    'created_at': len(user_quizzes) + 1,
                    'time_limit': int(request.form.get('time_limit', 0)),
                    'description': request.form.get('description', '')
                })
                return redirect(url_for('home'))
    
    return render_template('create_quiz.html')

@app.route('/quiz/take/<quiz_id>')
def take_quiz(quiz_id):
    quiz_obj = next((q for q in user_quizzes if q['id'] == quiz_id), None)
    if not quiz_obj:
        return redirect(url_for('home'))
    
    return render_template('take_quiz.html', quiz_id=quiz_id, questions=quiz_obj['questions'], quiz_title=quiz_obj['title'])

@app.route('/quiz/submit', methods=['POST'])
def submit_quiz():
    quiz_id = request.form.get('quiz_id')
    
    quiz_obj = next((q for q in user_quizzes if q['id'] == quiz_id), None)
    if not quiz_obj:
        return redirect(url_for('home'))
    
    questions = quiz_obj['questions']
    quiz_title = quiz_obj['title']
    
    score = 0
    for question in questions:
        answer = request.form.get(f'question_{question["id"]}')
        if answer is not None and int(answer) == question['correct']:
            score += 1
    
    total = len(questions)
    percentage = (score / total) * 100 if total > 0 else 0
    
    # Store score
    score_key = f'user_{quiz_id}'
    if score_key not in quiz_scores:
        quiz_scores[score_key] = []
    
    quiz_scores[score_key].append({
        'score': score,
        'total': total,
        'percentage': round(percentage, 2),
        'title': quiz_title
    })
    
    return render_template('quiz_result.html', score=score, total=total, percentage=round(percentage, 2), 
                         quiz_id=quiz_id, quiz_title=quiz_title, scores=quiz_scores.get(score_key, []))

@app.route('/quiz/results/<quiz_id>')
def quiz_results(quiz_id):
    quiz_obj = next((q for q in user_quizzes if q['id'] == quiz_id), None)
    quiz_title = quiz_obj['title'] if quiz_obj else 'Quiz'
    
    score_key = f'user_{quiz_id}'
    scores = quiz_scores.get(score_key, [])
    
    return render_template('quiz_results.html', scores=scores, quiz_title=quiz_title)

@app.route('/all-results')
def all_results():
    all_quiz_results = []
    
    # Aggregate results from all quizzes
    for score_key, scores in quiz_scores.items():
        quiz_id = score_key.replace('user_', '')
        quiz_obj = next((q for q in user_quizzes if q['id'] == quiz_id), None)
        quiz_title = quiz_obj['title'] if quiz_obj else 'Quiz'
        
        for score in scores:
            all_quiz_results.append({
                'quiz_title': quiz_title,
                'quiz_id': quiz_id,
                'score': score['score'],
                'total': score['total'],
                'percentage': score['percentage'],
                'timestamp': score.get('timestamp', 'N/A')
            })
    
    # Sort by timestamp (most recent first)
    all_quiz_results.sort(key=lambda x: x['timestamp'], reverse=True)
    
    return render_template('all_results.html', all_results=all_quiz_results)

@app.route('/quiz/delete/<quiz_id>', methods=['GET', 'POST'])
def delete_quiz(quiz_id):
    global user_quizzes
    user_quizzes = [q for q in user_quizzes if q['id'] != quiz_id]
    
    # Also delete associated scores
    score_key = f'user_{quiz_id}'
    if score_key in quiz_scores:
        del quiz_scores[score_key]
    
    return redirect(url_for('home'))

@app.route('/quiz/edit/<quiz_id>', methods=['GET', 'POST'])
def edit_quiz(quiz_id):
    quiz_obj = next((q for q in user_quizzes if q['id'] == quiz_id), None)
    if not quiz_obj:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        quiz_title = request.form.get('quiz_title')
        description = request.form.get('description', '')
        time_limit = int(request.form.get('time_limit', 0))
        
        if quiz_title:
            questions = []
            for i in range(1, len(quiz_obj['questions']) + 1):
                question_text = request.form.get(f'question_{i}')
                if question_text:
                    options = []
                    correct_answer = int(request.form.get(f'correct_{i}', 0))
                    
                    for j in range(1, 5):
                        option = request.form.get(f'option_{i}_{j}')
                        if option:
                            options.append(option)
                    
                    if len(options) >= 2:
                        questions.append({
                            'id': i,
                            'question': question_text,
                            'options': options,
                            'correct': correct_answer
                        })
            
            if questions:
                quiz_obj['title'] = quiz_title
                quiz_obj['description'] = description
                quiz_obj['time_limit'] = time_limit
                quiz_obj['questions'] = questions
                return redirect(url_for('home'))
    
    return render_template('edit_quiz.html', quiz=quiz_obj)

if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True)
