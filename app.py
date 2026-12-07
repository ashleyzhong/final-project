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
    """Return a sorted copy and record full-list frames for the visualizer."""
    working = stops.copy()
    locally_sorted = set()

    def record(message, phase, start=0, end=0, mid=None, compared=(), placed=()):
        # Record where each bar was in the preceding frame for animation.
        previous = steps[-1]["stops"] if steps else working
        old_positions = {name: i for i, (name, _) in enumerate(previous)}
        movements = {name: old_positions.get(name, i) - i
                     for i, (name, _) in enumerate(working)}
        # Copies keep earlier animation frames independent of later changes.
        steps.append({"stops": working.copy(), "message": message,
                      "phase": phase, "start": start, "end": end,
                      "mid": mid, "compared": compared, "placed": tuple(placed),
                      "sorted_names": locally_sorted.copy(), "movements": movements})

    def sort_range(start, end):
        # Base case: a single item is already sorted as a group of one.
        if end - start <= 1:
            if end > start:
                name = working[start][0]
                locally_sorted.add(name)
                record(f"{name} is a one-stop group, so it is already sorted.",
                       "base", start, end)
            return
        mid = (start + end) // 2
        record(f"Split positions {start + 1}–{end} into two smaller groups.",
               "split", start, end, mid)
        sort_range(start, mid)
        sort_range(mid, end)

        # The halves are sorted individually, but must now be merged together.
        left = working[start:mid]
        right = working[mid:end]
        for name, _ in working[start:end]:
            locally_sorted.discard(name)
        merged = []
        i = j = 0
        record("Both halves are sorted. Compare their front items to merge them.",
               "merge_start", start, end, mid)
        while i < len(left) and j < len(right):
            a, b = left[i], right[j]
            record(f"Compare {a[0]} ({a[1]:,}) and {b[0]} ({b[1]:,}). Which crowd is larger?",
                   "compare", start, end, compared=(a[0], b[0]),
                   placed=[name for name, _ in merged])
            # Choose the larger count; left wins ties to preserve input order.
            if a[1] >= b[1]:
                chosen = a
                i += 1
            else:
                chosen = b
                j += 1
            merged.append(chosen)
            working[start:end] = merged + left[i:] + right[j:]
            reason = "Tied counts: choose the left item first." if a[1] == b[1] else "The larger crowd comes first."
            record(f"{reason} Place {chosen[0]} in position {start + len(merged)}.",
                   "place", start, end, compared=(chosen[0],),
                   placed=[name for name, _ in merged])
        # Once a half runs out, the remaining entries are already in order.
        for chosen in left[i:] + right[j:]:
            merged.append(chosen)
            record(f"One half is empty. Place remaining stop {chosen[0]} in position {start + len(merged)}.",
                   "place", start, end, compared=(chosen[0],),
                   placed=[name for name, _ in merged])
        working[start:end] = merged
        locally_sorted.update(name for name, _ in merged)
        record("This entire group is now sorted from largest to smallest.",
               "merged", start, end)

    record("Start with the original, unsorted shuttle stops.", "initial")
    sort_range(0, len(working))
    record("Merge Sort complete! All stops are ranked from largest to smallest crowd.",
           "finished", 0, len(working))
    return working


# Each state has a distinct pastel fill, dark text and a descriptive label.
PALETTE = {
    "Waiting": ("#DCE6F5", "#465C80"),
    "Active": ("#D9E8FF", "#355E9A"),
    "Left half": ("#B9D7FF", "#305C9C"),
    "Right half": ("#DCCBFA", "#694B9B"),
    "Comparing": ("#FFD58D", "#86510C"),
    "Placing": ("#F6B6D2", "#972F64"),
    "Placed": ("#A8E4C7", "#24654D"),
    "Group sorted": ("#A8E4C7", "#24654D"),
    "Sorted": ("#91D8BB", "#185C43"),
    "Top stop": ("#91D8BB", "#185C43"),
}

STAGES = {
    "initial": "Ready to sort", "split": "01 / Divide",
    "base": "02 / Base case", "merge_start": "03 / Prepare to merge",
    "compare": "04 / Compare", "place": "05 / Place next stop",
    "merged": "06 / Group sorted", "finished": "Complete / Final ranking",
}

