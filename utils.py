"""
Question Generation Utilities for DigiBridge MVP
Handles AI model interaction and question generation logic
"""

from gpt4all import GPT4All
import random
import json

class QuestionGenerator:
    def __init__(self, model_name="ggml-gpt4all-j-v1.3-groovy.bin"):
        """Initialize the offline AI model"""
        print("Loading AI model... This may take a moment on first run.")
        try:
            self.model = GPT4All(model_name)
            print("✓ Model loaded successfully!")
        except Exception as e:
            print(f"Error loading model: {e}")
            self.model = None
        
        # Define subcategories for each subject
        self.subcategories = {
            'math': ['Algebra', 'Geometry', 'Fractions', 'Percentages', 'Word Problems'],
            'cs': ['Algorithms', 'Data Structures', 'Programming Basics', 'Loops & Logic', 'Debugging'],
            'english': ['Grammar', 'Vocabulary', 'Reading Comprehension', 'Sentence Structure', 'Writing']
        }
    
    def generate_questions(self, subject, difficulty, count=5, subcategory=None, avoid_questions=None):
        """
        Generate quiz questions for a given subject
        
        Args:
            subject: 'math', 'cs', or 'english'
            difficulty: 'easy', 'medium', or 'hard'
            count: number of questions to generate
            subcategory: optional specific subcategory
            avoid_questions: list of question texts to avoid repeating
        
        Returns:
            List of question dictionaries
        """
        if avoid_questions is None:
            avoid_questions = []
        
        questions = []
        max_attempts = count * 3  # Try 3x the needed questions to avoid repeats
        attempts = 0
        
        # If subcategory specified, focus on it; otherwise vary subcategories
        if subcategory:
            subcats_to_use = [subcategory] * max_attempts
        else:
            # Rotate through different subcategories for variety
            available_subcats = self.subcategories.get(subject, ['General'])
            subcats_to_use = [available_subcats[i % len(available_subcats)] for i in range(max_attempts)]
        
        # Try AI generation first
        if self.model:
            print(f"\n🤖 AI Generation Active - Creating {count} unique {difficulty} questions")
            print(f"📚 Avoiding {len(avoid_questions)} previously asked questions")
            
            while len(questions) < count and attempts < max_attempts:
                subcat = subcats_to_use[attempts]
                prompt = self._get_prompt(subject, difficulty, subcat, attempts, avoid_questions)
                
                try:
                    print(f"  Generating question {len(questions)+1}/{count} ({subject}/{subcat})...", end=" ")
                    
                    response = self.model.generate(
                        prompt,
                        max_tokens=300,
                        temp=0.95  # Very high temperature for maximum variety
                    )
                    
                    question = self._parse_question(response, subject, subcat)
                    
                    # Check if question is valid and not a repeat
                    if question and self._is_valid_question(question):
                        if question['question'] not in avoid_questions:
                            questions.append(question)
                            print(f"✓")
                        else:
                            print(f"⟳ (duplicate, retrying)")
                    else:
                        print(f"✗ (invalid format)")
                    
                except Exception as e:
                    print(f"✗ Error: {e}")
                
                attempts += 1
            
            # Fill remaining with unique fallbacks if needed
            if len(questions) < count:
                print(f"⚠️ Only generated {len(questions)}/{count} AI questions, using fallbacks for rest")
                while len(questions) < count:
                    fallback = self._get_single_fallback(subject, subcats_to_use[len(questions)], difficulty)
                    if fallback['question'] not in avoid_questions:
                        questions.append(fallback)
                    attempts += 1
                    if attempts > max_attempts * 2:
                        break
        else:
            # No AI model, use varied fallbacks
            print(f"⚠️ No AI model available, using varied fallback questions")
            all_fallbacks = self._get_all_fallback_questions().get(subject, [])
            
            for i, subcat in enumerate(subcats_to_use[:count]):
                matching = [q for q in all_fallbacks if q.get('subcategory') == subcat and q['question'] not in avoid_questions]
                if not matching:
                    matching = [q for q in all_fallbacks if q['question'] not in avoid_questions]
                
                if matching:
                    import random
                    questions.append(random.choice(matching))
        
        print(f"✅ Quiz ready: {len(questions)} unique questions generated\n")
        return questions
    
    def _get_prompt(self, subject, difficulty, subcategory, question_num, avoid_questions=None):
        """Generate varied prompts for question generation"""
        import random
        
        # Add variety to prompts
        variety_phrases = [
            "Create a completely unique and original",
            "Generate a fresh and never-before-seen",
            "Design a creative and innovative",
            "Develop a brand new",
            "Craft a distinct and original",
            "Invent a novel",
            "Compose an unprecedented"
        ]
        
        instruction_phrases = [
            "Make sure it's COMPLETELY different from typical textbook examples.",
            "Avoid ANY common or overused question patterns.",
            "Think of an unusual real-world scenario to make it interesting.",
            "Use unexpected numbers, contexts, and formats.",
            "Create something students have NEVER seen before.",
            "Be creative and think outside the box.",
            "Use unique angles and perspectives on the topic."
        ]
        
        # Build avoid list context
        avoid_context = ""
        if avoid_questions and len(avoid_questions) > 0:
            recent_questions = avoid_questions[-10:]  # Last 10 questions
            avoid_context = "\n\n⚠️ CRITICAL: DO NOT create questions similar to these already asked:\n"
            for i, q in enumerate(recent_questions, 1):
                avoid_context += f"{i}. {q}\n"
            avoid_context += "\nYour question MUST be completely different in concept, numbers, and approach!\n"
        
        variety = random.choice(variety_phrases)
        instruction = random.choice(instruction_phrases)
        
        # Difficulty specific numbers/complexity
        if difficulty == 'easy':
            complexity = "Use simple, small numbers (1-50). Single-step problems."
        elif difficulty == 'medium':
            complexity = "Use moderate numbers (50-500). Two-step problems with some complexity."
        else:  # hard
            complexity = "Use larger numbers or complex scenarios. Multi-step reasoning required."
        
        base_prompts = {
            'math': {
                'Algebra': f"""{variety} algebra question about {subcategory} for a {difficulty} difficulty quiz.

{complexity}
{instruction}
{avoid_context}

Examples of what to create:
- Solve equations with variables
- Simplify expressions  
- Substitute values
- Work with inequalities

Format (IMPORTANT - follow exactly):
Question: [Your question text here]
A) [First option]
B) [Second option]
C) [Third option]
D) [Fourth option]
Answer: [A, B, C, or D]

Generate now (Question #{question_num+1}):""",

                'Geometry': f"""{variety} geometry problem about shapes, angles, area, or volume.

{complexity}
{instruction}
{avoid_context}

Topics: circles, triangles, rectangles, angles, perimeter, area, volume

Format (IMPORTANT - follow exactly):
Question: [Your question text]
A) [Option 1]
B) [Option 2]
C) [Option 3]
D) [Option 4]
Answer: [A, B, C, or D]

{difficulty.capitalize()} level - Generate:""",

                'Fractions': f"""{variety} fractions question with operations or comparisons.

{complexity}
{instruction}
{avoid_context}

Operations: addition, subtraction, multiplication, division, simplification

Format (IMPORTANT):
Question: [Your question]
A) [Option]
B) [Option]
C) [Option]
D) [Option]
Answer: [Letter]

Generate now:""",

                'Percentages': f"""{variety} percentage problem with context.

{complexity}
{instruction}
{avoid_context}

Contexts: shopping, discounts, taxes, interest, statistics, growth

Format (IMPORTANT):
Question: [Question with real scenario]
A) [Answer option]
B) [Answer option]
C) [Answer option]
D) [Answer option]
Answer: [Letter]

{difficulty.capitalize()} - Generate:""",

                'Word Problems': f"""{variety} word problem requiring mathematical reasoning.

{complexity}
{instruction}
{avoid_context}

Scenarios: money, time, distance, age, work, combinations

Format (IMPORTANT):
Question: [Story problem]
A) [Solution option]
B) [Solution option]
C) [Solution option]
D) [Solution option]
Answer: [Correct letter]

Generate creative problem:"""
            },
            'cs': {
                'Algorithms': f"""{variety} algorithms question for {difficulty} level.

{complexity}
{instruction}
{avoid_context}

Topics: sorting, searching, time complexity, efficiency, Big O notation

Format:
Question: [Your question]
A) [Option]
B) [Option]
C) [Option]
D) [Option]
Answer: [Letter]

Generate:""",

                'Data Structures': f"""{variety} data structures question.

{complexity}
{instruction}
{avoid_context}

Topics: arrays, stacks, queues, trees, linked lists, graphs

Format:
Question: [Question text]
A) [Option]
B) [Option]
C) [Option]
D) [Option]
Answer: [Letter]

Create question:""",

                'Programming Basics': f"""{variety} programming fundamentals question.

{complexity}
{instruction}
{avoid_context}

Topics: variables, data types, operators, basic syntax, CPU/RAM concepts

Format:
Question: [Question]
A) [Option]
B) [Option]
C) [Option]
D) [Option]
Answer: [Letter]

Generate:""",

                'Loops & Logic': f"""{variety} loops and logic question.

{complexity}
{instruction}
{avoid_context}

Topics: for loops, while loops, conditionals, boolean logic, AND/OR/NOT

Format:
Question: [Question]
A) [Option]
B) [Option]
C) [Option]
D) [Option]
Answer: [Letter]

Create:""",

                'Debugging': f"""{variety} debugging or code analysis question.

{complexity}
{instruction}
{avoid_context}

Show code snippet with error or ask about debugging techniques

Format:
Question: [Question with code if needed]
A) [Option]
B) [Option]
C) [Option]
D) [Option]
Answer: [Letter]

Generate:"""
            },
            'english': {
                'Grammar': f"""{variety} grammar question.

{complexity}
{instruction}
{avoid_context}

Topics: parts of speech, sentence structure, punctuation, agreement

Format:
Question: [Question]
A) [Option]
B) [Option]
C) [Option]
D) [Option]
Answer: [Letter]

Create:""",

                'Vocabulary': f"""{variety} vocabulary question.

{complexity}
{instruction}
{avoid_context}

Use interesting, age-appropriate words. Ask about synonyms, antonyms, or meanings.

Format:
Question: [Question]
A) [Option]
B) [Option]
C) [Option]
D) [Option]
Answer: [Letter]

Generate:""",

                'Reading Comprehension': f"""{variety} comprehension question.

{complexity}
{instruction}
{avoid_context}

Include short passage or test inference skills

Format:
Question: [Question, possibly with short passage]
A) [Option]
B) [Option]
C) [Option]
D) [Option]
Answer: [Letter]

Create:""",

                'Sentence Structure': f"""{variety} sentence structure question.

{complexity}
{instruction}
{avoid_context}

Topics: clauses, phrases, sentence types, composition

Format:
Question: [Question]
A) [Option]
B) [Option]
C) [Option]
D) [Option]
Answer: [Letter]

Generate:""",

                'Writing': f"""{variety} writing mechanics question.

{complexity}
{instruction}
{avoid_context}

Topics: style, tone, organization, composition techniques

Format:
Question: [Question]
A) [Option]
B) [Option]
C) [Option]
D) [Option]
Answer: [Letter]

Create:"""
            }
        }
        
        subject_prompts = base_prompts.get(subject, {})
        return subject_prompts.get(subcategory, f"{variety} {difficulty} question about {subject} - {subcategory}.\n\n{instruction}\n{avoid_context}\n\nFormat:\nQuestion: [text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\nGenerate:")
        
        base_prompts = {
            'math': {
                'Algebra': f"{variety} algebra question about {subcategory} for grade {8 + (0 if difficulty=='easy' else 1 if difficulty=='medium' else 2)} students. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\nMake it {difficulty} difficulty. Question #{question_num+1}:",
                'Geometry': f"{variety} geometry problem about shapes, angles, or measurements. {instruction} Use interesting numbers.\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} level:",
                'Fractions': f"{variety} fractions question involving operations or comparisons. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} difficulty:",
                'Percentages': f"{variety} percentage problem with real-world context like shopping, discounts, or statistics. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} level:",
                'Word Problems': f"{variety} word problem that requires mathematical reasoning. Use interesting scenarios. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} difficulty:"
            },
            'cs': {
                'Algorithms': f"{variety} question about algorithms, efficiency, or problem-solving strategies. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} level:",
                'Data Structures': f"{variety} question about arrays, stacks, queues, trees, or linked lists. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} difficulty:",
                'Programming Basics': f"{variety} programming fundamentals question about variables, loops, or conditions. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} level:",
                'Loops & Logic': f"{variety} question about loops, conditional statements, or logical operators. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} difficulty:",
                'Debugging': f"{variety} debugging or code analysis question. Show a code snippet or error. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} level:"
            },
            'english': {
                'Grammar': f"{variety} grammar question about sentence structure, parts of speech, or punctuation. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} difficulty:",
                'Vocabulary': f"{variety} vocabulary question with interesting words appropriate for grade {8 + (0 if difficulty=='easy' else 1 if difficulty=='medium' else 2)}. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} level:",
                'Reading Comprehension': f"{variety} reading comprehension question with a short passage or inference task. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} difficulty:",
                'Sentence Structure': f"{variety} question about sentence types, clauses, or composition. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} level:",
                'Writing': f"{variety} writing mechanics question about style, tone, or composition. {instruction}\n\nFormat:\nQuestion: [question text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()} difficulty:"
            }
        }
        
        subject_prompts = base_prompts.get(subject, {})
        return subject_prompts.get(subcategory, f"{variety} question about {subject} - {subcategory}. {instruction}\n\nFormat:\nQuestion: [text]\nA) [option]\nB) [option]\nC) [option]\nD) [option]\nAnswer: [letter]\n\n{difficulty.capitalize()}:")
    
    def _is_valid_question(self, question):
        """Validate that question has all required components"""
        return (question and 
                question.get('question') and 
                len(question.get('options', [])) == 4 and
                question.get('correct_answer') is not None and
                0 <= question.get('correct_answer') < 4)
    
    def _get_single_fallback(self, subject, subcategory, difficulty):
        """Get a single random fallback question for specific subcategory"""
        import random
        
        all_fallbacks = self._get_all_fallback_questions()
        subject_questions = all_fallbacks.get(subject, [])
        
        # Filter by subcategory if possible
        matching = [q for q in subject_questions if q.get('subcategory') == subcategory]
        if not matching:
            matching = subject_questions
        
        if matching:
            return random.choice(matching)
        
        # Ultimate fallback
        return {
            'question': f'Sample {subject} question about {subcategory}',
            'options': ['Option A', 'Option B', 'Option C', 'Option D'],
            'correct_answer': 0,
            'subject': subject,
            'subcategory': subcategory
        }
    
    def _get_math_prompt(self, difficulty, subcategory=None):
        """Prompts for math questions"""
        base = "You are a math teacher creating questions for 8th-10th grade students."
        subcat_text = f" Focus on {subcategory}." if subcategory else ""
        
        if difficulty == 'easy':
            return f"{base}{subcat_text} Create a basic algebra or arithmetic problem with 4 multiple choice options. Include the correct answer."
        elif difficulty == 'medium':
            return f"{base}{subcat_text} Create a geometry or intermediate algebra problem with 4 multiple choice options. Include the correct answer."
        else:
            return f"{base}{subcat_text} Create a challenging problem involving functions, advanced algebra, or probability with 4 multiple choice options. Include the correct answer."
    
    def _get_cs_prompt(self, difficulty, subcategory=None):
        """Prompts for computer science questions"""
        base = "You are a computer science teacher creating questions for students learning programming."
        subcat_text = f" Focus on {subcategory}." if subcategory else ""
        
        if difficulty == 'easy':
            return f"{base}{subcat_text} Create a basic question about programming concepts, algorithms, or computer fundamentals with 4 multiple choice options. Include the correct answer."
        elif difficulty == 'medium':
            return f"{base}{subcat_text} Create a question about data structures, loops, or logical thinking with 4 multiple choice options. Include the correct answer."
        else:
            return f"{base}{subcat_text} Create a challenging question about algorithms, recursion, or problem-solving with 4 multiple choice options. Include the correct answer."
    
    def _get_english_prompt(self, difficulty, subcategory=None):
        """Prompts for English questions"""
        base = "You are an English teacher creating questions for 8th-10th grade students."
        subcat_text = f" Focus on {subcategory}." if subcategory else ""
        
        if difficulty == 'easy':
            return f"{base}{subcat_text} Create a question about grammar, vocabulary, or basic comprehension with 4 multiple choice options. Include the correct answer."
        elif difficulty == 'medium':
            return f"{base}{subcat_text} Create a question about sentence structure, literary devices, or reading comprehension with 4 multiple choice options. Include the correct answer."
        else:
            return f"{base}{subcat_text} Create a challenging question about advanced grammar, rhetoric, or critical analysis with 4 multiple choice options. Include the correct answer."
    
    def generate_hint(self, question_text, language='english'):
        """
        Generate a hint for a question in specified language
        
        Args:
            question_text: The question to generate hint for
            language: 'english', 'pidgin', 'igbo', 'yoruba', 'hausa', or 'french'
        
        Returns:
            String hint in the requested language
        """
        if not self.model:
            return self._fallback_hint(language)
        
        language_prompts = {
            'english': "Provide a helpful hint (not the answer) for this question in simple English:",
            'pidgin': "Give one helpful hint (no be the answer o) for dis question for Nigerian Pidgin English:",
            'igbo': "Nye ụzọ enyemaka (ọ bụghị azịza) maka ajụjụ a n'asụsụ Igbo:",
            'yoruba': "Fún ìmọ̀ràn tó wúlò (kìí ṣe ìdáhùn) fún ìbéèrè yìí ní èdè Yorùbá:",
            'hausa': "Ba da shawara mai taimako (ba amsa ba) ga wannan tambaya a cikin Hausa:",
            'french': "Fournissez un indice utile (pas la réponse) pour cette question en français:"
        }
        
        prompt = f"{language_prompts.get(language, language_prompts['english'])}\n\nQuestion: {question_text}\n\nHint:"
        
        try:
            hint = self.model.generate(
                prompt,
                max_tokens=100,
                temp=0.7
            )
            return hint.strip()
        except Exception as e:
            print(f"Error generating hint: {e}")
            return self._fallback_hint(language)
    
    def _fallback_hint(self, language):
        """Fallback hints if AI fails"""
        hints = {
            'english': "💡 Think about the key concepts and eliminate obviously wrong answers first.",
            'pidgin': "💡 Think am well well, comot the answers wey no make sense first.",
            'igbo': "💡 Chebara echiche gbasara isi okwu ahụ ma wepụ azịza ndị na-adịghị mma.",
            'yoruba': "💡 Ronu jinlẹ nipa koko-ọrọ naa ki o yọ awọn idahun ti ko tọ kuro.",
            'hausa': "💡 Yi tunani sosai game da mahimman abubuwan kuma cire amsoshin da ba daidai ba.",
            'french': "💡 Réfléchissez aux concepts clés et éliminez d'abord les réponses évidemment fausses."
        }
        return hints.get(language, hints['english'])
        """Parse AI response into structured question format"""
        # Basic parsing - you can enhance this
        lines = response.strip().split('\n')
        
        question_dict = {
            'subject': subject,
            'question': '',
            'options': [],
            'correct_answer': 0
        }
        
        # Simple parsing logic
        for line in lines:
            line = line.strip()
            if line and not line.startswith(('A)', 'B)', 'C)', 'D)', 'Answer:', 'Correct:')):
                if not question_dict['question']:
                    question_dict['question'] = line
            elif line.startswith(('A)', 'B)', 'C)', 'D)')):
                question_dict['options'].append(line[2:].strip())
            elif 'answer' in line.lower():
                # Try to extract correct answer
                if 'A' in line.upper():
                    question_dict['correct_answer'] = 0
                elif 'B' in line.upper():
                    question_dict['correct_answer'] = 1
                elif 'C' in line.upper():
                    question_dict['correct_answer'] = 2
                elif 'D' in line.upper():
                    question_dict['correct_answer'] = 3
        
        # Validate question has all components
        if question_dict['question'] and len(question_dict['options']) >= 4:
            return question_dict
        else:
            return None
    
    def analyze_weaknesses(self, questions, user_answers):
        """
        Analyze user's weak points based on their answers
        
        Args:
            questions: List of question dictionaries
            user_answers: Dictionary of user's answers
        
        Returns:
            Dictionary with weakness analysis
        """
        analysis = {
            'weak_subcategories': [],
            'recommendations': [],
            'overall_performance': {}
        }
        
        # Track performance by subcategory
        subcat_performance = {}
        
        for i, question in enumerate(questions):
            subcat = question.get('subcategory', 'General')
            user_answer = user_answers.get(i)
            is_correct = (user_answer == question['correct_answer'])
            
            if subcat not in subcat_performance:
                subcat_performance[subcat] = {'correct': 0, 'total': 0}
            
            subcat_performance[subcat]['total'] += 1
            if is_correct:
                subcat_performance[subcat]['correct'] += 1
        
        # Identify weak subcategories (< 60% correct)
        for subcat, perf in subcat_performance.items():
            percentage = (perf['correct'] / perf['total']) * 100
            if percentage < 60:
                analysis['weak_subcategories'].append({
                    'name': subcat,
                    'score': f"{perf['correct']}/{perf['total']}",
                    'percentage': percentage
                })
        
        # Generate AI recommendations if model available
        if self.model and analysis['weak_subcategories']:
            weak_areas = ", ".join([w['name'] for w in analysis['weak_subcategories']])
            prompt = f"As a tutor, give 3 specific tips to improve in these areas: {weak_areas}. Keep it brief and actionable."
            
            try:
                tips = self.model.generate(prompt, max_tokens=150, temp=0.7)
                analysis['recommendations'] = tips.strip().split('\n')[:3]
            except:
                analysis['recommendations'] = [
                    "Practice more questions in your weak areas",
                    "Review the fundamental concepts",
                    "Try easier difficulty first to build confidence"
                ]
        
        analysis['overall_performance'] = subcat_performance
        return analysis
    
    def _get_all_fallback_questions(self):
        """Expanded fallback question bank with more variety"""
        return {
            'math': [
                # Algebra
                {'question': 'Solve for x: 2x + 5 = 15', 'options': ['5', '10', '7.5', '3'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Algebra'},
                {'question': 'Simplify: 3(x + 2) - 2x', 'options': ['x + 6', '5x + 6', 'x + 2', '3x + 2'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Algebra'},
                {'question': 'If 5x - 3 = 22, what is x?', 'options': ['5', '4', '6', '7'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Algebra'},
                
                # Geometry
                {'question': 'What is the area of a circle with radius 5?', 'options': ['25π', '10π', '5π', '50π'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Geometry'},
                {'question': 'A triangle has angles of 60° and 70°. What is the third angle?', 'options': ['50°', '60°', '40°', '80°'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Geometry'},
                {'question': 'What is the perimeter of a rectangle with length 8 and width 5?', 'options': ['26', '40', '13', '30'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Geometry'},
                
                # Fractions
                {'question': 'Simplify: 1/2 + 1/4', 'options': ['3/4', '2/6', '1/6', '3/6'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Fractions'},
                {'question': 'What is 2/3 × 3/4?', 'options': ['1/2', '2/3', '6/12', '5/7'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Fractions'},
                {'question': 'Divide: 1/2 ÷ 1/4', 'options': ['2', '1/8', '4', '1/6'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Fractions'},
                
                # Percentages
                {'question': 'What is 15% of 200?', 'options': ['30', '25', '35', '40'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Percentages'},
                {'question': '40 is what percent of 160?', 'options': ['25%', '20%', '30%', '15%'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Percentages'},
                {'question': 'A $50 item is on sale for 20% off. What is the sale price?', 'options': ['$40', '$30', '$35', '$45'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Percentages'},
                
                # Word Problems
                {'question': 'Sarah has 3 times as many books as Tom. Together they have 28 books. How many does Sarah have?', 'options': ['21', '14', '7', '24'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Word Problems'},
                {'question': 'A train travels 120 miles in 2 hours. What is its average speed?', 'options': ['60 mph', '240 mph', '80 mph', '50 mph'], 'correct_answer': 0, 'subject': 'math', 'subcategory': 'Word Problems'},
            ],
            'cs': [
                # Algorithms
                {'question': 'What is the time complexity of binary search?', 'options': ['O(log n)', 'O(n)', 'O(n²)', 'O(1)'], 'correct_answer': 0, 'subject': 'cs', 'subcategory': 'Algorithms'},
                {'question': 'Which algorithm is best for finding the shortest path in a graph?', 'options': ["Dijkstra's", 'Bubble Sort', 'Linear Search', 'Quick Sort'], 'correct_answer': 0, 'subject': 'cs', 'subcategory': 'Algorithms'},
                {'question': 'What does O(n) time complexity mean?', 'options': ['Linear time', 'Constant time', 'Quadratic time', 'Logarithmic time'], 'correct_answer': 0, 'subject': 'cs', 'subcategory': 'Algorithms'},
                
                # Data Structures
                {'question': 'Which data structure uses LIFO (Last In First Out)?', 'options': ['Stack', 'Queue', 'Array', 'Tree'], 'correct_answer': 0, 'subject': 'cs', 'subcategory': 'Data Structures'},
                {'question': 'What data structure is best for implementing a to-do list?', 'options': ['Queue', 'Stack', 'Graph', 'Hash Table'], 'correct_answer': 0, 'subject': 'cs', 'subcategory': 'Data Structures'},
                {'question': 'In a binary tree, how many children can each node have at most?', 'options': ['2', '1', 'Unlimited', '3'], 'correct_answer': 0, 'subject': 'cs', 'subcategory': 'Data Structures'},
                
                # Programming Basics
                {'question': 'What does CPU stand for?', 'options': ['Central Processing Unit', 'Computer Personal Unit', 'Central Program Utility', 'Core Processing Unit'], 'correct_answer': 0, 'subject': 'cs', 'subcategory': 'Programming Basics'},
                {'question': 'What does RAM stand for?', 'options': ['Random Access Memory', 'Read Access Memory', 'Rapid Application Memory', 'Remote Access Memory'], 'correct_answer': 0, 'subject': 'cs', 'subcategory': 'Programming Basics'},
                {'question': 'Which of these is a programming language?', 'options': ['Python', 'HTML', 'CSS', 'JSON'], 'correct_answer': 0, 'subject': 'cs', 'subcategory': 'Programming Basics'},
                
                # Loops & Logic
                {'question': 'Which loop always executes at least once?', 'options': ['do-while', 'for', 'while', 'foreach'], 'correct_answer': 0, 'subject': 'cs', 'subcategory': 'Loops & Logic'},
                {'question': 'What does the AND operator return when both conditions are true?', 'options': ['True', 'False', 'Null', 'Error'], 'correct_answer': 0, 'subject': 'cs', 'subcategory': 'Loops & Logic'},
                
                # Debugging
                {'question': 'What is the purpose of a breakpoint in debugging?', 'options': ['Pause execution', 'Delete code', 'Speed up code', 'Compile code'], 'correct_answer': 0, 'subject': 'cs', 'subcategory': 'Debugging'},
            ],
            'english': [
                # Grammar
                {'question': 'Identify the verb: "The cat quickly ran across the street."', 'options': ['ran', 'cat', 'quickly', 'street'], 'correct_answer': 0, 'subject': 'english', 'subcategory': 'Grammar'},
                {'question': 'What is the plural of "child"?', 'options': ['children', 'childs', 'childes', 'child'], 'correct_answer': 0, 'subject': 'english', 'subcategory': 'Grammar'},
                {'question': 'Which is a proper noun?', 'options': ['London', 'city', 'person', 'book'], 'correct_answer': 0, 'subject': 'english', 'subcategory': 'Grammar'},
                {'question': 'What type of word describes a noun?', 'options': ['Adjective', 'Verb', 'Adverb', 'Pronoun'], 'correct_answer': 0, 'subject': 'english', 'subcategory': 'Grammar'},
                
                # Vocabulary
                {'question': 'What is a synonym for "happy"?', 'options': ['Joyful', 'Sad', 'Angry', 'Tired'], 'correct_answer': 0, 'subject': 'english', 'subcategory': 'Vocabulary'},
                {'question': 'What is an antonym of "begin"?', 'options': ['end', 'start', 'continue', 'commence'], 'correct_answer': 0, 'subject': 'english', 'subcategory': 'Vocabulary'},
                {'question': 'What does "benevolent" mean?', 'options': ['Kind and generous', 'Angry and mean', 'Lazy', 'Confused'], 'correct_answer': 0, 'subject': 'english', 'subcategory': 'Vocabulary'},
                
                # Reading Comprehension
                {'question': 'What is the main purpose of a topic sentence?', 'options': ['State the main idea', 'End the paragraph', 'Add details', 'Confuse readers'], 'correct_answer': 0, 'subject': 'english', 'subcategory': 'Reading Comprehension'},
                
                # Sentence Structure
                {'question': 'What is a compound sentence?', 'options': ['Two independent clauses joined', 'One simple sentence', 'A question', 'A fragment'], 'correct_answer': 0, 'subject': 'english', 'subcategory': 'Sentence Structure'},
                
                # Writing
                {'question': 'What should a good introduction include?', 'options': ['Hook and thesis', 'Only facts', 'Conclusion', 'References'], 'correct_answer': 0, 'subject': 'english', 'subcategory': 'Writing'},
            ]
        }
    
    def _fallback_questions(self, subject, count, subcategory=None):
        """Legacy fallback function - now calls improved version"""
        questions = []
        for i in range(count):
            questions.append(self._get_single_fallback(subject, subcategory, 'medium'))
        return questions


# Test function
if __name__ == "__main__":
    print("Testing Question Generator...")
    qg = QuestionGenerator()
    
    # Test with fallback questions first
    print("\n=== Testing Fallback Questions ===")
    questions = qg._fallback_questions('math', 2)
    for i, q in enumerate(questions, 1):
        print(f"\nQ{i}: {q['question']}")
        for j, opt in enumerate(q['options']):
            print(f"  {chr(65+j)}) {opt}")
        print(f"Correct: {chr(65+q['correct_answer'])}")