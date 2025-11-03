import streamlit as st
import time
import json
from datetime import datetime

try:
    from utils import QuestionGenerator
    UTILS_LOADED = True
except Exception as e:
    st.error(f"Error loading utils: {e}")
    UTILS_LOADED = False

st.set_page_config(
    page_title="DigiBridge Learning",
    page_icon="🎓",
    layout="centered"
)

if 'qg' not in st.session_state:
    st.session_state.qg = None
    st.session_state.model_loaded = False

if 'current_questions' not in st.session_state:
    st.session_state.current_questions = []
    st.session_state.user_answers = {}
    st.session_state.quiz_submitted = False
    st.session_state.score = 0
    st.session_state.hints = {}
    st.session_state.hint_language = 'english'
    st.session_state.current_page = 'quiz'
    st.session_state.weakness_analysis = None
    st.session_state.show_weakness_test = False
    st.session_state.user_name = ''
    st.session_state.user_surname = ''
    st.session_state.name_submitted = False
    st.session_state.teach_mode = False
    st.session_state.teaching_content = ''
    st.session_state.chat_messages = []
    st.session_state.show_ai_tutor = False
    st.session_state.asked_questions = []
    st.session_state.current_difficulty = 'medium'
    st.session_state.current_subject = 'math'
    st.session_state.current_subcategory = None

if 'leaderboard' not in st.session_state:
    try:
        with open('data/leaderboard.json', 'r') as f:
            st.session_state.leaderboard = json.load(f)
    except:
        st.session_state.leaderboard = {'math': [], 'cs': [], 'english': []}

if 'personal_history' not in st.session_state:
    try:
        with open('data/personal_history.json', 'r') as f:
            st.session_state.personal_history = json.load(f)
    except:
        st.session_state.personal_history = []

st.markdown("""
    <style>
    .big-font {
        font-size: 24px !important;
        font-weight: bold;
    }
    .success-box {
        padding: 20px;
        background-color: #d4edda;
        border-radius: 10px;
        border: 2px solid #28a745;
    }
    .error-box {
        padding: 20px;
        background-color: #f8d7da;
        border-radius: 10px;
        border: 2px solid #dc3545;
    }
    </style>
    """, unsafe_allow_html=True)

def load_model():
    if not UTILS_LOADED:
        st.error("Cannot load model - utils.py not properly loaded")
        return
        
    with st.spinner("🤖 Loading AI model... This may take 30-60 seconds on first run."):
        try:
            st.session_state.qg = QuestionGenerator()
            st.session_state.model_loaded = True
            st.success("✅ AI Model loaded successfully!")
            time.sleep(1)
            st.rerun()
        except Exception as e:
            st.error(f"❌ Error loading model: {e}")
            st.info("💡 Using offline fallback questions instead.")
            st.session_state.qg = QuestionGenerator()
            st.session_state.model_loaded = True

def generate_quiz(subject, difficulty, num_questions, subcategory=None):
    with st.spinner(f"🎲 Generating {num_questions} {difficulty} {subject} questions..."):
        try:
            st.session_state.current_difficulty = difficulty
            st.session_state.current_subject = subject
            st.session_state.current_subcategory = subcategory
            
            questions = st.session_state.qg.generate_questions(
                subject=subject,
                difficulty=difficulty,
                count=num_questions,
                subcategory=subcategory,
                avoid_questions=st.session_state.asked_questions
            )
            
            if len(questions) != num_questions:
                st.warning(f"Generated {len(questions)} questions instead of {num_questions}")
            
            for q in questions:
                st.session_state.asked_questions.append(q['question'])
            
            st.session_state.current_questions = questions
            st.session_state.user_answers = {}
            st.session_state.quiz_submitted = False
            st.session_state.score = 0
            st.session_state.hints = {}
            st.session_state.weakness_analysis = None
            st.session_state.show_weakness_test = False
            st.session_state.teach_mode = False
            st.session_state.teaching_content = ''
        except Exception as e:
            st.error(f"Error generating quiz: {e}")

