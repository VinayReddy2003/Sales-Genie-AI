import csv
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle, PageBreak
)
from reportlab.graphics.shapes import (
    Drawing, Rect, String, Line
)

base = Path(__file__).resolve().parent
run = base / "Run_20261214_120030_UTC"
output = base / "QA_02_Performance_and_Load_Testing_Report.pdf"

summary = json.loads((run / "Load_Summary.json").read_text())
runs = summary["runs"]
users = [10, 25, 50]

assert [r["users"] for r in runs] == users

def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

stats = {}
history = {}
verification = []

for r in runs:
    u = r["users"]
    folder = run / f"{u}_Users"
    rows = read_csv(folder / "Locust_stats.csv")
    stats[u] = {
        row["Name"]: row for row in rows
        if row["Name"] != "Aggregated"
    }

    aggregate = next(
        row for row in rows
        if row["Name"] == "Aggregated"
    )

    assert aggregate == r["aggregate"]
    assert r["exit_code"] == 0
    assert int(aggregate["Failure Count"]) == 0
    assert sum(
        int(row["Request Count"])
        for row in stats[u].values()
    ) == int(aggregate["Request Count"])

    assert all(
        int(row["Failure Count"]) == 0
        for row in stats[u].values()
    )

    assert int(stats[u]["POST Login"]["Request Count"]) == u

    assert not read_csv(folder / "Locust_failures.csv")
    assert not read_csv(folder / "Locust_exceptions.csv")

    log = (folder / "Backend.log").read_text()
    assert "Application startup complete" in log
    assert "Application shutdown complete" in log
    assert "ERROR" not in log

    h = [
        row for row in read_csv(
            folder / "Locust_stats_history.csv"
        )
        if row["Name"] == "Aggregated"
    ]

    counts = [int(row["User Count"]) for row in h]
    assert max(counts) == u

    full_load = [
        float(row["Timestamp"])
        for row in h
        if int(row["User Count"]) == u
    ]

    history[u] = max(full_load) - min(full_load)

    assert (folder / "Locust_Report.html").stat().st_size > 0

    verification.append([
        str(u), "Verified", "0", "0", "Clean",
        f"{history[u]:.0f} s"
    ])

    print(f"{u}-user evidence: VERIFIED")

total = sum(
    int(r["aggregate"]["Request Count"])
    for r in runs
)

failures = sum(
    int(r["aggregate"]["Failure Count"])
    for r in runs
)

weighted_avg = sum(
    float(r["aggregate"]["Average Response Time"])
    * int(r["aggregate"]["Request Count"])
    for r in runs
) / total

navy = colors.HexColor("#142D4E")
teal = colors.HexColor("#087F8C")
green = colors.HexColor("#16834A")
amber = colors.HexColor("#B7791F")
light = colors.HexColor("#EDF3F8")
grey = colors.HexColor("#526174")

styles = getSampleStyleSheet()
styles["Title"].textColor = navy
styles["Heading1"].textColor = navy
styles["Heading2"].textColor = teal
styles["BodyText"].fontSize = 10
styles["BodyText"].leading = 15

story = []

def title(text):
    story.append(Paragraph(text, styles["Title"]))
    story.append(Spacer(1, 12))

def heading(text):
    story.append(Paragraph(text, styles["Heading1"]))
    story.append(Spacer(1, 7))

def sub(text):
    story.append(Paragraph(text, styles["Heading2"]))

def para(text):
    story.append(Paragraph(text, styles["BodyText"]))
    story.append(Spacer(1, 9))

def table(rows, widths=None):
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), navy),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE", (0,0), (-1,-1), 9),
        ("BOTTOMPADDING", (0,0), (-1,-1), 9),
        ("TOPPADDING", (0,0), (-1,-1), 9),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0,1), (-1,-1),
         [colors.white, light]),
        ("LINEBELOW", (0,0), (-1,0), 1, teal),
        ("LINEBELOW", (0,-1), (-1,-1), 0.5, grey),
    ]))
    story.append(t)
    story.append(Spacer(1, 14))

