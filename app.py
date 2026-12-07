"""CampusFlow: interactive, descending Merge Sort for shuttle crowd counts."""
import html
import os
import time
import gradio as gr

SAMPLE_DATA = """Stauffer Library, 42
Victoria Hall, 18
ARC, 65
Mitchell Hall, 31
West Campus, 54"""


def parse_input(text):
    """Convert one stop per line into (name, count) tuples."""
    stops = []
    if not text.strip():
        raise ValueError("Please enter at least one shuttle stop.")
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        parts = line.split(",")
        if len(parts) != 2:
            raise ValueError(f"Line {line_number}: use Stop Name, Crowd Count.")
        name = parts[0].strip()
        if not name or len(name) > 60:
            raise ValueError(f"Line {line_number}: enter a stop name (1–60 characters).")
        try:
            count = int(parts[1].strip())
        except ValueError:
            raise ValueError(f"Line {line_number}: crowd count must be a whole number.")
        if count < 0 or count > 1000000:
            raise ValueError(f"Line {line_number}: crowd count must be between 0 and 1,000,000.")
        for existing in stops:
            if existing[0].casefold() == name.casefold():
                raise ValueError(f"Line {line_number}: duplicate stop name: {name}.")
        stops.append((name, count))
        if len(stops) > 20:
            raise ValueError("Please enter no more than 20 stops.")
    return stops


def merge_sort(stops, steps):
    """Return a sorted copy; record the full dataset at each sorting step."""
    working = stops.copy()

    def record(message, phase, start=0, end=0, mid=None, compared=()):
        # Each frame is a separate copy, so later changes cannot alter it.
        steps.append({"stops": working.copy(), "message": message,
                      "phase": phase, "start": start, "end": end,
                      "mid": mid, "compared": compared})

    def sort_range(start, end):
        # Base case: a range of at most one item is already sorted.
        if end - start <= 1:
            if end > start:
                record(f"Base case: {working[start][0]} is already sorted.",
                       "base", start, end)
            return
        mid = (start + end) // 2
        record(f"Split positions {start + 1}–{end} into two halves.",
               "split", start, end, mid)
        sort_range(start, mid)
        sort_range(mid, end)

        # Both halves are now sorted. Copy them before merging.
        left = working[start:mid]
        right = working[mid:end]
        merged = []
        i = j = 0
        while i < len(left) and j < len(right):
            a, b = left[i], right[j]
            record(f"Compare {a[0]} ({a[1]}) and {b[0]} ({b[1]}).",
                   "compare", start, end, compared=(a[0], b[0]))
            # Select the larger count; choose left first on ties for stability.
            if a[1] >= b[1]:
                chosen = a
                i += 1
            else:
                chosen = b
                j += 1
            merged.append(chosen)
            # Show the merged prefix followed by the two remaining queues.
            working[start:end] = merged + left[i:] + right[j:]
            record(f"Place {chosen[0]} ({chosen[1]}) next in the merged group.",
                   "place", start, end, compared=(chosen[0],))
        # One half is exhausted. Append the remaining sorted entries.
        merged.extend(left[i:])
        merged.extend(right[j:])
        working[start:end] = merged
        record("Append any remaining entries. This group is now sorted.",
               "merged", start, end)

    record("Start with the original, unsorted shuttle stops.", "initial")
    sort_range(0, len(working))
    record("Merge Sort complete: all stops are ranked from largest to smallest crowd.",
           "finished", 0, len(working))
    return working


def chart(frame):
    """Render a lightweight, accessible bar chart without another plotting library."""
    stops = frame["stops"]
    maximum = max((count for _, count in stops), default=0) or 1
    rows = []
    for index, (name, count) in enumerate(stops):
        color, label = "#6486ad", "Waiting"
        active = frame["start"] <= index < frame["end"]
        phase = frame["phase"]
        if phase == "finished" or (active and phase == "merged"):
            color, label = "#16806e", "Sorted"
        elif phase == "split" and active:
            if index < frame["mid"]:
                color, label = "#5276a5", "Left half"
            else:
                color, label = "#8063a8", "Right half"
        elif active and phase == "base":
            color, label = "#16806e", "Base case"
        elif active and phase == "compare" and name in frame["compared"]:
            color, label = "#c07b1c", "Comparing"
        elif active and phase == "place" and name in frame["compared"]:
            color, label = "#16806e", "Placed"
        elif active:
            label = "Active group"
        rows.append(f"""
        <div style="margin:12px 0">
          <div style="display:flex;justify-content:space-between;gap:12px">
            <strong>{index + 1}. {html.escape(name)}</strong>
            <span>{count:,} · {label}</span>
          </div>
          <div style="background:#e8eef4;height:15px;border-radius:5px;margin-top:5px">
            <div style="background:{color};width:{count / maximum * 100:.2f}%;height:15px;border-radius:5px"></div>
          </div>
        </div>""")
    return '<div style="padding:8px 12px;color:#23364a;background:#fff;border-radius:8px">' + ''.join(rows) + '</div>'


