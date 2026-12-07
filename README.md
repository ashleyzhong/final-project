# CampusFlow — Shuttle Stop Crowd Ranking

**CISC 121 | Merge Sort | Python + Gradio**

## Chosen Problem

Campus shuttle coordinators need to identify which stops have the largest waiting crowds so that additional shuttles can be allocated effectively. CampusFlow accepts shuttle stop names and crowd counts, ranks the stops from highest to lowest, and recommends which stop should receive priority.

## Chosen Algorithm: Merge Sort

Merge Sort is a recursive divide-and-conquer algorithm. It repeatedly splits the list into two contiguous halves until each group has at most one item. It then merges the sorted halves by comparing their first unprocessed crowd counts and choosing the larger count first. Remaining items are appended after one half is exhausted. Choosing the left item first when counts are equal preserves the original relative order (stable sorting).

Merge Sort fits this problem because its split and merge stages are easy to visualize, it handles initially unsorted data, and its core algorithm has O(n log n) time complexity in the best, average and worst cases. The core sorting algorithm requires O(n) auxiliary space; this educational implementation also records full-list snapshots for the animation, so its total tracing time and space are higher (up to O(n² log n)). No built-in sorting function is used by the application; `sorted()` appears only in verification tests.

**Input and assumptions:** Each stop is represented by a tuple `(name, crowd_count)` in a Python list. The app accepts 1–20 unique, non-empty names (up to 60 characters) and integer counts between 0 and 1,000,000. The input need not be ordered. Stop names are compared case-insensitively for duplicate detection. Equal crowd counts are permitted. Sample data is fictional, not live campus transportation information. Crowd count is the sole priority metric; ties preserve input order. If nobody is waiting, the app recommends no extra shuttle.

## Demo

> **Draft visuals:** The following images are prototype mockups based on the sample data. They are included as rough visual placeholders for the repository and can be replaced later with screenshots from the polished app.

**Initial state**

![Initial interface mockup](screenshots/initial.png)

**Comparison stage**

![Comparison mockup](screenshots/simulation.png)

**Completed ranking**

![Expected ranking mockup](screenshots/result.png)

The application keeps the full list visible as items move. Blue identifies waiting entries or the left half, purple identifies the right half, orange identifies the two items being compared, and green identifies a placed item or sorted group. Text labels accompany colors. The speed slider controls the interval between recorded steps. The final table shows the ranked stops and the recommendation, including tied highest counts when applicable.

## Problem Breakdown & Computational Thinking

### Decomposition

- Collect user input through the Gradio interface.
- Validate the names and counts and convert each row into a tuple.
- Recursively divide the list into smaller groups until a base case is reached.
- Merge the sorted halves in descending order and record each step.
- Replay the recorded steps, display the ranking and recommend a shuttle stop.

### Pattern Recognition

The same split operation is repeated at each level of recursion. During merging, the algorithm repeatedly compares the current front entries of the left and right halves and advances the pointer for the chosen entry. The process ends once one half is exhausted, at which point its remaining counterpart is appended.

### Abstraction

The visualization focuses on stop names, crowd counts, positions, active groups and comparisons. It excludes real-time route data, vehicle capacity, driver schedules, memory addresses and the internal call stack. Keeping all stops visible helps the user understand how the ordering changes, while highlighting the currently processed portion of the list.

### Algorithm Design

**Input → processing → output:** The user enters data and selects an animation speed. Input validation converts valid text into a list of tuples; invalid text triggers an explanatory error. The recursive algorithm sorts a copy of the data and records independent snapshots. Gradio displays these snapshots in sequence and then presents the descending ranking and recommendation. A sample button and reset button let the user try different datasets.

### Flowchart

![CampusFlow application and recursive Merge Sort flowchart](docs/flowchart.png)

The diamonds represent decisions, the parallelograms represent input/output, the rounded rectangles represent processing steps, and the ovals mark the start and end. The image is intentionally monochrome and title-free so it can be inserted directly into a document. Editable Graphviz source and SVG files are included in `docs/`.

## Steps to Run

