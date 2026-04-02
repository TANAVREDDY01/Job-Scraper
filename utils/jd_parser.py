"""
JD Parser - Extracts and analyzes Job Description text
Supports PDF, DOCX, and TXT formats
Uses NLP to identify key hiring criteria
"""

import re
import logging
from typing import List, Optional
from models.schemas import JDAnalysis

logger = logging.getLogger(__name__)

# Common skills database for NLP matching
TECH_SKILLS = [
    # Programming Languages
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust", "Swift",
    "Kotlin", "Ruby", "PHP", "Scala", "R", "MATLAB", "Perl", "Shell", "Bash",
    # Web
    "React", "Angular", "Vue.js", "Node.js", "Express", "Django", "Flask", "FastAPI",
    "Spring Boot", "Laravel", "Rails", "Next.js", "Nuxt.js", "Svelte",
    # Data & ML
    "TensorFlow", "PyTorch", "Scikit-learn", "Pandas", "NumPy", "Keras", "OpenCV",
    "Spark", "Hadoop", "Kafka", "Airflow", "dbt", "Tableau", "Power BI", "Looker",
    # Cloud & DevOps
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Ansible", "Jenkins",
    "GitHub Actions", "CircleCI", "ArgoCD", "Helm", "Prometheus", "Grafana",
    # Databases
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch", "Cassandra", "DynamoDB",
    "BigQuery", "Snowflake", "Oracle", "SQL Server", "SQLite",
    # Other
    "REST API", "GraphQL", "gRPC", "Microservices", "Agile", "Scrum", "Git",
    "Linux", "CI/CD", "Machine Learning", "Deep Learning", "NLP", "Computer Vision",
    "Data Science", "Data Engineering", "MLOps", "DevOps", "SRE",
    # Non-tech
    "Project Management", "Product Management", "Business Analysis", "Sales", "Marketing",
    "Finance", "Accounting", "HR", "Recruitment", "Customer Success", "Operations",
    "Excel", "PowerPoint", "Salesforce", "HubSpot", "Jira", "Confluence", "Slack"
]

EDUCATION_PATTERNS = [
    r"b\.?tech|bachelor of technology",
    r"m\.?tech|master of technology",
    r"b\.?e\.?|bachelor of engineering",
    r"m\.?e\.?|master of engineering",
    r"b\.?sc|bachelor of science",
    r"m\.?sc|master of science",
    r"mba|master of business",
    r"ph\.?d|doctorate|doctoral",
    r"b\.?a\.?|bachelor of arts",
    r"m\.?a\.?|master of arts",
    r"bca|mca",
    r"high school|diploma|associate",
]

EXPERIENCE_PATTERNS = [
    r"(\d+)\+?\s*(?:to|-)\s*(\d+)\s*years?",
    r"(\d+)\+?\s*years?\s*(?:of\s+)?experience",
    r"minimum\s+(\d+)\s*years?",
    r"at\s+least\s+(\d+)\s*years?",
    r"(\d+)\s*-\s*(\d+)\s*yrs?",
]

LOCATION_KEYWORDS = [
    "bangalore", "mumbai", "delhi", "hyderabad", "pune", "chennai", "kolkata",
    "noida", "gurgaon", "gurugram", "ahmedabad", "india", "remote", "hybrid",
    "san francisco", "new york", "london", "singapore", "dubai", "berlin",
    "toronto", "sydney", "on-site", "work from home", "wfh"
]

INDUSTRY_MAP = {
    "fintech": ["banking", "finance", "fintech", "payments", "insurance", "lending"],
    "healthtech": ["healthcare", "medical", "pharma", "biotech", "clinical", "hospital"],
    "edtech": ["education", "learning", "edtech", "e-learning", "online courses"],
    "ecommerce": ["ecommerce", "e-commerce", "retail", "marketplace", "shopping"],
    "saas": ["saas", "software", "platform", "cloud", "b2b", "enterprise"],
    "gaming": ["gaming", "game", "mobile game", "esports"],
    "logistics": ["logistics", "supply chain", "shipping", "transportation", "delivery"],
}