def final_outputs(ranked):
    table = [[i + 1, name, count] for i, (name, count) in enumerate(ranked)]
    if not ranked or ranked[0][1] == 0:
        return table, "No students are waiting. No extra shuttle is needed based on crowd count."
    top_name, top_count = ranked[0]
    ties = [name for name, count in ranked if count == top_count]
    if len(ties) > 1:
        return table, (f"Joint highest crowd: {', '.join(ties)} ({top_count} each). "
                       f"If only one extra shuttle is available, prioritize {top_name} "
                       "under the input-order tie-break rule.")
    return table, f"Prioritize {top_name}: {top_count} students are waiting, the highest crowd count."


def run_simulation(text, speed):
    try:
        stops = parse_input(text)
    except ValueError as error:
        yield "", f"Input error: {error}", [], ""
        return
    steps = []
    ranked = merge_sort(stops, steps)
    for index, frame in enumerate(steps, start=1):
        message = f"Step {index} of {len(steps)} — {frame['message']}"
        if frame["phase"] == "finished":
            table, recommendation = final_outputs(ranked)
            yield chart(frame), message, table, recommendation
        else:
            yield chart(frame), message, [], ""
            time.sleep(speed)


def initial_chart(text=SAMPLE_DATA):
    steps = []
    merge_sort(parse_input(text), steps)
    return chart(steps[0])


with gr.Blocks(title="CampusFlow") as demo:
    gr.Markdown("# CampusFlow\n**Shuttle Stop Crowd Ranking · CISC 121**\n"
                "Watch Merge Sort rank waiting crowds from largest to smallest. "
                "All sample counts are fictional.")
    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("## 1. Enter shuttle data")
            user_input = gr.Textbox(value=SAMPLE_DATA, lines=7, label="Shuttle stops",
                                    info="One stop per line: Stop Name, Crowd Count. Up to 20 unique stops.")
            speed = gr.Slider(0, 1, value=0.3, step=0.1, label="Seconds per step")
            with gr.Row():
                sample_button = gr.Button("Load sample")
                reset_button = gr.Button("Reset")
            sort_button = gr.Button("Run Merge Sort", variant="primary")
        with gr.Column(scale=2):
            gr.Markdown("## 2. Sorting visualization")
            explanation = gr.Textbox(value="Ready. Click Run Merge Sort.", label="Current sorting step", interactive=False)
            chart_output = gr.HTML(value=initial_chart(), label="Crowd distribution")
            gr.Markdown("**Legend:** Blue = waiting/left half · Purple = right half · "
                        "Orange = comparing · Green = placed/sorted. Labels identify each stage.")
    gr.Markdown("## 3. Final shuttle ranking")
    ranking = gr.Dataframe(headers=["Rank", "Shuttle stop", "Crowd count"],
                           datatype=["number", "str", "number"], interactive=False)
    recommendation = gr.Textbox(label="Recommended shuttle allocation", interactive=False)
    outputs = [chart_output, explanation, ranking, recommendation]
    run_event = sort_button.click(run_simulation, [user_input, speed], outputs)
    sample_button.click(lambda: (SAMPLE_DATA, initial_chart(), "Sample loaded. Ready to sort.", [], ""),
                        outputs=[user_input] + outputs, cancels=[run_event], queue=False)
    reset_button.click(lambda: ("", "", "Enter shuttle data to begin.", [], ""),
                       outputs=[user_input] + outputs, cancels=[run_event], queue=False)


if __name__ == "__main__":
    demo.queue().launch(server_name="0.0.0.0", server_port=int(os.environ.get("PORT", 7860)),
                        theme=gr.themes.Soft(primary_hue="teal", secondary_hue="blue"),
                        show_error=True)