def chart(label, values, maximum, unit, target=None):
    d = Drawing(480, 140)
    d.add(String(0, 125, label,
                 fontName="Helvetica-Bold",
                 fontSize=11, fillColor=navy))

    for i, (name, value) in enumerate(values):
        y = 91 - i * 34
        width = 285 * value / maximum
        fill = amber if target is not None and value > target else teal

        d.add(String(0, y+5, name, fontSize=10))
        d.add(Rect(85, y, 285, 20,
                   fillColor=light, strokeColor=None))
        d.add(Rect(85, y, width, 20,
                   fillColor=fill, strokeColor=None))
        d.add(String(380, y+5, f"{value:.2f} {unit}",
                     fontSize=9, fillColor=navy))

    if target is not None:
        x = 85 + 285 * target / maximum
        d.add(Line(x, 20, x, 114,
                   strokeColor=amber,
                   strokeDashArray=[3,3]))
        d.add(String(x-25, 5, f"{target} ms reference",
                     fontSize=8, fillColor=amber))

    story.append(d)
    story.append(Spacer(1, 8))

# PAGE 1 - EXECUTIVE SUMMARY

title("SalesGenie AI")
heading("QA-02 | Performance and Load Testing")
para("Final Validation - Quality Assurance")

table([
    ["Metric", "Verified result"],
    ["Total API requests", f"{total:,}"],
    ["Successful requests", f"{total-failures:,}"],
    ["Failed requests", str(failures)],
    ["Success rate", f"{100*(total-failures)/total:.2f}%"],
    ["Maximum tested concurrency", "50 virtual users"],
    ["Successful load scenarios", "3 / 3"],
    ["Request-weighted average latency", f"{weighted_avg:.3f} ms"],
    ["Highest scenario-average throughput",
     f"{float(runs[-1]['aggregate']['Requests/s']):.2f} req/s"],
], [270, 210])

heading("Executive summary")

para(
    "Performance validation was conducted using Locust "
    "with 10, 25 and 50 concurrent virtual users. "
    "All three scenarios completed with zero recorded "
    "request failures and successful process exit codes."
)

para(
    "The tested backend handled the selected workload "
    "with near-linear throughput growth. Actual ML "
    "inference was exercised while outreach generation "
    "used the mock provider."
)

para(
    "<b>Assessment:</b> Load execution passed. "
    "The 5 ms aggregate latency reference was met in "
    "two of three scenarios. Production performance "
    "certification remains outside the tested scope."
)

sub("Tested revision")
para(summary["commit"])

story.append(PageBreak())

# PAGE 2 - METHODOLOGY

heading("1. Testing methodology")

table([
    ["Parameter", "Configuration"],
    ["Test tool", "Locust 2.48.0"],
    ["Environment", "macOS / MacBook Air"],
    ["Runtime", "Python 3.12.16"],
    ["Backend", "FastAPI / Uvicorn"],
    ["Database", "Fresh temporary SQLite per scenario"],
    ["Concurrency", "10, 25 and 50 virtual users"],
    ["Spawn rate", "5 users per second"],
    ["Configured durations", "122, 125 and 130 seconds"],
    ["Task waiting time", "0.5 to 1.5 seconds"],
    ["Authentication", "Shared QA admin account"],
    ["ML mode", summary["mode"]],
    ["Outreach", "Mock provider"],
    ["Live CRM", "Disabled"],
], [170, 310])

sub("Workload design")
para(
    "Each virtual user authenticates before executing "
    "weighted tasks. The lead workflow creates a lead, "
    "generates intelligence, performs ML scoring, "
    "retrieves the latest score and generates mock outreach. "
    "Lead listing is exercised as a separate task."
)

sub("Data protection")
para(
    "A fresh temporary database and generated QA credentials "
    "are used for each scenario. The benchmark is designed "
    "to avoid modifying the original business dataset."
)

