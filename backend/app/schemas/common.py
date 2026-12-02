from __future__ import annotations

from enum import Enum


class RiskCategory(str, Enum):
    LOW_CONCERN = "LOW CONCERN"
    MODERATE_CONCERN = "MODERATE CONCERN"
    HIGH_CONCERN = "HIGH CONCERN"
    CRITICAL_WARNING = "CRITICAL WARNING"
    INSUFFICIENT_INFORMATION = "INSUFFICIENT INFORMATION"


class SeverityLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ConfidenceLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class RiskDomainCategory(str, Enum):
    RECRUITMENT_PAYMENT_RISK = "Recruitment Payment Risk"
    IDENTITY_IMPERSONATION_RISK = "Identity and Impersonation Risk"
    RECRUITMENT_PROCESS_RISK = "Recruitment Process Risk"
    MANIPULATION_PRESSURE_RISK = "Manipulation and Pressure Risk"
    INFORMATION_PRIVACY_RISK = "Information and Privacy Risk"
    COMPENSATION_OPPORTUNITY_RISK = "Compensation and Opportunity Risk"
    TECHNICAL_DIGITAL_RISK = "Technical and Digital Risk"
    COMMUNICATION_RISK = "Communication Risk"


class VerificationTier(str, Enum):
    VERIFIED = "VERIFIED INFORMATION"
    PARTIALLY_VERIFIED = "PARTIALLY VERIFIED INFORMATION"
    UNVERIFIED = "UNVERIFIED INFORMATION"
    CONTRADICTORY = "CONTRADICTORY INFORMATION"
    NOT_AVAILABLE = "INFORMATION NOT AVAILABLE"


class DataOrigin(str, Enum):
    REAL_DATA = "REAL_DATA"
    SYNTHETIC_DATA = "SYNTHETIC_DATA"
    USER_SUBMITTED_DATA = "USER_SUBMITTED_DATA"
    EXTERNAL_REFERENCE_DATA = "EXTERNAL_REFERENCE_DATA"