1. Install Python 3.13 (the tested version is 3.13.5) and VS Code.
2. Download or clone this repository and open its folder in VS Code.
3. Open Terminal → New Terminal and create a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   On Windows PowerShell, use `.venv\Scripts\Activate.ps1` instead of the `source` command.
4. Install dependencies and start the app:

   ```bash
   python -m pip install -r requirements.txt
   python app.py
   ```
5. Open `http://localhost:7860` in a browser, click **Run Merge Sort**, and experiment with different inputs. Stop the app with Ctrl+C in the terminal.

Gradio is the only direct dependency. The bar chart uses HTML and CSS generated by Python, avoiding extra plotting packages. No live data source or API key is needed.

## Render Link

**Pending deployment:** Replace this line with the actual public Render application URL after deployment and verify that it works. The PDF project guidelines request Render rather than the Hugging Face link mentioned in the starter README template.

Render web service configuration:

| Setting | Value |
|---|---|
| Runtime | Python |
| Build command | `pip install -r requirements.txt` |
| Start command | `python app.py` |
| Root directory | Repository root (leave blank if files are at root) |
| Python version | 3.13.5 (specified in `.python-version`) |

The app binds to `0.0.0.0` and reads the hosting service's `PORT` environment variable.

## Testing & Verification

Run the automated suite from the project root:

```bash
python test_app.py
```

Testing was completed in the AI-assisted development environment using Python 3.13.5 and Gradio 6.5.1. The detailed output is saved in [docs/test-results.txt](docs/test-results.txt). This testing verifies the algorithm, input validation and simulation output logic, even though the live browser interface was not opened directly in that environment.

| Test | Expected | Actual |
|---|---|---|
| Normal: A=42, B=18, C=65 | C, A, B | Pass: C, A, B |
| Ties: A=20, B=20, C=40 | C, A, B; stable order preserved | Pass: C, A, B |
| Empty algorithm list | Empty list | Pass: `[]` |
| Single stop: A=15 | A unchanged | Pass: A=15 |
| Already sorted: A=50, B=30, C=10 | A, B, C | Pass: A, B, C |
| Reverse sorted: A=10, B=30, C=50 | C, B, A | Pass: C, B, A |
| Zero counts: A=0, B=10, C=0 | B, A, C | Pass: B, A, C |
| Valid input with spaces and blank lines | Correct tuple list | Pass |
| Invalid input (empty, negative, decimal, duplicate, too many stops, etc.) | Reject with clear error | Pass: all 12 invalid inputs rejected |
| Simulation output: A=3, B=7 | B ranked first; recommendation names B | Pass |
| Joint highest count | Tie is identified in recommendation | Pass |
| Randomized data, lengths 0–20 | Match reference descending sort | Pass: all 21 randomized lists |

**Verification summary:** The core sorting algorithm, error handling, tie handling, recommendation logic and frame-by-frame simulation output were all verified successfully. The included mockup images show the intended interface states, and the actual deployment link can be inserted later once the app is hosted.

![Illustrative validation state](screenshots/error.png)

## Limitations

This is an educational simulation rather than a real dispatch system. Crowd estimates are manually entered and may not reflect actual passenger demand. Shuttle availability, accessibility, travel time and vehicle capacity are not modeled. The 20-stop limit keeps the visualization readable. Recording the full list at every step intentionally adds overhead compared with a non-visual Merge Sort.

## Author & AI Acknowledgment

**Author:** [Enter your name]

**Course:** CISC 121

**AI assistance:** OpenAI ChatGPT assisted with problem selection, computational thinking, the Python implementation, interface design, test creation and execution in its development environment, flowchart generation, illustrative mockups and drafting this README. AI-generated code and documentation should be reviewed and understood before submission. [Describe your own review, modifications, local tests, screenshots and deployment after completing them.]

**AI conversation:** [Insert share link if required by course instructions.]

**References and further reading:**

- CISC 121 Project Guidelines (Fall 2026), supplied by the course.
- Python documentation: https://docs.python.org/3/
- Gradio documentation: https://www.gradio.app/docs
- GitHub upload documentation: https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository
- Render web services documentation: https://render.com/docs/web-services

