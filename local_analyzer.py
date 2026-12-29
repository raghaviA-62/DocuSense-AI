"""
DocuSense AI — Built-in Local Document Analysis Engine (No API Key Required)

Provides fast, deterministic, offline analysis for all 10 DocuSense modes using
pure Python NLP heuristics (frequency scoring, sentence ranking, action/date
regex extraction, difflib comparison, and extractive Q&A).
"""

import re
import difflib
from collections import Counter

STOP_WORDS = {
    "the", "and", "for", "that", "this", "with", "from", "your", "have", "will",
    "would", "could", "should", "about", "there", "their", "they", "them", "been",
    "were", "was", "are", "is", "it", "in", "on", "at", "to", "of", "as", "by",
    "or", "an", "be", "not", "but", "can", "all", "one", "two", "more", "some",
    "also", "into", "than", "then", "when", "what", "which", "who", "how", "why",
    "may", "might", "must", "only", "very", "such", "other", "over", "after",
    "before", "between", "through", "during", "without", "within", "using", "used",
    "use", "each", "both", "well", "does", "did", "done", "has", "had", "here",
    "just", "like", "make", "made", "many", "most", "much", "need", "new", "now",
    "our", "out", "own", "per", "same", "see", "she", "his", "her", "its", "you",
    "while", "where", "because", "these", "those", "being", "any", "still", "even",
}

SIMPLE_REPLACEMENTS = {
    "utilize": "use",
    "utilizes": "uses",
    "utilization": "use",
    "implement": "put in place",
    "implementation": "rollout",
    "subsequently": "later",
    "consequently": "as a result",
    "approximately": "about",
    "demonstrate": "show",
    "demonstrates": "shows",
    "additional": "extra",
    "commence": "start",
    "terminate": "end",
    "facilitate": "help",
    "methodology": "method",
    "sufficient": "enough",
    "obtain": "get",
    "numerous": "many",
    "prioritize": "focus on",
    "prerequisite": "requirement",
    "therefore": "so",
    "however": "but",
    "furthermore": "also",
    "moreover": "also",
    "nevertheless": "still",
    "individuals": "people",
    "regarding": "about",
    "assistance": "help",
    "ensure": "make sure",
    "require": "need",
    "required": "needed",
    "objective": "goal",
    "objectives": "goals",
    "significant": "major",
    "comprehensive": "complete",
}

ACTION_PATTERN = re.compile(
    r"\b(must|should|need to|needs to|will|shall|action item|todo|to-do|deadline|"
    r"due|submit|review|complete|prepare|schedule|assign|assigned|owner|"
    r"follow up|follow-up|approve|approved|decided|decision|next step|plan to|"
    r"launch|finalize|send|update|verify|deliver|report back)\b",
    re.IGNORECASE,
)

FACT_PATTERN = re.compile(
    r"(\$\s?\d[\d,.]*|\b\d+(?:\.\d+)?%|\b20\d{2}\b|\b19\d{2}\b|"
    r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}\b|"
    r"\bQ[1-4]\b|\b\d+\s?(?:days?|weeks?|months?|years?|hours?|minutes?|users?|items?|pages?|mb|gb|kb)\b)",
    re.IGNORECASE,
)

LENGTH_COUNTS = {
    "concise": 4,
    "balanced": 6,
    "detailed": 10,
}


def _tokenize(text):
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’-]*", text)


def _content_words(text):
    return [
        w.lower().strip("'’-")
        for w in _tokenize(text)
        if len(w) >= 3 and not w.isdigit() and w.lower() not in STOP_WORDS
    ]


def _split_sentences(text):
    # Normalize line breaks while keeping bullet/table lines distinct
    raw_lines = [line.strip() for line in re.split(r"\r?\n+", text) if line.strip()]
    sentences = []
    for line in raw_lines:
        clean_line = re.sub(r"^[-*•]\s+", "", line).strip()
        if not clean_line:
            continue
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", clean_line)
        for p in parts:
            p = re.sub(r"\s+", " ", p).strip()
            if len(p) >= 20:
                sentences.append(p)
    # Fallback if text was very short
    if not sentences and text.strip():
        sentences = [re.sub(r"\s+", " ", text.strip())]
    return sentences


