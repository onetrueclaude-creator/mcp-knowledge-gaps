"""Concept noise filter — rejects UI artifacts, web boilerplate, and generic English.

Extracted and generalized from Gnosia's engine/thinking.py._is_valid_concept.
The Turkish-specific and Gnosia-specific noise was removed; what remains is
domain-agnostic: HTML/UI leakage, multilingual sidebars, and common English
words that aren't research topics.
"""
from __future__ import annotations


# Concepts that should always be rejected — high-confidence noise from web
# scraping, RSS feeds, and Wikipedia language sidebars.
NOISE_CONCEPTS: frozenset[str] = frozenset({
    # Wikipedia language sidebar labels
    "shqip", "sicilianu", "livvinkarjala", "seeltersk", "occitan",
    "svenska", "deutsch", "français", "español", "italiano",
    "português", "polski", "norsk", "català", "euskara", "dansk",
    # English web boilerplate
    "cookie policy", "privacy policy", "terms of service", "contact us",
    "about us", "copyright", "all rights reserved", "subscribe",
    "newsletter", "advertisement", "sponsored",
    # Common English words that leak into bold text but aren't research topics
    "wikipedia", "each", "from", "also", "many", "such", "much",
    "other", "more", "most", "some", "over", "both", "very",
    "first", "last", "next", "even", "only", "just", "like",
    "well", "still", "made", "make", "used", "using", "given",
    "known", "called", "based", "often", "several", "various",
    "including", "specific", "different", "particular", "general",
    "common", "important", "however", "example", "examples",
    "following", "related", "between", "within", "through",
    "during", "before", "after", "while", "where", "which",
    "about", "above", "below", "further", "then", "than",
    "here", "there", "when", "what", "with", "that", "this",
    "these", "those", "their", "them", "they", "have", "been",
    "would", "could", "should", "being", "having", "does",
    "into", "were", "will", "same", "among", "together",
    # Generic single-word concepts that yield garbage research topics
    "home", "action", "financial", "models", "data", "location",
    "value", "explained", "real", "free", "problem", "loss",
    "cognitive", "android", "social", "science", "latin", "back",
    "list", "central", "once", "education", "academic",
    "platform", "powered", "beta", "help", "service",
    "performance", "effects", "natural", "graph", "theme",
    "category", "alpha", "strategy", "momentum", "recovery",
    "method", "development", "studies", "process", "table",
    "implementation", "selection", "title", "beginning",
    "depending", "mobile", "class", "market",
})


_UI_VERBS_LEAD = frozenset({
    "get", "view", "enter", "submit", "close",
    "browse", "explore", "discover",
    "download", "install", "skip", "dismiss",
})

_DANGLING_END = frozenset({"also", "this", "that", "these", "those"})

_SOLE_REJECT = frozenset({
    "this", "that", "these", "those", "there", "here",
    "what", "which", "who", "when", "how", "why",
    "also", "more", "less", "other", "they", "them",
    "some", "any", "all", "many", "much", "few", "several",
    "unlike", "like", "similar", "different", "whatever",
    "find", "finds", "found", "take", "takes", "make",
    "gives", "show", "shows", "said", "says", "seen",
    "research", "explanation", "types", "type", "kind",
    "ways", "way", "time", "times", "day", "days",
    # Month names
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
    # Generic/structural
    "sources", "summary", "meaning", "merriam",
    "webster", "however", "definition", "example",
    "examples", "auto", "relevance", "explore", "discover",
    "references", "citation", "further", "additional",
    "related", "various", "general", "specific",
    "information", "content", "section", "topic", "article",
    # Common generic nouns/adjectives
    "domain", "benefits", "instead", "both", "study",
    "understanding", "primary", "dictionary", "causes",
    "since", "although", "individuals", "human", "written",
    "english", "words", "word", "things", "thing",
    "person", "people", "year", "years", "week", "weeks",
    "month", "months", "part", "parts", "new", "old",
    "first", "second", "third", "last", "next", "previous",
    "about", "between", "through", "within", "without",
    "because", "therefore", "thus", "hence", "while",
    "during", "after", "before", "above", "below",
    "essentially", "basically", "typically", "usually",
    "often", "sometimes", "always", "never",
    "important", "useful", "helpful", "good", "bad",
    "large", "small", "high", "low", "simple", "complex",
    "effective", "efficient", "common", "rare",
})

