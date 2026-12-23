# Billboard Organizer 2026

### A Data-Driven Solution for Digital Advertising Campaign Planning

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![JSON](https://img.shields.io/badge/Data-JSON-lightgrey)
![Status](https://img.shields.io/badge/Status-Deployed-success)

**[Live Application](https://billboard-organiser-2026.streamlit.app/)**

## Project Overview

Billboard Organizer is a Python-based web application designed to simplify digital advertising campaign planning through structured data, interactive filtering and decision-support functionality.

The project was inspired by my experience coordinating an international digital billboard campaign involving market research, stakeholder communication and advertising location selection, during the Ocean Jiang Birthday Project in April 2026.

It demonstrates how a real-world business problem can be translated into a practical IT solution.

## Business Background

During an international community-led advertising campaign, I:

- Conducted market research covering approximately 700 digital billboards across China.
- Helped secure collaborations with over 400 shopping centres.
- Coordinated campaign activities across China, Japan and Malaysia.
- Communicated with multiple stakeholders across different locations and time zones.

The campaign highlighted several challenges:

- Fragmented advertising information.
- Time-consuming manual screening of billboard options.
- Difficulty comparing locations consistently.
- Complex campaign planning requirements.

These challenges motivated me to explore a more structured, technology-driven approach.

## Proposed Solution

Billboard Organizer provides an interactive interface for exploring and comparing billboard information.

The application aims to:

- Centralise billboard information.
- Simplify the screening and selection process.
- Support consistent, data-driven comparisons.
- Improve information accessibility.
- Reduce reliance on manual information processing.

## Key Features

- Interactive billboard search and filtering.
- Rule-based ranking and decision support.
- Structured JSON data processing.
- Bilingual user interface.
- Web-based accessibility through Streamlit.
- Cloud deployment for convenient access.

## Business Requirements

| Requirement | Proposed Solution |
|---|---|
| Centralised information | Structured billboard dataset |
| Efficient selection | Interactive filtering |
| Consistent comparison | Rule-based ranking |
| Accessible interface | Bilingual web application |
| Convenient access | Cloud-based deployment |
| Maintainability | Git-based version control |

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic and data processing |
| Streamlit | Interactive web interface |
| JSON | Structured data storage |
| Git | Version control |
| GitHub | Source code management |
| Streamlit Community Cloud | Application deployment |

## System Architecture

```mermaid
flowchart TD
    A[User Requirements] --> B[Streamlit Interface]
    C[JSON Billboard Dataset] --> D[Python Data Processing]
    B --> E[Filtering and Ranking Logic]
    D --> E
    E --> F[Billboard Results]
    F --> G[Campaign Decision Support]
```

## Development Lifecycle

### 1. Problem Identification

Identified practical challenges associated with manual billboard research and selection during a large-scale advertising campaign.

### 2. Requirements Analysis

Translated campaign planning needs into functional requirements, including information accessibility, filtering and comparison.

### 3. Solution Design

Designed an interactive web-based solution supported by structured data and Python application logic.

### 4. Implementation

Developed the application using Python and Streamlit, with billboard information stored in JSON format.

### 5. Deployment

Deployed the application through Streamlit Community Cloud and maintained the source code using Git and GitHub.

## Repository Structure

```text
billboard-Organiser-2026/
├── app.py
├── screen_data.json
├── requirements.txt
├── .gitignore
└── README.md
```

- `app.py`: Application interface and business logic.
- `screen_data.json`: Structured billboard information.
- `requirements.txt`: Python dependencies.
- `.gitignore`: Version control exclusions.
- `README.md`: Project documentation.

## Getting Started

### Clone the Repository

```bash
git clone https://github.com/creamymewie/billboard-Organiser-2026.git
cd billboard-Organiser-2026
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run the Application

```bash
streamlit run app.py
```

Alternatively, access the deployed application:

https://billboard-organiser-2026.streamlit.app/

## Business Value

The project explores how digital tools can improve advertising campaign planning by making information easier to access, compare and evaluate.

Its intended benefits include:

- Reduced manual information screening.
- More structured decision-making.
- Improved information accessibility.
- Greater consistency in billboard comparisons.
- A more scalable approach to campaign planning.

The project also demonstrates the practical connection between business requirements, software development and operational process improvement.

## Future Improvements

- [ ] Migrate JSON data storage to a relational SQL database.
- [ ] Introduce automated data validation.
- [ ] Develop automated unit and integration tests.
- [ ] Document user acceptance testing scenarios.
- [ ] Add reporting and analytical dashboards.
- [ ] Improve application modularity and maintainability.
- [ ] Evaluate usability through structured user feedback.
- [ ] Measure time savings against manual screening.

## Skills Demonstrated

- Business Analysis
- Requirements Analysis
- Business Process Improvement
- Software Development
- Data Processing
- User Interface Design
- Decision Support
- Project Lifecycle Management
- Version Control
- Cloud Deployment

## Author

**Ella Mow**

Artificial Intelligence Undergraduate  
University of Edinburgh

Interested in Business Analysis, Software Development,
Data Analytics and Digital Transformation.

[GitHub Profile](https://github.com/creamymewie)
