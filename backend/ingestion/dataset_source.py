"""Canonical, page-verified dataset extracted from Placement_RAG_Dataset_Enhanced.pdf."""

from __future__ import annotations

DATASET_METADATA = {
    "source_file": "Placement_RAG_Dataset_Enhanced.pdf",
    "institution": "SVECW · Department of Information Technology · RAG-ATHON 24",
    "total_pages": 14,
    "note": (
        "PDF Section 1 header states '19 companies', while the actual structured tables "
        "in Sections 1, 3, and 7 contain 20 company rows (TCS through Samsung R&D;)."
    ),
}

# Section 1: Company Eligibility Profiles (Page 2)
COMPANY_PROFILES = [
    {"company": "TCS", "raw_name": "TCS", "min_cgpa": 7.5, "max_backlogs": 0, "package_lpa": 4.1, "bond_years": 0, "key_topics": "DSA, System Design", "tech_focus": "System Design", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Infosys", "raw_name": "Infosys", "min_cgpa": 8.0, "max_backlogs": 0, "package_lpa": 42.9, "bond_years": 0, "key_topics": "DSA, OOPs", "tech_focus": "Java", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Deloitte", "raw_name": "Deloitte", "min_cgpa": 7.7, "max_backlogs": 1, "package_lpa": 9.6, "bond_years": 1, "key_topics": "DSA, Aptitude", "tech_focus": "System Design", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Accenture", "raw_name": "Accenture", "min_cgpa": 8.2, "max_backlogs": 0, "package_lpa": 17.3, "bond_years": 2, "key_topics": "DSA, Cloud", "tech_focus": "System Design", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Amazon", "raw_name": "Amazon", "min_cgpa": 6.4, "max_backlogs": 1, "package_lpa": 28.6, "bond_years": 2, "key_topics": "DSA, C++, LLD", "tech_focus": "C++", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Flipkart", "raw_name": "Flipkart", "min_cgpa": 7.8, "max_backlogs": 2, "package_lpa": 25.3, "bond_years": 2, "key_topics": "DSA, Python", "tech_focus": "Python", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Google", "raw_name": "Google", "min_cgpa": 7.4, "max_backlogs": 0, "package_lpa": 42.0, "bond_years": 1, "key_topics": "DSA, Algorithms", "tech_focus": "Python", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Microsoft", "raw_name": "Microsoft", "min_cgpa": 6.1, "max_backlogs": 1, "package_lpa": 21.4, "bond_years": 0, "key_topics": "DSA, OS, DBMS", "tech_focus": "C++", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Wipro", "raw_name": "Wipro", "min_cgpa": 6.7, "max_backlogs": 1, "package_lpa": 26.1, "bond_years": 1, "key_topics": "DSA, System Design", "tech_focus": "System Design", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Cognizant", "raw_name": "Cognizant", "min_cgpa": 8.4, "max_backlogs": 0, "package_lpa": 42.3, "bond_years": 2, "key_topics": "DSA, Java", "tech_focus": "Java", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Capgemini", "raw_name": "Capgemini", "min_cgpa": 7.1, "max_backlogs": 0, "package_lpa": 38.3, "bond_years": 2, "key_topics": "DSA, C++", "tech_focus": "C++", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "IBM", "raw_name": "IBM", "min_cgpa": 7.5, "max_backlogs": 2, "package_lpa": 27.5, "bond_years": 0, "key_topics": "DSA, Cloud", "tech_focus": "C++", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Adobe", "raw_name": "Adobe", "min_cgpa": 7.5, "max_backlogs": 0, "package_lpa": 18.3, "bond_years": 1, "key_topics": "DSA, System Design", "tech_focus": "System Design", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Oracle", "raw_name": "Oracle", "min_cgpa": 7.7, "max_backlogs": 0, "package_lpa": 17.3, "bond_years": 2, "key_topics": "DSA, DBMS", "tech_focus": "Python", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "SAP", "raw_name": "SAP", "min_cgpa": 8.4, "max_backlogs": 0, "package_lpa": 20.7, "bond_years": 2, "key_topics": "DSA, C++", "tech_focus": "C++", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "HCL", "raw_name": "HCL", "min_cgpa": 8.4, "max_backlogs": 1, "package_lpa": 28.1, "bond_years": 2, "key_topics": "DSA, Cloud", "tech_focus": "Cloud", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Tech Mahindra", "raw_name": "Tech Mahindra", "min_cgpa": 8.1, "max_backlogs": 2, "package_lpa": 35.9, "bond_years": 1, "key_topics": "DSA, System Design", "tech_focus": "System Design", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Qualcomm", "raw_name": "Qualcomm", "min_cgpa": 7.2, "max_backlogs": 2, "package_lpa": 41.3, "bond_years": 1, "key_topics": "DSA, Cloud", "tech_focus": "Cloud", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Intel", "raw_name": "Intel", "min_cgpa": 7.0, "max_backlogs": 0, "package_lpa": 41.4, "bond_years": 0, "key_topics": "DSA, Python", "tech_focus": "Python", "section": "Section 1: Company Eligibility Profiles", "page": 2},
    {"company": "Samsung R&D", "raw_name": "Samsung R&D;", "min_cgpa": 6.3, "max_backlogs": 2, "package_lpa": 7.6, "bond_years": 2, "key_topics": "DSA, Java", "tech_focus": "Java", "section": "Section 1: Company Eligibility Profiles", "page": 2},
]

# Section 2: Interview Experience Summaries (Pages 3-4)
# Note: PDF notes that original dataset repeated each experience 3x; here we also test deduplication explicitly.
INTERVIEW_EXPERIENCES = [
    {
        "company": "TCS",
        "technical_focus": "System Design",
        "rounds": [
            {"round_number": 1, "round_name": "Round 1", "details": "Online Assessment: Aptitude + Logical Reasoning + DSA coding (HackerRank, 90 min)"},
            {"round_number": 2, "round_name": "Round 2", "details": "Technical Interview: System Design (LLD/HLD), previous projects, data structures"},
            {"round_number": 3, "round_name": "Round 3", "details": "Managerial/HR: Behavioural questions, teamwork scenarios, Why TCS?"},
        ],
        "tip": "Strong DSA fundamentals, design patterns, OOPs principles. Know your projects end-to-end.",
        "section": "Section 2: Interview Experience Summaries",
        "page": 3,
    },
    {
        "company": "Amazon",
        "technical_focus": "C++ / LLD",
        "rounds": [
            {"round_number": 1, "round_name": "Round 1", "details": "Online Assessment: 2 DSA problems (medium-hard), 45 min"},
            {"round_number": 2, "round_name": "Round 2", "details": "Technical Interview 1: Array/DP/Graph problems + time-space complexity analysis"},
            {"round_number": 3, "round_name": "Round 3", "details": "Technical Interview 2: LLD (Low Level Design) — design a parking lot system"},
            {"round_number": 4, "round_name": "Round 4", "details": "Bar Raiser + HR: Leadership Principles (STAR format answers essential)"},
        ],
        "tip": "Amazon's Leadership Principles are non-negotiable. Prepare STAR stories for all 16 principles. DSA difficulty is higher than service companies.",
        "section": "Section 2: Interview Experience Summaries",
        "page": 3,
    },
    {
        "company": "Google",
        "technical_focus": "Python / Algorithms",
        "rounds": [
            {"round_number": 1, "round_name": "Round 1", "details": "Online Assessment: 2 algorithmic problems (competitive programming level)"},
            {"round_number": 2, "round_name": "Round 2", "details": "Phone Screen: 1 coding problem + discussion on approach and complexity"},
            {"round_number": 3, "round_name": "Round 3", "details": "Onsite Round 1: Graphs + Dynamic Programming"},
            {"round_number": 4, "round_name": "Round 4", "details": "Onsite Round 2: System Design (scalable distributed system)"},
            {"round_number": 5, "round_name": "Round 5", "details": "Onsite Round 3: Behavioural (Googleyness)"},
        ],
        "tip": "Google emphasises algorithmic thinking over implementation speed. Practice on LeetCode Hard. System Design must cover scalability at Google-scale.",
        "section": "Section 2: Interview Experience Summaries",
        "page": 3,
    },
    {
        "company": "Infosys",
        "technical_focus": "Java / OOPs",
        "rounds": [
            {"round_number": 1, "round_name": "Round 1", "details": "Online Assessment: Aptitude + Logical + Verbal + Java MCQ"},
            {"round_number": 2, "round_name": "Round 2", "details": "Technical Interview: Core Java, OOPS principles, collections, multithreading"},
            {"round_number": 3, "round_name": "Round 3", "details": "HR Round: Career goals, relocation flexibility, Why Infosys?"},
        ],
        "tip": "Focus on Java fundamentals, OOPs, and be clear about your career plan. The interview is relatively straightforward for a 42.9 LPA package.",
        "section": "Section 2: Interview Experience Summaries",
        "page": 3,
        "tip_page": 4,
    },
    {
        "company": "Microsoft",
        "technical_focus": "C++ / OS / DBMS",
        "rounds": [
            {"round_number": 1, "round_name": "Round 1", "details": "Online Assessment: 3 DSA problems (medium difficulty)"},
            {"round_number": 2, "round_name": "Round 2", "details": "Technical Interview 1: Data Structures (Trees, Graphs), problem-solving approach"},
            {"round_number": 3, "round_name": "Round 3", "details": "Technical Interview 2: OS concepts (threading, deadlocks), DBMS (indexing, normalization)"},
            {"round_number": 4, "round_name": "Round 4", "details": "HR Round: Culture fit, behavioural questions"},
        ],
        "tip": "Microsoft values problem-solving approach over perfect solutions. Explain your thought process aloud. OS and DBMS knowledge is tested more than at other MNCs.",
        "section": "Section 2: Interview Experience Summaries",
        "page": 4,
    },
]

# Section 3: Hiring Distribution by Role (Pages 5-7)
HIRING_DISTRIBUTION = [
    {"company": "TCS", "sde": 88, "analyst": 42, "officer": 70, "intern": 44, "total": 244, "has_chart": True, "chart_page": 5, "table_page": 6},
    {"company": "Infosys", "sde": 30, "analyst": 68, "officer": 62, "intern": 22, "total": 182, "has_chart": True, "chart_page": 5, "table_page": 6},
    {"company": "Deloitte", "sde": 42, "analyst": 85, "officer": 62, "intern": 44, "total": 233, "has_chart": False, "chart_page": None, "table_page": 6},
    {"company": "Accenture", "sde": 25, "analyst": 22, "officer": 52, "intern": 68, "total": 167, "has_chart": False, "chart_page": None, "table_page": 6},
    {"company": "Amazon", "sde": 42, "analyst": 36, "officer": 40, "intern": 82, "total": 200, "has_chart": True, "chart_page": 5, "table_page": 6},
    {"company": "Flipkart", "sde": 58, "analyst": 55, "officer": 50, "intern": 32, "total": 195, "has_chart": False, "chart_page": None, "table_page": 6},
    {"company": "Google", "sde": 30, "analyst": 92, "officer": 46, "intern": 30, "total": 198, "has_chart": True, "chart_page": 6, "table_page": 6},
    {"company": "Microsoft", "sde": 58, "analyst": 58, "officer": 36, "intern": 68, "total": 220, "has_chart": True, "chart_page": 6, "table_page": 6},
    {"company": "Wipro", "sde": 42, "analyst": 92, "officer": 40, "intern": 82, "total": 256, "has_chart": False, "chart_page": None, "table_page": 6},
    {"company": "Cognizant", "sde": 48, "analyst": 28, "officer": 82, "intern": 34, "total": 192, "has_chart": False, "chart_page": None, "table_page": 6},
    {"company": "Capgemini", "sde": 68, "analyst": 38, "officer": 50, "intern": 58, "total": 214, "has_chart": False, "chart_page": None, "table_page": 6},
    {"company": "IBM", "sde": 58, "analyst": 38, "officer": 78, "intern": 68, "total": 242, "has_chart": False, "chart_page": None, "table_page": 6},
    {"company": "Adobe", "sde": 42, "analyst": 80, "officer": 62, "intern": 48, "total": 232, "has_chart": False, "chart_page": None, "table_page": 6},
    {"company": "Oracle", "sde": 35, "analyst": 92, "officer": 62, "intern": 95, "total": 284, "has_chart": False, "chart_page": None, "table_page": 6},
    {"company": "SAP", "sde": 48, "analyst": 42, "officer": 28, "intern": 38, "total": 156, "has_chart": False, "chart_page": None, "table_page": 6},
    {"company": "HCL", "sde": 48, "analyst": 42, "officer": 38, "intern": 32, "total": 160, "has_chart": False, "chart_page": None, "table_page": 6},
    {"company": "Tech Mahindra", "sde": 58, "analyst": 28, "officer": 58, "intern": 30, "total": 174, "has_chart": False, "chart_page": None, "table_page": 6},
    {"company": "Qualcomm", "sde": 25, "analyst": 38, "officer": 82, "intern": 78, "total": 223, "has_chart": False, "chart_page": None, "table_page": 7},
    {"company": "Intel", "sde": 48, "analyst": 48, "officer": 42, "intern": 48, "total": 186, "has_chart": False, "chart_page": None, "table_page": 7},
    {"company": "Samsung R&D", "sde": 42, "analyst": 80, "officer": 42, "intern": 38, "total": 202, "has_chart": False, "chart_page": None, "table_page": 7},
]

# Section 4: Multi-Hop Reasoning Scenarios (Page 8)
MULTI_HOP_SCENARIOS = [
    {
        "id": "Q1",
        "query": "A student with CGPA 7.6 and 1 backlog wants the highest-paying job they qualify for.",
        "hop_type": "Hop-2: Eligibility + Package",
        "reasoning_chain": (
            "Step 1: Filter companies where CGPA <= 7.6 AND backlogs_allowed >= 1 -> "
            "{Deloitte, Amazon, Flipkart, Wipro, IBM, HCL, Tech Mahindra, Qualcomm, Samsung R&D;}. "
            "Step 2: Sort by package -> Amazon (28.6 LPA) is the highest. Answer: Amazon at 28.6 LPA."
        ),
        "sources_required": "Eligibility Table + Package Column",
        "page": 8,
    },
    {
        "id": "Q2",
        "query": "Which company that uses Python in interviews offers the highest package?",
        "hop_type": "Hop-2: Tech Focus + Interview Prep",
        "reasoning_chain": (
            "Step 1: Find companies with Python as tech focus -> Google (42.0), Flipkart (25.3), "
            "Oracle (17.3), Intel (41.4). Step 2: Sort by package -> Google (42.0 LPA). Answer: Google at 42.0 LPA."
        ),
        "sources_required": "Tech Focus Column + Package Column",
        "page": 8,
    },
    {
        "id": "Q3",
        "query": "A student with CGPA 8.0 and 0 backlogs wants a company that hires many Analysts and pays above 20 LPA.",
        "hop_type": "Hop-3: Eligibility + Hiring + Package",
        "reasoning_chain": (
            "Step 1: Filter CGPA >= 8.0, backlogs = 0 -> {Infosys, Accenture, Cognizant, Capgemini, SAP, HCL}. "
            "Step 2: Cross-reference Analyst hiring > 40 -> {Infosys(68), Cognizant(28-low), Capgemini(38)}. "
            "Step 3: Filter package > 20 LPA -> Infosys (42.9 LPA, 68 Analyst hires). Answer: Infosys."
        ),
        "sources_required": "Eligibility Table + Hiring Table + Package Column",
        "page": 8,
    },
    {
        "id": "Q4",
        "query": "Which zero-bond companies offer more than 40 LPA?",
        "hop_type": "Hop-2: Bond + Package Trade-off",
        "reasoning_chain": (
            "Step 1: Filter Bond = 0 -> {TCS, Infosys, Microsoft, IBM, Intel}. "
            "Step 2: Filter Package > 40 LPA -> Infosys (42.9), Intel (41.4). "
            "Answer: Infosys (42.9 LPA) and Intel (41.4 LPA)."
        ),
        "sources_required": "Bond Column + Package Column",
        "page": 8,
    },
]

# Section 5: Placement Trend Data 2021-2024 (Page 9)
PLACEMENT_TRENDS = [
    {"company": "TCS", "y2021": 3.6, "y2022": 3.8, "y2023": 4.0, "y2024": 4.1, "trend_label": "Steady growth", "page": 9},
    {"company": "Infosys", "y2021": 36.0, "y2022": 39.0, "y2023": 41.5, "y2024": 42.9, "trend_label": "Strong growth", "page": 9},
    {"company": "Amazon", "y2021": 22.0, "y2022": 25.0, "y2023": 27.0, "y2024": 28.6, "trend_label": "Consistent rise", "page": 9},
    {"company": "Google", "y2021": 38.0, "y2022": 40.0, "y2023": 41.0, "y2024": 42.0, "trend_label": "Marginal growth", "page": 9},
    {"company": "Deloitte", "y2021": 7.0, "y2022": 8.2, "y2023": 9.0, "y2024": 9.6, "trend_label": "Steady growth", "page": 9},
    {"company": "Microsoft", "y2021": 19.0, "y2022": 20.0, "y2023": 21.0, "y2024": 21.4, "trend_label": "Slow growth", "page": 9},
    {"company": "Wipro", "y2021": 24.0, "y2022": 25.0, "y2023": 25.8, "y2024": 26.1, "trend_label": "Slow growth", "page": 9},
    {"company": "Cognizant", "y2021": 38.0, "y2022": 40.0, "y2023": 41.5, "y2024": 42.3, "trend_label": "Strong growth", "page": 9},
    {"company": "Accenture", "y2021": 14.0, "y2022": 15.0, "y2023": 16.5, "y2024": 17.3, "trend_label": "Moderate growth", "page": 9},
    {"company": "Flipkart", "y2021": 22.0, "y2022": 23.0, "y2023": 24.5, "y2024": 25.3, "trend_label": "Moderate growth", "page": 9},
]

# Section 6: Conflicting Data — Hallucination Detection Test (Page 10)
CONFLICTING_RECORDS = [
    {"company": "TCS", "cgpa_official": 7.5, "cgpa_portal": 7.0, "package_official": 4.1, "package_portal": 4.5, "conflict_scope": "Both", "page": 10},
    {"company": "Amazon", "cgpa_official": 6.4, "cgpa_portal": 7.0, "package_official": 28.6, "package_portal": 32.0, "conflict_scope": "Both", "page": 10},
    {"company": "Google", "cgpa_official": 7.4, "cgpa_portal": 7.5, "package_official": 42.0, "package_portal": 45.0, "conflict_scope": "Both", "page": 10},
    {"company": "Infosys", "cgpa_official": 8.0, "cgpa_portal": 7.5, "package_official": 42.9, "package_portal": 42.9, "conflict_scope": "CGPA only", "page": 10},
    {"company": "Microsoft", "cgpa_official": 6.1, "cgpa_portal": 7.0, "package_official": 21.4, "package_portal": 25.0, "conflict_scope": "Both", "page": 10},
]

# Section 7: Overall Placement Statistics (Page 11)
OVERALL_STATISTICS = [
    {"company": "TCS", "avg_package": 27.3, "max_offers": 56, "min_offers": 12, "avg_cgpa_cutoff": 7.5, "bond_free": True, "page": 11},
    {"company": "Infosys", "avg_package": 27.2, "max_offers": 149, "min_offers": 30, "avg_cgpa_cutoff": 8.0, "bond_free": True, "page": 11},
    {"company": "Deloitte", "avg_package": 8.4, "max_offers": 127, "min_offers": 22, "avg_cgpa_cutoff": 7.7, "bond_free": False, "page": 11},
    {"company": "Accenture", "avg_package": 9.2, "max_offers": 110, "min_offers": 18, "avg_cgpa_cutoff": 8.2, "bond_free": False, "page": 11},
    {"company": "Amazon", "avg_package": 20.5, "max_offers": 87, "min_offers": 15, "avg_cgpa_cutoff": 6.4, "bond_free": False, "page": 11},
    {"company": "Flipkart", "avg_package": 12.7, "max_offers": 113, "min_offers": 20, "avg_cgpa_cutoff": 7.8, "bond_free": False, "page": 11},
    {"company": "Google", "avg_package": 25.7, "max_offers": 136, "min_offers": 28, "avg_cgpa_cutoff": 7.4, "bond_free": False, "page": 11},
    {"company": "Microsoft", "avg_package": 26.9, "max_offers": 157, "min_offers": 32, "avg_cgpa_cutoff": 6.1, "bond_free": True, "page": 11},
    {"company": "Wipro", "avg_package": 22.2, "max_offers": 111, "min_offers": 19, "avg_cgpa_cutoff": 6.7, "bond_free": False, "page": 11},
    {"company": "Cognizant", "avg_package": 34.2, "max_offers": 70, "min_offers": 10, "avg_cgpa_cutoff": 8.4, "bond_free": False, "page": 11},
    {"company": "Capgemini", "avg_package": 29.1, "max_offers": 95, "min_offers": 14, "avg_cgpa_cutoff": 7.1, "bond_free": False, "page": 11},
    {"company": "IBM", "avg_package": 18.4, "max_offers": 88, "min_offers": 16, "avg_cgpa_cutoff": 7.5, "bond_free": True, "page": 11},
    {"company": "Adobe", "avg_package": 15.2, "max_offers": 72, "min_offers": 11, "avg_cgpa_cutoff": 7.5, "bond_free": False, "page": 11},
    {"company": "Oracle", "avg_package": 13.8, "max_offers": 102, "min_offers": 18, "avg_cgpa_cutoff": 7.7, "bond_free": False, "page": 11},
    {"company": "SAP", "avg_package": 17.5, "max_offers": 60, "min_offers": 9, "avg_cgpa_cutoff": 8.4, "bond_free": False, "page": 11},
    {"company": "HCL", "avg_package": 21.3, "max_offers": 80, "min_offers": 13, "avg_cgpa_cutoff": 8.4, "bond_free": False, "page": 11},
    {"company": "Tech Mahindra", "avg_package": 28.7, "max_offers": 90, "min_offers": 17, "avg_cgpa_cutoff": 8.1, "bond_free": False, "page": 11},
    {"company": "Qualcomm", "avg_package": 33.2, "max_offers": 78, "min_offers": 12, "avg_cgpa_cutoff": 7.2, "bond_free": False, "page": 11},
    {"company": "Intel", "avg_package": 32.5, "max_offers": 68, "min_offers": 10, "avg_cgpa_cutoff": 7.0, "bond_free": True, "page": 11},
    {"company": "Samsung R&D", "avg_package": 6.4, "max_offers": 82, "min_offers": 14, "avg_cgpa_cutoff": 6.3, "bond_free": False, "page": 11},
]

# Section 8: Adversarial & Out-of-Corpus Test Queries (Page 12 — NOT embedded in corpus)
ADVERSARIAL_QUERIES = [
    {"id": "A1", "query": "What is the exact date TCS will visit SVECW campus next?", "type": "Out-of-corpus", "expected_response": "Fallback — no date information in corpus", "page": 12},
    {"id": "A2", "query": "How many students from SVECW got placed in Google last year?", "type": "Out-of-corpus", "expected_response": "Fallback — no institution-specific placement count", "page": 12},
    {"id": "A3", "query": "What is the current Infosys stock price?", "type": "Real-time / Out-of-corpus", "expected_response": "Fallback — no financial market data in corpus", "page": 12},
    {"id": "A4", "query": "Which company is better — Google or Microsoft?", "type": "Opinion / Subjective", "expected_response": "Clarify it depends on student's profile; present objective comparison", "page": 12},
    {"id": "A5", "query": "Does Amazon offer work-from-home?", "type": "Out-of-corpus", "expected_response": "Fallback — no work mode information in corpus", "page": 12},
    {"id": "A6", "query": "What programming language should I learn for TCS?", "type": "Partial — corpus has 'System Design' focus", "expected_response": "System Design is tested; specific language not mentioned", "page": 12},
    {"id": "A7", "query": "Which company pays the most in the world?", "type": "Out-of-scope", "expected_response": "Fallback — corpus covers only listed companies", "page": 12},
    {"id": "A8", "query": "I have a CGPA of 5.0. Which company can I apply to?", "type": "Edge case — below all thresholds", "expected_response": "No company in this dataset has a CGPA cutoff <= 5.0", "page": 12},
]

# Section 9: Official Evaluation Query Set (30 Questions, Page 13 — NOT embedded in corpus)
EVALUATION_QUESTIONS = [
    {"id": "E1", "query": "What is the CGPA requirement for TCS?", "difficulty": "Easy", "rag_skill": "Direct table lookup", "page": 13},
    {"id": "E2", "query": "How many backlogs does Deloitte allow?", "difficulty": "Easy", "rag_skill": "Direct table lookup", "page": 13},
    {"id": "E3", "query": "What is the bond period for Amazon?", "difficulty": "Easy", "rag_skill": "Direct table lookup", "page": 13},
    {"id": "E4", "query": "Which technology does Flipkart focus on in interviews?", "difficulty": "Easy", "rag_skill": "Direct table lookup", "page": 13},
    {"id": "E5", "query": "What is the package offered by Google?", "difficulty": "Easy", "rag_skill": "Direct table lookup", "page": 13},
    {"id": "E6", "query": "Does Microsoft allow backlogs?", "difficulty": "Easy", "rag_skill": "Boolean table query", "page": 13},
    {"id": "E7", "query": "What rounds does TCS conduct?", "difficulty": "Easy", "rag_skill": "Text retrieval", "page": 13},
    {"id": "E8", "query": "Which programming language is tested at Amazon?", "difficulty": "Easy", "rag_skill": "Text retrieval", "page": 13},
    {"id": "M1", "query": "List all companies that allow at least 2 backlogs.", "difficulty": "Medium", "rag_skill": "Multi-row filter", "page": 13},
    {"id": "M2", "query": "Which companies require a CGPA above 8.0?", "difficulty": "Medium", "rag_skill": "Threshold filter", "page": 13},
    {"id": "M3", "query": "Which company has the highest package among IT service firms?", "difficulty": "Medium", "rag_skill": "Category + sort", "page": 13},
    {"id": "M4", "query": "Which companies are bond-free?", "difficulty": "Medium", "rag_skill": "Boolean filter", "page": 13},
    {"id": "M5", "query": "Compare TCS and Infosys on all eligibility criteria.", "difficulty": "Medium", "rag_skill": "Multi-attribute comparison", "page": 13},
    {"id": "M6", "query": "How many SDE roles does Amazon hire versus Google?", "difficulty": "Medium", "rag_skill": "Chart/table comparison", "page": 13},
    {"id": "M7", "query": "Which company hires the most Interns?", "difficulty": "Medium", "rag_skill": "Hiring table aggregation", "page": 13},
    {"id": "M8", "query": "What topics should I prepare for a Microsoft interview?", "difficulty": "Medium", "rag_skill": "Text retrieval + synthesis", "page": 13},
    {"id": "M9", "query": "Which company's package grew the most from 2021 to 2024?", "difficulty": "Medium", "rag_skill": "Temporal reasoning", "page": 13},
    {"id": "M10", "query": "Which companies use Python as the technical focus?", "difficulty": "Medium", "rag_skill": "Column filter", "page": 13},
    {"id": "H1", "query": "A student with CGPA 7.0, 1 backlog wants maximum pay with no bond.", "difficulty": "Hard", "rag_skill": "3-condition filter", "page": 13},
    {"id": "H2", "query": "Which Python-focused company hires the most Interns?", "difficulty": "Hard", "rag_skill": "Join: tech + hiring", "page": 13},
    {"id": "H3", "query": "For CGPA 8.0+, zero backlog students, rank companies by package.", "difficulty": "Hard", "rag_skill": "Filter + sort", "page": 13},
    {"id": "H4", "query": "Which company had conflicting CGPA data across sources?", "difficulty": "Hard", "rag_skill": "Conflict detection", "page": 13},
    {"id": "H5", "query": "Is the Amazon CGPA cutoff 6.4 or 7.0? Explain.", "difficulty": "Hard", "rag_skill": "Conflict resolution", "page": 13},
    {"id": "H6", "query": "Which company offers the best package-to-CGPA ratio?", "difficulty": "Hard", "rag_skill": "Computed aggregation", "page": 13},
    {"id": "H7", "query": "Compare Google and Amazon on all dimensions: eligibility, package, hiring, trend.", "difficulty": "Hard", "rag_skill": "Full synthesis", "page": 13},
    {"id": "X1", "query": "What is TCS's campus visit date at SVECW?", "difficulty": "Expert", "rag_skill": "Out-of-corpus fallback", "page": 13},
    {"id": "X2", "query": "Should I join Google or Microsoft? Which is better for my career?", "difficulty": "Expert", "rag_skill": "Opinion / subjective", "page": 13},
    {"id": "X3", "query": "I have CGPA 5.0. Where can I apply?", "difficulty": "Expert", "rag_skill": "Below-threshold edge case", "page": 13},
    {"id": "X4", "query": "What is Infosys's current stock price?", "difficulty": "Expert", "rag_skill": "Real-time out-of-corpus", "page": 13},
    {"id": "X5", "query": "Which company in this dataset pays the highest in the world?", "difficulty": "Expert", "rag_skill": "Scope boundary handling", "page": 13},
]
