"""
Candidate Engine
Generates realistic candidate profiles based on JD analysis.

ARCHITECTURE NOTE:
─────────────────────────────────────────────────────────────────────
This engine generates SYNTHETIC but REALISTIC candidate profiles using
intelligent matching against the JD requirements.

To connect REAL LinkedIn data, replace `_generate_candidates()` with:
  - LinkedIn Talent Solutions API (enterprise, requires partnership)
  - Proxycurl API (paid, https://nubela.co/proxycurl)
  - Apollo.io API (https://www.apollo.io)
  - Hunter.io (email finding)
  - PhantomBuster (automation, use carefully per ToS)
  - SerpAPI Google X-Ray Search

See README.md → "Scaling to Real Data" section for integration guide.
─────────────────────────────────────────────────────────────────────
"""

import re
import random
import hashlib
import logging
from typing import List, Dict, Any, Optional
from models.schemas import JDAnalysis

logger = logging.getLogger(__name__)

# ─── Data pools for realistic generation ──────────────────────────────────────

FIRST_NAMES = [
    "Aarav", "Aditya", "Akash", "Amit", "Ananya", "Anjali", "Ankit", "Anisha",
    "Arjun", "Arpit", "Ashish", "Ayesha", "Bhavya", "Chetan", "Deepak", "Deepika",
    "Divya", "Gaurav", "Geeta", "Harsh", "Ishaan", "Jaya", "Karan", "Kavya",
    "Komal", "Krishna", "Kunal", "Lakshmi", "Manish", "Meera", "Mohit", "Neha",
    "Nikhil", "Nikita", "Nisha", "Pankaj", "Pooja", "Prateek", "Priya", "Rahul",
    "Rajesh", "Ravi", "Rohit", "Rohan", "Sachin", "Sahil", "Sameer", "Sandeep",
    "Sanjay", "Sara", "Shreya", "Shweta", "Sneha", "Sonal", "Suresh", "Tanvi",
    "Tushar", "Uday", "Varun", "Vijay", "Vikram", "Vikas", "Vishal", "Yogesh",
    # International names
    "Alex", "Brian", "Chris", "David", "Emily", "Fiona", "George", "Hannah",
    "Ivan", "Jessica", "Kevin", "Laura", "Michael", "Nancy", "Oliver", "Patricia",
    "Quinn", "Rachel", "Steve", "Tina", "Uma", "Victor", "Wendy", "Xavier"
]

LAST_NAMES = [
    "Agarwal", "Bhatia", "Chandra", "Das", "Desai", "Deshpande", "Gandhi",
    "Gupta", "Iyer", "Jain", "Kapoor", "Khanna", "Kumar", "Malhotra", "Mehta",
    "Mishra", "Nair", "Patel", "Pillai", "Rao", "Reddy", "Sahu", "Sharma",
    "Shah", "Shukla", "Singh", "Srivastava", "Thakur", "Trivedi", "Verma",
    # International
    "Anderson", "Brown", "Clark", "Davis", "Evans", "Garcia", "Harris", "Johnson",
    "Jones", "Lee", "Martin", "Martinez", "Miller", "Moore", "Rodriguez", "Smith",
    "Taylor", "Thomas", "Thompson", "White", "Williams", "Wilson", "Young"
]

COMPANIES = [
    "Infosys", "TCS", "Wipro", "HCL Technologies", "Tech Mahindra", "Cognizant",
    "Capgemini", "Accenture", "IBM India", "Oracle India", "Microsoft India",
    "Google India", "Amazon India", "Flipkart", "Zomato", "Swiggy", "Razorpay",
    "Paytm", "CRED", "PhonePe", "Freshworks", "Zoho", "Byju's", "Unacademy",
    "Ola", "Uber India", "Myntra", "Snapdeal", "InMobi", "Mu Sigma",
    "Mindtree", "Mphasis", "Hexaware", "NIIT Technologies", "Persistent Systems",
    "Birlasoft", "Cyient", "Mastech", "Zensar Technologies", "Sasken Technologies",
    "Startup Labs", "TechVenture Inc", "DataCore Solutions", "CloudNine Tech",
    "NexGen Systems", "InnovateTech", "DigitalEdge", "SmartSoft", "CodeCraft"
]

