import json
import os

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

MODEL = "openai/gpt-oss-20b"
COLUMNS = ["book_id", "title", "author", "subject", "level", "copies_available", "shelf"]
SAMPLE_PATH = "data/library_catalogue.csv"

FILTER_PROMPT = """You convert a college student's library request into search filters.
Input is JSON with "request", "subjects" and "levels".
Return only raw JSON: {"subject": string|null, "level": string|null, "available_only": boolean, "keyword": string|null}
Rules:
- subject and level must be copied exactly from the lists, or be null.
- Map short forms and misspellings (e.g. "databse", "database") to the matching listed subject.
- available_only is true only if the student asks for books available now.
- keyword is a specific book title or author named in the request. If the request is about a topic
  that is not in the subject list, put that topic in keyword. Otherwise null.
- If the request looks like a book title (e.g. "Introduction to DBMS"), put the full title in keyword and set subject and level to null.
- Do not repeat the subject or level in keyword.
- Never state availability and never invent books, authors or ISBNs."""

REASON_PROMPT = """Input is JSON with a student's "request" and a list of "books".
For each book write one short line on why it fits, using only the given fields.
Do not mention availability, copies or ISBNs. Do not add books.
Return only raw JSON: {"reasons": [{"book_id": string, "reason": string}]}"""

RELATED_PROMPT = """Input is JSON with a student's "request" that matched no books, and a list of "subjects".
Pick up to 3 related subjects, copied exactly from the list. If none are related, return an empty list.
Return only raw JSON: {"subjects": [string]}"""

FOOTER = ("Availability comes only from the catalogue data. AI interprets requests and writes text. "
          "Review AI output. Use synthetic or public data only.")


def get_api_key():
    load_dotenv()
    try:
        key = st.secrets["GROQ_API_KEY"]
    except Exception:  # no secrets file or no such key
        key = None
    return key or os.getenv("GROQ_API_KEY")


def call_ai(prompt, payload):
    """Call Groq and return a dict, or None after showing an error. Good replies are cached."""
    user_text = json.dumps(payload)
    cache = st.session_state.setdefault("ai_cache", {})
    if (prompt, user_text) in cache:
        return cache[(prompt, user_text)]
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": prompt},
                      {"role": "user", "content": user_text}],
            temperature=0,
            reasoning_effort="low",
            response_format={"type": "json_object"},
            max_completion_tokens=2000,
        )
        text = (response.choices[0].message.content or "").strip()
    except Exception as e:
        st.error(f"Groq API error: {e}")
        return None
    if not text:
        st.error("The AI returned an empty result. Please try again.")
        return None
    # strip code fences before parsing
    text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError
    except ValueError:
        st.error("The AI returned invalid output. Please try again.")
        return None
    cache[(prompt, user_text)] = data
    return data


def load_catalogue(source):
    try:
        df = pd.read_csv(source, dtype=str)
    except pd.errors.EmptyDataError:
        st.error("The file is empty.")
        st.stop()
    except Exception as e:
        st.error(f"Could not read the file: {e}")
        st.stop()
    df.columns = df.columns.str.strip()
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        st.error(f"Missing required column(s): {', '.join(missing)}")
        st.stop()
    if df.empty:
        st.error("The file has no book rows.")
        st.stop()
    df = df[COLUMNS].fillna("")
    for col in ["book_id", "title", "author", "subject", "level", "shelf"]:
        df[col] = df[col].str.strip()
    df["level"] = df["level"].str.title()
    copies = pd.to_numeric(df["copies_available"], errors="coerce")
    bad = ~((copies >= 0) & (copies % 1 == 0))
    if bad.any():
        st.warning(f"{bad.sum()} row(s) have invalid copies_available. They are treated as 0.")
    df["copies_available"] = copies.mask(bad, 0).astype(int)
    return df


def check_filters(raw, subjects, levels):
    """Keep only values that really exist in the CSV."""
    clean = {"rejected": False}
    for key, allowed in [("subject", subjects), ("level", levels)]:
        value = raw.get(key)
        clean[key] = value if value in allowed else None
        if value and value not in allowed:
            st.warning(f"Ignored unknown {key} from AI: {value}")
            clean["rejected"] = True
    clean["available_only"] = raw.get("available_only") is True
    keyword = raw.get("keyword")
    clean["keyword"] = keyword.strip() if isinstance(keyword, str) else ""
    return clean


