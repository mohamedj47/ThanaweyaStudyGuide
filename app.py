import streamlit as st
import random
try:
    from fpdf import FPDF
    from fpdf.enums import XPos, YPos
    FPDF_AVAILABLE = True
except ImportError:
    FPDF_AVAILABLE = False
    FPDF = None
import base64
import os
import json
import google.generativeai as genai
from arabic_reshaper import reshape
from bidi.algorithm import get_display
import psycopg2
from datetime import datetime
import time

# نظام Multi-API الذكي مع Fallback تلقائي
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

# تكوين Gemini API
gemini_model = None
if GEMINI_API_KEY:
    try:
        genai.configure(api_key=GEMINI_API_KEY)
        generation_config = {
            "temperature": 0.7,
            "top_p": 0.95,
            "top_k": 40,
            "max_output_tokens": 8192,
        }
        gemini_model = genai.GenerativeModel('gemini-2.0-flash-exp', generation_config=generation_config)
    except Exception as e:
        st.warning(f"⚠️ Gemini API غير متاح: {str(e)}")
        gemini_model = None

# تكوين OpenAI API (Fallback)
openai_client = None
if OPENAI_API_KEY:
    try:
        from openai import OpenAI
        openai_client = OpenAI(api_key=OPENAI_API_KEY)
    except Exception as e:
        st.warning(f"⚠️ OpenAI API غير متاح: {str(e)}")
        openai_client = None

# دالة ذكية لتوليد المحتوى مع Fallback تلقائي
def smart_generate_content(prompt, max_retries=2):
    """
    دالة ذكية تجرب Gemini أولاً، وإذا فشل تستخدم OpenAI تلقائياً
    """
    # المحاولة 1: Gemini
    if gemini_model:
        try:
            response = gemini_model.generate_content(prompt)
            return response.text, "Gemini"
        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg or "Resource exhausted" in error_msg:
                st.info("⏳ Gemini مشغول الآن... التبديل التلقائي لـ OpenAI...")
            else:
                st.warning(f"⚠️ Gemini: {error_msg}")
    
    # المحاولة 2: OpenAI (Fallback)
    if openai_client:
        try:
            response = openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "أنت معلم متميز للصف الأول الثانوي في مصر."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=3000
            )
            return response.choices[0].message.content, "OpenAI"
        except Exception as e:
            st.error(f"❌ OpenAI: {str(e)}")
    
    # لا يوجد API متاح
    return None, None

# رسالة الحالة
if not gemini_model and not openai_client:
    st.error("❌ لم يتم إضافة أي API Key. يرجى إضافة GEMINI_API_KEY أو OPENAI_API_KEY في الأسرار.")
elif gemini_model and openai_client:
    st.success("✅ نظام Multi-API فعال! (Gemini + OpenAI كاحتياطي)")
elif gemini_model:
    st.info("ℹ️ Gemini فعال. يُفضل إضافة OPENAI_API_KEY كاحتياطي.")
elif openai_client:
    st.info("ℹ️ OpenAI فعال. يُفضل إضافة GEMINI_API_KEY (مجاني) أيضاً.")

# المواد الدراسية للصف الأول الثانوي العام - منهج مصر 2025/2026
LESSONS_DATA = {
    "اللغة العربية": [
        "النحو: الجملة الاسمية والفعلية",
        "البلاغة: التشبيه والاستعارة",
        "الأدب: العصر الجاهلي",
        "القراءة: فهم النصوص الأدبية",
        "التعبير: الكتابة الإبداعية"
    ],
    "English Language": [
        "Present Simple Tense - المضارع البسيط",
        "Present Continuous Tense - المضارع المستمر",
        "Past Simple Tense - الماضي البسيط",
        "Future Simple (will & going to) - المستقبل البسيط",
        "Present Perfect Tense - المضارع التام",
        "Conditionals (If Clauses) - الجمل الشرطية",
        "Passive Voice - المبني للمجهول",
        "Adjectives & Adverbs - الصفات والظروف",
        "Prepositions - حروف الجر",
        "Modal Verbs (can, must, should) - الأفعال الناقصة",
        "Question Formation - تكوين الأسئلة",
        "Reported Speech - الكلام المنقول",
        "Vocabulary: Academic Words - مفردات أكاديمية",
        "Reading Comprehension - فهم المقروء",
        "Writing: Essay Structure - كتابة المقال",
        "Writing: Paragraph Structure - كتابة الفقرة",
        "Literature: Short Stories - القصص القصيرة",
        "Relative Clauses (who, which, that) - جمل الوصل"
    ],
    "الرياضيات": [
        "الجبر: المعادلات والمتباينات",
        "الهندسة: المثلثات",
        "حساب المثلثات: النسب المثلثية",
        "الإحصاء: البيانات والاحتمالات",
        "الهندسة التحليلية"
    ],
    "الفيزياء": [
        "الكميات الفيزيائية والقياس",
        "الحركة في خط مستقيم",
        "الحركة في بعدين",
        "قوانين نيوتن للحركة",
        "الشغل والطاقة والقدرة"
    ],
    "الكيمياء": [
        "البنية الذرية",
        "الجدول الدوري",
        "الروابط الكيميائية",
        "المعادلات الكيميائية",
        "الكيمياء العضوية: الهيدروكربونات"
    ],
    "الأحياء": [
        "التنوع والتكيف في الكائنات الحية",
        "الخلية: التركيب والوظيفة",
        "الكيمياء الحيوية",
        "التغذية والهضم",
        "النقل في الكائنات الحية"
    ],
    "التاريخ": [
        "مصر القديمة: الحضارة الفرعونية",
        "مصر في العصر اليوناني والروماني",
        "مصر الإسلامية",
        "مصر في العصر الحديث",
        "الثورات المصرية"
    ],
    "الجغرافيا": [
        "الموقع والمساحة لمصر",
        "التضاريس في مصر",
        "المناخ والأقاليم المناخية",
        "الموارد الطبيعية",
        "السكان والنشاط الاقتصادي"
    ],
    "الفلسفة والمنطق": [
        "مدخل إلى الفلسفة",
        "الفلسفة اليونانية",
        "المنطق: مبادئ التفكير",
        "فلسفة الأخلاق",
        "الفلسفة الإسلامية"
    ],
    "علوم الحاسب": [
        "مقدمة في البرمجة",
        "هياكل البيانات الأساسية",
        "الخوارزميات",
        "قواعد البيانات",
        "تطبيقات الويب"
    ]
}

@st.cache_data(ttl=3600, show_spinner="جاري تحميل الملخص...")
def generate_summary(subject, lesson):
    """
    توليد ملخص للدرس باستخدام النظام الذكي Multi-API
    """
    if not gemini_model and not openai_client:
        return "⚠️ يرجى إضافة GEMINI_API_KEY (مجاني) أو OPENAI_API_KEY في الأسرار"
    
    try:
        is_english = (subject == "English Language")
        
        if is_english:
            prompt = f"""أنت معلم إنجليزي متميز للصف الأول الثانوي في مصر. اشرح "{lesson}" بأسلوب ذكي وبسيط.

اكتب شرحاً منظماً يحتوي على:

**📌 القاعدة ببساطة:**
[اشرح ببساطة شديدة]

**🧠 التفاصيل:**
- متى نستخدمها؟
- تركيب الجملة: Subject + Verb + ...
- الكلمات المفتاحية مع النطق بالعربي

**📖 أمثلة (7 جمل مع الترجمة والنطق):**
1. من الحياة اليومية
2. عن المدرسة
3. عن الطعام المصري
4. مع سؤال
5. مع نفي
6. من الامتحانات
7. للتطبيق

**⚠️ أخطاء شائعة (3 أخطاء):**
❌ الخطأ → ✅ الصواب + السبب

**🎯 حيل الحفظ:**
- 3 طرق ذكية سريعة

**🏆 الفرق مع قواعد مشابهة:**
[مقارنة سريعة]

الطول: 500-650 كلمة | استخدم emojis"""
        else:
            prompt = f"""أنت معلم متميز جداً للصف الأول الثانوي في مصر.
هدفك هو تحويل الطالب الضعيف إلى متفوق من خلال شرح مفصل وواضح جداً.

اكتب ملخصاً شاملاً لدرس "{lesson}" في مادة "{subject}" يحتوي على:

1. **المفهوم الأساسي**: اشرح الدرس بأبسط طريقة ممكنة كأنك تشرح لطالب يدرس الدرس لأول مرة
2. **الشرح المفصل**: اشرح كل نقطة بالتفصيل مع أمثلة واقعية
3. **القوانين والتعريفات**: اكتب كل قانون أو تعريف مهم بوضوح
4. **أمثلة محلولة**: على الأقل 3-5 أمثلة محلولة خطوة بخطوة
5. **نصائح للحفظ والفهم**: طرق سهلة لتذكر المعلومات
6. **الأخطاء الشائعة**: ما هي الأخطاء التي يقع فيها الطلاب وكيف نتجنبها
7. **ربط بالحياة**: كيف نستخدم هذا الدرس في حياتنا اليومية

مواصفات الملخص:
- لغة بسيطة جداً مناسبة للطالب الضعيف
- شرح تفصيلي لكل فكرة
- أمثلة كثيرة ومتنوعة
- منظم بعناوين وأقسام واضحة
- بطول 500-700 كلمة

الملخص:"""
        
        result, api_used = smart_generate_content(prompt)
        if result:
            if api_used:
                st.caption(f"🤖 تم التوليد باستخدام: {api_used}")
            return result
        return "❌ عذراً، لا يمكن توليد المحتوى الآن. يرجى إضافة API key"
    
    except Exception as e:
        return f"حدث خطأ في توليد الملخص: {str(e)}"