def submit_quiz():
    correct = 0
    total = len(st.session_state.current_questions)
    
    for i, question in enumerate(st.session_state.current_questions):
        user_answer = st.session_state.user_answers.get(i)
        if user_answer is not None and user_answer == question['correct_answer']:
            correct += 1
    
    st.session_state.score = correct
    st.session_state.quiz_submitted = True
    
    try:
        st.session_state.weakness_analysis = st.session_state.qg.analyze_weaknesses(
            st.session_state.current_questions,
            st.session_state.user_answers
        )
    except Exception as e:
        print(f"Error analyzing weaknesses: {e}")
        st.session_state.weakness_analysis = None
    
    if st.session_state.current_questions:
        subject = st.session_state.current_questions[0]['subject']
        history_entry = {
            'date': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'subject': subject,
            'score': correct,
            'total': total,
            'percentage': (correct/total)*100,
            'difficulty': st.session_state.current_difficulty
        }
        st.session_state.personal_history.append(history_entry)
        save_personal_history()

def save_leaderboard():
    try:
        import os
        os.makedirs('data', exist_ok=True)
        with open('data/leaderboard.json', 'w') as f:
            json.dump(st.session_state.leaderboard, f)
    except Exception as e:
        print(f"Error saving leaderboard: {e}")

def save_personal_history():
    try:
        import os
        os.makedirs('data', exist_ok=True)
        with open('data/personal_history.json', 'w') as f:
            json.dump(st.session_state.personal_history, f)
    except Exception as e:
        print(f"Error saving history: {e}")

def add_to_leaderboard(name, subject, score, total):
    percentage = (score / total) * 100
    entry = {
        'name': name,
        'score': f"{score}/{total}",
        'percentage': percentage,
        'date': datetime.now().strftime('%Y-%m-%d')
    }
    
    st.session_state.leaderboard[subject].append(entry)
    st.session_state.leaderboard[subject] = sorted(
        st.session_state.leaderboard[subject],
        key=lambda x: x['percentage'],
        reverse=True
    )[:20]
    save_leaderboard()

def get_subcategory_summary(questions, user_answers):
    subcat_stats = {}
    
    for i, question in enumerate(questions):
        subcat = question.get('subcategory', 'General')
        user_answer = user_answers.get(i)
        is_correct = (user_answer == question['correct_answer'])
        
        if subcat not in subcat_stats:
            subcat_stats[subcat] = {
                'correct': 0,
                'total': 0,
                'questions': []
            }
        
        subcat_stats[subcat]['total'] += 1
        if is_correct:
            subcat_stats[subcat]['correct'] += 1
        
        subcat_stats[subcat]['questions'].append({
            'question': question['question'],
            'correct': is_correct,
            'user_answer': user_answer,
            'correct_answer': question['correct_answer'],
            'options': question['options']
        })
    
    return subcat_stats

def teach_wrong_answers(questions, user_answers):
    wrong_questions = []
    for i, question in enumerate(questions):
        user_answer = user_answers.get(i)
        if user_answer is None or user_answer != question['correct_answer']:
            wrong_questions.append(question)
    
    if not wrong_questions:
        return "🎉 **Great job! You got all questions correct!**\n\nThere's nothing to teach - you demonstrated excellent understanding of all the concepts!"
    
    teaching_content = "# 📚 Your Personalized Learning Session\n\n"
    teaching_content += f"*Let me help you understand the {len(wrong_questions)} question(s) you got wrong...*\n\n---\n\n"
    
    for i, q in enumerate(wrong_questions, 1):
        teaching_content += f"## Question {i}: {q['question']}\n\n"
        teaching_content += f"**✅ Correct Answer:** {q['options'][q['correct_answer']]}\n\n"
        
        if st.session_state.qg and st.session_state.qg.model:
            prompt = f"You are a patient tutor. Explain why this is the correct answer in simple terms for a student:\n\nQuestion: {q['question']}\nCorrect Answer: {q['options'][q['correct_answer']]}\n\nProvide a clear, brief explanation (2-3 sentences):"
            
            try:
                explanation = st.session_state.qg.model.generate(prompt, max_tokens=150, temp=0.7)
                teaching_content += f"**📖 Explanation:**\n\n{explanation.strip()}\n\n"
            except Exception as e:
                teaching_content += f"**📖 Explanation:**\n\nThe correct answer is **{q['options'][q['correct_answer']]}**. "
                teaching_content += f"Review this concept in your textbook or ask your teacher for more details about {q.get('subcategory', 'this topic')}.\n\n"
        else:
            teaching_content += f"**📖 Key Point:**\n\nThe correct answer is **{q['options'][q['correct_answer']]}**. "
            teaching_content += f"This question tests your understanding of **{q.get('subcategory', 'core concepts')}**. "
            teaching_content += "Try to understand why the other options were incorrect and review similar problems.\n\n"
        
        teaching_content += "---\n\n"
    
    teaching_content += "## 💪 Next Steps:\n\n"
    teaching_content += "1. Review the explanations above carefully\n"
    teaching_content += "2. Practice similar problems in this topic\n"
    teaching_content += "3. Consider taking another quiz on your weak areas\n"
    
    return teaching_content

