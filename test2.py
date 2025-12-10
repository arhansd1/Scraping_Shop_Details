import time
from dataclasses import dataclass
from enum import IntEnum
from urllib.parse import quote_plus

import requests
from injectq import inject, singleton

from src.app.core import logger
from src.app.core.config.settings import get_settings


settings = get_settings()


class RecruiterPriority(IntEnum):
    """Priority levels for recruiter profiles."""

    HIGH = 1
    MEDIUM = 2
    LOW = 3
    UNKNOWN = 4


@dataclass
class RecruiterProfile:
    """Data class for recruiter profile information."""

    name: str
    linkedin_url: str
    designation: str
    profile_photo: str | None = None
    priority_score: int = RecruiterPriority.UNKNOWN.value
    company_match_confidence: float = 0.0
    snippet: str | None = None
    location: str | None = None

    def to_dict(self) -> dict:
        """Convert to dictionary for database insertion."""
        return {
            "recruiter_name": self.name,
            "recruiter_url": self.linkedin_url,
            "designation": self.designation,
            "profile_photo": self.profile_photo,
            "priority_score": self.priority_score,
            "company_match_confidence": self.company_match_confidence,
            "snippet": self.snippet,
            "location": self.location,
        }


@singleton
class LinkedInRecruiterService:
    """Professional service for extracting LinkedIn recruiter profiles."""

    # Hierarchical role prioritization
    PRIORITY_ROLES = {
        RecruiterPriority.HIGH: [
            "talent acquisition",
            "senior talent acquisition",
            "ta lead",
            "hiring manager",
            "recruitment manager",
            "recruiting lead",
            "senior recruiter",
            "technical recruiter",
            "it recruiter",
        ],
        RecruiterPriority.MEDIUM: [
            "hr business partner",
            "human resources business partner",
            "talent acquisition partner",
            "recruitment specialist",
            "staffing specialist",
            "recruitment coordinator",
            "client delivery manager",
            "talent sourcer",
        ],
        RecruiterPriority.LOW: [
            "coach",
            "leadership hiring",
            "professional services hiring",
            "hr generalist",
            "people operations",
            "workforce planning",
        ],
    }

    # Comprehensive target roles for search
    TARGET_ROLES = [
        "Talent Acquisition",
        "Senior Talent Acquisition Specialist",
        "Talent Acquisition Manager",
        "TA Lead",
        "TA Partner",
        "Hiring Manager",
        "Recruiter",
        "Senior Recruiter",
        "Recruitment Manager",
        "Recruiting Lead",
        "Technical Recruiter",
        "IT Recruiter",
        "HR Business Partner",
        "Human Resources Business Partner",
        "Talent Acquisition Partner",
        "Staffing Specialist",
        "Recruitment Coordinator",
        "Recruitment Specialist",
        "Client Delivery Manager",
        "Talent Sourcer",
        "Executive Recruiter",
        "Campus Recruiter",
        "Global Recruiter",
        "Regional Recruiter",
    ]

    # Keywords to exclude former employees
    EXCLUSION_KEYWORDS = [
        "former",
        "ex-",
        "previously",
        "past",
        "alumni",
        "veteran",
        "retired",
        "emeritus",
        "consultant at",
        "freelance",
    ]

    @inject
    def __init__(self, api_key: str | None = None, search_engine_id: str | None = None):
        """Initialize the LinkedIn recruiter service."""
        self.api_key = settings.SEARCH_ENGINE_API_KEY
        self.search_engine_id = settings.SEARCH_ENGINE_ID

        if not self.api_key or not self.search_engine_id:
            logger.warning("Google Custom Search API credentials not configured")

        self.base_url = "https://www.googleapis.com/customsearch/v1"
        self.request_timeout = 30
        self.max_retries = 3

    def _calculate_priority_score(self, designation: str) -> int:
        """Calculate priority score based on designation keywords."""
        if not designation:
            return RecruiterPriority.UNKNOWN.value

        designation_lower = designation.lower()

        for priority, roles in self.PRIORITY_ROLES.items():
            for role in roles:
                if role in designation_lower:
                    return priority.value

        return RecruiterPriority.UNKNOWN.value

    def _calculate_company_match_confidence(self, text: str, company_name: str) -> float:
        """Calculate confidence score for company match."""
        if not text or not company_name:
            return 0.0

        text_lower = text.lower()
        company_lower = company_name.lower()

        confidence = 0.0

        # Direct company name match
        if company_lower in text_lower:
            confidence += 0.4

        # "at company" pattern
        if f"at {company_lower}" in text_lower:
            confidence += 0.3

        # Current employment indicators
        current_indicators = ["current", "present", "now at", "working at"]
        if any(indicator in text_lower for indicator in current_indicators):
            confidence += 0.2

        # Multiple mentions increase confidence
        company_mentions = text_lower.count(company_lower)
        confidence += min(company_mentions * 0.1, 0.3)

        return min(confidence, 1.0)

    def _is_current_employee(self, text: str, company_name: str) -> bool:
        """Determine if the profile represents a current employee."""
        if not text or not company_name:
            return False

        text_lower = text.lower()

        # Check for exclusion keywords
        if any(keyword in text_lower for keyword in self.EXCLUSION_KEYWORDS):
            return False

        CURRENT_EMPLOYEE_CONFIDENCE_THRESHOLD = 0.3
        # Check for company match with reasonable confidence
        confidence = self._calculate_company_match_confidence(text, company_name)
        return confidence >= CURRENT_EMPLOYEE_CONFIDENCE_THRESHOLD

    def _build_search_query(self, company_name: str, location: str) -> str:
        """Build optimized search query for LinkedIn recruiter profiles."""
        # Create role query
        role_query = " OR ".join([f'"{role}"' for role in self.TARGET_ROLES])

        # Build comprehensive query with filters
        query_parts = [
            "site:linkedin.com/in",
            f'("{company_name}" "{location}")',
            f"({role_query})",
            f'"at {company_name}"',
        ]

        # Add exclusion filters
        exclusions = [f'-"{keyword}"' for keyword in self.EXCLUSION_KEYWORDS]
        exclusions.extend([f'-"ex {company_name}"', f'-"former {company_name}"'])

        return " ".join(query_parts + exclusions)

    def _extract_profile_data(self, item: dict) -> tuple[str, str, str] | None:
        """Extract name and designation from search result item."""
        title = item.get("title", "")
        link = item.get("link", "")

        # Skip invalid links
        if not link or "linkedin.com/in/" not in link:
            return None

        # Extract name and designation
        if " - " in title:
            name, designation = title.split(" - ", 1)
        elif " | " in title:
            name, designation = title.split(" | ", 1)
        else:
            name, designation = title, ""

        return name.strip(), designation.strip(), link.strip()

    def _extract_profile_photo(self, pagemap: dict) -> str | None:
        """Extract profile photo URL from pagemap data."""
        # Try different pagemap sources
        photo_sources = ["cse_thumbnail", "cse_image", "metatags"]

        for source in photo_sources:
            if source in pagemap:
                data = pagemap[source]
                if isinstance(data, list) and data:
                    return data[0].get("src")

        return None

    def _make_api_request(self, query: str) -> dict | None:
        """Make API request with retry logic and error handling."""
        if not self.api_key or not self.search_engine_id:
            logger.error("API credentials not configured")
            return None

        url = f"{self.base_url}?q={quote_plus(query)}&key={self.api_key}&cx={self.search_engine_id}"

        for attempt in range(self.max_retries):
            try:
                response = requests.get(url, timeout=self.request_timeout)
                response.raise_for_status()

                data = response.json()

                # Check for API errors
                if "error" in data:
                    logger.error(f"API Error: {data['error']}")
                    return None

                return data

            except requests.exceptions.Timeout:
                logger.warning(f"Request timeout on attempt {attempt + 1}")
                if attempt < self.max_retries - 1:
                    time.sleep(2**attempt)  # Exponential backoff

            except requests.exceptions.RequestException as e:
                logger.error(f"Request failed on attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2**attempt)

            except Exception as e:
                logger.error(f"Unexpected error during API request: {e}")
                break

        return None

    def extract_recruiter_profiles(
        self, company_name: str, location: str, max_results: int = 10
    ) -> list[RecruiterProfile]:
        """
        Extract current recruiter profiles for a company.

        Args:
            company_name: Name of the company
            location: Location/region to search in
            max_results: Maximum number of profiles to return

        Returns:
            List of RecruiterProfile objects sorted by priority
        """
        if not company_name:
            logger.error("Company name is required")
            return []

        logger.info(f"Extracting recruiter profiles for {company_name} in {location}")

        # Build and execute search query
        query = self._build_search_query(company_name, location)
        logger.debug(f"Search query: {query}")

        data = self._make_api_request(query)
        if not data:
            logger.error("Failed to retrieve search results")
            return []

        profiles = []
        items = data.get("items", [])

        logger.info(f"Processing {len(items)} search results")

        for item in items:
            try:
                # Extract basic profile data
                profile_data = self._extract_profile_data(item)
                if not profile_data:
                    continue

                name, designation, linkedin_url = profile_data
                snippet = item.get("snippet", "")
                pagemap = item.get("pagemap", {})

                # Validate current employment
                text_to_check = f"{designation} {snippet}"
                if not self._is_current_employee(text_to_check, company_name):
                    logger.debug(f"Skipping {name} - not current employee")
                    continue

                # Extract additional data
                profile_photo = self._extract_profile_photo(pagemap)
                priority_score = self._calculate_priority_score(designation)
                company_match_confidence = self._calculate_company_match_confidence(
                    text_to_check, company_name
                )

                # Create profile object
                profile = RecruiterProfile(
                    name=name,
                    linkedin_url=linkedin_url,
                    designation=designation,
                    profile_photo=profile_photo,
                    priority_score=priority_score,
                    company_match_confidence=company_match_confidence,
                    snippet=snippet,
                    location=location,
                )

                profiles.append(profile)

                if len(profiles) >= max_results:
                    break

            except Exception as e:
                logger.warning(f"Error processing profile: {e}")
                continue

        # Sort by priority score and company match confidence
        profiles.sort(key=lambda x: (x.priority_score, -x.company_match_confidence))

        logger.info(f"Successfully extracted {len(profiles)} recruiter profiles")
        return profiles