@st.cache_data(ttl=3600, show_spinner="جاري توليد الأسئلة...")
def generate_questions(subject, lesson):
    """
    توليد أسئلة متعددة الخيارات باستخدام النظام الذكي Multi-API
    """
    if not gemini_model and not openai_client:
        demo_questions = []
        for i in range(10):
            demo_questions.append({
                "question": f"سؤال تجريبي {i+1} عن {lesson} في {subject}؟",
                "options": ["الخيار أ", "الخيار ب", "الخيار ج", "الخيار د"],
                "answer": random.choice(["الخيار أ", "الخيار ب", "الخيار ج", "الخيار د"]),
                "explanation": f"هذا تفسير تجريبي للسؤال {i+1}. يرجى إضافة GEMINI_API_KEY أو OPENAI_API_KEY"
            })
        return demo_questions
    
    try:
        is_english = (subject == "English Language")
        
        if is_english:
            prompt = f"""أنشئ 10 أسئلة إنجليزي متدرجة لدرس "{lesson}" للطلاب المصريين:

التوزيع: أسئلة 1-3 سهلة، 4-7 متوسطة، 8-10 صعبة

كل سؤال:
- السؤال بالعربي (إذا فيه إنجليزي: اكتب النطق بالعربي)
- 4 خيارات منطقية
- التفسير يحتوي على:
  ✅ لماذا صحيحة (شرح القاعدة)
  ❌ لماذا الأخرى خاطئة
  📖 مثال إضافي مع الترجمة
  🎯 نصيحة ذكية للحفظ
  🗣️ النطق (إن وجد)

أنواع متنوعة: تصريف، زمن، أخطاء، حروف جر، تحويل جمل

JSON فقط:
{{
  "questions": [
    {{
      "question": "السؤال",
      "options": ["أ", "ب", "ج", "د"],
      "answer": "الصحيح",
      "explanation": "✅ السبب ❌ الأخطاء 📖 مثال 🎯 نصيحة 🗣️ نطق"
    }}
  ]
}}"""
        else:
            prompt = f"""أنت معلم متميز جداً للصف الأول الثانوي في مصر.
هدفك مساعدة الطالب الضعيف ليصبح متفوقاً من خلال أسئلة متدرجة وشرح ممتاز.

قم بإنشاء 10 أسئلة اختيار من متعدد لدرس "{lesson}" في مادة "{subject}" مرتبة كالتالي:
- الأسئلة 1-3: سهلة جداً (لبناء الثقة)
- الأسئلة 4-7: متوسطة (لتطوير المهارات)
- الأسئلة 8-10: صعبة (للتفوق)

لكل سؤال:
1. **السؤال**: واضح ومباشر
2. **4 خيارات**: متنوعة ومنطقية
3. **الإجابة الصحيحة**: محددة بوضوح
4. **التفسير المفصل** يجب أن يحتوي على:
   - خطوات الحل بالتفصيل (لو سؤال حسابي)
   - شرح المفهوم أو القاعدة المستخدمة
   - لماذا هذه الإجابة صحيحة
   - لماذا الإجابات الأخرى خاطئة
   - مثال إضافي مشابه
   - نصيحة لتجنب الخطأ في المستقبل

مواصفات:
- أسئلة متنوعة تغطي كل جوانب الدرس
- التفسيرات طويلة ومفصلة جداً (5-8 أسطر لكل سؤال)
- لغة بسيطة مناسبة للطالب الضعيف

أرجع النتيجة بتنسيق JSON فقط:
{{
  "questions": [
    {{
      "question": "نص السؤال",
      "options": ["الخيار أ", "الخيار ب", "الخيار ج", "الخيار د"],
      "answer": "الخيار الصحيح",
      "explanation": "تفسير مفصل جداً مع خطوات الحل والشرح والأمثلة والنصائح"
    }}
  ]
}}"""
        
        result_text, api_used = smart_generate_content(prompt)
        if not result_text:
            return []
        
        if api_used:
            st.caption(f"🤖 تم التوليد باستخدام: {api_used}")
        
        response_text = result_text.strip()
        
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        result = json.loads(response_text)
        return result.get("questions", [])
    
    except Exception as e:
        st.error(f"حدث خطأ في توليد الأسئلة: {str(e)}")
        return []