def ai_tutor_response(user_question, context_questions):
    quiz_context = "**QUIZ CONTEXT:**\n"
    for i, q in enumerate(context_questions, 1):
        quiz_context += f"\nQuestion {i}:\n"
        quiz_context += f"  Q: {q['question']}\n"
        quiz_context += f"  Options: {', '.join([f'{chr(65+j)}) {opt}' for j, opt in enumerate(q['options'])])}\n"
        quiz_context += f"  Correct: {chr(65+q['correct_answer'])}) {q['options'][q['correct_answer']]}\n"
        quiz_context += f"  Topic: {q.get('subcategory', 'General')}\n"
        quiz_context += f"  Subject: {q.get('subject', 'Unknown').upper()}\n"
    
    if st.session_state.qg and st.session_state.qg.model:
        prompt = f"""You are an expert tutor helping a student (ages 13-16) understand their quiz. Be conversational, patient, and thorough like ChatGPT.

{quiz_context}

STUDENT QUESTION: {user_question}

INSTRUCTIONS:
- Answer ANY question the student asks naturally
- If they ask about a specific question number, explain it step-by-step
- If they ask a concept question, teach the concept clearly with examples
- If they ask "why", explain the reasoning
- If they're confused, break it down into simpler parts
- Use analogies and real-world examples when helpful
- Be encouraging and supportive

YOUR RESPONSE (be conversational and natural):"""
        
        try:
            response = st.session_state.qg.model.generate(
                prompt, 
                max_tokens=400,
                temp=0.8
            )
            
            response = response.strip()
            
            if len(response) > 50 and "I don't" not in response.lower():
                return response
                
        except Exception as e:
            print(f"AI generation error: {e}")
    
    return f"""I'm your AI tutor, here to help! 

**Your quiz covered:** {', '.join(set(q.get('subcategory', 'General') for q in context_questions))}

**I can help you with:**
- 📝 Explaining specific questions (try: "explain question 3")
- 🧠 Teaching concepts (try: "help me understand percentages")
- ❓ Answering "why" questions
- 📖 Giving examples and practice tips

**Try asking me:**
- "Explain question [number]"
- "I don't understand [topic]"
- "Why is [answer] correct?"

What would you like to know? 😊"""

