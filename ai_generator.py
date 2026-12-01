# ai_generator.py
# Generate Jeopardy questions with CUHK Azure OpenAI API

import json
import os
import random
import time

from dotenv import load_dotenv
from openai import OpenAI

from question import Question


# call API , creates question 
class AIQuestionGenerator:
    def __init__(self, api_key="", old_questions=None):
        env_path = os.path.join(os.path.dirname(__file__), ".env")
        load_dotenv(env_path)

        self.api_key = api_key
        if self.api_key == "":
            self.api_key = os.getenv("AZURE_API_KEY", "")

        self.base_url = "https://cuhk-apip.azure-api.net/openai-eus2/openai/v1"
        self.model = "gpt-5.1"

        # fix categories 
        self.categories = [
            "Science",
            "History",
            "Movies",
            "Sports",
            "Python",
            "Geography",
        ]

        self.points = [200, 400, 600, 800, 1000]

        if old_questions is None:
            self.old_questions = []
        else:
            self.old_questions = old_questions

        # avoid getting the same question
        self.question_seed = str(int(time.time())) + "-" + str(random.randint(1000, 9999))

    # the main method used in game.py
    def generate_questions(self):
        if self.api_key == "":
            print("No API key found.")
            return []

        print("AI categories:", self.categories)
        print("AI seed:", self.question_seed)

        prompt = self.build_prompt()
        content = self.call_api(prompt)

        if content == "":
            return []

        data = self.parse_json(content)

        if data is None:
            return []

        questions = self.make_question_objects(data)
        return questions

    # send prompt 
    def call_api(self, prompt):
        client = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            default_headers={"api-key": self.api_key},
        )

        try:
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You create fresh quiz clues for a Jeopardy game.",
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                temperature=0.9,
            )

            return response.choices[0].message.content

        except Exception as error:
            # Keep the game alive if the school API has a problem.
            print("API error:", error)
            return ""

    # return JSON file
    def build_prompt(self):
        category_text = ", ".join(self.categories)
        point_text = ", ".join([str(point) for point in self.points])

        old_question_text = ""

        for old_question in self.old_questions[-60:]:
            old_question_text += "- " + old_question + "\n"

        if old_question_text == "":
            old_question_text = "None"

        prompt = f"""
Create a new set of Jeopardy-style quiz clues for a Python pygame game.

Random seed:
{self.question_seed}

Categories:
{category_text}

Point values:
{point_text}

Previous questions to avoid:
{old_question_text}

Rules:
- Create exactly 30 questions.
- Each category must have exactly 5 questions.
- Each category should use points 200, 400, 600, 800, and 1000 once.
- Each question has one clue.
- Each question has exactly 3 answer options.
- Only one option is correct.
- The correct answer must be in the options list.
- Use simple English.
- Make 200 easier and 1000 harder.
- Do not create the same clue as previous questions.
- Avoid very similar questions, even if the wording is different.
- Do not use Mars, Great Wall, Frozen, Titanic, Batman, or append questions.
- Do not repeat questions from previous outputs.

Return only valid JSON.
Do not use markdown.
Do not add explanation.

JSON format:
{{
  "questions": [
    {{
      "category": "<one category from the list>",
      "clue": "<question clue>",
      "answer": "<correct answer>",
      "points": 200,
      "options": ["<option 1>", "<option 2>", "<option 3>"]
    }}
  ]
}}
"""
        return prompt

    # extract the JSON file
    def parse_json(self, content):
        try:
            start = content.index("{")
            end = content.rindex("}")
            json_text = content[start:end + 1]
            data = json.loads(json_text)
            return data

        except ValueError:
            print("No JSON found in AI response.")
            print(content)
            return None

        except json.JSONDecodeError:
            print("AI returned broken JSON.")
            print(content)
            return None

    # generate question 
    def make_question_objects(self, data):
        questions = []

        if "questions" not in data:
            print("Missing questions field.")
            return questions

        for item in data["questions"]:
            question = self.make_one_question(item)

            if question is not None:
                questions.append(question)

        return questions

    # skip AI output with problem
    def make_one_question(self, item):
        try:
            category = item["category"]
            clue = item["clue"]
            answer = item["answer"]
            points = int(item["points"])
            options = item["options"]

        except KeyError:
            print("A question is missing a field.")
            return None

        if category not in self.categories:
            return None

        if points not in self.points:
            return None

        if not isinstance(options, list):
            return None

        if len(options) != 3:
            return None

        if answer not in options:
            # simple fix, not perfect but enough for this project.
            options[0] = answer

        question = Question(category, clue, answer, points, options)
        return question