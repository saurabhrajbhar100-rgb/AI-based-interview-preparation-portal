"""
question_bank.py
-----------------
Static question pools for each interview category, plus a helper to draw a
random, non-repeating set for a new session. If an AI provider key is
configured, app.py may extend this pool with dynamically generated
questions (see ai_evaluator.generate_questions).
"""

import random

QUESTIONS = {
    "HR": [
        "Tell me about yourself and your professional background.",
        "Why do you want to work for this company?",
        "What are your greatest strengths and how do they apply to this role?",
        "What is your biggest weakness, and what are you doing to improve it?",
        "Describe a time you handled a conflict with a coworker.",
        "Where do you see yourself in five years?",
        "Why are you leaving your current job / Why did you leave your last job?",
        "Tell me about a time you failed and what you learned from it.",
        "How do you handle stress and tight deadlines?",
        "Describe a situation where you showed leadership.",
        "What motivates you to do your best work?",
        "How would your previous manager or colleagues describe you?",
        "Tell me about a time you had to persuade someone to see things your way.",
        "What is your expected salary and why?",
        "Do you have any questions for us?",
    ],
    "Technical": [
        "Explain the difference between a stack and a queue, and give a real use case for each.",
        "What is the time complexity of binary search, and why does it achieve that complexity?",
        "Describe how you would design a URL-shortening service like bit.ly.",
        "What is the difference between SQL and NoSQL databases? When would you choose one over the other?",
        "Explain how a hash table works and how collisions are typically handled.",
        "What is the difference between synchronous and asynchronous programming?",
        "Walk me through how you would debug a production API that suddenly became slow.",
        "Explain the concept of RESTful API design and its core principles.",
        "What is the difference between process and thread?",
        "How does garbage collection work in most modern programming languages?",
        "Explain normalization in databases and why it matters.",
        "What are the SOLID principles of object-oriented design?",
        "Describe the difference between horizontal and vertical scaling.",
        "What is a race condition, and how can it be prevented?",
        "Explain the CAP theorem and its implications for distributed systems.",
    ],
    "Aptitude": [
        "A train travels 60 km in 45 minutes. What is its speed in km/h?",
        "If the ratio of boys to girls in a class of 35 is 4:3, how many girls are there?",
        "A shopkeeper marks up an item by 25% and then gives a 10% discount. What is the net profit percentage?",
        "Find the next number in the series: 2, 6, 12, 20, 30, ?",
        "If a person invests $2000 at 5% simple interest per year, how much interest is earned in 3 years?",
        "A can complete a task in 8 days and B can complete it in 12 days. How long will they take working together?",
        "What is the probability of getting exactly two heads when flipping three fair coins?",
        "The average of five consecutive integers is 20. What is the largest integer?",
        "A car covers a certain distance at 40 km/h and returns at 60 km/h. What is its average speed for the trip?",
        "If 15 workers can build a wall in 20 days, how many workers are needed to build it in 12 days?",
        "Simplify: (3/4) of 60 minus (1/3) of 90.",
        "A sum of money doubles itself in 8 years at simple interest. Find the rate of interest per annum.",
        "How many ways can 5 people be seated in a row?",
        "If today is Wednesday, what day will it be after 100 days?",
        "Two numbers are in the ratio 3:5. If their sum is 96, find the numbers.",
    ],
}


def get_random_questions(category, count=5):
    pool = QUESTIONS.get(category, [])
    if not pool:
        return []
    count = min(count, len(pool))
    return random.sample(pool, count)
