import os

import pandas as pd

subjects = ["DBMS", "Python", "Operating Systems", "Computer Networks",
            "Digital Electronics", "Power Systems", "Control Systems", "Mathematics"]
titles = {
    "Beginner": ["{} for Beginners", "Introduction to {}", "{} Made Simple",
                 "First Steps in {}", "{} Basics"],
    "Intermediate": ["Practical {}", "{} in Practice", "Applied {}",
                     "{} Problem Solving", "Working with {}"],
    "Advanced": ["Advanced {}", "{} Internals", "Mastering {}",
                 "{} Design and Optimisation", "Research Topics in {}"],
}
# made-up author names
authors = ["Asha Raman", "Vikram Sen", "Neha Iyer", "Arun Das", "Meera Nair",
           "Karan Bose", "Divya Rao", "Sanjay Pillai", "Ritu Shah", "Imran Ali"]

rows = []
i = 0
for s_no, subject in enumerate(subjects, start=1):
    for level, patterns in titles.items():
        for pattern in patterns:
            i += 1
            rows.append({
                "book_id": f"B{i:04d}",
                "title": pattern.format(subject),
                "author": authors[i % len(authors)],
                "subject": subject,
                "level": level,
                "copies_available": 0 if i % 4 == 0 else i % 5 + 1,  # every 4th book has 0
                "shelf": f"S{s_no}-{level[0]}",
            })

os.makedirs("data", exist_ok=True)
pd.DataFrame(rows).to_csv("data/library_catalogue.csv", index=False)
print(f"Created {len(rows)} books")
