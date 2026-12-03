# Resume and Cover Letter Writer

A web application that uses AI agents to generate tailored, single-page resumes and cover letters from your background, target job description, and customizable markdown templates. Built with **FastAPI**, **CrewAI**, **Google Gemini**, and a lightweight **HTML/CSS/JS** frontend.

## Features

- **Tailored Resume Generation**: Creates structured resumes highlighting your skills, experience, education, projects, and achievements.
- **Cover Letter Creation**: Generates personalized cover letters aligned with the target role.
- **Clean 1-Page PDF & Word Export**: Formats headings, bold text, and bullet points cleanly and exports as 1-page PDF (`.pdf`) or Word (`.docx`) files.
- **Customizable Templates**: Markdown templates in `templates/` control the output structure.

## Project Structure

```
.
├── main.py              # FastAPI backend & export endpoints
├── agents.py            # CrewAI ResumeAgent & CoverLetterAgent (Gemini)
├── tasks.py             # CrewAI task definitions
├── tools.py             # Custom CrewAI formatting tools
├── utils.py             # Markdown-to-PDF (1-page) & Word export builders
├── templates/           # Resume and cover letter markdown templates
├── static/              # HTML, CSS, and JS frontend
├── example.env          # Environment variable template
├── requirements.txt     # Python dependencies
└── start.bat            # Windows launcher (VS Code + server + browser)
```

## Setup

1. Create and activate a Python 3.11 virtual environment:
   ```bash
   uv venv --python 3.11 .venv
   .venv\Scripts\activate
   ```

2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment variables:
   - Copy `example.env` to `.env`.
   - Add your Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey):
     ```env
     GEMINI_API_KEY=your-gemini-api-key
     GEMINI_MODEL_NAME=gemini-3.5-flash-lite
     ```

## Usage

### Option 1: Windows Quick Start
Double-click `start.bat` (or run `.\start.bat`) to open the project in VS Code, start the FastAPI server, and launch `http://127.0.0.1:8000` in your browser.

### Option 2: Manual Start
1. Run the FastAPI server:
   ```bash
   uvicorn main:app --host 127.0.0.1 --port 8000
   ```
2. Open `http://127.0.0.1:8000` in your browser.
3. Fill in your details and target job description, select **Resume** and/or **Cover Letter**, and click **Generate**.
4. Copy the generated text or download it as **Word** or **PDF**.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

Made by:
1. Yash Mangal
2. Dhairya Agarwal
3. Parth Bhardwaj
4. Navdeep Jain