# The animation moves each tile from its old column to its new column.
# Reduced-motion preferences are respected; ordering still updates instantly.
APP_CSS = """
@keyframes campus-slide {
    from { transform: translateX(var(--shift)); }
    to   { transform: translateX(0); }
}
@media (prefers-reduced-motion: reduce) {
    .campus-tile { animation: none !important; }
}
#campus-chart { min-width: 0; }
#campus-hero { padding: 18px 20px; border-radius: 18px;
    background: #e6f5ef; border: 1px solid #c9e6d9; color: #244b42; }
#campus-hero h1, #campus-hero h2, #campus-hero p { color: #244b42; }
"""


def chart(frame, speed=0.6, step=1, total=1):
    """Display full-list vertical bars with positions, focus and movement."""
    stops = frame["stops"]
    maximum = max((count for _, count in stops), default=0) or 1
    phase = frame["phase"]
    sorted_names = frame.get("sorted_names", set())
    placed = frame.get("placed", ())
    duration = min(0.65, max(0, speed * 0.72))
    tiles = []
    for index, (name, count) in enumerate(stops):
        active = frame["start"] <= index < frame["end"]
        status = "Waiting"
        if phase == "finished":
            status = "Top stop" if index == 0 and count > 0 else "Sorted"
        elif active and phase == "split":
            status = "Left half" if index < frame["mid"] else "Right half"
        elif active and phase == "compare" and name in frame["compared"]:
            status = "Comparing"
        elif active and phase == "place" and name in frame["compared"]:
            status = "Placing"
        elif name in placed:
            status = "Placed"
        elif name in sorted_names:
            status = "Group sorted"
        elif active:
            status = "Active"

        fill, ink = PALETTE[status]
        shift = frame.get("movements", {}).get(name, 0)
        animation = (f"animation:campus-slide {duration:.3f}s ease-in-out both;"
                     f"--shift:{shift * 100}%;" if shift and duration else "")
        border = f"2px solid {ink}" if status in ("Comparing", "Placing", "Top stop") else "2px solid transparent"
        track = "#EEF2FA" if active and phase != "finished" else "#FAFBFE"
        badge = "↔ Compare" if status == "Comparing" else ("↓ Place" if status == "Placing" else status)
        if status == "Top stop":
            badge = "★ Top stop"
        escaped_name = html.escape(name, quote=True)
        # Fixed plot height and scale: all bars share a zero baseline.
        height = 220 * count / maximum
        # A zero value remains visible as a small outlined baseline marker.
        bar = (f'<div style="height:{height:.3f}px;width:76%;background:{fill};'
               f'border-radius:12px 12px 3px 3px;box-shadow:inset 0 0 0 1px {ink}33;"></div>'
               if count else f'<div style="height:3px;width:76%;background:{ink};border-radius:3px;"></div>')
        tiles.append(f"""
        <div class="campus-tile" style="flex:1 0 0;min-width:102px;position:relative;{animation}">
          <div style="margin:0 4px;padding:8px 4px 7px;border:{border};border-radius:16px;background:{track};text-align:center;box-sizing:border-box;">
            <div style="height:30px;display:flex;align-items:center;justify-content:center;">
              <span style="font-size:10px;font-weight:750;background:{fill};color:{ink};border-radius:999px;padding:4px 6px;line-height:1.15;">{badge}</span>
            </div>
            <div style="height:250px;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;border-bottom:1px solid #CFD9E8;">
              <div style="font-size:18px;font-weight:800;color:{ink};line-height:1.3;margin-bottom:6px;font-variant-numeric:tabular-nums;">{count:,}</div>
              {bar}
            </div>
            <div title="{escaped_name}" style="height:52px;display:flex;align-items:center;justify-content:center;overflow-wrap:anywhere;overflow:hidden;font-size:11px;font-weight:700;line-height:1.25;color:#31425C;">{escaped_name}</div>
            <div style="font-size:10px;color:#61748D;">{index + 1:02d}</div>
          </div>
        </div>""")

    if phase == "finished":
        focus = "All stops sorted • largest crowd on the left"
    elif frame["end"] > frame["start"]:
        focus = f"Focus: positions {frame['start'] + 1}–{frame['end']} of {len(stops)}"
    else:
        focus = "Full dataset • original input order"
    legend = []
    for label, key in [("Waiting", "Waiting"), ("Left half", "Left half"), ("Right half", "Right half"),
                       ("Comparing", "Comparing"), ("Moving / placing", "Placing"), ("Placed / locally sorted", "Group sorted")]:
        fill, ink = PALETTE[key]
        legend.append(f'<span style="display:inline-flex;gap:5px;align-items:center;font-size:11px;color:#46556D;">'
                      f'<span style="width:12px;height:12px;border-radius:4px;background:{fill};border:1px solid {ink}55;"></span>{label}</span>')
    progress = step / max(1, total) * 100
    return f"""
    <section aria-label="Merge Sort vertical bar visualization" style="box-sizing:border-box;background:#FFFFFF;border:1px solid #DFE6F0;border-radius:20px;padding:16px;color:#293B56;font-family:inherit;">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;">
        <div style="font-size:11px;font-weight:800;letter-spacing:1.3px;color:#62778F;">CROWD VISUALIZER</div>
        <span style="font-size:12px;font-weight:700;color:#27604D;background:#E1F3EA;border-radius:99px;padding:6px 11px;">{STAGES[phase]}</span>
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:12px;font-size:12px;color:#52657F;"><strong>{focus}</strong><span>{step}/{total}</span></div>
      <div style="height:5px;background:#E9EEF5;border-radius:99px;margin:8px 0 12px;"><div style="height:5px;width:{progress:.2f}%;background:#89CDB4;border-radius:99px;"></div></div>
      <div style="font-size:11px;color:#62778F;margin:4px 0;">Waiting students · taller bar = larger crowd</div>
      <div style="overflow-x:auto;padding:4px 0 8px;">
        <div style="display:flex;min-width:{max(0,len(stops)*102)}px;align-items:stretch;">{''.join(tiles)}</div>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:9px 13px;border-top:1px solid #E4EAF2;padding-top:12px;margin-top:5px;">{''.join(legend)}</div>
      <div style="font-size:11px;line-height:1.45;color:#52657F;margin-top:9px;">Green means placed in the current merge or sorted within a smaller group. Only the final screen means the whole list is sorted.</div>
    </section>"""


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
            yield chart(frame, speed, index, len(steps)), message, table, recommendation
        else:
            yield chart(frame, speed, index, len(steps)), message, [], ""
            time.sleep(speed)


