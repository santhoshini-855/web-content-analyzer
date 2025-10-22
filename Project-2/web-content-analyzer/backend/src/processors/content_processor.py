import sys, os
sys.path.append(os.path.dirname(__file__))


def load_raw_quotes():
    file_path = os.path.join(os.path.dirname(__file__), "../data/raw/quotes.txt")
    if not os.path.exists(file_path):
        return []
    with open(file_path, "r", encoding="utf-8") as f:
        quotes = f.readlines()
    return [q.strip() for q in quotes]

def clean_quotes(quotes_list):
    cleaned = []
    for q in quotes_list:
        q = q.replace("\n", "").strip()
        if q:
            cleaned.append(q)
    return cleaned

def structure_quotes(quotes_list):
    structured = []
    for q in quotes_list:
        if "—" in q:
            text, author = q.split("—", 1)
        else:
            text, author = q, "Unknown"
        structured.append({"text": text.strip(), "author": author.strip()})
    return structured

def get_structured_quotes():
    raw = load_raw_quotes()
    cleaned = clean_quotes(raw)
    structured = structure_quotes(cleaned)
    return structured


def analyze_content(text, top_n_keywords: int = 8) -> dict:
    """Analyze text and return a simple NLP summary.

    Signature: analyze_content(text: str, top_n_keywords: int = 8) -> dict

    Args:
        text: input text to analyze. For backward compatibility a list of
            strings (quotes) is also accepted and will be joined.
        top_n_keywords: how many keywords to return.

    Returns:
        dict with keys: summary (str), keywords (list[str]), sentiment (one of
        'positive', 'negative', 'neutral').

    Empty or None input returns empty summary, empty keywords, and 'neutral'.
    """
    import re
    import string
    from collections import Counter

    # Normalize input to a single text string; accept list[str] for backward compatibility
    if isinstance(text, list):
        text = "\n".join([str(t).strip() for t in text if t])
    else:
        text = (text or "").strip()

    if not text:
        return {"summary": "", "keywords": [], "sentiment": "neutral"}

    # Helper: sentence splitter
    def _first_sentences(s, n=2):
        parts = re.split(r'(?<=[.!?])\s+', s)
        return " ".join(parts[:n]).strip()

    # Try TextBlob if available
    try:
        from textblob import TextBlob

        tb = TextBlob(text)
        # summary: use first 2 sentences as a light summary
        summary = _first_sentences(text, n=2)
        # keywords: noun phrases (if available) then fallback to most common words
        noun_phrases = []
        try:
            noun_phrases = list(tb.noun_phrases)
        except Exception:
            noun_phrases = []

        if noun_phrases:
            keywords = [p.strip() for p in noun_phrases][:top_n_keywords]
        else:
            # simple freq-based keywords
            tokens = [w.strip(string.punctuation).lower() for w in re.findall(r"\w+", text)]
            stop = set(('the','and','is','in','it','of','to','a','that','on','for','with','as','are'))
            tokens = [t for t in tokens if t and t not in stop]
            counts = Counter(tokens)
            keywords = [k for k,_ in counts.most_common(top_n_keywords)]

        # sentiment polarity: map to positive/negative/neutral
        try:
            polarity = tb.sentiment.polarity
            if polarity > 0.1:
                sentiment = 'positive'
            elif polarity < -0.1:
                sentiment = 'negative'
            else:
                sentiment = 'neutral'
        except Exception:
            sentiment = 'neutral'

        return {"summary": summary, "keywords": keywords, "sentiment": sentiment}
    except Exception:
        # TextBlob not available; continue to transformers or heuristic
        pass

    # Try transformers if installed (but don't force downloads)
    try:
        from transformers import pipeline

        sentiment_pipeline = None
        summarizer = None
        try:
            sentiment_pipeline = pipeline('sentiment-analysis')
        except Exception:
            sentiment_pipeline = None
        try:
            summarizer = pipeline('summarization')
        except Exception:
            summarizer = None

        # summary
        if summarizer and len(text) > 200:
            try:
                sres = summarizer(text, max_length=130, min_length=30, truncation=True)
                summary = sres[0].get('summary_text', _first_sentences(text, n=2))
            except Exception:
                summary = _first_sentences(text, n=2)
        else:
            summary = _first_sentences(text, n=2)

        # keywords via simple freq (transformers doesn't provide keywords directly)
        tokens = [w.strip(string.punctuation).lower() for w in re.findall(r"\w+", text)]
        stop = set(('the','and','is','in','it','of','to','a','that','on','for','with','as','are'))
        tokens = [t for t in tokens if t and t not in stop]
        counts = Counter(tokens)
        keywords = [k for k,_ in counts.most_common(top_n_keywords)]

        # sentiment
        sentiment = 'neutral'
        if sentiment_pipeline:
            try:
                s = sentiment_pipeline(text[:1000])
                if isinstance(s, list) and s:
                    lab = s[0].get('label','')
                    if 'POS' in lab or lab.lower().startswith('positive'):
                        sentiment = 'positive'
                    elif 'NEG' in lab or lab.lower().startswith('negative'):
                        sentiment = 'negative'
                    else:
                        sentiment = 'neutral'
            except Exception:
                sentiment = 'neutral'

        return {"summary": summary, "keywords": keywords, "sentiment": sentiment}
    except Exception:
        # Fallback heuristic: simple summarization, freq keywords, lexicon sentiment
        tokens = [w.strip(string.punctuation).lower() for w in re.findall(r"\w+", text)]
        stop = set(('the','and','is','in','it','of','to','a','that','on','for','with','as','are'))
        tokens = [t for t in tokens if t and t not in stop]
        counts = Counter(tokens)
        keywords = [k for k,_ in counts.most_common(top_n_keywords)]
        summary = _first_sentences(text, n=2)

        # Very small sentiment lexicon
        pos_words = set(('good','great','excellent','positive','fortunate','correct','superior','happy'))
        neg_words = set(('bad','poor','sad','negative','unfortunate','wrong','inferior','angry','terrible'))
        pos_count = sum(1 for t in tokens if t in pos_words)
        neg_count = sum(1 for t in tokens if t in neg_words)
        if pos_count > neg_count:
            sentiment = 'positive'
        elif neg_count > pos_count:
            sentiment = 'negative'
        else:
            sentiment = 'neutral'

        return {"summary": summary, "keywords": keywords, "sentiment": sentiment}
