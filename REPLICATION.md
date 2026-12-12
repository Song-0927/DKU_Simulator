# Replication Instructions

**DKU Simulator · Ziqian Song · INFOSCI 102**

## 1. Prepare the environment

The development machine was an Apple Silicon Mac (arm64) running macOS 27.2.1 (build 26B131). The installed runtime was CPython 3.15.2 with Tkinter, Tcl 9.0.4, and Tk 9.0.5. The simulator uses a graphical desktop. The following steps target macOS.

1. On the project’s GitHub page, select **Code → Download ZIP**. Unzip the archive. Keep `Main.py` and the entire `dku_journey/` directory together in a writable folder.
2. Install the macOS universal2 installer for [CPython 3.15.2](https://www.python.org/downloads/release/python-3152/). The installer includes Tkinter and Tcl/Tk. To install the downloaded package from Terminal, run the first command below. Skip that command if you already installed the package graphically.
3. Check the Python version and open the Tkinter test window. Close that window before launching the game.

```bash
sudo installer -pkg "$HOME/Downloads/python-3.15.2-macos11.pkg" -target /
python3.15 --version
python3.15 -m tkinter
```

Expect `Python 3.15.2` and a small Tk window. All Python imports come from the standard library or the project itself. There are no pip dependencies. The optional music player uses macOS’s built-in `afplay`.

## 2. Launch and verify

Open Terminal in the extracted folder containing `Main.py`. On macOS you can right-click the folder in Finder and choose **New Terminal at Folder**. Run:

```bash
python3.15 Main.py
```

The equivalent package command is `python3.15 -m dku_journey`. The home screen should display **Start Simulator**, **Open Major Planner**, and **Classroom Demo**.

The app reads `dku_journey/catalog_index.json` and `dku_journey/catalog.py` locally. The `art/` directory inside the package supplies `home.png`, `parchment.png`, `hat.png`, and `theme.mp3`. No separate downloads, API keys, accounts, or model weights are required to run the extracted project.

**Quick check.** Choose **Start Simulator**, accept the profile defaults, add MATH 105, and confirm registration. In Session 1, leave all allocations at zero and click **Finish session**. The app should reject the total and keep you on the same session. Enter 7 for Study, 1 for Leadership, and 2 for Recovery, leaving Social at 0. Click **Finish session** again. The results should show changes to your attributes. Research should still be unavailable in Session 2.

## 3. Classroom Demo

Choose **Classroom Demo** for a four-session walkthrough. The game simulates Sessions 1–6 in advance, including COMPSCI 101.

1. **Session 7** — Confirm the preselected courses to try the INFOSCI 102 academic integrity scenario. Play the homework appeal and choose how to complete the final project. Review the suggested time allocation and click **Finish session**.
2. **Session 8** — Declare a major. Click **Open Major Planner** to review its requirements alongside the game.
3. **Sessions 9–10** — Register for junior fall at Duke. Each exchange session gives you 15 time units. You can adjust the prefilled allocations before finishing each session.
4. After Session 10, click **View My Resume** to see a resume in progress, including the project outcome and exchange experience.

## 4. Start Simulator

The full game covers eight semesters, each with two seven-week sessions. Set your follow-through rate, subject preferences, and exercise share. Register once per semester, then allocate time separately for each session.

- **Time budget** — Enter nonnegative whole numbers that add up to the displayed budget. A regular session gives you 10 units, or 9 when Fitness falls below 30. Recovery includes rest and exercise.
- **Research** — Research stays locked in Sessions 1 and 2. Starting in Session 3, it becomes available when cumulative Study exceeds 10 units or Experience reaches 60. Exactly 10 Study units alone will not unlock it.
- **Session 5** — Choose junior fall or spring for your Duke exchange. The game preselects INFOSCI 102 only if you have passed COMPSCI 101 or STATS 102 and have yet to pass INFOSCI 102. Otherwise, if a prerequisite is missing, the registration screen explains what to take first.
- **Session 8** — Declare your major. At the next registration, when **Load suggested mix** offers a different schedule, review both lists before replacing existing selections. Cancel to keep your choices. An empty recommendation leaves your schedule intact.
- **Session 16** — Finish the session, open **View summary**, then select **View My Resume** to review your four-year record.

After each session, review changes to Knowledge, Experience, Fitness, and Relationship. Milestones reward cumulative time spent on Study, Research, Leadership, and Recovery.

## 5. Open Major Planner

Use the planner independently or keep it open beside the Simulator. Choose a major track and the number of future semesters. In **Catalog and course history**, search by course code or title and mark courses **Completed** or **In progress**. Use **Copy current game** to bring the current simulation's course history into the planner.

The requirements and recommended semesters update automatically. **Completed only** shows how many tracked major courses remain based on passed courses alone. The projected count assumes all in-progress courses pass. For example, if seven courses remain and three in-progress courses satisfy separate requirements, the projected count is four.

A workload alert appears when the projected average rounds to at least three major courses per future semester. Recommendations use the requirements modeled in this project. Check the official DKU bulletin and course offerings when planning actual registration.

**Save plan** writes the planner draft to `saved_plan.json` beside `Main.py`. The planner reloads it the next time you open it. This file stores the plan only. Simulator and demo progress lasts for the current run.

**Save check.** In a fresh copy, mark a course as completed, click **Save plan**, close the planner, and reopen it. The course should retain its status. A previously saved plan can change the initial selection and counts.
