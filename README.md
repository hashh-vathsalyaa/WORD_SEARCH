#  WORD SEARCH – CSP AI Word-Connect Quest

An interactive AI-powered word search game that combines **Constraint Satisfaction Problems (CSP)** with an unlimited question-generation engine to create an engaging puzzle-solving experience.

##  Project Overview

WORD SEARCH is an intelligent word puzzle game where players solve topic-based clues by connecting letters in a randomly generated grid.

The project uses a Constraint Satisfaction Problem (CSP) approach to place words in the grid while satisfying constraints such as word direction, grid boundaries, and letter intersections.

It provides two implementations:
- **Python Version:** Built using Tkinter for a desktop gaming experience.
- **Web Version:** Built using HTML, CSS, and JavaScript for browser-based gameplay.

## ✨ Features

- **Multiple Knowledge Fields:** Choose from Computer Science, Space, Geography, Biology, Physics, and History.
- **Custom Topics:** Add your own topics to generate topic-based questions.
- **Unlimited Question Engine:** Fetches fresh words and definitions using the Datamuse API.
- **Offline Support:** Uses a predefined question bank when an internet connection is unavailable.
- **CSP-Based Grid Generation:** Automatically places words while satisfying placement constraints.
- **Multiple Directions:** Supports horizontal, vertical, and diagonal word placement, with additional directions as levels increase.
- **Progressive Levels:** Grid size, number of words, and difficulty increase as players progress.
- **Hints System:** Helps players discover hidden words.
- **Reward System:** Earn diamonds and maintain winning streaks.
- **Interactive Gameplay:** Select or drag across letters to form words.
- **Sound Effects:** Provides audio feedback for game actions in the web version.

##  AI Concepts Used

### Constraint Satisfaction Problem (CSP)

The game uses CSP techniques to generate valid word-search grids.

- **Variables:** Words that must be placed in the grid.
- **Domains:** Possible starting positions and directions for each word.
- **Constraints:** Words must remain within grid boundaries, and overlapping letters must match.
- **Backtracking:** Explores alternative placements when a conflict occurs.
- **Forward Checking:** Checks whether remaining words still have valid placements.
- **Intersection Optimization:** Prioritizes placements that overlap with existing matching letters.

### Unlimited Question Engine

The question engine retrieves words and definitions from the Datamuse API. It filters invalid words, avoids repeated answers, and maintains an offline question bank as a backup.

##  Technologies Used

| Technology | Purpose |
|---|---|
| Python | Game logic and CSP implementation |
| Tkinter | Desktop graphical interface |
| HTML5 | Web page structure |
| CSS3 | Styling and responsive layout |
| JavaScript | Web game logic and interactions |
| Datamuse API | Dynamic word and clue generation |
| JSON | Processing API responses |

##  Project Structure

```text
WORD_SEARCH/
│
├── ai_studio_code.py    # Python desktop implementation
├── index.html           # Web-based implementation
└── README.md            # Project documentation
```

##  How to Run the Project

### 1. Python Desktop Version

**Prerequisites:**
- Python 3.x
- Tkinter (included with most standard Python installations)
- Internet connection for live question generation (optional)

**Steps:**

Clone the repository:

```bash
git clone https://github.com/hashh-vathsalyaa/WORD_SEARCH.git
```

Navigate to the project folder:

```bash
cd WORD_SEARCH
```

Run the Python application:

```bash
python ai_studio_code.py
```

### 2. Web Version

1. Open the project folder.
2. Locate `index.html`.
3. Double-click the file.
4. The game will open in your default web browser.

No additional installation is required for the basic web version.

##  How to Play

1. Select one or more knowledge fields.
2. Add a custom topic if desired.
3. Click **Start** to begin the game.
4. Read the clues displayed on the screen.
5. Find the corresponding words in the letter grid.
6. Drag across the letters to form a word in the web version.
7. Click **Check** to validate your selection.
8. Use hints when needed.
9. Earn rewards and complete levels.

##  Working Principle

```text
Select Knowledge Fields
          |
          v
Generate Questions
          |
          v
Extract Words
          |
          v
CSP Agent Generates Grid
          |
          v
Fill Empty Cells
          |
          v
Display Word Search Puzzle
          |
          v
Player Finds Hidden Words
          |
          v
Validate Answers
          |
          v
Update Score and Level
```

##  Future Enhancements

- Add a leaderboard to track player performance.
- Introduce multiplayer gameplay.
- Add more knowledge categories and difficulty levels.
- Implement player profiles and progress tracking.
- Improve question generation and answer validation.
- Add additional AI-based puzzle-solving features.

##  Project Objective

The main objective of this project is to demonstrate how Artificial Intelligence concepts, particularly Constraint Satisfaction Problems, can be applied to an interactive word-search game. It combines intelligent puzzle generation, dynamic question retrieval, and engaging gameplay into a single application.

---

**Developed as an Artificial Intelligence and Machine Learning Lab Project.**