def _score_sentences(sentences, all_text):
    freq = Counter(_content_words(all_text))
    if not freq:
        return [(s, i, 1.0) for i, s in enumerate(sentences)]

    max_freq = max(freq.values())
    norm = {w: c / max_freq for w, c in freq.items()}
    total = len(sentences)
    scored = []
    for idx, sent in enumerate(sentences):
        words = _content_words(sent)
        if not words:
            score = 0.1
        else:
            tf_score = sum(norm.get(w, 0.0) for w in words) / (len(words) ** 0.55)
            # Mild boost for intro/conclusion and fact-bearing sentences
            pos_boost = 1.22 if idx == 0 else (1.12 if idx < 3 or idx == total - 1 else 1.0)
            fact_boost = 1.15 if FACT_PATTERN.search(sent) else 1.0
            len_penalty = 0.72 if len(sent) < 40 else (0.85 if len(sent) > 320 else 1.0)
            score = tf_score * pos_boost * fact_boost * len_penalty
        scored.append((sent, idx, score))
    return scored


def _top_sentences(sentences, all_text, count):
    if not sentences:
        return []
    scored = _score_sentences(sentences, all_text)
    picked = sorted(scored, key=lambda x: x[2], reverse=True)[:count]
    # Restore original document order for natural reading
    picked.sort(key=lambda x: x[1])
    return [p[0] for p in picked]


def _top_keywords(text, limit=8):
    freq = Counter(
        w.lower() for w in _content_words(text) if len(w) >= 4
    )
    return [w for w, _ in freq.most_common(limit)]


def _extract_facts(sentences, limit=6):
    found = []
    for s in sentences:
        if FACT_PATTERN.search(s):
            found.append(s)
        if len(found) >= limit:
            break
    return found


def _tone_intro(tone):
    mapping = {
        "general": "Prepared in clear everyday language using local extractive analysis.",
        "student": "Formatted for quick study and revision using key extracted concepts.",
        "executive": "Focused on core signals, metrics, and decisions for fast review.",
        "beginner": "Broken into short, approachable points without assuming prior knowledge.",
    }
    return mapping.get(tone, mapping["general"])


def _simplify_sentence(sentence):
    def repl(match):
        word = match.group(0)
        simple = SIMPLE_REPLACEMENTS.get(word.lower())
        if not simple:
            return word
        return simple.capitalize() if word[0].isupper() else simple

    pattern = re.compile(r"\b(" + "|".join(SIMPLE_REPLACEMENTS.keys()) + r")\b", re.IGNORECASE)
    return pattern.sub(repl, sentence)


def _format_bullets(items):
    return "\n".join(f"- {item}" for item in items)