sub("Preflight and measurement")
para(
    "Database migrations, backend health, authentication "
    "and actual ML inference are checked before load execution. "
    "Warm-up requests are excluded; Locust login and ramp-up "
    "requests are included in aggregate statistics."
)

story.append(PageBreak())

# PAGE 3 - RESULTS

heading("2. Performance results")

rows = [["Metric", "10 users", "25 users", "50 users"]]

metrics = [
    ("Requests", "Request Count", ",d"),
    ("Failures", "Failure Count", "d"),
    ("Average (ms)", "Average Response Time", ".3f"),
    ("Median (ms)", "Median Response Time", ".0f"),
    ("P95 (ms)", "95%", ".0f"),
    ("P99 (ms)", "99%", ".0f"),
    ("Maximum (ms)", "Max Response Time", ".2f"),
    ("Requests/sec", "Requests/s", ".2f"),
]

for label, key, fmt in metrics:
    values = []
    for r in runs:
        value = r["aggregate"][key]
        value = int(value) if fmt.endswith("d") else float(value)
        values.append(format(value, fmt))
    rows.append([label] + values)

rows.append(["Exit code"] + [str(r["exit_code"]) for r in runs])
table(rows, [180, 100, 100, 100])

chart(
    "Throughput scalability",
    [(f"{r['users']} users",
      float(r["aggregate"]["Requests/s"])) for r in runs],
    210, "req/s"
)

chart(
    "Average response time",
    [(f"{r['users']} users",
      float(r["aggregate"]["Average Response Time"])) for r in runs],
    6, "ms", target=5
)

para(
    "Throughput increased approximately 4.95 times "
    "between 10 and 50 users. P99 latency increased "
    "from 14 ms to 24 ms, indicating higher tail latency "
    "under the heavier workload."
)

story.append(PageBreak())

# PAGE 4 - ENDPOINT ANALYSIS

heading("3. Endpoint-level performance")

rows = [["API operation", "10 users", "25 users", "50 users"]]

for name in stats[10]:
    rows.append([
        name,
        *[
            f"{float(stats[u][name]['Average Response Time']):.2f}"
            for u in users
        ]
    ])

table(rows, [210, 90, 90, 90])
para("All endpoint averages are expressed in milliseconds.")

sub("Request distribution")

rows = [["API operation", "Total requests", "Failures"]]

for name in stats[10]:
    rows.append([
        name,
        f"{sum(int(stats[u][name]['Request Count']) for u in users):,}",
        str(sum(int(stats[u][name]['Failure Count']) for u in users))
    ])

table(rows, [260, 120, 100])

sub("Performance observations")

para(
    "<b>ML scoring:</b> Average response time exceeded "
    "the 5 ms reference in all three scenarios. "
    "Profile model inference and database operations."
)

para(
    "<b>Lead creation:</b> Average response time also "
    "exceeded 5 ms across all scenarios."
)

para(
    "<b>Authentication:</b> Login was the slowest operation. "
    "Password verification has a security-related computational "
    "cost. Use a separate authentication latency target rather "
    "than weakening password hashing."
)

story.append(PageBreak())

# PAGE 5 - BASELINE COMPARISON

heading("4. Milestone 4 comparison")

old_path = (
    base.parents[1] / "QA_Milestone_4" /
    "07_Locust_Load_Testing" /
    "Run_20261207_202802_UTC" / "Load_Summary.json"
)

old = json.loads(old_path.read_text())
previous = next(
    r for r in old["runs"] if r["users"] == 10
)

current = runs[0]

rows = [["Metric", "Milestone 4", "Final QA"]]

