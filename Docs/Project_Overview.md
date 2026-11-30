# ImpactLens AI
## AI-Powered Research and Decision Intelligence Platform

**Project Name:** ImpactLens AI  
**Project Type:** AI-Powered Research and Decision Intelligence Platform  
**Backend:** Python, FastAPI  
**Database:** MongoDB Atlas  
**AI Orchestration:** LangGraph  
**Frontend:** React, Vite and Tailwind CSS  
**LLM Integration:** Google Gemini  
**Search Integration:** Tavily  

---

## 1. Project Overview

ImpactLens AI is an AI-powered research and decision intelligence platform designed to transform complex research questions into structured, evidence-backed reports.

Traditional research often requires users to manually search multiple websites, collect information, verify sources, analyse findings and prepare reports. This process can be time-consuming and may result in incomplete or inconsistent information.

ImpactLens AI aims to simplify this process using a multi-agent AI architecture.

The platform uses multiple specialized AI agents that collaborate to understand a research question, gather relevant information, verify evidence, analyse findings and generate a structured research report.

The system is designed to provide organized, transparent and evidence-supported information to help users make informed decisions.

## 2. Problem Statement

Research and decision-making activities involve several challenges:

1. Manual research requires significant time and effort.
2. Information is distributed across multiple online sources.
3. It is difficult to identify reliable and relevant information.
4. Contradictory information can make analysis difficult.
5. Preparing structured research reports requires additional effort.
6. Previous research context may be lost between sessions.
7. Users need a centralized platform to manage research activities.

There is a need for an intelligent system that can automate research workflows while maintaining evidence traceability and clear separation between verified information and unsupported claims.

## 3. Proposed Solution

ImpactLens AI proposes a multi-agent research system powered by LangGraph.

The platform divides the research process into specialized tasks handled by five agents:

1. **Planner Agent:** Understands the user's research question and creates a research plan.
2. **Researcher Agent:** Searches for relevant information using external search tools.
3. **Verifier Agent:** Evaluates collected information and checks supporting evidence.
4. **Analyst Agent:** Analyses verified findings and identifies important insights.
5. **Reporter Agent:** Generates a structured final research report.

LangGraph coordinates these agents through a controlled workflow.

The application also includes authentication, role-based access control, database persistence, memory management and research dashboards.

## 4. Project Objectives

The primary objectives are:

- Automate multi-step research activities.
- Implement a multi-agent architecture using LangGraph.
- Integrate Google Gemini for AI-powered reasoning and generation.
- Integrate Tavily for external information retrieval.
- Verify research findings before using them in final reports.
- Generate structured and readable research reports.
- Implement secure authentication using JWT.
- Implement role-based access control.
- Store user and research information in MongoDB Atlas.
- Implement short-term and long-term memory.
- Enable AI workflow monitoring through LangSmith.
- Provide a user-friendly React frontend.
- Implement automated backend and frontend testing.
- Establish a CI/CD workflow using GitHub Actions.

## 5. Target Users

The platform supports three primary user roles.

### 5.1 Admin

The Admin manages the platform and has access to administrative functionality.

Expected responsibilities:

- Access the administrative dashboard.
- Monitor platform activities.
- Manage users and platform-level settings.
- Review system information.
- Access administrative APIs.

### 5.2 Analyst

The Analyst uses the platform to conduct research.

Expected responsibilities:

- Submit research questions.
- Execute AI research workflows.
- Review generated reports.
- Access research-related information.
- Use available research and analysis features.

### 5.3 Viewer

The Viewer has restricted access to the platform.

Expected responsibilities:

- Access permitted dashboard information.
- View authorized research results.
- Read available reports.

Viewers must not access restricted administrative or research execution endpoints.

## 6. Main System Modules

### 6.1 Authentication Module

Responsible for:

- User login.
- Password verification.
- Password hashing using bcrypt.
- JWT token generation.
- Token validation.
- Current-user identification.

### 6.2 Role-Based Access Control Module

Controls access according to user roles.

Supported roles:

- Admin
- Analyst
- Viewer

The backend validates user permissions before allowing access to protected endpoints.

### 6.3 Multi-Agent Research Module

Coordinates the five specialized agents:

- Planner
- Researcher
- Verifier
- Analyst
- Reporter

The module will use LangGraph to manage execution order, shared state, conditional transitions and workflow completion.

### 6.4 AI and Search Integration Module

Provides external