def main():
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        try:
            st.image("digibridge_logo.png", width=300)
        except:
            st.markdown("""
                <div style="text-align: center; padding: 20px;">
                    <div style="font-size: 36px; font-weight: bold; color: #1e5a8e;">DigiBridge</div>
                </div>
            """, unsafe_allow_html=True)
    
    st.markdown("<h3 style='text-align: center;'>AI-Powered Offline Quiz Generator for CS Aspirants</h3>", unsafe_allow_html=True)
    st.markdown("---")
    
    if not UTILS_LOADED:
        st.error("❌ Failed to load question generator. Check terminal for errors.")
        st.info("Make sure utils.py is in the same folder as main.py")
        return
    
    if not st.session_state.model_loaded:
        st.info("👋 Welcome! Click below to initialize the AI learning system.")
        if st.button("🚀 Start DigiBridge", type="primary", use_container_width=True):
            load_model()
        
        st.markdown("### ✨ Features:")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("📚 **Math**\nAlgebra, Geometry, Logic")
        with col2:
            st.markdown("💻 **Computer Science**\nProgramming, Algorithms")
        with col3:
            st.markdown("📝 **English**\nGrammar, Vocabulary")
        return
    
    with st.sidebar:
        st.header("⚙️ Navigation")
        page = st.radio(
            "Go to:",
            options=['quiz', 'leaderboard', 'history'],
            format_func=lambda x: {'quiz': '📝 Take Quiz', 'leaderboard': '🏆 Leaderboard', 'history': '📊 My History'}[x],
            key='page_selector'
        )
        st.session_state.current_page = page
        st.markdown("---")
        
        if st.session_state.name_submitted:
            st.success(f"👤 {st.session_state.user_name} {st.session_state.user_surname}")
            if st.button("🔄 Change User", use_container_width=True, key='change_user_btn'):
                st.session_state.name_submitted = False
                st.session_state.user_name = ''
                st.session_state.user_surname = ''
                st.rerun()
            st.markdown("---")
        
        if page == 'quiz':
            st.header("Quiz Settings")
            
            subject = st.selectbox("📚 Subject", options=['math', 'cs', 'english'],
                                 format_func=lambda x: {'math': '📐 Mathematics', 'cs': '💻 Computer Science', 'english': '📝 English'}[x],
                                 key='subject_select')
            
            if st.session_state.qg:
                subcategories = ['All'] + st.session_state.qg.subcategories.get(subject, [])
                subcategory = st.selectbox("🎯 Focus Area", options=subcategories, key='subcat_select')
                subcategory = None if subcategory == 'All' else subcategory
            else:
                subcategory = None
            
            difficulty = st.selectbox("⚡ Difficulty", options=['easy', 'medium', 'hard'], 
                                    format_func=lambda x: x.capitalize(), key='diff_select')
            num_questions = st.slider("📊 Number of Questions", min_value=3, max_value=10, value=5, key='num_select')
            
            st.markdown("---")
            st.subheader("🌍 Hint Language")
            st.session_state.hint_language = st.selectbox("Choose hint language:", 
                options=['english', 'pidgin', 'igbo', 'yoruba', 'hausa', 'french'],
                format_func=lambda x: {'english': '🇬🇧 English', 'pidgin': '🇳🇬 Nigerian Pidgin', 'igbo': '🇳🇬 Igbo', 
                                      'yoruba': '🇳🇬 Yoruba', 'hausa': '🇳🇬 Hausa', 'french': '🇫🇷 French'}[x],
                key='hint_lang_select')
            st.markdown("---")
            
            if st.button("🎲 Generate New Quiz", type="primary", use_container_width=True, key='gen_quiz_btn'):
                generate_quiz(subject, difficulty, num_questions, subcategory)
                st.rerun()
            
            if st.session_state.current_questions and st.session_state.quiz_submitted:
                if st.button("🔄 Restart Same Quiz", use_container_width=True, key='restart_quiz_btn'):
                    st.session_state.user_answers = {}
                    st.session_state.quiz_submitted = False
                    st.session_state.weakness_analysis = None
                    st.rerun()
    
    if st.session_state.current_page == 'leaderboard':
        st.markdown("## 🏆 Global Leaderboard")
        st.markdown("*Top scores from all users*")
        st.markdown("---")
        
        tab1, tab2, tab3 = st.tabs(["📐 Math", "💻 Computer Science", "📝 English"])
        
        for tab, subj in [(tab1, 'math'), (tab2, 'cs'), (tab3, 'english')]:
            with tab:
                if st.session_state.leaderboard[subj]:
                    for i, entry in enumerate(st.session_state.leaderboard[subj][:10], 1):
                        col1, col2, col3, col4 = st.columns([1, 3, 2, 2])
                        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"#{i}"
                        col1.markdown(f"**{medal}**")
                        col2.markdown(f"**{entry['name']}**")
                        col3.markdown(f"{entry['score']} ({entry['percentage']:.0f}%)")
                        col4.markdown(f"*{entry['date']}*")
                else:
                    st.info("No scores yet. Be the first!")
    
    elif st.session_state.current_page == 'history':
        st.markdown("## 📊 My Quiz History")
        st.markdown("*Track your progress over time*")
        st.markdown("---")
        
        if st.session_state.personal_history:
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Quizzes", len(st.session_state.personal_history))
            avg_score = sum([h['percentage'] for h in st.session_state.personal_history]) / len(st.session_state.personal_history)
            col2.metric("Average Score", f"{avg_score:.1f}%")
            best_score = max([h['percentage'] for h in st.session_state.personal_history])
            col3.metric("Best Score", f"{best_score:.0f}%")
            st.markdown("---")
            
            filter_subject = st.selectbox("Filter by subject:", ['All', 'Math', 'CS', 'English'])
            filtered_history = st.session_state.personal_history
            if filter_subject != 'All':
                filtered_history = [h for h in filtered_history if h['subject'] == filter_subject.lower()]
            
            for entry in reversed(filtered_history[-20:]):
                col1, col2, col3, col4 = st.columns([2, 2, 2, 2])
                col1.markdown(f"**{entry['date']}**")
                subject_emoji = {'math': '📐', 'cs': '💻', 'english': '📝'}
                col2.markdown(f"{subject_emoji.get(entry['subject'], '📚')} {entry['subject'].upper()}")
                col3.markdown(f"{entry['score']}/{entry['total']}")
                color = "🟢" if entry['percentage'] >= 80 else "🟡" if entry['percentage'] >= 60 else "🔴"
                col4.markdown(f"{color} {entry['percentage']:.0f}%")
                st.markdown("---")
        else:
            st.info("No quiz history yet. Take a quiz to start tracking your progress!")
    
    elif not st.session_state.current_questions:
        st.info("👈 Select your preferences in the sidebar and click 'Generate New Quiz' to begin!")
        st.markdown("### 📝 Sample Question:")
        st.markdown("**Question:** What is 15% of 200?\n- A) 25\n- B) 30 ✅\n- C) 35\n- D) 40")
    
    else:
        if not st.session_state.quiz_submitted:
            if not st.session_state.name_submitted:
                st.markdown("### 👤 Before You Start")
                st.markdown("Please enter your details to begin the quiz:")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.session_state.user_name = st.text_input("First Name *", value=st.session_state.user_name, key="name_input")
                with col2:
                    st.session_state.user_surname = st.text_input("Surname *", value=st.session_state.user_surname, key="surname_input")
                
                if st.button("✅ Start Quiz", type="primary", use_container_width=True):
                    if st.session_state.user_name and st.session_state.user_surname:
                        st.session_state.name_submitted = True
                        st.rerun()
                    else:
                        st.error("⚠️ Please enter both your first name and surname to continue.")
                
                return
            
            subject = st.session_state.current_questions[0]['subject']
            difficulty = st.session_state.current_difficulty
            
            st.info(f"👤 **Student:** {st.session_state.user_name} {st.session_state.user_surname}")
            
            st.markdown(f"### 📝 Quiz: {subject.upper()} ({difficulty.capitalize()})")
            st.markdown(f"**Questions:** {len(st.session_state.current_questions)}")
            st.markdown("---")
            
            for i, question in enumerate(st.session_state.current_questions):
                st.markdown(f"#### Question {i+1}")
                st.markdown(f"**{question['question']}**")
                
                hint_key = f"hint_{i}_{st.session_state.hint_language}"
                if hint_key not in st.session_state.hints:
                    col_hint1, col_hint2 = st.columns([3, 1])
                    with col_hint2:
                        if st.button(f"💡 Get Hint", key=f"btn_hint_{i}"):
                            with st.spinner("Generating hint..."):
                                hint = st.session_state.qg.generate_hint(question['question'], st.session_state.hint_language)
                                st.session_state.hints[hint_key] = hint
                                st.rerun()
                else:
                    st.info(f"💡 **Hint:** {st.session_state.hints[hint_key]}")
                
                answer = st.radio("Select your answer:", options=range(len(question['options'])),
                                format_func=lambda x: f"{chr(65+x)}) {question['options'][x]}", key=f"q_{i}",
                                index=st.session_state.user_answers.get(i))
                st.session_state.user_answers[i] = answer
                st.markdown("---")
            
            if st.button("✅ Submit Quiz", type="primary", use_container_width=True, key='submit_quiz_btn'):
                unanswered = []
                for i in range(len(st.session_state.current_questions)):
                    if i not in st.session_state.user_answers:
                        unanswered.append(i+1)
                
                if unanswered:
                    st.warning(f"⚠️ Please answer question(s): {', '.join(map(str, unanswered))}")
                else:
                    submit_quiz()
                    st.rerun()
        
        else:
            total = len(st.session_state.current_questions)
            score = st.session_state.score
            percentage = (score / total) * 100
            subject = st.session_state.current_questions[0]['subject']
            
            st.balloons()
            
            st.markdown(f"## 🎓 Results for {st.session_state.user_name} {st.session_state.user_surname}")
            
            if percentage >= 80:
                st.markdown('<div class="success-box">', unsafe_allow_html=True)
                st.markdown(f"## 🎉 Excellent Work!\n### Score: {score}/{total} ({percentage:.0f}%)")
                st.markdown('</div>', unsafe_allow_html=True)
            elif percentage >= 60:
                st.markdown(f"## 👍 Good Job!\n### Score: {score}/{total} ({percentage:.0f}%)")
            else:
                st.markdown(f"## 📚 Keep Practicing!\n### Score: {score}/{total} ({percentage:.0f}%)")
            
            st.markdown("---")
            
            st.markdown("## 📊 Performance by Category")
            subcat_summary = get_subcategory_summary(st.session_state.current_questions, st.session_state.user_answers)
            
            for subcat, stats in subcat_summary.items():
                percentage_subcat = (stats['correct'] / stats['total']) * 100
                
                col1, col2, col3 = st.columns([3, 1, 1])
                with col1:
                    if percentage_subcat >= 80:
                        st.success(f"✅ **{subcat}**")
                    elif percentage_subcat >= 60:
                        st.warning(f"⚠️ **{subcat}**")
                    else:
                        st.error(f"❌ **{subcat}**")
                with col2:
                    st.markdown(f"**{stats['correct']}/{stats['total']}**")
                with col3:
                    st.markdown(f"**{percentage_subcat:.0f}%**")
            
            st.markdown("---")
            
            full_name = f"{st.session_state.user_name} {st.session_state.user_surname}"
            add_to_leaderboard(full_name, subject, score, total)
            st.success(f"✅ Your score has been added to the {subject.upper()} leaderboard!")
            
            st.markdown("---")
            st.markdown("### 📋 Review Your Answers:")
            
            for i, question in enumerate(st.session_state.current_questions):
                user_answer = st.session_state.user_answers.get(i)
                correct_answer = question['correct_answer']
                
                if user_answer is None:
                    st.error(f"❌ **Question {i+1}:** Unanswered (Incorrect)")
                elif user_answer == correct_answer:
                    st.success(f"✅ **Question {i+1}:** Correct!")
                else:
                    st.error(f"❌ **Question {i+1}:** Incorrect")
                
                st.markdown(f"**{question['question']}**")
                
                if user_answer is None:
                    st.markdown(f"Your answer: **⚠️ UNANSWERED**")
                else:
                    st.markdown(f"Your answer: **{chr(65+user_answer)}) {question['options'][user_answer]}**")
                
                st.markdown(f"Correct answer: **{chr(65+correct_answer)}) {question['options'][correct_answer]}**")
                st.markdown("---")
            
            st.markdown("---")
            st.markdown("## 🎓 Learn from Your Mistakes")
            
            wrong_count = sum(1 for i, q in enumerate(st.session_state.current_questions) 
                            if st.session_state.user_answers.get(i) != q['correct_answer'])
            
            if wrong_count > 0:
                col1, col2, col3 = st.columns(3)
                with col1:
                    if st.button("📚 Detailed Explanations", use_container_width=True, type="primary", key="teach_btn_1"):
                        with st.spinner("🤖 Preparing your lesson..."):
                            st.session_state.teaching_content = teach_wrong_answers(
                                st.session_state.current_questions,
                                st.session_state.user_answers
                            )
                            st.session_state.teach_mode = True
                            st.session_state.show_ai_tutor = False
                        st.rerun()
                
                with col2:
                    if st.button("🤖 Chat with AI Tutor", use_container_width=True, key="tutor_btn"):
                        st.session_state.show_ai_tutor = True
                        st.session_state.teach_mode = False
                        st.rerun()
                
                with col3:
                    if st.session_state.weakness_analysis and st.session_state.weakness_analysis['recommendations']:
                        if st.button("💡 Quick Tips", use_container_width=True, key="tips_btn_1"):
                            st.session_state.teach_mode = False
                            st.session_state.show_ai_tutor = False
                            st.rerun()
            else:
                st.success("🎉 Perfect score! You didn't get any questions wrong!")
            
            if st.session_state.teach_mode and st.session_state.teaching_content:
                st.markdown("---")
                st.markdown(st.session_state.teaching_content)
            
            if st.session_state.show_ai_tutor:
                st.markdown("---")
                st.markdown("## 🤖 AI Tutor Chat")
                st.markdown("*Ask me anything about the quiz questions or concepts you don't understand!*")
                
                for msg in st.session_state.chat_messages:
                    if msg['role'] == 'user':
                        st.markdown(f"**You:** {msg['content']}")
                    else:
                        st.info(f"**🤖 Tutor:** {msg['content']}")
                
                with st.form(key="tutor_chat_form", clear_on_submit=True):
                    user_input = st.text_input("Ask your question:", placeholder="E.g., Can you explain question 2 in more detail?")
                    submit_chat = st.form_submit_button("Send", use_container_width=True)
                    
                    if submit_chat and user_input:
                        st.session_state.chat_messages.append({'role': 'user', 'content': user_input})
                        
                        with st.spinner("🤖 Tutor is thinking..."):
                            ai_response = ai_tutor_response(user_input, st.session_state.current_questions)
                        
                        st.session_state.chat_messages.append({'role': 'assistant', 'content': ai_response})
                        st.rerun()
                
                if st.button("🔙 Back to Explanations", key="back_to_teach"):
                    st.session_state.show_ai_tutor = False
                    st.session_state.teach_mode = True
                    st.rerun()
            
            if st.session_state.weakness_analysis and st.session_state.weakness_analysis['weak_subcategories']:
                st.markdown("---")
                st.markdown("## 🎯 Areas for Improvement")
                st.markdown("*Based on your performance, here are the topics you should focus on:*")
                st.markdown("")
                
                for weak in st.session_state.weakness_analysis['weak_subcategories']:
                    with st.expander(f"❌ {weak['name']} - {weak['score']} ({weak['percentage']:.0f}%)", expanded=True):
                        st.markdown(f"**Performance:** {weak['score']} - You need more practice in this area.")
                        st.markdown("")
                        
                        subcat_questions = [q for q in st.session_state.current_questions if q.get('subcategory') == weak['name']]
                        st.markdown(f"**Questions from this category:**")
                        for q in subcat_questions:
                            st.markdown(f"- {q['question'][:80]}...")
                
                if st.session_state.weakness_analysis['recommendations']:
                    st.markdown("---")
                    st.markdown("### 💡 Personalized Tips to Improve:")
                    for i, tip in enumerate(st.session_state.weakness_analysis['recommendations'], 1):
                        if tip.strip():
                            st.info(f"**Tip {i}:** {tip.strip()}")
                
                st.markdown("---")
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("🎯 Generate Practice Test on Weak Areas", type="primary", use_container_width=True, key="weak_test_btn"):
                        weak_subcategory = st.session_state.weakness_analysis['weak_subcategories'][0]['name']
                        generate_quiz(subject, 'medium', 5, weak_subcategory)
                        st.rerun()
                with col2:
                    if st.button("🤖 Ask AI Tutor About Weak Topics", use_container_width=True, key="learn_more_btn"):
                        st.session_state.chat_messages = []
                        
                        weak_topics = [w['name'] for w in st.session_state.weakness_analysis['weak_subcategories']]
                        initial_msg = f"Hello! I noticed you struggled with: {', '.join(weak_topics)}. What would you like me to explain?"
                        st.session_state.chat_messages.append({'role': 'assistant', 'content': initial_msg})
                        
                        st.session_state.show_ai_tutor = True
                        st.session_state.teach_mode = False
                        st.rerun()
            
            st.markdown("---")
            st.markdown("---")
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🔄 Retry Quiz", use_container_width=True, key='retry_quiz_bottom'):
                    st.session_state.user_answers = {}
                    st.session_state.quiz_submitted = False
                    st.session_state.weakness_analysis = None
                    st.session_state.chat_messages = []
                    st.session_state.show_ai_tutor = False
                    st.session_state.teach_mode = False
                    st.rerun()
            with col2:
                if st.button("🎲 New Quiz", type="primary", use_container_width=True, key='new_quiz_bottom'):
                    subject = st.session_state.current_subject
                    difficulty = st.session_state.current_difficulty
                    subcategory = st.session_state.current_subcategory
                    num_questions = len(st.session_state.current_questions)
                    
                    generate_quiz(subject, difficulty, num_questions, subcategory)
                    st.rerun()

if __name__ == "__main__":
    main()