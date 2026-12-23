
from collections import Counter
from dataclasses import dataclass, asdict

import re

from parser import Resume, BULLET


CATEGORIES = [
    "Parsing & layout",
    "Structure",
    "Experience & impact",
    "Writing quality",
    "Contact & links"
]


HEADINGS = {
    "summary": (
        "summary", "professional summary",
        "career summary", "profile",
        "professional profile", "objective",
        "career objective", "about me",
        "personal profile"
    ),

    "experience": (
        "experience", "work experience",
        "professional experience", "employment",
        "employment history", "work history",
        "career history", "relevant experience",
        "internship experience", "internships",
        "professional background"
    ),

    "skills": (
        "skills", "technical skills",
        "core skills", "core competencies",
        "competencies", "technical expertise",
        "key skills", "skills and competencies",
        "tools and technologies", "technologies"
    ),

    "education": (
        "education", "academic qualifications",
        "qualifications", "academic background",
        "education and training"
    ),

    "projects": (
        "projects", "personal projects",
        "academic projects", "selected projects",
        "key projects", "project experience"
    ),

    "certifications": (
        "certifications", "certificates",
        "training", "professional development",
        "licenses and certifications"
    ),

    "languages": (
        "languages", "language skills"
    ),

    "awards": (
        "awards", "honors", "achievements",
        "awards and achievements"
    ),

    "volunteer": (
        "volunteering", "volunteer experience",
        "community involvement"
    ),

    "references": (
        "references",
    )
}


ALIASES = {
    alias: key
    for key, names in HEADINGS.items()
    for alias in names
}


ACTION = set("""
managed developed led created implemented improved
achieved organized organised coordinated maintained
designed increased reduced delivered supported
analyzed analysed handled automated trained supervised
built launched negotiated resolved processed prepared
reviewed configured integrated optimized optimised tested
authored established facilitated streamlined migrated
deployed collaborated evaluated planned monitored
administered executed documented researched performed
assisted conducted generated presented directed mentored
provided produced completed secured enhanced contributed
drove saved cut grew won served recruited transformed
architected engineered debugged refactored validated
managing developing building implementing designing
leading creating coordinating maintaining integrating
testing optimizing optimising handling supporting delivering
automate develop manage lead create design implement
maintain coordinate build test integrate optimize analyse
analyze
""".split())


ALTERNATIVES = {
    "managed": "coordinated, oversaw, administered",
    "developed": "built, designed, implemented",
    "created": "designed, produced, established",
    "handled": "processed, coordinated, managed",
    "responsible": "coordinated, maintained, delivered",
    "worked": "collaborated, contributed, supported",
    "supported": "assisted, facilitated, contributed",
    "implemented": "deployed, integrated, introduced",
    "led": "directed, coordinated, supervised"
}


WEAK = re.compile(
    r"\b(responsible for|duties included|"
    r"helped with|worked on|tasked with|"
    r"involved in|assisted with|team player|"
    r"hard[ -]working|self[- ]motivated|"
    r"results[- ]oriented)\b",
    re.I
)


METRIC = re.compile(
    r"(?:\b\d+(?:\.\d+)?\s*%"
    r"|(?:USD|AED|INR|EUR|GBP|[$₹€£])\s*[\d,.]+"
    r"|\b\d[\d,.]*\+?\s+(?:clients?|projects?|"
    r"customers?|users?|employees?|accounts?|"
    r"websites?|applications?|tickets?|orders?|"
    r"invoices?|hours?|days?|minutes?|transactions?|"
    r"requests?|teams?|vendors?|records?|campaigns?|"
    r"events?|products?|reports?|units?|locations?|"
    r"systems?|deliveries|participants?|members?|"
    r"students?|calls?|issues?|pages?|documents?|"
    r"modules?|features?)\b)",
    re.I
)


