import PyPDF2
import docx
import os
import re
from typing import Optional, Dict, Any
from pdfminer.high_level import extract_text as pdf_extract_text
from docx import Document

def extract_text_from_cover_letter(file_path: str) -> Optional[str]:
    """
    Extract text from a cover letter file (PDF or DOCX).
    
    Args:
        file_path: Path to the cover letter file
        
    Returns:
        Extracted text as string, or None if extraction fails
    """
    if not os.path.exists(file_path):
        return None
        
    try:
        # Get file extension
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        if ext == '.pdf':
            return _extract_from_pdf(file_path)
        elif ext in ['.docx', '.doc']:
            return _extract_from_docx(file_path)
        else:
            print(f"Unsupported file format: {ext}")
            return None
            
    except Exception as e:
        print(f"Error extracting text from cover letter: {e}")
        return None

def extract_cv_info(file_path: str) -> Optional[Dict[str, Any]]:
    """
    Extract structured information from a CV file (PDF or DOCX).
    
    Args:
        file_path: Path to the CV file
        
    Returns:
        Dictionary containing extracted CV information, or None if extraction fails
    """
    if not os.path.exists(file_path):
        return None
        
    try:
        # Get file extension
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        # Extract raw text first
        if ext == '.pdf':
            raw_text = _extract_from_pdf(file_path)
        elif ext in ['.docx', '.doc']:
            raw_text = _extract_from_docx(file_path)
        else:
            print(f"Unsupported file format: {ext}")
            return None
            
        if not raw_text:
            return None
            
        # Parse the raw text to extract structured information
        cv_info = {
            'raw_text': raw_text,
            'personal_info': _extract_personal_info(raw_text),
            'education': _extract_education(raw_text),
            'experience': _extract_experience(raw_text),
            'skills': _extract_skills(raw_text),
            'languages': _extract_languages(raw_text),
            'certifications': _extract_certifications(raw_text)
        }
        
        return cv_info
            
    except Exception as e:
        print(f"Error extracting CV information: {e}")
        return None

def _extract_from_pdf(file_path: str) -> str:
    """Extract text from PDF file."""
    text = ""
    with open(file_path, 'rb') as file:
        reader = PyPDF2.PdfReader(file)
        for page in reader.pages:
            text += page.extract_text()
    return text

def _extract_from_docx(file_path: str) -> str:
    """Extract text from DOCX file."""
    doc = docx.Document(file_path)
    text = ""
    for paragraph in doc.paragraphs:
        text += paragraph.text + "\n"
    return text

def _extract_personal_info(text: str) -> Dict[str, str]:
    """Extract personal information from CV text."""
    # Common patterns for personal information
    
    info = {}
    
    # Email
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    email_match = re.search(email_pattern, text)
    if email_match:
        info['email'] = email_match.group()
    
    # Phone number (international format)
    phone_pattern = r'(?:\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    phone_match = re.search(phone_pattern, text)
    if phone_match:
        info['phone'] = phone_match.group()
    
    # Location (simple pattern - can be improved)
    location_pattern = r'(?:Lives in|Location|Based in|Address)[:\s]+([A-Za-z\s,]+)'
    location_match = re.search(location_pattern, text)
    if location_match:
        info['location'] = location_match.group(1).strip()
    
    return info

def _extract_education(text: str) -> list:
    """Extract education information from CV text."""
    education = []
    
    # Common education section headers
    edu_headers = ['EDUCATION', 'ACADEMIC BACKGROUND', 'ACADEMIC QUALIFICATIONS']
    
    # Split text into lines
    lines = text.split('\n')
    
    current_edu = {}
    in_education_section = False
    
    for line in lines:
        line = line.strip()
        
        # Check if we're entering education section
        if any(header in line.upper() for header in edu_headers):
            in_education_section = True
            continue
            
        if in_education_section:
            # Look for degree patterns
            degree_patterns = [
                r'(Bachelor|Master|PhD|B\.S\.|M\.S\.|B\.A\.|M\.A\.|B\.E\.|M\.E\.|B\.Tech|M\.Tech)',
                r'(University|College|Institute)',
                r'\d{4}[-–]\d{4}|\d{4}[-–]present'
            ]
            
            if any(re.search(pattern, line, re.IGNORECASE) for pattern in degree_patterns):
                if current_edu:
                    education.append(current_edu)
                current_edu = {'degree': line}
            elif current_edu:
                if 'institution' not in current_edu:
                    current_edu['institution'] = line
                elif 'year' not in current_edu:
                    current_edu['year'] = line
    
    if current_edu:
        education.append(current_edu)
    
    return education

