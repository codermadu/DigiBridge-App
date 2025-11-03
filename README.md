# 🎓 DigiBridge Learning App MVP



**DigiBridge** is a Minimum Viable Product (MVP) for an **AI-Powered Offline Learning Application** designed to provide personalized educational content, quizzes, and tutoring without relying on a constant internet connection. It leverages local, offline AI models (specifically GPT4All) to generate educational content.

## ✨ Features

* **Offline AI Quiz Generation:** Utilizes a local **GPT4All** model to generate multiple-choice questions on-demand.
* **Multiple Subjects:** Supports quiz generation for **Math, Computer Science, and English**.
* **Difficulty Selection:** Quizzes can be generated across **easy, medium, and hard** difficulties.
* **Weakness Analysis:** After submitting a quiz, the app provides a breakdown of the user's performance, identifying **weak subcategories**.
* **Personalized AI Tutor:** A dedicated **AI Tutor** chat interface is launched based on identified weak topics to provide targeted explanations and help.
* **Streamlit Interface:** Built using **Streamlit** for a clean, interactive web application interface.

## 🛠️ Technology Stack

* **Frontend/App Framework:** Streamlit
* **Backend/AI:** Python
* **Offline LLM:** GPT4All (specifically referencing `ggml-gpt4all-j-v1.3-groovy.bin` in the code)

## 🚀 Getting Started

Follow these instructions to set up and run the application locally.

### Prerequisites

1.  **Python 3.x**
2.  **Pip** (Python package installer)

### Installation

1.  **Clone the repository:**
    ```bash
    git clone [YOUR_REPO_URL]
    cd [YOUR_REPO_NAME]
    ```

2.  **Install the required Python packages:**
    The project uses `streamlit`, `gpt4all`, and likely other standard libraries.
    ```bash
    pip install streamlit gpt4all
    ```
    *Note: The `gpt4all` installation can sometimes be complex and may require additional system dependencies.*

3.  **Download the GPT4All Model:**
    The application is configured to use the `ggml-gpt4all-j-v1.3-groovy.bin` model (as indicated in `utils.py`). You need to download this file and place it in the expected directory where the `gpt4all` library looks for models, or update the model path in `utils.py`.

    * [Find the model download link on the official GPT4All website.]

### Running the App

1.  Make sure you are in the directory containing `main.py` and `utils.py`.
2.  Execute the Streamlit command:
    ```bash
    streamlit run main.py
    ```
3.  The application will automatically open in your web browser. If it doesn't, navigate to the local URL provided in the terminal (usually `http://localhost:8501`).

## ⚙️ Core Logic

### `main.py`

This file handles the main Streamlit application flow, including:
* Page configuration and session state management.
* User input forms for name, subject, and quiz generation.
* Rendering the quiz interface, score calculation, and submission handling.
* Displaying the **Weakness Analysis** and launching the **AI Tutor** chat.

### `utils.py`

This file contains the core logic for content generation:
* The **`QuestionGenerator`** class initializes and interacts with the **GPT4All** model for question generation.
* It includes logic to select subjects and subcategories (`math`, `cs`, `english`).
* It contains a **fallback mechanism** (`_fallback_questions`) to provide pre-defined questions if the AI model fails to load or generate content.

## 🤝 Contributing

We welcome contributions! Please feel free to submit issues or pull requests to help improve the DigiBridge application.

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.
---

## Contact

Name : David Traoré 
Email : davidmadunatu@gmail.com
LinkedIn : [David Traoré Madunatu](https://www.linkedin.com/in/david-traore-madunatu/)
Project Link: [DigiBridge](https://www.linkedin.com/company/digibridgefrng/?viewAsMember=true)