EMAIL = re.compile(
    r"\b[A-Za-z0-9._%+-]+@"
    r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

PHONE = re.compile(
    r"(?<!\w)\+?\d[\d(). \t-]{7,}\d(?!\w)"
)

LINK = re.compile(
    r"(?:https?://|www\.|linkedin\.com/|"
    r"github\.com/)[^\s<>]+",
    re.I
)

DATE = re.compile(
    r"\b(?:(?:0?[1-9]|1[0-2])[/.-])?"
    r"((?:19|20)\d{2})\s*(?:[-–—]|to)\s*"
    r"(?:(?:0?[1-9]|1[0-2])[/.-])?"
    r"((?:19|20)\d{2}|present|current|now)\b",
    re.I
)


TYPOS = {
    "recieve": "receive",
    "recieved": "received",
    "recieving": "receiving",
    "mangement": "management",
    "managment": "management",
    "sucessfully": "successfully",
    "sucessful": "successful",
    "experiance": "experience",
    "profesional": "professional",
    "responsiblities": "responsibilities",
    "responsibilites": "responsibilities",
    "accomodate": "accommodate",
    "enviroment": "environment",
    "developement": "development",
    "comunication": "communication",
    "communciation": "communication",
    "maintainance": "maintenance",
    "maintenence": "maintenance",
    "seperate": "separate",
    "definately": "definitely",
    "acheived": "achieved",
    "acheivement": "achievement",
    "improvment": "improvement",
    "teh": "the",
    "collaberated": "collaborated",
    "writting": "writing",
    "analysys": "analysis",
    "effecient": "efficient",
    "authentification": "authentication",
    "postgressql": "PostgreSQL",
    "postgress": "PostgreSQL",
    "javascrpt": "JavaScript",
    "pyhton": "Python",
    "heirarchy": "hierarchy",
    "languge": "language"
}


TERMS = {
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "postgresql": "PostgreSQL",
    "mysql": "MySQL",
    "mongodb": "MongoDB",
    "node.js": "Node.js",
    "next.js": "Next.js",
    "github": "GitHub",
    "gitlab": "GitLab",
    "wordpress": "WordPress",
    "linkedin": "LinkedIn",
    "rest api": "REST API",
    "restful api": "RESTful API",
    "html": "HTML",
    "css": "CSS",
    "jira": "Jira",
    "python": "Python"
}


@dataclass
class Check:

    id: str
    category: str
    title: str
    weight: int
    fraction: float | None
    evidence: list[str]
    fix: str
    priority: str = "Medium"

    def to_dict(self):

        data = asdict(self)

        data["status"] = (
            "Not assessed"
            if self.fraction is None
            else (
                "Passed"
                if self.fraction >= 0.999
                else "Review"
            )
        )

        data["earned"] = (
            None
            if self.fraction is None
            else round(
                self.weight * self.fraction, 2
            )
        )

        return data


def clean(text):

    return " ".join(
        text.replace("\u2060", "")
        .replace("\u200b", "")
        .split()
    )


def words(text):

    return re.findall(
        r"\b[\w]+(?:[-'][\w]+)*\b",
        text
    )


def heading(text):

    text = clean(text).casefold().strip(
        " :–—-•|"
    )

    return ALIASES.get(text)


def first_word(text):

    text = BULLET.sub("", text)

    found = words(text)

    return found[0].lower() if found else ""


def sections_and_bullets(doc):

    sections = {}
    active = None
    bullets = []

    for index, line in enumerate(doc.lines):

        current_heading = heading(line)

        if current_heading:

            active = current_heading

            sections.setdefault(active, [])

            continue

        if active:

            sections[active].append(line)

        if active in {
            "experience", "projects", "volunteer"
        } and (
            index in doc.bullet_lines
            or first_word(line) in ACTION
            or WEAK.match(BULLET.sub("", line))
        ):

            bullets.append(
                BULLET.sub("", line).strip()
            )

        elif (
            bullets
            and active in {
                "experience", "projects", "volunteer"
            }
            and index > 0
            and line
            and line[0].islower()
            and len(bullets[-1]) + len(line) < 650
            and not heading(doc.lines[index - 1])
        ):

            bullets[-1] += " " + line

    return sections, bullets


def analyze(doc: Resume):

    text = doc.text

    if not text.strip():

        raise ValueError(
            "No selectable text was extracted. "
            "Export a text-based resume or use OCR first."
        )

    sections, bullets = sections_and_bullets(doc)

    word_count = len(words(text))

    checks = []

    def add(
        id,
        category,
        title,
        weight,
        fraction,
        evidence,
        fix,
        priority="Medium"
    ):

        if isinstance(evidence, str):

            evidence = [evidence]

        if fraction is not None:

            fraction = max(
                0,
                min(1, float(fraction))
            )

        checks.append(
            Check(
                id,
                category,
                title,
                weight,
                fraction,
                evidence[:6],
                fix,
                priority
            ).to_dict()
        )

    layout, structure, impact, writing, contact = (
        CATEGORIES
    )

    # ========================================
    # 1. PARSING AND LAYOUT — 25 POINTS
    # ========================================

    add(
        "text", layout, "Selectable text", 8,
        min(1, word_count / 80),
        f"{word_count} words extracted.",
        "Export as a text-based PDF or DOCX.",
        "High"
    )

    add(
        "pages", layout, "Text across pages", 5,
        (
            1 - doc.empty_pages / max(doc.pages, 1)
            if doc.pages else None
        ),
        (
            f"{doc.empty_pages} of {doc.pages} "
            "pages have no text."
            if doc.pages
            else "Word pagination is unavailable."
        ),
        "Remove blank pages or OCR scanned pages.",
        "High"
    )

    bad = text.count("\ufffd") + text.count("\x00")

    add(
        "encoding", layout, "Text encoding", 4,
        not bad,
        f"{bad} corrupted characters detected.",
        "Re-export with common fonts.",
        "High"
    )

    add(
        "columns", layout, "Reading order", 3,
        not doc.columns,
        (
            "Possible side-by-side columns."
            if doc.columns
            else "No multi-column pattern found."
        ),
        "Verify reading order and simplify layout."
    )

    add(
        "tables", layout, "Table layout", 2,
        None if doc.tables is None else not doc.tables,
        (
            "Table check unavailable."
            if doc.tables is None
            else f"{doc.tables} potential table(s)."
        ),
        "Keep critical information outside complex tables."
    )

    add(
        "images", layout, "Images and graphics", 1,
        not doc.images,
        f"{doc.images} image or drawing(s) detected.",
        "Keep essential information as selectable text.",
        "Low"
    )

    add(
        "font", layout, "Text size", 2,
        (
            None if doc.small_font_ratio is None
            else max(0, 1 - doc.small_font_ratio * 5)
        ),
        (
            "Font size unavailable."
            if doc.small_font_ratio is None
            else f"{doc.small_font_ratio:.1%} "
            "of assessed characters below 9 pt."
        ),
        "Use a legible body font size, often 10–12 pt.",
        "Low"
    )

    # ========================================
    # 2. RESUME STRUCTURE — 20 POINTS
    # ========================================

    add(
        "experience", structure,
        "Experience or projects section", 6,

        bool(
            sections.get("experience")
            or sections.get("projects")
        ),

        (
            "Experience or projects content detected."
            if sections.get("experience")
            or sections.get("projects")
            else "No recognized experience/projects section."
        ),

        "Use a clearly labelled Experience or Projects section.",
        "High"
    )

    skill_text = " ".join(
        sections.get("skills", [])
    )

    add(
        "skills", structure, "Skills section", 4,
        bool(skill_text),
        (
            "Skills content detected."
            if skill_text
            else "No recognized skills section."
        ),
        "Group actual skills into relevant categories."
    )

    skills = [
        item.strip(" •-")
        for item in re.split(
            r"[,;|\n]",
            "\n".join(sections.get("skills", []))
        )
        if item.strip(" •-")
    ]

    duplicates = [
        item for item, count in Counter(
            s.casefold() for s in skills
        ).items()
        if count > 1
    ]

    add(
        "skill_dupes", structure,
        "Skills duplication", 1,
        None if not skills else not duplicates,
        duplicates or [
            "No exact repeated skill entries detected."
        ],
        "Remove duplicate skills.",
        "Low"
    )

    add(
        "education", structure, "Education section", 4,
        bool(sections.get("education")),
        (
            "Education content detected."
            if sections.get("education")
            else "No recognized education section."
        ),
        "Add applicable education or qualifications."
    )

    summary_words = len(
        words(" ".join(sections.get("summary", [])))
    )

    add(
        "summary", structure,
        "Professional summary", 2,
        (
            None if not sections.get("summary")
            else min(1, summary_words / 20)
        ),
        (
            "Summary is optional; none recognized."
            if not sections.get("summary")
            else f"{summary_words} summary words."
        ),
        "Consider adding a concise, factual summary.",
        "Low"
    )

    ranges = DATE.findall(
        "\n".join(sections.get("experience", []))
    )

    invalid = [
        f"{start} – {end}"
        for start, end in ranges
        if end.isdigit() and int(end) < int(start)
    ]

    add(
        "dates", structure,
        "Date range consistency", 2,
        None if not ranges else not invalid,
        invalid or [
            f"{len(ranges)} recognizable date ranges."
        ],
        "Verify employment dates and use consistent formatting."
    )

    start_years = [
        int(start)
        for start, end in ranges
    ]

    add(
        "chronology", structure,
        "Experience chronology", 1,

        (
            None if len(start_years) < 2
            else all(
                a >= b
                for a, b in zip(
                    start_years, start_years[1:]
                )
            )
        ),

        f"{len(start_years)} recognized start years.",

        "Review whether recent roles appear first.",
        "Low"
    )

    add(
        "sections", structure,
        "Recognized section coverage", 0,
        None,

        [
            "Detected: "
            + (", ".join(sections) or "none")
        ],

        "Use conventional section headings.",
        "Low"
    )

    # ========================================
    # 3. EXPERIENCE AND IMPACT — 30 POINTS
    # ========================================

    count = len(bullets)

    add(
        "bullets", impact,
        "Experience detail", 4,

        (
            min(1, count / 4)
            if sections.get("experience")
            or sections.get("projects")
            else None
        ),

        f"{count} likely experience statements identified.",

        "Use concise bullets describing responsibilities "
        "and actual achievements."
    )

    action = [
        bullet for bullet in bullets
        if first_word(bullet) in ACTION
    ]

    add(
        "verbs", impact,
        "Action-led statements", 6,

        len(action) / count if count else None,

        [
            f"{len(action)} of {count} statements "
            "start with a recognized action verb."
        ] + [
            bullet for bullet in bullets
            if bullet not in action
        ][:3],

        "Start bullets with specific action verbs."
    )

    measured = [
        bullet for bullet in bullets
        if METRIC.search(bullet)
    ]

    add(
        "metrics", impact,
        "Quantified impact", 8,

        (
            min(
                1,
                len(measured) / max(1, count * 0.25)
            )
            if count else None
        ),

        [
            f"{len(measured)} of {count} statements "
            "contain recognized measurable information."
        ] + measured[:3],

        "Add verified results, quantities, time saved "
        "or scale where available."
    )

    weak = [
        bullet for bullet in bullets
        if WEAK.search(bullet)
    ]

    add(
        "weak", impact,
        "Specific responsibility wording", 4,
        1 - len(weak) / count if count else None,
        weak or [
            "No common weak phrases detected."
        ],
        "Replace generic phrases with precise actions."
    )

    starts = Counter(
        first_word(bullet)
        for bullet in bullets
        if first_word(bullet) in ACTION
    )

    repeated = {
        verb: amount
        for verb, amount in starts.items()
        if amount >= 3
    }

    add(
        "repeat_verbs", impact,
        "Repeated action verbs", 4,

        (
            1 - min(
                1,
                sum(
                    amount - 2
                    for amount in repeated.values()
                ) / max(count, 1) * 2
            )
            if count >= 3 else None
        ),

        [
            f"{verb}: {amount} uses. Alternatives: "
            f"{ALTERNATIVES.get(verb, 'Use a more specific action')}"

            for verb, amount in repeated.items()
        ] or [
            "No action verb used three or more times."
        ],

        "Vary repeated action verbs while preserving meaning."
    )

    lengths = [
        (bullet, len(words(bullet)))
        for bullet in bullets
    ]

    awkward = [
        (bullet, amount)
        for bullet, amount in lengths
        if amount < 5 or amount > 45
    ]

    add(
        "bullet_length", impact,
        "Bullet readability", 4,

        1 - len(awkward) / count if count else None,

        [
            f"{amount} words: {bullet}"
            for bullet, amount in awkward
        ] or [
            "No excessively short or long bullets detected."
        ],

        "Keep each bullet focused on one action or result."
    )

    # ========================================
    # 4. WRITING QUALITY — 15 POINTS
    # ========================================

    typo_hits = [
        f"{match.group()} → "
        f"{TYPOS[match.group().lower()]}"

        for match in re.finditer(
            r"\b[A-Za-z]+\b", text
        )

        if match.group().lower() in TYPOS
    ]

    add(
        "typos", writing,
        "Common spelling errors", 5,

        max(0, 1 - len(typo_hits) * 0.2),

        list(dict.fromkeys(typo_hits)) or [
            "No matches in the common-error dictionary."
        ],

        "Review suggested spelling corrections."
    )

    doubles = [
        match.group()
        for match in re.finditer(
            r"\b([A-Za-z]+)\s+\1\b",
            text,
            re.I
        )
    ]

    add(
        "doubles", writing,
        "Duplicated words", 3,

        max(0, 1 - len(doubles) * 0.33),

        doubles or [
            "No adjacent repeated words detected."
        ],

        "Remove accidental word repetitions."
    )

    periods = sum(
        bullet.rstrip().endswith((".", "!", "?"))
        for bullet in bullets
    )

    add(
        "punct", writing,
        "Bullet punctuation consistency", 3,

        (
            None if count < 3
            else 1 - min(
                periods, count - periods
            ) / count * 2
        ),

        f"{periods} of {count} bullets "
        "end with terminal punctuation.",

        "Use consistent punctuation across bullets.",
        "Low"
    )

    case_issues = []

    for term, correct in TERMS.items():

        for match in re.finditer(
            r"(?<![\w.])"
            + re.escape(term)
            + r"(?![\w.])",
            text,
            re.I
        ):

            if (
                match.group() != correct
                and match.group().lower() == term
                and match.group() not in {
                    term.upper()
                    if len(term) <= 3 else correct
                }
            ):

                case_issues.append(
                    f"{match.group()} → {correct}"
                )

    case_issues = list(
        dict.fromkeys(case_issues)
    )

    add(
        "capitalization", writing,
        "Technical term capitalization", 2,

        max(0, 1 - len(case_issues) * 0.25),

        case_issues or [
            "No known technical casing issues found."
        ],

        "Use consistent casing for technologies.",
        "Low"
    )

    first_person = [
        bullet for bullet in bullets
        if re.search(
            r"\b(?:I|my|me|we|our)\b",
            bullet,
            re.I
        )
    ]

    add(
        "person", writing,
        "Concise resume voice", 2,

        (
            1 - len(first_person) / count
            if count else None
        ),

        first_person or [
            "No first-person pronouns in detected bullets."
        ],

        "Use concise action-led statements.",
        "Low"
    )

    # ========================================
    # 5. CONTACT AND LINKS — 10 POINTS
    # ========================================

    top = "\n".join(doc.lines[:20])

    emails = EMAIL.findall(top)

    add(
        "email", contact,
        "Email in main content", 4,
        bool(emails),

        (
            "Email pattern detected near the top."
            if emails
            else "No email pattern near the top."
        ),

        "Add a reachable professional email address.",
        "High"
    )

    phones = [
        phone for phone in PHONE.findall(top)

        if 9 <= len(
            re.sub(r"\D", "", phone)
        ) <= 15

        and not re.fullmatch(
            r"\s*\d{4}\s*-\s*\d{4}\s*",
            phone
        )
    ]

    add(
        "phone", contact,
        "Phone in main content", 3,
        bool(phones),

        (
            "Phone pattern detected near the top."
            if phones
            else "No likely phone number detected."
        ),

        "Include a reachable phone number.",
        "High"
    )

    header_contact = bool(
        EMAIL.search(
            doc.header_text + " " + doc.footer_text
        )
        or PHONE.search(
            doc.header_text + " " + doc.footer_text
        )
    )

    add(
        "header", contact,
        "Contact outside headers and text boxes", 2,

        (
            None if doc.kind == "PDF"
            else (
                not (
                    header_contact
                    and not (emails and phones)
                )
                and not doc.text_boxes
            )
        ),

        (
            "PDF headers cannot be identified reliably."
            if doc.kind == "PDF"
            else f"Header/footer contact: "
            f"{'yes' if header_contact else 'no'}; "
            f"text boxes: {doc.text_boxes}."
        ),

        "Keep important contact details in the main body.",
        "High"
    )

    links = LINK.findall(top)

    malformed = [
        item for item in links
        if re.search(
            r"(?:linkedin\.com/in/?|github\.com/?)$",
            item.rstrip(".,;")
        )
    ]

    add(
        "links", contact,
        "Professional link format", 1,

        None if not links else not malformed,

        malformed or [
            f"{len(links)} link-like strings detected. "
            "Destinations were not opened."
        ],

        "Use complete professional profile URLs.",
        "Low"
    )

    # ========================================
    # FINAL WEIGHTED SCORING
    # ========================================

    assessed = sum(
        check["weight"]
        for check in checks
        if check["fraction"] is not None
    )

    earned = sum(
        check["earned"] or 0
        for check in checks
    )

    score = (
        round(earned / assessed * 100)
        if assessed else None
    )

    categories = []

    for category in CATEGORIES:

        rows = [
            check for check in checks
            if check["category"] == category
        ]

        maximum = sum(
            check["weight"] for check in rows
        )

        available = sum(
            check["weight"]
            for check in rows
            if check["fraction"] is not None
        )

        points = round(
            sum(
                check["earned"] or 0
                for check in rows
            ),
            2
        )

        categories.append({
            "name": category,
            "earned": points,
            "assessed": available,
            "maximum": maximum,
            "percent": (
                round(points / available * 100)
                if available else None
            )
        })

    priority_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2
    }

    issues = sorted(
        [
            check for check in checks
            if check["status"] == "Review"
            and check["weight"]
        ],
        key=lambda check: (
            priority_order[check["priority"]],
            -(check["weight"] - check["earned"])
        )
    )

    notes = list(doc.warnings)

    if doc.pages and doc.pages > 3:

        notes.append(
            "Resume exceeds three pages. Review relevance "
            "and length for your career level."
        )

    if not bullets:

        notes.append(
            "Experience bullets could not be reliably "
            "identified. Some impact checks are unassessed."
        )

    return {
        "score": score,
        "earned": round(earned, 2),
        "assessed": assessed,
        "maximum": sum(
            check["weight"] for check in checks
        ),
        "checks": checks,
        "categories": categories,
        "issues": issues,
        "sections": sections,
        "bullets": bullets,
        "metrics": {
            "Words": word_count,
            "Experience bullets": count,
            "Quantified bullets": len(measured),
            "Pages": doc.pages
        },
        "notes": notes,
        "filename": doc.name,
        "text": text
    }


def rule_fixes(result):

    fixes = []

    for bullet in result["bullets"]:

        match = WEAK.match(bullet)

        if match:

            fixes.append({
                "original": bullet,
                "suggestion": (
                    "Replace the opening with the precise "
                    "action performed and a verified outcome."
                ),
                "reason": (
                    f"Generic phrase: {match.group()}"
                ),
                "kind": "Writing guidance"
            })

        elif not METRIC.search(bullet):

            fixes.append({
                "original": bullet,
                "suggestion": (
                    "If available, add a verified measure "
                    "of scale, efficiency or business impact."
                ),
                "reason": (
                    "No recognized quantified measure."
                ),
                "kind": "Impact guidance"
            })

        if len(fixes) >= 5:

            break

    return fixes