def run_local_analysis(
    document_text,
    mode,
    question="",
    length="balanced",
    tone="general",
    target_language="Spanish",
    second_document="",
):
    count = LENGTH_COUNTS.get(length, 6)
    sentences = _split_sentences(document_text)
    keywords = _top_keywords(document_text, limit=8)
    top = _top_sentences(sentences, document_text, count)
    facts = _extract_facts(sentences, limit=max(3, count))
    word_count = len(_tokenize(document_text))
    intro_note = _tone_intro(tone)

    if mode == "summarize":
        central = top[0] if top else document_text[:280]
        themes = ", ".join(keywords[:6]) if keywords else "General content"
        conclusions = top[-1] if len(top) > 1 else "See the key points above for the document's main takeaway."
        sections = [
            "## Overview",
            f"This document contains approximately **{word_count:,} words** across **{len(sentences)} sentences**. {intro_note}",
            "",
            "## Central Topic",
            f"- **Primary Themes:** {themes}",
            f"- **Lead Statement:** {central}",
            "",
            "## Key Ideas",
            _format_bullets(top),
        ]
        if facts:
            sections.extend(["", "## Important Facts & Numbers", _format_bullets(facts[:5])])
        sections.extend(["", "## Conclusion", f"- {conclusions}"])
        return "\n".join(sections)

    if mode == "ask":
        q_words = set(_content_words(question))
        q_lower = question.lower().strip()
        if not q_words:
            q_words = {w.lower() for w in _tokenize(question) if len(w) >= 2}

        ranked = []
        for idx, sent in enumerate(sentences):
            s_words = set(_content_words(sent))
            overlap = q_words & s_words
            if not overlap:
                # Partial substring match for stems / plurals
                partial = sum(1 for qw in q_words if len(qw) >= 4 and qw[:4] in sent.lower())
                score = partial * 0.5
            else:
                score = len(overlap) * 2.0 + (len(overlap) / max(1, len(q_words)))
                if q_lower and q_lower in sent.lower():
                    score += 3.0
            if score > 0:
                ranked.append((sent, idx, score))

        if not ranked:
            return "\n".join([
                "## Answer",
                f"No direct evidence for **\"{question}\"** was found in the supplied document.",
                "",
                "## Closest Topics Present",
                f"- Main keywords in this document: {', '.join(keywords) if keywords else 'None identified'}.",
                "- Try rephrasing your question using one of the words above.",
            ])

        ranked.sort(key=lambda x: x[2], reverse=True)
        best = [r[0] for r in ranked[: max(3, count // 2 + 1)]]
        return "\n".join([
            "## Direct Answer (Grounded in Document)",
            best[0],
            "",
            "## Supporting Evidence",
            _format_bullets(best),
            "",
            "## Note",
            "- Matched locally by keyword and phrase relevance (no external API key used).",
        ])

    if mode == "key_points":
        core = top[0] if top else document_text[:280]
        questions = [s for s in sentences if s.endswith("?")][:4]
        sections = [
            "## Core Takeaway",
            f"- {core}",
            "",
            "## Top Key Points",
            _format_bullets(top),
            "",
            "## Notable Numbers, Dates, or Facts",
            _format_bullets(facts) if facts else "- No explicit dates, percentages, or numeric figures were detected.",
            "",
            "## Open Questions or Risks",
            _format_bullets(questions) if questions else "- No explicit question lines were found in the document.",
        ]
        return "\n".join(sections)

    if mode == "action_items":
        actions = [s for s in sentences if ACTION_PATTERN.search(s)]
        decisions = [s for s in actions if re.search(r"\b(decided|decision|approved|agreed|finalized)\b", s, re.I)]
        tasks = [s for s in actions if s not in decisions][:count + 2]
        blockers = [s for s in sentences if re.search(r"\b(risk|blocker|issue|problem|pending|delay|unclear|missing|gap)\b", s, re.I)][:4]

        sections = [
            "## Key Decisions Made",
            _format_bullets(decisions[:5]) if decisions else "- No explicit decision statements were detected.",
            "",
            "## Action Items & Tasks",
            _format_bullets(tasks) if tasks else "- No explicit action items were found. Review the key points below:",
        ]
        if not tasks and top:
            sections.append(_format_bullets(top[:4]))
        sections.extend([
            "",
            "## Follow-Up Questions & Blockers",
            _format_bullets(blockers) if blockers else "- No explicit blockers or risks were flagged in the text.",
        ])
        return "\n".join(sections)

    if mode == "study_notes":
        glossary = []
        used_sents = set()
        for kw in keywords[:6]:
            match = next((s for s in sentences if kw in s.lower() and s not in used_sents), None)
            if match:
                used_sents.add(match)
                glossary.append(f"**{kw.title()}**: {match}")

        quiz = []
        for i, kw in enumerate(keywords[:5], start=1):
            source = next((s for s in sentences if re.search(rf"\b{re.escape(kw)}\b", s, re.I)), None)
            if source:
                blanked = re.sub(rf"\b{re.escape(kw)}\b", "______", source, count=1, flags=re.I)
                quiz.append(f"Q{i}: Complete this statement — \"{blanked}\"  **Answer:** {kw}")
        if not quiz and top:
            quiz.append(f"Q1: Summarize the main idea of this statement: \"{top[0][:140]}...\"")

        return "\n".join([
            "## Topic Summary",
            f"- Core focus: {', '.join(keywords[:5]) if keywords else 'General topic'}",
            f"- {top[0] if top else ''}",
            "",
            "## Organized Study Notes",
            _format_bullets(top),
            "",
            "## Key Terms & Context",
            _format_bullets(glossary) if glossary else "- No recurring domain terms met the threshold.",
            "",
            "## Review Questions (Self-Check)",
            _format_bullets(quiz),
        ])

    if mode == "simplify":
        simple_points = [_simplify_sentence(s) for s in top]
        decoded = []
        lower_text = document_text.lower()
        for hard, easy in SIMPLE_REPLACEMENTS.items():
            if re.search(rf"\b{re.escape(hard)}\b", lower_text):
                decoded.append(f"**{hard}** → *{easy}*")
            if len(decoded) >= 8:
                break

        return "\n".join([
            "## What This Document Is About (In Simple Terms)",
            f"- {_simplify_sentence(top[0]) if top else document_text[:240]}",
            "",
            "## Main Points Explained Simply",
            _format_bullets(simple_points),
            "",
            "## Important Terms Decoded",
            _format_bullets(decoded) if decoded else "- The source already uses mostly straightforward vocabulary.",
            "",
            "## What Matters Most",
            f"- Focus on these key topics: **{', '.join(keywords[:5]) if keywords else 'general content'}**.",
        ])

    if mode == "email_draft":
        subject_topic = ", ".join(k.title() for k in keywords[:3]) if keywords else "Document Update"
        actions = [s for s in sentences if ACTION_PATTERN.search(s)][:4]
        return "\n".join([
            "## Suggested Subject Line",
            f"- Summary & Key Updates: {subject_topic}",
            "",
            "## Email Body",
            "Hi team,",
            f"Here is a quick summary of the shared document covering **{subject_topic}**:",
            _format_bullets(top[:max(3, count // 2 + 1)]),
            "",
            "## Key Highlights to Emphasize",
            _format_bullets(facts[:4]) if facts else _format_bullets(top[:3]),
            "",
            "## Recommended Next Steps",
            _format_bullets(actions) if actions else "- Please review the summary above and reply with any questions or feedback.",
            "",
            "Best regards,\n[Your Name]",
        ])

    if mode == "slide_outline":
        title_topic = " & ".join(k.title() for k in keywords[:2]) if keywords else "Document Overview"
        slides = [
            f"## Slide 1: {title_topic}",
            "- Document overview and core objectives",
            f"- Scope: ~{word_count:,} words · {len(sentences)} key sentences",
            "- *Speaker Note:* Open by framing why this document matters to the audience.",
        ]
        chunk_size = max(2, len(top) // 3) if len(top) >= 4 else max(1, len(top))
        slide_num = 2
        for i in range(0, len(top), chunk_size):
            chunk = top[i:i + chunk_size]
            slide_kw = _top_keywords(" ".join(chunk), limit=2)
            heading = " & ".join(k.title() for k in slide_kw) if slide_kw else f"Key Section {slide_num - 1}"
            slides.extend(["", f"## Slide {slide_num}: {heading}"])
            slides.append(_format_bullets(chunk))
            slides.append(f"- *Speaker Note:* Walk through the main point connecting {heading.lower()}.")
            slide_num += 1
        if facts:
            slides.extend([
                "",
                f"## Slide {slide_num}: Key Facts & Figures",
                _format_bullets(facts[:4]),
                "- *Speaker Note:* Highlight the measurable dates, metrics, or quantities.",
            ])
            slide_num += 1
        slides.extend([
            "",
            f"## Slide {slide_num}: Closing Takeaways",
            f"- Core themes: {', '.join(keywords[:5]) if keywords else 'Summary'}",
            "- Questions, feedback & next steps",
            "- *Speaker Note:* Invite discussion on open items.",
        ])
        return "\n".join(slides)

    if mode == "translate":
        return "\n".join([
            f"## Translation Mode ({target_language}) — Local Fallback Notice",
            f"- You are running **without an OpenAI API key**, so full neural translation into **{target_language}** is unavailable offline.",
            "- Below is the extracted English summary and key vocabulary ready to translate when an API key is added.",
            "",
            "## Structured Summary (Source Language)",
            _format_bullets(top),
            "",
            "## Key Vocabulary Terms",
            _format_bullets([f"**{k}**" for k in keywords]) if keywords else "- None identified.",
        ])

    if mode == "compare":
        sents_a = _split_sentences(document_text)
        sents_b = _split_sentences(second_document)
        set_a = {s.lower(): s for s in sents_a}
        set_b = {s.lower(): s for s in sents_b}

        shared = [set_a[k] for k in set_a.keys() & set_b.keys()]
        only_a = [set_a[k] for k in set_a.keys() - set_b.keys()]
        only_b = [set_b[k] for k in set_b.keys() - set_a.keys()]

        ratio = difflib.SequenceMatcher(None, document_text.lower(), second_document.lower()).ratio()
        pct = round(ratio * 100, 1)

        kw_a = set(_top_keywords(document_text, 10))
        kw_b = set(_top_keywords(second_document, 10))
        added_kw = sorted(kw_b - kw_a)
        removed_kw = sorted(kw_a - kw_b)

        return "\n".join([
            "## High-Level Summary of Differences",
            f"- **Text Similarity Score:** {pct}%",
            f"- **Document A:** {len(_tokenize(document_text)):,} words · {len(sents_a)} sentences",
            f"- **Document B:** {len(_tokenize(second_document)):,} words · {len(sents_b)} sentences",
            f"- **Exact Shared Sentences:** {len(shared)}",
            "",
            "## Shared / Unchanged Points",
            _format_bullets(shared[:count]) if shared else "- No exact identical sentences were found between the two documents.",
            "",
            "## Only in Document A",
            _format_bullets(only_a[:count]) if only_a else "- Nothing unique to Document A.",
            "",
            "## Only in Document B",
            _format_bullets(only_b[:count]) if only_b else "- Nothing unique to Document B.",
            "",
            "## Keyword Shifts",
            f"- **Added focus in B:** {', '.join(added_kw) if added_kw else 'None'}",
            f"- **Removed focus from A:** {', '.join(removed_kw) if removed_kw else 'None'}",
        ])

    return "## Summary\n" + _format_bullets(top)