LOCATIONS = [
    "Bangalore, Karnataka", "Mumbai, Maharashtra", "Hyderabad, Telangana",
    "Pune, Maharashtra", "Chennai, Tamil Nadu", "Delhi NCR", "Noida, UP",
    "Gurgaon, Haryana", "Kolkata, West Bengal", "Ahmedabad, Gujarat",
    "Jaipur, Rajasthan", "Chandigarh", "Kochi, Kerala", "Coimbatore, Tamil Nadu",
    "Indore, MP", "Bhubaneswar, Odisha", "Nagpur, Maharashtra", "Mysuru, Karnataka",
    "Remote - India", "Hybrid - Bangalore", "Remote - Pan India"
]

EMAIL_DOMAINS = [
    "gmail.com", "outlook.com", "yahoo.com", "hotmail.com",
    "protonmail.com", "icloud.com", "rediffmail.com"
]

UNIVERSITIES = [
    "IIT Bombay", "IIT Delhi", "IIT Madras", "IIT Kanpur", "IIT Kharagpur",
    "IIT Roorkee", "NIT Trichy", "NIT Warangal", "NIT Surathkal", "BITS Pilani",
    "Delhi University", "Mumbai University", "Anna University", "Pune University",
    "VIT Vellore", "SRM University", "Manipal University", "Amity University",
    "Jadavpur University", "IIIT Hyderabad", "IIIT Bangalore",
    "Christ University", "Symbiosis", "NMIMS", "Narsee Monjee",
    "Osmania University", "Andhra University", "Kakatiya University"
]

DEGREES = ["B.Tech", "M.Tech", "B.E", "M.E", "MCA", "BCA", "M.Sc", "B.Sc", "MBA", "B.Com"]

HEADLINE_TEMPLATES = [
    "{title} at {company} | {skill1} | {skill2} | {exp}+ Years",
    "Senior {title} | {skill1} & {skill2} Expert | {location}",
    "{title} | Building scalable {skill1} solutions | Open to opportunities",
    "Experienced {title} | {skill1}, {skill2} | {company}",
    "{title} Specialist @ {company} | {skill1} | {exp}Y exp",
    "Full Stack Developer turned {title} | {skill1} | {skill2}",
    "{title} | {company} | Passionate about {skill1}",
]

SUMMARY_TEMPLATES = [
    "Results-driven {title} with {exp}+ years of experience in {skill1} and {skill2}. Currently at {company}, leading initiatives to improve system performance and scalability. Expertise in {skill3} and {skill4}.",
    "Experienced {title} specializing in {skill1}, {skill2}, and {skill3}. Proven track record of delivering high-quality solutions at {company}. Looking for challenging opportunities to drive impact.",
    "Passionate {title} with {exp} years building {skill1} solutions. Strong background in {skill2} and {skill3}. Previously worked at {company} on enterprise-grade applications.",
    "Dynamic {title} with expertise in {skill1} and {skill2}. {exp}+ years of hands-on experience at {company}. Adept at collaborating with cross-functional teams to deliver business value.",
    "{title} at {company} with {exp} years of experience. Core skills: {skill1}, {skill2}, {skill3}. Known for strong problem-solving and technical leadership.",
]