for label, key, fmt in [
    ("Requests", "Request Count", ",d"),
    ("Failures", "Failure Count", "d"),
    ("Average (ms)", "Average Response Time", ".3f"),
    ("P95 (ms)", "95%", ".0f"),
    ("P99 (ms)", "99%", ".0f"),
    ("Requests/sec", "Requests/s", ".2f")
]:
    vals = []
    for r in [previous, current]:
        v = r["aggregate"][key]
        v = int(v) if fmt.endswith("d") else float(v)
        vals.append(format(v, fmt))
    rows.append([label] + vals)

rows.append(["Duration", "30 seconds", "122 seconds"])
rows.append(["Maximum tested users", "20", "50"])
table(rows, [200, 140, 140])

old_avg = float(previous["aggregate"]["Average Response Time"])
new_avg = float(current["aggregate"]["Average Response Time"])

reduction = 100 * (old_avg-new_avg) / old_avg

chart(
    "Common 10-user scenario: average latency",
    [("Milestone 4", old_avg), ("Final QA", new_avg)],
    7, "ms"
)

para(
    f"The observed average latency reduction was "
    f"{reduction:.2f}%. However, throughput in the "
    "common 10-user scenario decreased."
)

para(
    "The benchmark durations and tested revisions differ. "
    "These results indicate observed differences, not "
    "controlled proof of a specific optimization."
)

story.append(PageBreak())

# PAGE 6 - EVIDENCE AND CONCLUSION

heading("5. Evidence verification")

table([
    ["Users", "Stats", "Failures", "Exceptions",
     "Backend", "Full-load span"],
    *verification
], [45, 75, 65, 75, 90, 130])

para(
    "Full-load span is the difference between the first "
    "and last saved aggregate history samples at the "
    "requested user count. It is not an exact measurement "
    "of continuous sustained-load duration."
)

sub("Evidence inventory")

table([
    ["Artifact", "Quantity"],
    ["Locust HTML reports", "3"],
    ["Endpoint statistics CSV", "3"],
    ["Statistics history CSV", "3"],
    ["Failure CSV", "3"],
    ["Exception CSV", "3"],
    ["Backend logs", "3"],
    ["Load summary JSON", "1"],
    ["Reproducible Locust script", "1"],
], [360, 120])

sub("Evidence location")
para(run.name)

sub("Limitations and recommendations")

para(
    "Testing was limited to local loopback HTTP, SQLite, "
    "a shared QA account and mock outreach. It did not "
    "measure independent account isolation, Google OAuth "
    "load, live CRM, real LLM latency, browser rendering, "
    "PostgreSQL performance or production infrastructure."
)

para(
    "CPU and memory utilization were not recorded. "
    "Maximum system capacity was not established. "
    "Repeat performance testing on Docker/PostgreSQL "
    "staging, monitor resource usage and agree on "
    "endpoint-specific latency thresholds."
)

sub("Final QA conclusion")

para(
    "<b>QA-02 load execution: PASSED.</b> "
    f"All three requested concurrency scenarios completed "
    f"with {total:,} requests and zero recorded failures. "
    "The 5 ms aggregate reference was met in two scenarios. "
    "Remaining performance observations are documented "
    "for future validation."
)

def footer(canvas, doc):
    canvas.setStrokeColor(teal)
    canvas.line(50, 42, 545, 42)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(grey)
    canvas.drawString(50, 28, "SalesGenie AI | QA-02 Final Validation")
    canvas.drawRightString(545, 28, f"Page {doc.page}")

doc = SimpleDocTemplate(
    str(output),
    pagesize=A4,
    rightMargin=50,
    leftMargin=50,
    topMargin=42,
    bottomMargin=55,
    title="QA-02 Performance and Load Testing Report",
    author="Quality Assurance"
)

doc.build(story, onFirstPage=footer, onLaterPages=footer)

print("\nQA-02 PDF GENERATED SUCCESSFULLY")
print(f"Total requests: {total:,}")
print(f"Failed requests: {failures}")
print(f"Weighted average latency: {weighted_avg:.3f} ms")
print(f"PDF size: {output.stat().st_size:,} bytes")
print(f"Report: {output}")
