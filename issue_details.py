
import re

from collections import Counter

from analyzer import (
    ACTION,
    ALTERNATIVES,
    METRIC,
    WEAK,
    TYPOS,
    TERMS,
    DATE,
    first_word,
    words
)


def finding(evidence, problem, recommendation):

    return {
        "evidence": evidence,
        "problem": problem,
        "recommendation": recommendation
    }


def metric_recommendation(bullet):

    text = bullet.lower()

    if any(word in text for word in [
        "website", "application", "software",
        "website performance", "seo"
    ]):

        return (
            "If available, include the number of websites "
            "or applications delivered, actual loading-time "
            "improvements, or verified user engagement results."
        )

    if any(word in text for word in [
        "api", "integration", "rest"
    ]):

        return (
            "Include the actual number of integrations, "
            "API endpoints delivered or verified performance "
            "improvements, if these figures are available."
        )

    if any(word in text for word in [
        "invoice", "payment", "account", "finance"
    ]):

        return (
            "Consider including the number of invoices "
            "processed, accounts managed or verified "
            "payment collection results."
        )

    if any(word in text for word in [
        "customer", "client", "support"
    ]):

        return (
            "Include the actual number of clients supported, "
            "requests resolved or verified service results."
        )

    if any(word in text for word in [
        "team", "managed", "supervised", "led"
    ]):

        return (
            "If applicable, include the actual team size, "
            "number of projects managed or documented results."
        )

    if any(word in text for word in [
        "automation", "automated", "workflow"
    ]):

        return (
            "Consider including verified time saved, "
            "manual steps eliminated or processing "
            "efficiency improvements."
        )

    return (
        "Describe the outcome of this responsibility. "
        "Include an actual quantity, timeframe or "
        "measurable achievement if available."
    )


