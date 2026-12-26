import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app.db import store

TEST_USER = os.getenv("UNSTUCK_TEST_USER", "test-user-a")

facts = {
    "name": ("Priya Sharma", "resume"),
    "email": ("priya.sharma@example.com", "resume"),
    "phone": ("+91 98765 43210", "resume"),
    "location": ("Bengaluru, India", "resume"),
    "skills": ("Python, JavaScript, SQL, FastAPI, React, Flask, Git, Docker, Linux, scikit-learn, PyTorch", "resume"),
    "projects": ("Campus Events API, Hindi Sentiment Classifier, Expense Tracker CLI", "resume"),
    "availability": ("Available from July 2027, 20 hrs/week during semester", "resume"),
}
for k, (v, s) in facts.items():
    store.save_fact(k, v, s, TEST_USER)
print("seeded", len(facts), "facts")
print(store.get_facts(TEST_USER))