def load_past_exams():
    """
    تحميل نماذج امتحانات السنوات السابقة من ملف JSON
    """
    try:
        with open('data/past_exams/past_exams_data.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        st.error(f"خطأ في تحميل نماذج الامتحانات: {str(e)}")
        return {}

def create_pdf(subject, lesson, summary, questions, output_filename="study_material.pdf"):
    """
    إنشاء ملف PDF مع دعم اللغة العربية باستخدام fpdf2
    """
    try:
        pdf = FPDF()
        pdf.add_page()
        
        # استخدام خط يدعم Unicode
        pdf.add_font("DejaVu", "", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
        pdf.add_font("DejaVu", "B", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
        pdf.add_font("DejaVu", "I", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf")
        
        # العنوان
        pdf.set_font("DejaVu", 'B', 16)
        title_text = f"{subject}: {lesson}"
        
        # معالجة النص العربي للعنوان
        if any(char in title_text for char in 'ابتثجحخدذرزسشصضطظعغفقكلمنهوي'):
            reshaped_title = reshape(title_text)
            display_title = get_display(reshaped_title)
            pdf.cell(0, 10, display_title, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
        else:
            pdf.cell(0, 10, title_text, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
        
        pdf.ln(5)
        
        # الملخص
        pdf.set_font("DejaVu", 'B', 14)
        summary_header = "الملخص:"
        reshaped_header = reshape(summary_header)
        display_header = get_display(reshaped_header)
        pdf.cell(0, 10, display_header, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        
        pdf.set_font("DejaVu", "", 11)
        
        # معالجة النص العربي في الملخص
        summary_lines = summary.split('\n')
        for line in summary_lines:
            if line.strip():
                if any(char in line for char in 'ابتثجحخدذرزسشصضطظعغفقكلمنهوي'):
                    reshaped_text = reshape(line)
                    display_text = get_display(reshaped_text)
                    pdf.multi_cell(0, 8, display_text)
                else:
                    pdf.multi_cell(0, 8, line)
        
        pdf.ln(5)
        
        # الأسئلة
        pdf.set_font("DejaVu", 'B', 14)
        questions_header = "الأسئلة:"
        reshaped_qheader = reshape(questions_header)
        display_qheader = get_display(reshaped_qheader)
        pdf.cell(0, 10, display_qheader, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        
        pdf.set_font("DejaVu", "", 11)
        
        for i, q in enumerate(questions):
            pdf.ln(2)
            question_text = f"{q['question']} :{i+1}س"
            
            if any(char in question_text for char in 'ابتثجحخدذرزسشصضطظعغفقكلمنهوي'):
                reshaped_q = reshape(question_text)
                display_q = get_display(reshaped_q)
                pdf.multi_cell(0, 8, display_q)
            else:
                pdf.multi_cell(0, 8, question_text)
            
            pdf.ln(1)
            
            for option in q['options']:
                option_text = f"{option} -"
                if any(char in option_text for char in 'ابتثجحخدذرزسشصضطظعغفقكلمنهوي'):
                    reshaped_opt = reshape(option_text)
                    display_opt = get_display(reshaped_opt)
                    pdf.cell(0, 7, display_opt, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                else:
                    pdf.cell(0, 7, option_text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            
            pdf.set_font("DejaVu", 'I', 10)
            answer_text = f"{q['answer']} :الإجابة الصحيحة"
            
            if any(char in answer_text for char in 'ابتثجحخدذرزسشصضطظعغفقكلمنهوي'):
                reshaped_ans = reshape(answer_text)
                display_ans = get_display(reshaped_ans)
                pdf.cell(0, 7, display_ans, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            else:
                pdf.cell(0, 7, answer_text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            
            explanation_text = q.get('explanation', 'لا يوجد تفسير')
            if any(char in explanation_text for char in 'ابتثجحخدذرزسشصضطظعغفقكلمنهوي'):
                reshaped_exp = reshape(explanation_text)
                display_exp = get_display(reshaped_exp)
                pdf.multi_cell(0, 7, display_exp)
            else:
                pdf.multi_cell(0, 7, explanation_text)
            
            pdf.set_font("DejaVu", "", 11)
        
        # حفظ الملف
        pdf.output(output_filename)
        return output_filename
    except Exception as e:
        st.error(f"خطأ في إنشاء ملف PDF: {str(e)}")
        return None

# Database helper functions
def get_db_connection():
    """إنشاء اتصال بقاعدة البيانات"""
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        return conn
    except Exception as e:
        st.error(f"خطأ في الاتصال بقاعدة البيانات: {str(e)}")
        return None

def create_study_room(room_name, subject, max_students=10):
    """إنشاء غرفة دراسة جديدة"""
    conn = get_db_connection()
    if not conn:
        return None
    
    try:
        cur = conn.cursor()
        room_code = ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', k=6))
        cur.execute(
            "INSERT INTO study_rooms (room_name, room_code, subject, max_students) VALUES (%s, %s, %s, %s) RETURNING room_code",
            (room_name, room_code, subject, max_students)
        )
        result = cur.fetchone()[0]
        conn.commit()
        cur.close()
        conn.close()
        return result
    except Exception as e:
        st.error(f"خطأ في إنشاء الغرفة: {str(e)}")
        return None

def join_room(room_code, student_name):
    """الانضمام لغرفة دراسة"""
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM room_participants WHERE room_code = %s", (room_code,))
        current_count = cur.fetchone()[0]
        
        cur.execute("SELECT max_students FROM study_rooms WHERE room_code = %s", (room_code,))
        result = cur.fetchone()
        if not result:
            st.error("كود الغرفة غير صحيح")
            return False
        
        max_students = result[0]
        if current_count >= max_students:
            st.error("الغرفة ممتلئة")
            return False
        
        cur.execute(
            "INSERT INTO room_participants (room_code, student_name) VALUES (%s, %s)",
            (room_code, student_name)
        )
        conn.commit()
        cur.close()
        conn.close()
        return True
    except Exception as e:
        st.error(f"خطأ في الانضمام للغرفة: {str(e)}")
        return False

def get_room_info(room_code):
    """الحصول على معلومات الغرفة"""
    conn = get_db_connection()
    if not conn:
        return None
    
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT room_name, subject, max_students FROM study_rooms WHERE room_code = %s",
            (room_code,)
        )
        result = cur.fetchone()
        cur.close()
        conn.close()
        return result
    except Exception as e:
        st.error(f"خطأ في الحصول على معلومات الغرفة: {str(e)}")
        return None

def get_room_participants(room_code):
    """الحصول على المشاركين في الغرفة"""
    conn = get_db_connection()
    if not conn:
        return []
    
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT student_name, joined_at FROM room_participants WHERE room_code = %s ORDER BY joined_at",
            (room_code,)
        )
        results = cur.fetchall()
        cur.close()
        conn.close()
        return results
    except Exception as e:
        st.error(f"خطأ في الحصول على المشاركين: {str(e)}")
        return []

def share_question_to_room(room_code, shared_by, question, options, correct_answer, explanation):
    """مشاركة سؤال في الغرفة"""
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO shared_questions (room_code, shared_by, question, options, correct_answer, explanation) VALUES (%s, %s, %s, %s, %s, %s)",
            (room_code, shared_by, question, options, correct_answer, explanation)
        )
        conn.commit()
        cur.close()
        conn.close()
        return True
    except Exception as e:
        st.error(f"خطأ في مشاركة السؤال: {str(e)}")
        return False

def get_shared_questions(room_code):
    """الحصول على الأسئلة المشتركة في الغرفة"""
    conn = get_db_connection()
    if not conn:
        return []
    
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT shared_by, question, options, correct_answer, explanation, created_at FROM shared_questions WHERE room_code = %s ORDER BY created_at DESC",
            (room_code,)
        )
        results = cur.fetchall()
        cur.close()
        conn.close()
        return results
    except Exception as e:
        st.error(f"خطأ في الحصول على الأسئلة: {str(e)}")
        return []

# إعداد صفحة Streamlit
st.set_page_config(
    page_title="تطبيق المواد الدراسية - الصف الأول الثانوي",
    page_icon="📚",
    layout="wide"
)

# شريط جانبي للتنقل
st.sidebar.title("📚 التنقل")
page = st.sidebar.radio("اذهب إلى", [
    "الصفحة الرئيسية", 
    "وضع المراجعة العشوائية",
    "📝 نماذج امتحانات سنوات سابقة",
    "🎴 البطاقات التعليمية",
    "⏱️ امتحان محدد بوقت",
    "🔄 مراجعة سريعة",
    "👥 مذاكرة جماعية",
    "📊 تقدمك الدراسي"
])

# تهيئة متغيرات الجلسة
if 'page' not in st.session_state:
    st.session_state['page'] = 'Home'
if 'selected_subject' not in st.session_state:
    st.session_state['selected_subject'] = None
if 'selected_lesson' not in st.session_state:
    st.session_state['selected_lesson'] = None
if 'questions' not in st.session_state:
    st.session_state['questions'] = []
if 'show_answers' not in st.session_state:
    st.session_state['show_answers'] = False
if 'user_answers' not in st.session_state:
    st.session_state['user_answers'] = {}
if 'show_feedback' not in st.session_state:
    st.session_state['show_feedback'] = False
if 'revision_subject' not in st.session_state:
    st.session_state['revision_subject'] = None
if 'revision_lesson' not in st.session_state:
    st.session_state['revision_lesson'] = None
if 'current_summary' not in st.session_state:
    st.session_state['current_summary'] = ''
if 'study_progress' not in st.session_state:
    st.session_state['study_progress'] = {}
if 'exam_start_time' not in st.session_state:
    st.session_state['exam_start_time'] = None
if 'exam_duration' not in st.session_state:
    st.session_state['exam_duration'] = 60
if 'flashcard_index' not in st.session_state:
    st.session_state['flashcard_index'] = 0
if 'flashcards' not in st.session_state:
    st.session_state['flashcards'] = []
if 'wrong_answers' not in st.session_state:
    st.session_state['wrong_answers'] = []

# الصفحة الرئيسية
if page == "الصفحة الرئيسية":
    st.title("📚 تطبيق المواد الدراسية للصف الأول الثانوي")
    st.markdown("### مرحباً بك في تطبيق المواد الدراسية الشامل! 👋")
    st.markdown("اختر مادة دراسية من الأسفل للبدء في التعلم")
    
    if not gemini_model:
        st.warning("⚠️ لم يتم تكوين مفتاح Google Gemini API المجاني. يمكنك استخدام التطبيق ولكن سيتم عرض محتوى تجريبي فقط. احصل على مفتاح مجاني من https://makersuite.google.com/app/apikey")
    
    st.header("📖 المواد الدراسية المتاحة")
    
    # عرض المواد في شبكة
    cols = st.columns(3)
    subject_list = list(LESSONS_DATA.keys())
    
    for i, subject in enumerate(subject_list):
        with cols[i % 3]:
            with st.container():
                if st.button(f"📘 {subject}", key=f"subject_button_{subject}", use_container_width=True):
                    st.session_state['selected_subject'] = subject
                    st.session_state['page'] = 'Subject'
                    st.session_state['selected_lesson'] = None
                    st.session_state['questions'] = []
                    st.session_state['user_answers'] = {}
                    st.session_state['show_feedback'] = False
                    st.rerun()
                st.markdown("---")

elif page == "وضع المراجعة العشوائية":
    st.title("🎲 وضع المراجعة العشوائية")
    st.markdown("### اختبر معلوماتك بأسئلة عشوائية من جميع المواد!")
    
    if st.button("🎯 توليد أسئلة عشوائية", use_container_width=True, type="primary"):
        random_subject = random.choice(list(LESSONS_DATA.keys()))
        random_lesson = random.choice(LESSONS_DATA[random_subject])
        
        st.session_state['revision_subject'] = random_subject
        st.session_state['revision_lesson'] = random_lesson
        
        with st.spinner('جاري توليد الأسئلة...'):
            st.session_state['questions'] = generate_questions(random_subject, random_lesson)
        
        st.session_state['user_answers'] = {}
        st.session_state['show_feedback'] = False
        st.session_state['show_answers'] = False
        st.rerun()
    
    if st.session_state['questions']:
        st.subheader(f"📚 الأسئلة من: **{st.session_state['revision_subject']}** - **{st.session_state['revision_lesson']}**")
        
        with st.form(key='revision_questions_form'):
            user_answers = {}
            
            for i, q in enumerate(st.session_state['questions']):
                st.markdown(f"#### السؤال {i+1}")
                st.markdown(f"**{q['question']}**")
                options = q['options']
                user_answers[f"q{i+1}"] = st.radio(
                    "اختر إجابتك:",
                    options,
                    key=f"revision_q{i+1}_radio",
                    label_visibility="collapsed"
                )
                st.markdown("---")
            
            submit_button = st.form_submit_button(label='✅ إرسال الإجابات', use_container_width=True, type="primary")
        
        if submit_button:
            st.session_state['user_answers'] = user_answers
            st.session_state['show_feedback'] = True
            st.rerun()
        
        if st.session_state['show_feedback']:
            st.subheader("📊 نتائج الإجابات")
            correct_count = 0
            
            for i, q in enumerate(st.session_state['questions']):
                question_key = f"q{i+1}"
                user_answer = st.session_state['user_answers'].get(question_key)
                correct_answer = q['answer']
                
                st.markdown(f"#### السؤال {i+1}: {q['question']}")
                st.write(f"**إجابتك:** {user_answer}")
                
                if user_answer == correct_answer:
                    st.success("✅ إجابة صحيحة!")
                    correct_count += 1
                else:
                    st.error(f"❌ إجابة خاطئة. الإجابة الصحيحة: **{correct_answer}**")
                    st.info(f"💡 التفسير: {q.get('explanation', 'لا يوجد تفسير')}")
                
                st.markdown("---")
            
            score_percentage = (correct_count / len(st.session_state['questions'])) * 100
            st.subheader(f"🎯 نتيجتك النهائية: **{correct_count}/{len(st.session_state['questions'])}** ({score_percentage:.1f}%)")
            
            if score_percentage >= 80:
                st.balloons()
                st.success("🌟 ممتاز! أداء رائع!")
            elif score_percentage >= 60:
                st.success("👍 جيد جداً! استمر في التحسن!")
            else:
                st.info("💪 حاول مرة أخرى! المراجعة تؤدي إلى التحسن!")
        
        if st.session_state['questions']:
            st.markdown("---")
            pdf_filename = "revision_material.pdf"
            revision_summary = generate_summary(
                st.session_state['revision_subject'],
                st.session_state['revision_lesson']
            )
            
            create_pdf(
                st.session_state['revision_subject'],
                st.session_state['revision_lesson'],
                revision_summary,
                st.session_state['questions'],
                pdf_filename
            )
            
            with open(pdf_filename, "rb") as pdf_file:
                pdf_bytes = pdf_file.read()
                st.download_button(
                    label="📥 تحميل المادة الدراسية بصيغة PDF",
                    data=pdf_bytes,
                    file_name=pdf_filename,
                    mime="application/pdf",
                    use_container_width=True,
                    type="secondary"
                )

elif page == "📝 نماذج امتحانات سنوات سابقة":
    st.title("📝 نماذج امتحانات سنوات سابقة")
    st.markdown("### اختبر نفسك بأسئلة امتحانات حقيقية من السنوات السابقة!")
    
    past_exams = load_past_exams()
    
    if not past_exams:
        st.error("⚠️ لم يتم العثور على نماذج امتحانات. يرجى التأكد من وجود ملف البيانات.")
    else:
        st.info("📚 هنا ستجد أسئلة امتحانات حقيقية من سنوات سابقة لجميع المواد")
        
        col1, col2 = st.columns(2)
        
        with col1:
            selected_subject_past = st.selectbox(
                "اختر المادة:",
                list(past_exams.keys()),
                key="past_exam_subject"
            )
        
        if selected_subject_past and selected_subject_past in past_exams:
            subject_exams = past_exams[selected_subject_past]
            
            if subject_exams:
                with col2:
                    exam_options = [f"{exam['year']} - {exam['term']}" for exam in subject_exams]
                    selected_exam_index = st.selectbox(
                        "اختر السنة والفصل الدراسي:",
                        range(len(exam_options)),
                        format_func=lambda x: exam_options[x],
                        key="past_exam_year"
                    )
                
                selected_exam = subject_exams[selected_exam_index]
                
                st.markdown("---")
                st.header(f"📋 امتحان {selected_subject_past} - {selected_exam['year']}")
                st.subheader(f"🗓️ {selected_exam['term']}")
                
                st.info(f"📊 عدد الأسئلة: {len(selected_exam['questions'])} سؤال")
                
                col_mode1, col_mode2 = st.columns(2)
                
                with col_mode1:
                    study_mode = st.button("📖 وضع الدراسة (مع الإجابات)", use_container_width=True, type="secondary")
                
                with col_mode2:
                    exam_mode = st.button("✍️ وضع الامتحان (بدون إجابات)", use_container_width=True, type="primary")
                
                if study_mode:
                    st.session_state['past_exam_mode'] = 'study'
                    st.session_state['past_exam_questions'] = selected_exam['questions']
                    st.session_state['past_exam_answers'] = {}
                    st.session_state['show_past_exam_feedback'] = False
                    st.rerun()
                
                if exam_mode:
                    st.session_state['past_exam_mode'] = 'exam'
                    st.session_state['past_exam_questions'] = selected_exam['questions']
                    st.session_state['past_exam_answers'] = {}
                    st.session_state['show_past_exam_feedback'] = False
                    st.rerun()
                
                if 'past_exam_questions' in st.session_state and st.session_state.get('past_exam_questions'):
                    
                    if st.session_state.get('past_exam_mode') == 'study':
                        st.markdown("---")
                        st.subheader("📖 وضع الدراسة - الأسئلة مع الإجابات والتفسيرات")
                        
                        for i, q in enumerate(st.session_state['past_exam_questions']):
                            with st.expander(f"السؤال {i+1}: {q['question']}", expanded=False):
                                st.markdown(f"**السؤال:** {q['question']}")
                                st.markdown("**الخيارات:**")
                                for option in q['options']:
                                    if option == q['answer']:
                                        st.success(f"✅ {option} (الإجابة الصحيحة)")
                                    else:
                                        st.write(f"• {option}")
                                
                                st.info(f"💡 **التفسير:** {q.get('explanation', 'لا يوجد تفسير')}")
                                st.markdown("---")
                        
                        if st.button("🔄 اختر امتحان آخر", key="reset_past_exam_study"):
                            if 'past_exam_questions' in st.session_state:
                                del st.session_state['past_exam_questions']
                            if 'past_exam_mode' in st.session_state:
                                del st.session_state['past_exam_mode']
                            st.rerun()
                    
                    elif st.session_state.get('past_exam_mode') == 'exam':
                        st.markdown("---")
                        st.subheader("✍️ وضع الامتحان - اختبر نفسك!")
                        
                        if not st.session_state.get('show_past_exam_feedback'):
                            with st.form(key='past_exam_form'):
                                user_answers = {}
                                
                                for i, q in enumerate(st.session_state['past_exam_questions']):
                                    st.markdown(f"#### السؤال {i+1}")
                                    st.markdown(f"**{q['question']}**")
                                    options = q['options']
                                    user_answers[f"q{i+1}"] = st.radio(
                                        "اختر إجابتك:",
                                        options,
                                        key=f"past_exam_q{i+1}_radio",
                                        label_visibility="collapsed"
                                    )
                                    st.markdown("---")
                                
                                submit_button = st.form_submit_button(label='✅ إرسال الإجابات', use_container_width=True, type="primary")
                            
                            if submit_button:
                                st.session_state['past_exam_answers'] = user_answers
                                st.session_state['show_past_exam_feedback'] = True
                                st.rerun()
                        
                        if st.session_state.get('show_past_exam_feedback'):
                            st.subheader("📊 نتائج الامتحان")
                            correct_count = 0
                            
                            for i, q in enumerate(st.session_state['past_exam_questions']):
                                question_key = f"q{i+1}"
                                user_answer = st.session_state['past_exam_answers'].get(question_key)
                                correct_answer = q['answer']
                                
                                st.markdown(f"#### السؤال {i+1}: {q['question']}")
                                st.write(f"**إجابتك:** {user_answer}")
                                
                                if user_answer == correct_answer:
                                    st.success("✅ إجابة صحيحة!")
                                    correct_count += 1
                                else:
                                    st.error(f"❌ إجابة خاطئة. الإجابة الصحيحة: **{correct_answer}**")
                                    st.info(f"💡 التفسير: {q.get('explanation', 'لا يوجد تفسير')}")
                                
                                st.markdown("---")
                            
                            score_percentage = (correct_count / len(st.session_state['past_exam_questions'])) * 100
                            st.subheader(f"🎯 نتيجتك النهائية: **{correct_count}/{len(st.session_state['past_exam_questions'])}** ({score_percentage:.1f}%)")
                            
                            if score_percentage >= 80:
                                st.balloons()
                                st.success("🌟 ممتاز جداً! أنت مستعد للامتحان!")
                            elif score_percentage >= 60:
                                st.success("👍 جيد جداً! مع مزيد من المراجعة ستكون رائعاً!")
                            elif score_percentage >= 40:
                                st.info("💪 جيد! راجع الأسئلة الخاطئة وحاول مرة أخرى!")
                            else:
                                st.warning("📖 يحتاج إلى مزيد من المذاكرة. راجع المادة جيداً!")
                            
                            if st.button("🔄 إعادة الامتحان", key="retry_past_exam"):
                                st.session_state['past_exam_answers'] = {}
                                st.session_state['show_past_exam_feedback'] = False
                                st.rerun()
                            
                            if st.button("📚 اختر امتحان آخر", key="reset_past_exam"):
                                if 'past_exam_questions' in st.session_state:
                                    del st.session_state['past_exam_questions']
                                if 'past_exam_mode' in st.session_state:
                                    del st.session_state['past_exam_mode']
                                if 'past_exam_answers' in st.session_state:
                                    del st.session_state['past_exam_answers']
                                if 'show_past_exam_feedback' in st.session_state:
                                    del st.session_state['show_past_exam_feedback']
                                st.rerun()

# صفحة المادة
if st.session_state['page'] == 'Subject' and st.session_state['selected_subject'] and page == "الصفحة الرئيسية":
    selected_subject = st.session_state['selected_subject']
    st.title(f"📖 {selected_subject}")
    
    lessons = LESSONS_DATA.get(selected_subject, [])
    
    if lessons:
        selected_lesson = st.selectbox(
            "اختر درساً:",
            lessons,
            index=lessons.index(st.session_state['selected_lesson']) if st.session_state['selected_lesson'] in lessons else 0
        )
        
        st.session_state['selected_lesson'] = selected_lesson
        
        if selected_lesson:
            st.header(f"📝 الدرس: {selected_lesson}")
            
            st.subheader("📋 ملخص الدرس")
            
            with st.spinner('جاري توليد الملخص...'):
                summary = generate_summary(selected_subject, selected_lesson)
                st.session_state['current_summary'] = summary
            
            st.markdown(summary)
            
            st.markdown("---")
            
            if st.button("📝 توليد أسئلة تدريبية", use_container_width=True, type="primary"):
                with st.spinner('جاري توليد الأسئلة...'):
                    st.session_state['questions'] = generate_questions(selected_subject, selected_lesson)
                
                st.session_state['user_answers'] = {}
                st.session_state['show_feedback'] = False
                st.session_state['show_answers'] = False
                st.rerun()
            
            if st.session_state['questions']:
                st.subheader("❓ أسئلة تدريبية")
                
                with st.form(key='subject_questions_form'):
                    user_answers = {}
                    
                    for i, q in enumerate(st.session_state['questions']):
                        st.markdown(f"#### السؤال {i+1}")
                        st.markdown(f"**{q['question']}**")
                        options = q['options']
                        user_answers[f"q{i+1}"] = st.radio(
                            "اختر إجابتك:",
                            options,
                            key=f"subject_q{i+1}_radio",
                            label_visibility="collapsed"
                        )
                        st.markdown("---")
                    
                    submit_button = st.form_submit_button(label='✅ إرسال الإجابات', use_container_width=True, type="primary")
                
                if submit_button:
                    st.session_state['user_answers'] = user_answers
                    st.session_state['show_feedback'] = True
                    st.rerun()
                
                if st.session_state['show_feedback']:
                    st.subheader("📊 نتائج الإجابات")
                    correct_count = 0
                    
                    for i, q in enumerate(st.session_state['questions']):
                        question_key = f"q{i+1}"
                        user_answer = st.session_state['user_answers'].get(question_key)
                        correct_answer = q['answer']
                        
                        st.markdown(f"#### السؤال {i+1}: {q['question']}")
                        st.write(f"**إجابتك:** {user_answer}")
                        
                        if user_answer == correct_answer:
                            st.success("✅ إجابة صحيحة!")
                            correct_count += 1
                        else:
                            st.error(f"❌ إجابة خاطئة. الإجابة الصحيحة: **{correct_answer}**")
                            st.info(f"💡 التفسير: {q.get('explanation', 'لا يوجد تفسير')}")
                            st.session_state['wrong_answers'].append({
                                'subject': selected_subject,
                                'lesson': selected_lesson,
                                'question': q['question'],
                                'options': q['options'],
                                'your_answer': user_answer,
                                'correct_answer': correct_answer,
                                'explanation': q.get('explanation', 'لا يوجد تفسير')
                            })
                        
                        st.markdown("---")
                    
                    score_percentage = (correct_count / len(st.session_state['questions'])) * 100
                    st.subheader(f"🎯 نتيجتك النهائية: **{correct_count}/{len(st.session_state['questions'])}** ({score_percentage:.1f}%)")
                    
                    if score_percentage >= 80:
                        st.balloons()
                        st.success("🌟 ممتاز! أداء رائع!")
                    elif score_percentage >= 60:
                        st.success("👍 جيد جداً! استمر في التحسن!")
                    else:
                        st.info("💪 حاول مرة أخرى! المراجعة تؤدي إلى التحسن!")
                
                if FPDF_AVAILABLE and (st.session_state['questions'] or 'current_summary' in st.session_state):
                    st.markdown("---")
                    pdf_filename = f"{selected_subject}_{selected_lesson}_study_material.pdf".replace(" ", "_").replace(":", "_")
                    current_summary = st.session_state.get('current_summary', '')
                    
                    create_pdf(selected_subject, selected_lesson, current_summary, st.session_state['questions'], pdf_filename)
                    
                    if os.path.exists(pdf_filename):
                        with open(pdf_filename, "rb") as pdf_file:
                            pdf_bytes = pdf_file.read()
                            st.download_button(
                                label="📥 تحميل المادة الدراسية بصيغة PDF",
                                data=pdf_bytes,
                                file_name=pdf_filename,
                                mime="application/pdf",
                                use_container_width=True,
                                type="secondary"
                            )
    else:
        st.write("لا توجد دروس متاحة لهذه المادة.")

# صفحة نماذج امتحانات السنوات السابقة
elif page == "📝 نماذج امتحانات سنوات سابقة":
    st.title("📝 نماذج امتحانات السنوات السابقة")
    st.markdown("### احصل على نماذج امتحانات حقيقية من السنوات السابقة!")
    
    selected_exam_subject = st.selectbox("اختر المادة:", list(LESSONS_DATA.keys()))
    exam_year = st.selectbox("اختر السنة:", ["2024", "2023", "2022", "2021", "2020"])
    exam_term = st.radio("اختر الفصل الدراسي:", ["الترم الأول", "الترم الثاني"])
    
    if st.button("🎯 توليد نموذج الامتحان", use_container_width=True, type="primary"):
        with st.spinner("جاري توليد نموذج امتحان السنوات السابقة..."):
            if gemini_model:
                try:
                    is_english_exam = (selected_exam_subject == "English Language")
                    
                    if is_english_exam:
                        prompt = f"""أنت خبير في وضع امتحانات اللغة الإنجليزية للثانوية العامة في مصر.
قم بإنشاء نموذج امتحان واقعي جداً لمادة {selected_exam_subject} - {exam_term} - سنة {exam_year}.

الامتحان يجب أن يحتوي على 20 سؤال مرتبة كالتالي:
- الأسئلة 1-6: سهلة (Grammar أساسي، Vocabulary بسيط)
- الأسئلة 7-14: متوسطة (Reading comprehension، تطبيقات القواعد)
- الأسئلة 15-20: صعبة (تحليل نصوص، قواعد متقدمة)

لكل سؤال:
1. السؤال بالعربي (أو إنجليزي مع شرح عربي)
2. 4 خيارات منطقية
3. الإجابة الصحيحة
4. تفسير مفصل جداً يشمل:
   - شرح القاعدة المستخدمة
   - لماذا هذا الخيار صحيح
   - لماذا الخيارات الأخرى خاطئة
   - مثال إضافي
   - نصيحة للحفظ

أرجع النتيجة بتنسيق JSON فقط:
{{
  "questions": [
    {{
      "question": "نص السؤال",
      "options": ["الخيار أ", "الخيار ب", "الخيار ج", "الخيار د"],
      "answer": "الخيار الصحيح",
      "explanation": "تفسير مفصل جداً مع شرح القاعدة وأمثلة"
    }}
  ]
}}"""
                    else:
                        prompt = f"""أنت خبير في وضع امتحانات الثانوية العامة في مصر.
قم بإنشاء نموذج امتحان واقعي جداً لمادة {selected_exam_subject} - {exam_term} - سنة {exam_year}.

الامتحان يجب أن يحتوي على 20 سؤال مرتبة كالتالي:
- الأسئلة 1-6: سهلة (مفاهيم أساسية)
- الأسئلة 7-14: متوسطة (تطبيقات ومسائل)
- الأسئلة 15-20: صعبة (تحليل وتفكير نقدي)

لكل سؤال:
1. السؤال واضح ومباشر
2. 4 خيارات منطقية
3. الإجابة الصحيحة
4. تفسير مفصل جداً يشمل:
   - خطوات الحل التفصيلية (للمسائل الحسابية)
   - شرح المفهوم أو القانون
   - لماذا هذا الخيار صحيح
   - لماذا الخيارات الأخرى خاطئة
   - مثال إضافي مشابه
   - نصائح لتجنب الأخطاء الشائعة

يجب أن يغطي الامتحان جميع أجزاء المنهج ويكون بمستوى امتحانات الثانوية الفعلية.

أرجع النتيجة بتنسيق JSON فقط:
{{
  "questions": [
    {{
      "question": "نص السؤال",
      "options": ["الخيار أ", "الخيار ب", "الخيار ج", "الخيار د"],
      "answer": "الخيار الصحيح",
      "explanation": "تفسير مفصل جداً مع خطوات الحل والشرح والأمثلة"
    }}
  ]
}}"""
                    
                    response = gemini_model.generate_content(prompt)
                    response_text = response.text.strip()
                    
                    if response_text.startswith("```json"):
                        response_text = response_text[7:]
                    if response_text.endswith("```"):
                        response_text = response_text[:-3]
                    response_text = response_text.strip()
                    
                    result = json.loads(response_text)
                    exam_questions = result.get("questions", [])
                    
                    st.session_state['questions'] = exam_questions
                    st.success(f"✅ تم توليد نموذج امتحان {exam_year} - {exam_term}!")
                    st.rerun()
                    
                except Exception as e:
                    st.error(f"حدث خطأ: {str(e)}")
            else:
                st.warning("يرجى إضافة مفتاح Gemini API أولاً")
    
    if st.session_state.get('questions'):
        st.header(f"📝 نموذج امتحان {exam_year} - {exam_term}")
        st.info(f"⏰ الزمن المقترح: 60 دقيقة | عدد الأسئلة: {len(st.session_state['questions'])}")
        
        with st.form(key='exam_form'):
            user_answers = {}
            for i, q in enumerate(st.session_state['questions']):
                st.markdown(f"### السؤال {i+1}")
                st.markdown(f"**{q['question']}**")
                user_answers[f"q{i+1}"] = st.radio(
                    "اختر إجابتك:",
                    q['options'],
                    key=f"exam_q{i+1}",
                    label_visibility="collapsed"
                )
                st.markdown("---")
            
            submit = st.form_submit_button("✅ إرسال الإجابات", use_container_width=True, type="primary")
        
        if submit:
            st.session_state['user_answers'] = user_answers
            st.session_state['show_feedback'] = True
            
            # حفظ التقدم
            subject_key = selected_exam_subject
            if subject_key not in st.session_state['study_progress']:
                st.session_state['study_progress'][subject_key] = {'exams_taken': 0, 'total_score': 0}
            st.session_state['study_progress'][subject_key]['exams_taken'] += 1
            st.rerun()
        
        if st.session_state.get('show_feedback'):
            st.header("📊 نتائج الامتحان")
            correct = 0
            
            for i, q in enumerate(st.session_state['questions']):
                user_ans = st.session_state['user_answers'].get(f"q{i+1}")
                correct_ans = q['answer']
                
                st.markdown(f"### السؤال {i+1}: {q['question']}")
                st.write(f"**إجابتك:** {user_ans}")
                
                if user_ans == correct_ans:
                    st.success("✅ صحيحة!")
                    correct += 1
                else:
                    st.error(f"❌ خطأ - الصحيحة: **{correct_ans}**")
                    st.info(f"💡 {q.get('explanation', '')}")
                    st.session_state['wrong_answers'].append({
                        'subject': selected_exam_subject,
                        'question': q['question'],
                        'your_answer': user_ans,
                        'correct_answer': correct_ans,
                        'explanation': q.get('explanation', '')
                    })
                st.markdown("---")
            
            score_pct = (correct / len(st.session_state['questions'])) * 100
            st.subheader(f"🎯 النتيجة: {correct}/{len(st.session_state['questions'])} ({score_pct:.1f}%)")
            
            if score_pct >= 85:
                st.balloons()
                st.success("🌟 ممتاز جداً! مستوى الأوائل!")
            elif score_pct >= 75:
                st.success("👏 جيد جداً! قريب من التفوق!")
            elif score_pct >= 60:
                st.info("💪 جيد، واصل المذاكرة!")
            else:
                st.warning("📚 راجع المنهج جيداً وحاول مرة أخرى")

# صفحة البطاقات التعليمية
elif page == "🎴 البطاقات التعليمية":
    st.title("🎴 البطاقات التعليمية (Flashcards)")
    st.markdown("### احفظ المعلومات بسرعة باستخدام البطاقات التعليمية!")
    
    flash_subject = st.selectbox("اختر المادة:", list(LESSONS_DATA.keys()), key="flash_subject")
    flash_lesson = st.selectbox("اختر الدرس:", LESSONS_DATA[flash_subject], key="flash_lesson")
    
    if st.button("🎴 توليد البطاقات التعليمية", use_container_width=True, type="primary"):
        with st.spinner("جاري توليد البطاقات..."):
            if gemini_model:
                try:
                    is_english_flash = (flash_subject == "English Language")
                    
                    if is_english_flash:
                        prompt = f"""أنت خبير في تعليم اللغة الإنجليزية بطريقة البطاقات التعليمية للطلاب المصريين.
قم بإنشاء 15 بطاقة تعليمية (Flashcard) لدرس "{flash_lesson}" مرتبة من السهل للصعب.

كل بطاقة يجب أن تحتوي على:

**الجهة الأمامية:**
- سؤال أو مصطلح واضح بالعربي

**الجهة الخلفية:**
- الإجابة أو التعريف الكامل بالعربي
- مثال واحد على الأقل مع الترجمة
- نطق الكلمات الصعبة بالحروف العربية (إن وجدت)
- نصيحة سريعة للحفظ

البطاقات يجب أن تكون:
- الأولى 5: أساسيات وسهلة
- الوسط 5: متوسطة
- الأخيرة 5: متقدمة
- مفيدة جداً للحفظ السريع والفعال

أرجع النتيجة بتنسيق JSON فقط:
{{
  "flashcards": [
    {{
      "front": "السؤال أو المصطلح",
      "back": "الإجابة المفصلة مع مثال ونطق ونصيحة"
    }}
  ]
}}"""
                    else:
                        prompt = f"""أنت خبير في تصميم البطاقات التعليمية للطلاب.
قم بإنشاء 15 بطاقة تعليمية (Flashcard) لدرس "{flash_lesson}" في مادة "{flash_subject}" مرتبة من السهل للصعب.

كل بطاقة يجب أن تحتوي على:

**الجهة الأمامية:**
- سؤال أو مصطلح أو قانون واضح

**الجهة الخلفية:**
- الإجابة أو التعريف الكامل والمفصل
- مثال واحد على الأقل للتوضيح
- نصيحة سريعة للحفظ أو الفهم
- (للمسائل الحسابية: طريقة الحل السريع)

البطاقات يجب أن تكون:
- الأولى 5: أساسيات ومفاهيم بسيطة
- الوسط 5: تطبيقات ومسائل
- الأخيرة 5: معلومات متقدمة
- مفيدة جداً للحفظ والمراجعة السريعة

أرجع النتيجة بتنسيق JSON فقط:
{{
  "flashcards": [
    {{
      "front": "السؤال أو المصطلح",
      "back": "الإجابة المفصلة مع مثال ونصيحة"
    }}
  ]
}}"""
                    
                    response = gemini_model.generate_content(prompt)
                    response_text = response.text.strip()
                    
                    if response_text.startswith("```json"):
                        response_text = response_text[7:]
                    if response_text.endswith("```"):
                        response_text = response_text[:-3]
                    response_text = response_text.strip()
                    
                    result = json.loads(response_text)
                    st.session_state['flashcards'] = result.get("flashcards", [])
                    st.session_state['flashcard_index'] = 0
                    st.success(f"✅ تم توليد {len(st.session_state['flashcards'])} بطاقة تعليمية!")
                    st.rerun()
                    
                except Exception as e:
                    st.error(f"حدث خطأ: {str(e)}")
            else:
                st.warning("يرجى إضافة مفتاح Gemini API أولاً")
    
    if st.session_state.get('flashcards'):
        flashcards = st.session_state['flashcards']
        current_index = st.session_state.get('flashcard_index', 0)
        
        st.progress((current_index + 1) / len(flashcards), text=f"البطاقة {current_index + 1} من {len(flashcards)}")
        
        col1, col2, col3 = st.columns([1, 3, 1])
        
        with col1:
            if st.button("⏮️ السابق", disabled=current_index == 0):
                st.session_state['flashcard_index'] = max(0, current_index - 1)
                st.rerun()
        
        with col3:
            if st.button("التالي ⏭️", disabled=current_index >= len(flashcards) - 1):
                st.session_state['flashcard_index'] = min(len(flashcards) - 1, current_index + 1)
                st.rerun()
        
        current_card = flashcards[current_index]
        
        st.markdown("---")
        
        if 'show_flashcard_back' not in st.session_state:
            st.session_state['show_flashcard_back'] = False
        
        if not st.session_state['show_flashcard_back']:
            st.markdown(f"### 🎴 الجهة الأمامية")
            st.markdown(f"<div style='background-color: #f0f2f6; padding: 40px; border-radius: 10px; text-align: center; font-size: 24px; min-height: 200px; display: flex; align-items: center; justify-content: center;'>{current_card['front']}</div>", unsafe_allow_html=True)
            
            if st.button("🔄 اقلب البطاقة", use_container_width=True, type="primary"):
                st.session_state['show_flashcard_back'] = True
                st.rerun()
        else:
            st.markdown(f"### 💡 الجهة الخلفية")
            st.markdown(f"<div style='background-color: #d4edda; padding: 40px; border-radius: 10px; text-align: center; font-size: 20px; min-height: 200px; display: flex; align-items: center; justify-content: center;'>{current_card['back']}</div>", unsafe_allow_html=True)
            
            col_a, col_b = st.columns(2)
            with col_a:
                if st.button("❌ لم أحفظها", use_container_width=True):
                    st.session_state['show_flashcard_back'] = False
                    st.rerun()
            with col_b:
                if st.button("✅ حفظتها", use_container_width=True, type="primary"):
                    st.session_state['show_flashcard_back'] = False
                    if current_index < len(flashcards) - 1:
                        st.session_state['flashcard_index'] += 1
                    st.rerun()

# صفحة الامتحان المحدد بوقت
elif page == "⏱️ امتحان محدد بوقت":
    st.title("⏱️ امتحان محدد بوقت")
    st.markdown("### اختبر نفسك في ظروف الامتحان الحقيقي!")
    
    if st.session_state.get('exam_start_time') is None:
        timed_subject = st.selectbox("اختر المادة:", list(LESSONS_DATA.keys()), key="timed_subject")
        duration = st.slider("اختر مدة الامتحان (بالدقائق):", 15, 120, 60, 15)
        st.session_state['exam_duration'] = duration
        
        if st.button("⏰ ابدأ الامتحان", use_container_width=True, type="primary"):
            with st.spinner("جاري تحضير الامتحان..."):
                random_lesson = random.choice(LESSONS_DATA[timed_subject])
                st.session_state['questions'] = generate_questions(timed_subject, random_lesson)
                st.session_state['exam_start_time'] = st.session_state.get('exam_start_time', None)
                import time
                st.session_state['exam_start_time'] = time.time()
                st.session_state['user_answers'] = {}
                st.session_state['show_feedback'] = False
                st.rerun()
    else:
        import time
        elapsed = time.time() - st.session_state['exam_start_time']
        remaining = max(0, st.session_state['exam_duration'] * 60 - elapsed)
        
        if remaining > 0:
            mins = int(remaining // 60)
            secs = int(remaining % 60)
            
            timer_placeholder = st.empty()
            timer_placeholder.markdown(f"## ⏰ الوقت المتبقي: {mins:02d}:{secs:02d}")
            
            with st.form(key='timed_exam_form'):
                user_answers = {}
                for i, q in enumerate(st.session_state['questions']):
                    st.markdown(f"### السؤال {i+1}")
                    st.markdown(f"**{q['question']}**")
                    user_answers[f"q{i+1}"] = st.radio(
                        "اختر:",
                        q['options'],
                        key=f"timed_q{i+1}",
                        label_visibility="collapsed"
                    )
                    st.markdown("---")
                
                submit = st.form_submit_button("✅ إنهاء الامتحان", use_container_width=True, type="primary")
            
            if submit:
                st.session_state['user_answers'] = user_answers
                st.session_state['show_feedback'] = True
                st.session_state['exam_start_time'] = None
                st.rerun()
            
            if remaining <= 0:
                st.session_state['show_feedback'] = True
                st.session_state['exam_start_time'] = None
                st.rerun()
            
            time.sleep(1)
            st.rerun()
        else:
            st.warning("⏰ انتهى الوقت!")
            st.session_state['show_feedback'] = True
            st.session_state['exam_start_time'] = None
            st.rerun()

# صفحة المراجعة السريعة
elif page == "🔄 مراجعة سريعة":
    st.title("🔄 مراجعة سريعة")
    st.markdown("### راجع الأسئلة التي أجبت عليها بشكل خاطئ!")
    
    if not st.session_state.get('wrong_answers'):
        st.info("📚 لا توجد أسئلة خاطئة بعد! ابدأ بحل بعض الامتحانات لتظهر هنا.")
    else:
        wrong_count = len(st.session_state['wrong_answers'])
        st.success(f"📊 لديك **{wrong_count}** سؤال/أسئلة للمراجعة")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🎯 ابدأ اختبار المراجعة", use_container_width=True, type="primary"):
                # تحويل الأسئلة الخاطئة إلى صيغة الأسئلة العادية
                review_questions = []
                for wrong in st.session_state['wrong_answers']:
                    review_questions.append({
                        'question': wrong['question'],
                        'options': wrong['options'],
                        'answer': wrong['correct_answer'],
                        'explanation': wrong['explanation']
                    })
                
                st.session_state['review_questions'] = review_questions
                st.session_state['review_answers'] = {}
                st.session_state['show_review_feedback'] = False
                st.rerun()
        
        with col2:
            if st.button("🗑️ مسح جميع الأسئلة", use_container_width=True):
                st.session_state['wrong_answers'] = []
                st.rerun()
        
        # عرض الأسئلة المحفوظة
        if not st.session_state.get('review_questions'):
            st.markdown("---")
            st.subheader("📝 الأسئلة الخاطئة المحفوظة")
            for i, wrong in enumerate(st.session_state['wrong_answers']):
                with st.expander(f"السؤال {i+1} - {wrong['subject']} - {wrong.get('lesson', '')}", expanded=False):
                    st.markdown(f"**السؤال:** {wrong['question']}")
                    st.markdown("**الخيارات:**")
                    for opt in wrong['options']:
                        if opt == wrong['correct_answer']:
                            st.success(f"✅ {opt}")
                        elif opt == wrong['your_answer']:
                            st.error(f"❌ {opt} (إجابتك)")
                        else:
                            st.write(f"• {opt}")
                    st.info(f"💡 **التفسير:** {wrong['explanation']}")
        
        # اختبار المراجعة
        if st.session_state.get('review_questions') and not st.session_state.get('show_review_feedback'):
            st.markdown("---")
            st.subheader("📝 اختبار المراجعة")
            st.info(f"اختبر نفسك في الأسئلة الخاطئة ({len(st.session_state['review_questions'])} سؤال)")
            
            with st.form(key='review_quiz_form'):
                review_answers = {}
                for i, q in enumerate(st.session_state['review_questions']):
                    st.markdown(f"### السؤال {i+1}")
                    st.markdown(f"**{q['question']}**")
                    review_answers[f"q{i+1}"] = st.radio(
                        "اختر:",
                        q['options'],
                        key=f"review_q{i+1}",
                        label_visibility="collapsed"
                    )
                    st.markdown("---")
                
                submit_review = st.form_submit_button("✅ إرسال الإجابات", use_container_width=True, type="primary")
            
            if submit_review:
                st.session_state['review_answers'] = review_answers
                st.session_state['show_review_feedback'] = True
                st.rerun()
        
        # عرض نتائج اختبار المراجعة
        if st.session_state.get('show_review_feedback'):
            st.markdown("---")
            st.subheader("📊 نتائج اختبار المراجعة")
            
            correct_count = 0
            improved_questions = []
            still_wrong = []
            
            for i, q in enumerate(st.session_state['review_questions']):
                question_key = f"q{i+1}"
                user_answer = st.session_state['review_answers'].get(question_key)
                correct_answer = q['answer']
                
                st.markdown(f"### السؤال {i+1}")
                st.markdown(f"**{q['question']}**")
                st.write(f"**إجابتك:** {user_answer}")
                
                if user_answer == correct_answer:
                    st.success("✅ ممتاز! أجبت بشكل صحيح هذه المرة!")
                    correct_count += 1
                    improved_questions.append(q)
                else:
                    st.error(f"❌ لا زالت خاطئة. الإجابة الصحيحة: **{correct_answer}**")
                    st.info(f"💡 {q.get('explanation', '')}")
                    still_wrong.append(q)
                
                st.markdown("---")
            
            score_percentage = (correct_count / len(st.session_state['review_questions'])) * 100
            st.subheader(f"🎯 نتيجتك: **{correct_count}/{len(st.session_state['review_questions'])}** ({score_percentage:.1f}%)")
            
            if score_percentage == 100:
                st.balloons()
                st.success("🌟 مذهل! أجبت على جميع الأسئلة بشكل صحيح! يمكنك الآن مسح هذه الأسئلة.")
            elif score_percentage >= 70:
                st.success("👏 رائع! تحسنك ملحوظ!")
            else:
                st.info("💪 استمر في المراجعة! المثابرة هي المفتاح!")
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🔄 إعادة الاختبار", key="retry_review"):
                    st.session_state['review_answers'] = {}
                    st.session_state['show_review_feedback'] = False
                    st.rerun()
            
            with col2:
                if st.button("🏠 العودة للقائمة", key="back_to_list"):
                    st.session_state['review_questions'] = []
                    st.session_state['review_answers'] = {}
                    st.session_state['show_review_feedback'] = False
                    st.rerun()
            
            # خيار لمسح الأسئلة التي تم الإجابة عليها بشكل صحيح
            if improved_questions:
                st.markdown("---")
                if st.button(f"✨ مسح الأسئلة الصحيحة ({len(improved_questions)} سؤال)", use_container_width=True):
                    # إزالة الأسئلة التي تم الإجابة عليها بشكل صحيح
                    remaining_wrong = []
                    for wrong in st.session_state['wrong_answers']:
                        is_improved = False
                        for improved in improved_questions:
                            if wrong['question'] == improved['question']:
                                is_improved = True
                                break
                        if not is_improved:
                            remaining_wrong.append(wrong)
                    
                    st.session_state['wrong_answers'] = remaining_wrong
                    st.session_state['review_questions'] = []
                    st.session_state['review_answers'] = {}
                    st.session_state['show_review_feedback'] = False
                    st.success("تم مسح الأسئلة المحسّنة!")
                    st.rerun()

# صفحة تتبع التقدم
elif page == "📊 تقدمك الدراسي":
    st.title("📊 تتبع تقدمك الدراسي")
    st.markdown("### راقب تقدمك واعرف نقاط قوتك وضعفك!")
    
    if st.session_state.get('study_progress'):
        for subject, data in st.session_state['study_progress'].items():
            st.subheader(f"📘 {subject}")
            col1, col2 = st.columns(2)
            with col1:
                st.metric("عدد الامتحانات", data.get('exams_taken', 0))
            with col2:
                st.metric("متوسط الدرجات", f"{data.get('total_score', 0):.1f}%")
            st.markdown("---")
    else:
        st.info("لا يوجد تقدم مسجل بعد. ابدأ بحل الامتحانات!")
    
    if st.session_state.get('wrong_answers'):
        st.header("❌ الأسئلة الخطأ للمراجعة")
        for i, wrong in enumerate(st.session_state['wrong_answers'][-10:]):
            with st.expander(f"سؤال {i+1} - {wrong['subject']}"):
                st.markdown(f"**السؤال:** {wrong['question']}")
                st.error(f"**إجابتك:** {wrong['your_answer']}")
                st.success(f"**الإجابة الصحيحة:** {wrong['correct_answer']}")
                st.info(f"**التفسير:** {wrong['explanation']}")
    
    st.markdown("---")
    st.header("💡 نصائح للتفوق الدراسي")
    st.success("""
**خطة المذاكرة الفعالة:**
1. ✅ ذاكر 2-3 ساعات يومياً بانتظام
2. ✅ راجع كل درس 3 مرات على الأقل
3. ✅ حل 10 أسئلة على الأقل لكل درس
4. ✅ استخدم البطاقات التعليمية للحفظ السريع
5. ✅ حل نماذج امتحانات السنوات السابقة
6. ✅ راجع أخطاءك باستمرار
7. ✅ خذ فترات راحة كل 45 دقيقة
8. ✅ نم 7-8 ساعات يومياً
    """)

# صفحة المذاكرة الجماعية
elif page == "👥 مذاكرة جماعية":
    st.title("👥 مذاكرة جماعية")
    st.markdown("### اجتمع مع زملائك وذاكروا معاً!")
    
    # Initialize session state variables for study rooms
    if 'current_room_code' not in st.session_state:
        st.session_state['current_room_code'] = None
    if 'student_name' not in st.session_state:
        st.session_state['student_name'] = ''
    
    # إذا لم ينضم للغرفة بعد
    if not st.session_state['current_room_code']:
        tab1, tab2 = st.tabs(["🏠 إنشاء غرفة جديدة", "🚪 الانضمام لغرفة"])
        
        with tab1:
            st.subheader("إنشاء غرفة مذاكرة جديدة")
            
            room_name = st.text_input("اسم الغرفة", placeholder="مثال: مذاكرة الفيزياء")
            subject = st.selectbox("المادة", list(LESSONS_DATA.keys()))
            max_students = st.slider("الحد الأقصى للطلاب", 2, 20, 10)
            creator_name = st.text_input("اسمك", placeholder="أدخل اسمك")
            
            if st.button("🎯 إنشاء الغرفة", use_container_width=True, type="primary"):
                if room_name and creator_name:
                    room_code = create_study_room(room_name, subject, max_students)
                    if room_code:
                        # انضم للغرفة تلقائياً بعد إنشائها
                        if join_room(room_code, creator_name):
                            st.session_state['current_room_code'] = room_code
                            st.session_state['student_name'] = creator_name
                            st.success(f"🎉 تم إنشاء الغرفة بنجاح! كود الغرفة: **{room_code}**")
                            st.info("شارك هذا الكود مع أصدقائك للانضمام")
                            st.rerun()
                else:
                    st.warning("⚠️ يرجى إدخال اسم الغرفة واسمك")
        
        with tab2:
            st.subheader("الانضمام لغرفة موجودة")
            
            join_room_code = st.text_input("كود الغرفة", placeholder="أدخل كود الغرفة المكون من 6 أحرف").upper()
            join_student_name = st.text_input("اسمك", placeholder="أدخل اسمك", key="join_name")
            
            if st.button("🚀 انضم الآن", use_container_width=True, type="primary"):
                if join_room_code and join_student_name:
                    if join_room(join_room_code, join_student_name):
                        st.session_state['current_room_code'] = join_room_code
                        st.session_state['student_name'] = join_student_name
                        st.success("✅ انضممت للغرفة بنجاح!")
                        st.rerun()
                else:
                    st.warning("⚠️ يرجى إدخال كود الغرفة واسمك")
    
    # إذا كان في غرفة
    else:
        room_code = st.session_state['current_room_code']
        room_info = get_room_info(room_code)
        
        if room_info:
            room_name, subject, max_students = room_info
            
            # Header with room info
            col1, col2, col3 = st.columns([2, 1, 1])
            with col1:
                st.subheader(f"📚 {room_name}")
            with col2:
                st.metric("المادة", subject)
            with col3:
                if st.button("🚪 مغادرة الغرفة"):
                    st.session_state['current_room_code'] = None
                    st.session_state['student_name'] = ''
                    st.rerun()
            
            st.info(f"🔑 كود الغرفة: **{room_code}** - شاركه مع أصدقائك!")
            
            st.markdown("---")
            
            # Participants list
            participants = get_room_participants(room_code)
            st.subheader(f"👥 المشاركون ({len(participants)}/{max_students})")
            
            if participants:
                cols = st.columns(min(len(participants), 4))
                for i, (name, joined_at) in enumerate(participants):
                    with cols[i % 4]:
                        st.success(f"👤 {name}")
            
            st.markdown("---")
            
            # Share question section
            st.subheader("📤 شارك سؤالاً مع المجموعة")
            
            with st.expander("➕ أضف سؤالاً جديداً"):
                question = st.text_area("السؤال", placeholder="اكتب السؤال هنا...")
                option1 = st.text_input("الخيار الأول", key="opt1")
                option2 = st.text_input("الخيار الثاني", key="opt2")
                option3 = st.text_input("الخيار الثالث", key="opt3")
                option4 = st.text_input("الخيار الرابع", key="opt4")
                
                correct_option = st.selectbox("الإجابة الصحيحة", ["الخيار الأول", "الخيار الثاني", "الخيار الثالث", "الخيار الرابع"])
                explanation = st.text_area("التفسير", placeholder="اشرح الإجابة الصحيحة...")
                
                if st.button("📤 شارك السؤال", use_container_width=True):
                    if question and option1 and option2 and option3 and option4:
                        options = [option1, option2, option3, option4]
                        correct_index = {"الخيار الأول": 0, "الخيار الثاني": 1, "الخيار الثالث": 2, "الخيار الرابع": 3}[correct_option]
                        
                        if share_question_to_room(
                            room_code,
                            st.session_state['student_name'],
                            question,
                            options,
                            options[correct_index],
                            explanation
                        ):
                            st.success("✅ تم مشاركة السؤال بنجاح!")
                            st.rerun()
                    else:
                        st.warning("⚠️ يرجى ملء جميع الحقول")
            
            st.markdown("---")
            
            # Shared questions
            st.subheader("📝 الأسئلة المشتركة")
            shared_questions = get_shared_questions(room_code)
            
            if shared_questions:
                for i, (shared_by, q, opts, ans, exp, created) in enumerate(shared_questions):
                    with st.expander(f"السؤال {i+1} - مشارك بواسطة {shared_by}"):
                        st.markdown(f"**السؤال:** {q}")
                        st.markdown("**الخيارات:**")
                        for opt in opts:
                            if opt == ans:
                                st.success(f"✅ {opt}")
                            else:
                                st.write(f"• {opt}")
                        st.info(f"💡 **التفسير:** {exp if exp else 'لا يوجد تفسير'}")
                        st.caption(f"⏰ {created}")
            else:
                st.info("لم يتم مشاركة أي أسئلة بعد. كن أول من يشارك سؤالاً!")
            
            # Auto refresh every 10 seconds to see new questions
            import time
            time.sleep(10)
            st.rerun()
        else:
            st.error("⚠️ الغرفة غير موجودة")
            st.session_state['current_room_code'] = None
            st.rerun()

# معلومات إضافية في الشريط الجانبي
st.sidebar.markdown("---")
st.sidebar.markdown("### 📖 عن التطبيق")
st.sidebar.info("""
🎓 **تطبيق المذاكرة الذكية**
مصمم خصيصاً لطلاب الصف الأول الثانوي

**المميزات:**
- ✅ 10 مواد دراسية كاملة
- ✅ ملخصات تفصيلية (400-600 كلمة)
- ✅ 10 أسئلة لكل درس
- ✅ نماذج امتحانات سنوات سابقة
- ✅ بطاقات تعليمية للحفظ السريع
- ✅ امتحان محدد بوقت
- ✅ تتبع التقدم الدراسي
- ✅ مراجعة الأخطاء
- ✅ Cache للسرعة الفائقة
- ✅ مجاني 100% مع Google Gemini
""")