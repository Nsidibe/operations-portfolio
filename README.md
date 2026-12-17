# 🎯 Contextual Resume-to-Role Matcher

![Python](https://img.shields.io/badge/Python-3.x-blue?style=for-the-badge&logo=python)
![Anthropic](https://img.shields.io/badge/Anthropic_Claude-API-purple?style=for-the-badge)
![HR_Tech](https://img.shields.io/badge/Domain-Talent_Engineering-success?style=for-the-badge)

An automated, LLM-powered screening pipeline that replaces rigid ATS keyword matching with contextual, human-like candidate evaluation.

<div align="center">
  <!-- REPLACE THE LINK BELOW WITH A SCREENSHOT OR GIF OF YOUR TERMINAL RUNNING -->
  <img src="https://github.com/Nsidibe/operations-portfolio/commit/ce10d735122f7c0267488c7b1cb005fd3bff73ce#diff-4d98fbc1af77f1595d530053eb96687e0d8b10292e8cd687d7d713b201f5025b" alt="Project Demo" width="800"/>
</div>

## 📖 About The Project

Standard Applicant Tracking Systems (ATS) create a massive bottleneck for talent acquisition teams. They filter out highly qualified candidates who don't use exact keyword matches, while passing through underqualified applicants who "keyword-stuff" their resumes. Recruiters are left manually reviewing hundreds of false positives.

This project solves the top-of-funnel screening bottleneck by extracting raw text from candidate PDFs and leveraging the Anthropic Claude API to generate a deterministic "Fit Score" based on the *context* of their actual achievements.

### ✨ Key Features
* **Contextual Analysis:** Understands that "managed data pipelines" and "data engineering" are related, even if exact keywords aren't used.
* **Format Agnostic:** Uses `pdfplumber` to accurately parse multi-column and heavily formatted PDFs.
* **Deterministic Output:** Uses prompt engineering to force strict JSON outputs (Fit Score + 3-bullet rationale) for easy database integration.
* **Cost-Optimized Architecture:** Runs on Claude Haiku 5.5, evaluating candidates for fractions of a penny.

## 🛠 Built With
* **Python**
* **pdfplumber** (Text Extraction)
* **Anthropic API** (LLM Engine)
* **python-dotenv** (Secrets Management)

## 🚀 Getting Started

### Prerequisites
* Python 3.8+
* An Anthropic API Key

### Installation
1. Clone the repo:
   ```sh
   git clone [https://github.com/YOUR_USERNAME/resume-matcher.git](https://github.com/YOUR_USERNAME/resume-matcher.git)
