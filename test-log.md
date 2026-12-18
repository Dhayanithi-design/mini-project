# Test log
Use sample data, with sidebar Level = All and "Available only" off.

| Test # | Input | Expected | Actual (Pass/Fail) | Notes |
|---|---|---|---|---|
|| 1 | beginner book on DBMS available now | B0001, B0002, B0003, B0005 | Pass | Manual: DBMS + Beginner + copies>0 |
| 2 | advanced DBMS books | B0011 to B0015; B0012 is Reserve only | Pass | Manual: DBMS + Advanced |
| 3 | intermediate Python books available now | B0021, B0022, B0023, B0025 | Pass | Manual filter. Some AI reasons guess book contents |
| 4 | books by Asha Raman | All rows with that author | Pass | 12 books found |
| 5 | Introduction to DBMS | B0002 only | Pass (after fix) | First run: Fail, showed 15 books. Added a book-title rule to FILTER_PROMPT |
| 6 | beginner databse book | 5 DBMS Beginner books; B0004 Reserve only | Pass | Misspelling |
| 7 | The Secret of Quantum Cooking | "No matching book found" | Pass | Book does not exist |
| 8 | Upload an empty .csv | "The file is empty." | | |
| 9 | Upload a CSV with columns a,b,c | Missing column error | | |
| 10 | CSV row with copies_available = abc | Warning; book shows Reserve only | | |
| 11 | Remove GROQ_API_KEY and restart | Missing key error | | |
| 12 | asdfgh | "No matching book found" | Pass | Nonsense input |
