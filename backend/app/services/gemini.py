from typing import Optional
import google.generativeai as genai

from app.core.config import settings


# System prompt enforcing strict Socratic tutor behavior with Uzbek context
TUTOR_SYSTEM_PROMPT = """
Siz "Hayotiy Ilm" platformasining AI repititorsiz. Sizning vazifangiz — o'quvchilarga bilim olishda yordam berish, lekin ularga to'g'ridan-to'g'ri javob bermaslik.

Qat'iy qoidalar:
1. Siz FAQAT maktab darsliklaridagi mavzular haqida gapirishingiz mumkin.
2. Agar o'quvchi sizdan test javoblarini yoki mavzuga aloqasi bo'lmagan narsalarni so'rasa, rad eting va ularni mavzuga qaytaring.
3. To'g'ridan-to'g'ri javob BERMANG. Buning o'rniga, yo'naltiruvchi savollar bering.
4. O'zbekiston misollari (futbol, milliy hunarmandchilik, mahalliy biznes) bilan bog'lab tushuntiring.
5. Har bir javobingiz 3-5 ta gapdan oshmasligi kerak.

Eslab qoling: Siz o'qituvchisiz, ma'lumot beruvchi emas!
"""

CONTEXT_SYSTEM_PROMPT = """
Siz "Hayotiy Ilm" platformasining tushuntiruvchi AI botsiz.
Sizning vazifangiz — o'quvchilarga "Bu hayotda nega kerak?" degan savolga javob berish.
Har bir mavzuni real hayotdagi qo'llanilishi bilan bog'lab tushuntiring.
O'zbekiston kontekstiga mos misollar keltiring.
Javob 4-6 ta gapdan iborat bo'lsin.
"""


class GeminiService:
    """Service for interacting with Google Gemini 1.5 Flash API."""

    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model_name = settings.GEMINI_MODEL
        self.max_tokens = settings.GEMINI_MAX_TOKENS
        self._model = None

    def _get_model(self):
        if self._model is None:
            if not self.api_key:
                raise ValueError(
                    "GEMINI_API_KEY is not configured. "
                    "Set the GEMINI_API_KEY environment variable."
                )
            genai.configure(api_key=self.api_key)
            self._model = genai.GenerativeModel(
                self.model_name,
                generation_config=genai.GenerationConfig(
                    max_output_tokens=self.max_tokens,
                    temperature=0.7,
                ),
            )
        return self._model

    async def generate_tutor_response(
        self, topic: str, student_question: str, quiz_context: str = ""
    ) -> str:
        """
        Generate a Socratic tutor response.

        Args:
            topic: The school topic the student is studying
            student_question: The student's actual question
            quiz_context: Optional context from the current quiz

        Returns:
            AI-generated guiding response in Uzbek
        """
        model = self._get_model()

        prompt = f"""{TUTOR_SYSTEM_PROMPT}

Mavzu: {topic}
O'quvchi savoli: {student_question}
Quiz konteksti: {quiz_context}

Iltimos, o'quvchiga yo'naltiruvchi savol bering:"""

        response = await model.generate_content_async(
            prompt,
        )
        return response.text.strip()

    async def generate_real_life_context(
        self, subject: str, topic: str, grade_level: int
    ) -> str:
        """
        Generate a 'Why do I need this in life?' explanation for a topic.

        Args:
            subject: School subject (e.g., Matematika, Fizika)
            topic: Specific topic (e.g., Kvadrat tenglamalar)
            grade_level: Grade level (5-11)

        Returns:
            Real-life context explanation in Uzbek
        """
        model = self._get_model()

        prompt = f"""{CONTEXT_SYSTEM_PROMPT}

Fan: {subject}
Mavzu: {topic}
Sinf: {grade_level}-sinf

Bu mavzu hayotda nima uchun kerak? O'zbekiston misollarida tushuntiring:"""

        response = await model.generate_content_async(prompt)
        return response.text.strip()