def generate_issue_details(check, result):

    check_id = check["id"]

    bullets = result["bullets"]

    lines = result["text"].splitlines()

    sections = result["sections"]

    details = []

    # ========================================
    # QUANTIFIED ACHIEVEMENTS
    # ========================================

    if check_id == "metrics":

        for bullet in bullets:

            if not METRIC.search(bullet):

                details.append(
                    finding(
                        bullet,

                        "No measurable result or recognized "
                        "quantity was detected in this statement.",

                        metric_recommendation(bullet)
                    )
                )

    # ========================================
    # REPEATED ACTION VERBS
    # ========================================

    elif check_id == "repeat_verbs":

        counts = Counter(
            first_word(bullet)
            for bullet in bullets
            if first_word(bullet) in ACTION
        )

        for verb, count in counts.items():

            if count < 3:

                continue

            alternatives = ALTERNATIVES.get(
                verb,
                "Use a more specific action verb"
            )

            matching = [
                bullet for bullet in bullets
                if first_word(bullet) == verb
            ]

            details.append(
                finding(
                    "\n".join(matching[:3]),

                    f"The action verb '{verb.title()}' "
                    f"appears {count} times.",

                    f"Consider alternatives such as "
                    f"{alternatives}. Choose only verbs "
                    "that accurately describe the work performed."
                )
            )

    # ========================================
    # WEAK OR GENERIC STATEMENTS
    # ========================================

    elif check_id == "weak":

        for bullet in bullets:

            match = WEAK.search(bullet)

            if match:

                details.append(
                    finding(
                        bullet,

                        f"The phrase '{match.group()}' "
                        "does not clearly communicate "
                        "the candidate's contribution.",

                        "Replace this phrase with the specific "
                        "action you performed. Describe what "
                        "you delivered and its outcome, "
                        "where that information is available."
                    )
                )

    # ========================================
    # MISSING ACTION VERBS
    # ========================================

    elif check_id == "verbs":

        for bullet in bullets:

            verb = first_word(bullet)

            if verb not in ACTION:

                details.append(
                    finding(
                        bullet,

                        f"The statement begins with '{verb}' "
                        "instead of a recognized action verb.",

                        "Begin with a verb that accurately "
                        "describes your contribution, such as "
                        "Developed, Coordinated, Implemented "
                        "or Managed, where appropriate."
                    )
                )

    # ========================================
    # SHORT OR LONG BULLETS
    # ========================================

    elif check_id == "bullet_length":

        for bullet in bullets:

            count = len(words(bullet))

            if count < 5:

                details.append(
                    finding(
                        bullet,

                        f"This statement contains only "
                        f"{count} words.",

                        "Explain the responsibility, tools "
                        "used, purpose or actual outcome."
                    )
                )

            elif count > 45:

                details.append(
                    finding(
                        bullet,

                        f"This statement contains "
                        f"{count} words and may be "
                        "difficult to scan.",

                        "Split the statement into two "
                        "shorter bullets, each describing "
                        "one main responsibility or achievement."
                    )
                )

    # ========================================
    # COMMON SPELLING ERRORS
    # ========================================

    elif check_id == "typos":

        for line in lines:

            for match in re.finditer(
                r"\b[A-Za-z]+\b",
                line
            ):

                original = match.group()

                correct = TYPOS.get(
                    original.lower()
                )

                if correct:

                    details.append(
                        finding(
                            line,

                            f"Possible spelling error: "
                            f"'{original}'.",

                            f"Replace '{original}' "
                            f"with '{correct}' if appropriate."
                        )
                    )

    # ========================================
    # DUPLICATED WORDS
    # ========================================

    elif check_id == "doubles":

        for line in lines:

            matches = re.finditer(
                r"\b([A-Za-z]+)\s+\1\b",
                line,
                re.I
            )

            for match in matches:

                corrected = (
                    line[:match.start()]
                    + match.group(1)
                    + line[match.end():]
                )

                details.append(
                    finding(
                        line,

                        f"The word '{match.group(1)}' "
                        "appears consecutively.",

                        f"Suggested correction: {corrected}"
                    )
                )

    # ========================================
    # TECHNICAL TERMINOLOGY
    # ========================================

    elif check_id == "capitalization":

        for line in lines:

            for term, correct in TERMS.items():

                pattern = (
                    r"(?<![\w.])"
                    + re.escape(term)
                    + r"(?![\w.])"
                )

                for match in re.finditer(
                    pattern,
                    line,
                    re.I
                ):

                    original = match.group()

                    if original == correct:

                        continue

                    details.append(
                        finding(
                            line,

                            f"Inconsistent technical "
                            f"capitalization: '{original}'.",

                            f"Use the standard spelling "
                            f"'{correct}'."
                        )
                    )

    # ========================================
    # BULLET PUNCTUATION
    # ========================================

    elif check_id == "punct":

        with_punctuation = [
            bullet for bullet in bullets
            if bullet.rstrip().endswith(
                (".", "!", "?")
            )
        ]

        without_punctuation = [
            bullet for bullet in bullets
            if not bullet.rstrip().endswith(
                (".", "!", "?")
            )
        ]

        use_punctuation = (
            len(with_punctuation)
            >= len(without_punctuation)
        )

        inconsistent = (
            without_punctuation
            if use_punctuation
            else with_punctuation
        )

        for bullet in inconsistent:

            corrected = (
                bullet.rstrip() + "."
                if use_punctuation
                else bullet.rstrip(".!?")
            )

            details.append(
                finding(
                    bullet,

                    "This bullet uses a different "
                    "punctuation style from other bullets.",

                    f"For consistent formatting, "
                    f"consider: {corrected}"
                )
            )

    # ========================================
    # FIRST-PERSON PRONOUNS
    # ========================================

    elif check_id == "person":

        for bullet in bullets:

            match = re.search(
                r"\b(?:I|my|me|we|our)\b",
                bullet,
                re.I
            )

            if match:

                details.append(
                    finding(
                        bullet,

                        f"First-person wording "
                        f"'{match.group()}' detected.",

                        "Use a concise action-led sentence "
                        "without unnecessary personal pronouns."
                    )
                )

    # ========================================
    # DUPLICATE SKILLS
    # ========================================

    elif check_id == "skill_dupes":

        skill_lines = sections.get(
            "skills", []
        )

        skills = [
            item.strip(" •-")
            for item in re.split(
                r"[,;|\n]",
                "\n".join(skill_lines)
            )
            if item.strip(" •-")
        ]

        counts = Counter(
            skill.casefold()
            for skill in skills
        )

        for skill, count in counts.items():

            if count > 1:

                details.append(
                    finding(
                        f"{skill} — {count} occurrences",

                        "The same skill appears more "
                        "than once in the skills section.",

                        f"Keep one appropriate entry "
                        f"for '{skill}'."
                    )
                )

    # ========================================
    # DATE CONSISTENCY
    # ========================================

    elif check_id == "dates":

        for line in sections.get(
            "experience", []
        ):

            for start, end in DATE.findall(line):

                if end.isdigit() and int(end) < int(start):

                    details.append(
                        finding(
                            line,

                            "The detected employment "
                            "end year occurs before its start year.",

                            "Verify the actual employment "
                            "dates and correct the date range."
                        )
                    )

    # ========================================
    # WORK EXPERIENCE ORDER
    # ========================================

    elif check_id == "chronology":

        date_lines = [
            line
            for line in sections.get(
                "experience", []
            )
            if DATE.search(line)
        ]

        details.append(
            finding(
                "\n".join(date_lines[:6]),

                "The detected start years are not "
                "arranged consistently from newest to oldest.",

                "Review the sequence of employment records. "
                "Normally, the latest role should appear first. "
                "Overlapping roles may be valid."
            )
        )

    # ========================================
    # SHORT PROFESSIONAL SUMMARY
    # ========================================

    elif check_id == "summary":

        summary = " ".join(
            sections.get("summary", [])
        )

        details.append(
            finding(
                summary,

                f"The detected summary contains "
                f"{len(words(summary))} words.",

                "Consider a concise summary covering your "
                "profession, actual experience, core skills "
                "and relevant strengths."
            )
        )

    # ========================================
    # MISSING RESUME SECTIONS
    # ========================================

    elif check_id in [
        "experience", "education", "skills"
    ]:

        section_name = {
            "experience": "Work Experience or Projects",
            "education": "Education",
            "skills": "Technical Skills or Skills"
        }[check_id]

        details.append(
            finding(
                "Recognized sections: "
                + (", ".join(sections) or "None"),

                f"A nonempty '{section_name}' section "
                "could not be reliably identified.",

                f"Verify that the resume contains a clear "
                f"'{section_name}' heading with appropriate "
                "information underneath."
            )
        )

    # ========================================
    # CONTACT INFORMATION
    # ========================================

    elif check_id == "email":

        details.append(
            finding(
                "No email address detected near the "
                "top of the extracted resume.",

                "Recruiters or automated systems "
                "may not easily locate the email address.",

                "Place your existing professional email "
                "address in the main resume body, "
                "immediately below your name."
            )
        )

    elif check_id == "phone":

        details.append(
            finding(
                "No likely phone number detected "
                "near the top of the extracted resume.",

                "The contact number may be missing "
                "or stored in an inaccessible element.",

                "Add your reachable phone number "
                "below your name and email address "
                "in the main text of the document."
            )
        )

    # ========================================
    # FORMATTING CHECKS AND OTHER FINDINGS
    # ========================================

    if not details:

        evidence = "\n".join(
            check["evidence"]
        )

        details.append(
            finding(
                evidence,

                f"The '{check['title']}' check "
                "identified a potential issue.",

                check["fix"]
            )
        )

    # REMOVE EXACT DUPLICATE FINDINGS

    unique = []

    seen = set()

    for item in details:

        key = (
            item["evidence"],
            item["recommendation"]
        )

        if key not in seen:

            seen.add(key)
            unique.append(item)

    return unique[:6]


def enrich_findings(result):

    for check in result["issues"]:

        check["findings"] = generate_issue_details(
            check,
            result
        )

    return result