_COMMON_ENGLISH = frozenset({
    "where", "google", "stack", "formula", "overview", "introduction",
    "implied", "note", "notes", "contents", "calculate", "frontiers",
    "american", "habitual", "origin", "fewer", "cambridge", "dictionary",
    "background", "chapter", "paragraph", "abstract", "conclusion",
    "references", "appendix", "index", "footnote", "page", "pages",
    "site", "sites", "link", "links", "url", "urls",
    "text", "texts", "word", "phrase", "sentence", "sentences",
    "is", "are", "was", "were", "be", "been", "being", "have", "has",
    "had", "having", "do", "does", "did", "doing", "done", "will",
    "would", "should", "could", "might", "may", "must", "can", "cannot",
    "get", "got", "gotten", "keeping", "keep", "kept",
    "put", "putting", "let", "letting", "go", "going", "gone",
    "come", "coming", "came", "see", "saw", "seeing", "seen",
    "know", "known", "knew", "knowing", "think", "thought", "thinking",
    "look", "looking", "looked", "want", "wanted", "use", "used", "using",
    "work", "working", "worked", "call", "called", "try", "tried",
    "ask", "asked", "need", "needed", "feel", "felt", "become",
    "leave", "mean", "turn", "start", "show",
    "play", "run", "move", "live", "believe", "hold", "bring",
    "happen", "write", "provide", "sit", "stand", "lose", "pay",
    "meet", "include", "continue", "set", "learn", "change",
    "lead", "watch", "follow", "stop", "create", "speak", "read",
    "allow", "add", "spend", "grow", "open", "walk", "win", "offer",
    "remember", "consider", "appear", "buy", "wait", "serve",
    "die", "send", "expect", "build", "stay", "fall", "cut",
    "reach", "kill", "remain", "suggest", "raise", "pass",
    "sell", "require", "report", "decide", "pull",
    "with", "about", "your", "his", "her", "our", "their", "its",
    "my", "me", "him", "us", "you", "we",
    "today", "yesterday", "tomorrow", "monitoring", "directed",
    "training", "description", "selective", "synonyms", "scientific",
    "learner", "download", "upload", "online", "offline",
    "new", "old", "fast", "slow", "big", "small", "long", "short",
    "high", "low", "good", "bad", "right", "wrong", "true", "false",
    "open", "closed", "full", "empty", "early", "late",
    "simply", "simple", "easy", "hard", "tough",
})

_NOISE_PHRASES = (
    "search please", "click here", "toggle ", "auto ",
    "sign up", "sign in", "log in", "log out", "submit form",
    "loading...", "subscribe to", "cookie policy",
    "advertisement", "sponsored content",
    "investopedia", "wikipedia says", "britannica",
    "bookshop", "homepage", "footer", "sidebar",
    "official site", "external site",
    "ask anything", "homework help", "more resources",
    "last updated", "save word", "news article",
)

_FORBIDDEN_ANYWHERE = frozenset({
    "powered", "sponsored", "advertisement", "advertising",
    "click", "subscribe", "signup", "login",
    "sidebar", "footer", "header", "navbar",
    "checkbox", "dropdown", "tooltip",
    "trending", "viral",
})

_TRAILING_NOISE_NOUNS = frozenset({
    "view", "menu", "button", "link", "tab",
    "panel", "pane", "widget", "icon",
    "examples", "guide", "draft",
})

_GENERIC_PHRASES = frozenset({
    "how it works", "what it is", "main idea",
    "key idea", "the concept", "the definition",
    "some examples", "in general", "in summary",
    "in conclusion", "the topic", "the article",
    "what is it", "getting started",
})


def is_valid_concept(concept: str) -> bool:
    """Return True if the concept looks like a real research topic (not UI noise).

    Rejection rules (OR — any one fires):
      * Longer than 60 chars or contains newlines
      * More than 8 words (sentence fragment, not concept)
      * In the NOISE_CONCEPTS high-confidence blocklist
      * Contains a noise phrase substring ("click here", "wikipedia says", ...)
      * Starts with a UI action verb ("Get X", "View Source Based")
      * Ends with a dangling grammatical word when >= 3 words
      * A sole or 2-word phrase made entirely of common-English / sole-reject words
      * Contains a forbidden-anywhere word ("powered", "subscribe", ...)
      * Ends with a UI/meta-content noun ("split view", "reference guide", ...)
      * Exactly matches a generic phrase ("how it works", "getting started", ...)
    """
    c = concept.lower().strip()

    if not c or len(c) > 60 or "\n" in c:
        return False

    words = c.split()
    if not words or len(words) > 8:
        return False

    if c in NOISE_CONCEPTS:
        return False

    if c in _GENERIC_PHRASES:
        return False

    for phrase in _NOISE_PHRASES:
        if phrase in c:
            return False

    if len(words) >= 2 and words[0] in _UI_VERBS_LEAD:
        return False

    if len(words) >= 3 and words[-1] in _DANGLING_END:
        return False

    if len(words) == 1:
        if words[0] in _SOLE_REJECT or words[0] in _COMMON_ENGLISH:
            return False

    if len(words) == 2 and words[0] in _SOLE_REJECT and words[1] in _SOLE_REJECT:
        return False

    if len(words) >= 2 and words[0] in {"what", "how"} and words[1] in {"is", "are", "to", "does", "do"}:
        return False

    if len(words) >= 2 and words[0] in _COMMON_ENGLISH:
        return False

    if any(w in _FORBIDDEN_ANYWHERE for w in words):
        return False

    if len(words) >= 2 and words[-1] in _TRAILING_NOISE_NOUNS:
        return False

    return True