class JDParser:
    """Parses Job Description files and extracts structured hiring criteria"""

    def extract_text(self, content: bytes, file_ext: str) -> str:
        """Extract raw text from uploaded file"""
        if file_ext == "pdf":
            return self._extract_from_pdf(content)
        elif file_ext in ("docx", "doc"):
            return self._extract_from_docx(content)
        else:
            return content.decode("utf-8", errors="ignore")

    def _extract_from_pdf(self, content: bytes) -> str:
        try:
            import PyPDF2
            import io
            reader = PyPDF2.PdfReader(io.BytesIO(content))
            text = ""
            for page in reader.pages:
                text += page.extract_text() or ""
            return text
        except ImportError:
            logger.warning("PyPDF2 not installed, trying pdfminer")
            try:
                from pdfminer.high_level import extract_text_to_fp
                from pdfminer.layout import LAParams
                import io
                output = io.StringIO()
                extract_text_to_fp(io.BytesIO(content), output, laparams=LAParams())
                return output.getvalue()
            except Exception as e:
                logger.error(f"PDF extraction failed: {e}")
                return ""

    def _extract_from_docx(self, content: bytes) -> str:
        try:
            import docx
            import io
            doc = docx.Document(io.BytesIO(content))
            return "\n".join([para.text for para in doc.paragraphs])
        except Exception as e:
            logger.error(f"DOCX extraction failed: {e}")
            return ""

    def parse(self, text: str) -> JDAnalysis:
        """Main parsing function - extracts all JD criteria"""
        text_lower = text.lower()

        return JDAnalysis(
            job_title=self._extract_title(text),
            skills=self._extract_skills(text),
            experience_years=self._extract_experience(text_lower),
            location=self._extract_location(text_lower),
            education=self._extract_education(text_lower),
            keywords=self._extract_keywords(text),
            industry=self._detect_industry(text_lower),
            employment_type=self._extract_employment_type(text_lower),
            raw_text=text[:2000],
            summary=self._generate_summary(text)
        )

    def _extract_title(self, text: str) -> str:
        """Extract job title from JD"""
        lines = [l.strip() for l in text.strip().split("\n") if l.strip()]
        
        title_patterns = [
            r"(?:job\s+title|position|role|opening)[:\s]+(.+)",
            r"(?:hiring|looking for|seeking)[:\s]+(?:a\s+)?(.+?)(?:\n|$)",
            r"^(.{5,60}?)(?:\s+at\s+|\s*[-|]\s*|\n)",
        ]
        
        for pattern in title_patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                title = match.group(1).strip()
                if len(title) < 80:
                    return title

        # Fallback: first non-empty line
        for line in lines[:5]:
            if 5 < len(line) < 80 and not any(w in line.lower() for w in ["dear", "we are", "about us"]):
                return line

        return "Software Engineer"

    def _extract_skills(self, text: str) -> List[str]:
        """Extract skills from JD text"""
        found = []
        text_lower = text.lower()
        
        for skill in TECH_SKILLS:
            # Case-insensitive word boundary match
            pattern = r'\b' + re.escape(skill.lower()) + r'\b'
            if re.search(pattern, text_lower):
                found.append(skill)
        
        # Also extract skills from bullet points
        bullet_pattern = r'[•\-\*]\s*([A-Za-z][A-Za-z\s\./#+]{2,30})'
        bullets = re.findall(bullet_pattern, text)
        for b in bullets:
            b = b.strip()
            if 3 < len(b) < 35 and b not in found:
                found.append(b)
        
        return list(dict.fromkeys(found))[:25]  # Deduplicate, limit to 25

    def _extract_experience(self, text: str) -> Optional[str]:
        """Extract required experience"""
        for pattern in EXPERIENCE_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(0).strip()
        return None

    def _extract_location(self, text: str) -> Optional[str]:
        """Extract location from JD"""
        found = []
        for loc in LOCATION_KEYWORDS:
            if loc in text:
                found.append(loc.title())
        
        if found:
            return ", ".join(found[:3])
        return None

    def _extract_education(self, text: str) -> Optional[str]:
        """Extract education requirements"""
        for pattern in EDUCATION_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(0).strip().upper()
        return None

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract important keywords for search"""
        # Remove common words
        stop_words = {"the", "and", "for", "are", "with", "will", "have", "this",
                      "that", "from", "they", "been", "their", "would", "could",
                      "should", "you", "your", "our", "we", "is", "in", "of", "a",
                      "an", "to", "be", "as", "at", "by", "on", "or", "but", "not"}
        
        words = re.findall(r'\b[A-Za-z][a-zA-Z]{3,}\b', text)
        freq: dict = {}
        for w in words:
            wl = w.lower()
            if wl not in stop_words:
                freq[w] = freq.get(w, 0) + 1
        
        sorted_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        return [w for w, _ in sorted_words[:20]]

    def _detect_industry(self, text: str) -> Optional[str]:
        """Detect industry from JD text"""
        for industry, keywords in INDUSTRY_MAP.items():
            if any(kw in text for kw in keywords):
                return industry.title()
        return "Technology"

    def _extract_employment_type(self, text: str) -> Optional[str]:
        """Detect full-time, part-time, contract, etc."""
        types = {
            "Full-Time": ["full-time", "full time", "permanent"],
            "Part-Time": ["part-time", "part time"],
            "Contract": ["contract", "freelance", "consulting"],
            "Internship": ["intern", "internship", "trainee"]
        }
        for etype, patterns in types.items():
            if any(p in text for p in patterns):
                return etype
        return "Full-Time"

    def _generate_summary(self, text: str) -> str:
        """Generate a brief summary of the JD"""
        sentences = re.split(r'[.!?]\s+', text)
        valid = [s.strip() for s in sentences if 30 < len(s.strip()) < 200]
        return ". ".join(valid[:3]) + "." if valid else text[:300]