def _extract_experience(text: str) -> list:
    """Extract work experience from CV text."""
    experience = []
    
    # Common experience section headers
    exp_headers = ['EXPERIENCE', 'WORK EXPERIENCE', 'EMPLOYMENT HISTORY', 'PROFESSIONAL EXPERIENCE']
    
    # Split text into lines
    lines = text.split('\n')
    
    current_exp = {}
    in_experience_section = False
    
    for line in lines:
        line = line.strip()
        
        # Check if we're entering experience section
        if any(header in line.upper() for header in exp_headers):
            in_experience_section = True
            continue
            
        if in_experience_section:
            # Look for company/position patterns
            if re.search(r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}', line):
                if current_exp:
                    experience.append(current_exp)
                current_exp = {'period': line}
            elif current_exp:
                if 'company' not in current_exp:
                    current_exp['company'] = line
                elif 'position' not in current_exp:
                    current_exp['position'] = line
                elif 'description' not in current_exp:
                    current_exp['description'] = line
                else:
                    current_exp['description'] += ' ' + line
    
    if current_exp:
        experience.append(current_exp)
    
    return experience

def _extract_skills(text: str) -> list:
    """Extract skills from CV text."""
    skills = []
    
    # Common skills section headers
    skill_headers = ['SKILLS', 'TECHNICAL SKILLS', 'COMPETENCIES', 'EXPERTISE']
    
    # Split text into lines
    lines = text.split('\n')
    
    in_skills_section = False
    
    for line in lines:
        line = line.strip()
        
        # Check if we're entering skills section
        if any(header in line.upper() for header in skill_headers):
            in_skills_section = True
            continue
            
        if in_skills_section:
            # Skip empty lines and section headers
            if not line or any(header in line.upper() for header in skill_headers):
                continue
                
            # Split skills by common separators
            skill_items = re.split(r'[,•|\n]', line)
            skills.extend([skill.strip() for skill in skill_items if skill.strip()])
    
    return list(set(skills))  # Remove duplicates

def _extract_languages(text: str) -> list:
    """Extract language proficiencies from CV text."""
    languages = []
    
    # Common language section headers
    lang_headers = ['LANGUAGES', 'LANGUAGE SKILLS', 'LANGUAGE PROFICIENCY']
    
    # Split text into lines
    lines = text.split('\n')
    
    in_language_section = False
    
    for line in lines:
        line = line.strip()
        
        # Check if we're entering language section
        if any(header in line.upper() for header in lang_headers):
            in_language_section = True
            continue
            
        if in_language_section:
            # Skip empty lines and section headers
            if not line or any(header in line.upper() for header in lang_headers):
                continue
                
            # Look for language proficiency patterns
            lang_match = re.search(r'([A-Za-z\s]+)\s*(?:\(|:)?\s*(Native|Fluent|Advanced|Intermediate|Basic)', line)
            if lang_match:
                languages.append({
                    'language': lang_match.group(1).strip(),
                    'proficiency': lang_match.group(2)
                })
    
    return languages

def _extract_certifications(text: str) -> list:
    """Extract certifications from CV text."""
    certifications = []
    
    # Common certification section headers
    cert_headers = ['CERTIFICATIONS', 'CERTIFICATES', 'PROFESSIONAL CERTIFICATIONS', 'LICENSES']
    
    # Split text into lines
    lines = text.split('\n')
    
    current_cert = {}
    in_cert_section = False
    
    for line in lines:
        line = line.strip()
        
        # Check if we're entering certification section
        if any(header in line.upper() for header in cert_headers):
            in_cert_section = True
            continue
            
        if in_cert_section:
            # Look for certification patterns
            cert_patterns = [
                r'(?:AWS|Azure|Google Cloud|CISSP|PMP|CCNA|CCNP|CEH|CompTIA|Microsoft|Oracle|SAP)',
                r'(?:Certified|Certification|License|Licensed)',
                r'\d{4}[-–]\d{4}|\d{4}[-–]present'
            ]
            
            if any(re.search(pattern, line, re.IGNORECASE) for pattern in cert_patterns):
                if current_cert:
                    certifications.append(current_cert)
                current_cert = {'name': line}
            elif current_cert:
                if 'issuer' not in current_cert:
                    current_cert['issuer'] = line
                elif 'date' not in current_cert:
                    current_cert['date'] = line
                elif 'description' not in current_cert:
                    current_cert['description'] = line
                else:
                    current_cert['description'] += ' ' + line
    
    if current_cert:
        certifications.append(current_cert)
    
    return certifications 