def search(df, f):
    # A request with nothing usable must not return the whole catalogue
    usable = f["subject"] or f["level"] or f["keyword"] or f["available_only"]
    if not usable or (f["rejected"] and not (f["subject"] or f["keyword"])):
        return df.iloc[0:0]
    result = df
    if f["subject"]:
        result = result[result["subject"] == f["subject"]]
    if f["level"]:
        result = result[result["level"] == f["level"]]
    if f["available_only"]:
        result = result[result["copies_available"] > 0]
    if f["keyword"]:
        in_title = result["title"].str.contains(f["keyword"], case=False, regex=False)
        in_author = result["author"].str.contains(f["keyword"], case=False, regex=False)
        result = result[in_title | in_author]
    return result


def show_results(result, request):
    top = result.head(10)
    # copies_available is deliberately NOT sent
    books = top[["book_id", "title", "subject", "level"]].to_dict("records")
    data = call_ai(REASON_PROMPT, {"request": request, "books": books}) or {}
    reasons = {}
    items = data.get("reasons")
    for item in items if isinstance(items, list) else []:
        if isinstance(item, dict) and item.get("book_id") in set(top["book_id"]):
            reasons[item["book_id"]] = str(item.get("reason", ""))

    # availability is computed here, from the CSV only
    table = pd.DataFrame({
        "title": result["title"],
        "author": result["author"],
        "shelf": result["shelf"],
        "availability": result["copies_available"].apply(
            lambda n: f"Available ({n})" if n > 0 else "Reserve only"),
        "why it fits": result["book_id"].map(reasons).fillna("-"),
    })

    def highlight(row):
        style = "background-color: #ffe0b2; color: #000" if row["availability"] == "Reserve only" else ""
        return [style] * len(row)

    st.success(f"{len(result)} matching book(s). AI reasons are shown for the top 10.")
    st.dataframe(table.style.apply(highlight, axis=1), hide_index=True)


# ---------- UI ----------
st.set_page_config(page_title="Library Catalogue Search Assistant", layout="wide")
st.title("📚 Library Catalogue Search Assistant")
st.caption(FOOTER)  # also here, because st.stop() can end the page early

api_key = get_api_key()
if not api_key:
    st.error("GROQ_API_KEY is missing. Add it to .env or to Streamlit Secrets.")
    st.stop()
client = Groq(api_key=api_key)

uploaded = st.file_uploader("Upload library_catalogue.csv", type="csv")
use_sample = st.checkbox("Use sample data")
if use_sample:
    df = load_catalogue(SAMPLE_PATH)
elif uploaded:
    df = load_catalogue(uploaded)
else:
    st.info("Upload a CSV or tick 'Use sample data'.")
    st.caption(FOOTER)
    st.stop()

with st.expander("Preview catalogue"):
    st.dataframe(df, hide_index=True)

subjects = sorted(s for s in df["subject"].unique() if s)
levels = sorted(l for l in df["level"].unique() if l)
side_level = st.sidebar.selectbox("Level", ["All"] + levels)
side_available = st.sidebar.checkbox("Available only")

request = st.text_input("What are you looking for?", placeholder="beginner book on DBMS available now")
if st.button("Search"):
    st.session_state.pop("search", None)
    if not request.strip():
        st.warning("Please type a request.")
    else:
        raw = call_ai(FILTER_PROMPT, {"request": request, "subjects": subjects, "levels": levels})
        if raw is not None:
            st.session_state["search"] = (request, raw)

if "search" in st.session_state:
    last_request, raw = st.session_state["search"]
    filters = check_filters(raw, subjects, levels)
    result = search(df, filters)
    if side_level != "All":
        result = result[result["level"] == side_level]
    if side_available:
        result = result[result["copies_available"] > 0]

    if result.empty:
        st.error("No matching book found")
        data = call_ai(RELATED_PROMPT, {"request": last_request, "subjects": subjects})
        if data is not None:
            found = data.get("subjects")
            related = [s for s in found if s in subjects][:3] if isinstance(found, list) else []
            if related:
                st.info("Related subjects you can try: " + ", ".join(related))
            else:
                st.info("No related subjects found in this catalogue.")
    else:
        show_results(result, last_request)

st.caption(FOOTER)