def initial_chart(text=SAMPLE_DATA):
    steps = []
    merge_sort(parse_input(text), steps)
    return chart(steps[0], 0, 0, len(steps))


with gr.Blocks(title="CampusFlow") as demo:
    gr.Markdown("# CampusFlow 🚌\n**Shuttle Stop Crowd Ranking · CISC 121**\n"
                "Watch Merge Sort bring the busiest stops to the front. "
                "All sample counts are fictional.", elem_id="campus-hero")
    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("## 1. Enter shuttle data")
            user_input = gr.Textbox(value=SAMPLE_DATA, lines=7, label="Shuttle stops",
                                    info="One stop per line: Stop Name, Crowd Count. Up to 20 unique stops.")
            speed = gr.Slider(0.2, 1.5, value=0.6, step=0.1, label="Seconds per step", info="Increase for a slower, easier-to-follow animation.")
            with gr.Row():
                sample_button = gr.Button("Load sample")
                reset_button = gr.Button("Reset")
            sort_button = gr.Button("Run Merge Sort", variant="primary")
        with gr.Column(scale=2):
            gr.Markdown("## 2. Sorting visualization")
            explanation = gr.Textbox(value="Ready. Click Run Merge Sort.", label="Current sorting step", interactive=False)
            chart_output = gr.HTML(value=initial_chart(), label="Crowd distribution", elem_id="campus-chart")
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
                        css=APP_CSS, show_error=True)