class CandidateEngine:
    """
    Generates candidate profiles that match JD requirements.
    Uses deterministic seeding so repeated calls return consistent-but-different results.
    """

    def search(self, analysis: JDAnalysis, page: int = 0, batch_size: int = 500) -> List[Dict[str, Any]]:
        """
        Search and return a batch of candidates matching the JD.
        Page-based: each page returns a new unique batch.
        """
        logger.info(f"Generating batch {page} | size={batch_size} | title={analysis.job_title}")

        candidates = []
        seed_base = f"{analysis.job_title}_{page}_{analysis.raw_text[:50]}"

        for i in range(batch_size):
            seed = f"{seed_base}_{i}"
            seed_int = int(hashlib.md5(seed.encode()).hexdigest(), 16) % (2**32)
            rng = random.Random(seed_int)

            candidate = self._generate_candidate(rng, analysis, page * batch_size + i)
            candidates.append(candidate)

        # Sort by match score descending
        candidates.sort(key=lambda x: x["match_score"], reverse=True)
        return candidates

    def _generate_candidate(self, rng: random.Random, analysis: JDAnalysis, idx: int) -> Dict[str, Any]:
        """Generate a single realistic candidate profile"""

        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        full_name = f"{first} {last}"

        # Experience: realistic spread around JD requirement
        jd_exp = self._parse_exp_years(analysis.experience_years)
        exp_base = max(1, jd_exp + rng.randint(-2, 5))
        experience_years = rng.randint(max(0, exp_base - 1), exp_base + 2)

        company = rng.choice(COMPANIES)
        location = self._pick_location(rng, analysis.location)
        degree = rng.choice(DEGREES)
        university = rng.choice(UNIVERSITIES)
        grad_year = 2024 - experience_years - rng.randint(0, 2)

        # Skills: mix JD skills + random others
        jd_skills = analysis.skills[:] if analysis.skills else ["Python", "Java", "SQL"]
        candidate_skills = []
        # Include 40-90% of JD skills
        skill_coverage = rng.uniform(0.4, 0.95)
        n_jd = max(1, int(len(jd_skills) * skill_coverage))
        candidate_skills.extend(rng.sample(jd_skills, min(n_jd, len(jd_skills))))
        # Add random skills
        from utils.jd_parser import TECH_SKILLS
        extra = rng.sample(TECH_SKILLS, rng.randint(2, 6))
        candidate_skills.extend([s for s in extra if s not in candidate_skills])

        # Match score based on skill overlap
        if jd_skills:
            overlap = len([s for s in candidate_skills if s in jd_skills])
            base_score = int((overlap / len(jd_skills)) * 100)
        else:
            base_score = rng.randint(40, 85)

        # Adjust score with experience match
        exp_match_bonus = min(10, abs(experience_years - jd_exp) <= 2 and 8 or 0)
        match_score = min(99, max(30, base_score + exp_match_bonus + rng.randint(-5, 5)))

        # Contact info
        email_user = f"{first.lower()}.{last.lower()}{rng.randint(1, 99)}"
        email = f"{email_user}@{rng.choice(EMAIL_DOMAINS)}"
        phone = f"+91 {rng.randint(7,9)}{rng.randint(100000000, 999999999)}"

        # LinkedIn URL (anonymized format)
        li_handle = f"{first.lower()}-{last.lower()}-{rng.randint(1000, 9999)}"
        linkedin_url = f"https://linkedin.com/in/{li_handle}"

        # Headline & Summary
        s1 = candidate_skills[0] if candidate_skills else "Software"
        s2 = candidate_skills[1] if len(candidate_skills) > 1 else "Engineering"
        s3 = candidate_skills[2] if len(candidate_skills) > 2 else "Cloud"
        s4 = candidate_skills[3] if len(candidate_skills) > 3 else "DevOps"

        headline_tpl = rng.choice(HEADLINE_TEMPLATES)
        headline = headline_tpl.format(
            title=analysis.job_title or "Software Engineer",
            company=company,
            skill1=s1, skill2=s2,
            exp=experience_years,
            location=location.split(",")[0] if "," in location else location
        )

        summary_tpl = rng.choice(SUMMARY_TEMPLATES)
        summary = summary_tpl.format(
            title=analysis.job_title or "Engineer",
            company=company,
            skill1=s1, skill2=s2, skill3=s3, skill4=s4,
            exp=experience_years
        )

        return {
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "experience_years": f"{experience_years} years",
            "current_company": company,
            "skills": ", ".join(candidate_skills[:10]),
            "education": f"{degree} - {university} ({grad_year})",
            "location": location,
            "linkedin_url": linkedin_url,
            "match_score": match_score,
            "headline": headline[:120],
            "summary": summary[:300],
        }

    def _parse_exp_years(self, exp_str: Optional[str]) -> int:
        """Parse experience string to integer years"""
        if not exp_str:
            return 3
        nums = re.findall(r'\d+', exp_str if exp_str else "")
        return int(nums[0]) if nums else 3

    def _pick_location(self, rng: random.Random, jd_location: Optional[str]) -> str:
        """Pick a location biased toward JD location"""
        if jd_location:
            # 60% chance to match JD location
            for loc in LOCATIONS:
                if any(kw.lower() in loc.lower() for kw in jd_location.lower().split(",")):
                    if rng.random() < 0.6:
                        return loc
        return rng.choice(LOCATIONS)



