# AI Usage

## Tools I used and for what
I used two AI tools on this project. Claude (the chat app) helped at the start: we brainstormed the idea of a tool that explains F1 races to newcomers, picked the first three commands (`explain`, `why-pit`, `glossary`), and drafted the first version of the code, tests, CI workflow and docs. After that I used Claude Code in the terminal and the desktop app for almost everything else: moving the project to uv, testing error handling, adding gap data, building the interactive menu, testing against the real OpenF1 API, and adding features like penalties, rival battles, lap times and weather. I described each change I wanted, Claude Code wrote it and its tests, and I reviewed the result, ran it, and pushed it. The full step-by-step history is in the commit log.

## Where AI genuinely helped
The biggest help was speed on work I understood but would have taken much longer to type out: test fixtures, argparse setup, docs, and keeping README, AGENTS.md and PLAN.md in step with the code. Two early design ideas from Claude shaped the whole project for the better. The first was passing a `fetch` function into everything, so the tests run offline on saved JSON files instead of calling the API. The second was having the menu talk to the user only through `ask` and `say` functions, so the menu can be tested with scripted answers. Claude Code was also good at checking its own work against real data when I asked it to. It wrote a script that saves real OpenF1 responses for four races, which made it possible to test the stories against what actually happened in those races.

## Where it was wrong or misleading, and how it was caught
The most important lesson matches the assignment's warning about tests that pass against broken code. The first version passed every test, but the tests only used small JSON files that Claude had written to match OpenF1's documentation. When we ran the tool on real races, a lot broke that no test could have shown:
- Real driver names come back as "Lando NORRIS".
- OpenF1 answers "no results" with a 404 error instead of an empty list, which crashed the tool for drivers who never pitted.
- The 23-minute red-flag stoppage in São Paulo was described as a 1,409-second pit stop.
- A switch to wet tyres in the rain was explained as tyre wear.
- Drivers who retired were described as if they had finished.

These were caught by running the commands on real races, and every fix got a test built from the real data.

Other mistakes were caught in different ways:
- **By me:**
  - I checked OpenF1's documentation and found that the first "live race" label ignored OpenF1's 30-minute window before and after a session.
  - I asked for a check of the README against what the tool really does. That showed `--race Italy` silently explained the Imola race instead of Monza, because Italy had two races that season.
- **By the tests and CI:**
  - The failing menu tests caught a Python mistake where `input` was bound as a default argument when the module loaded.
  - The first CI run failed because Claude Code used a version tag (`setup-uv@v10`) that doesn't exist.
- **By Claude Code itself, when it looked at output that didn't seem right:**
  - Norris supposedly made 23 overtakes in a dry race at Monza. Most of them turned out to be cars swapping places while one was in the pit lane.
  - Hamilton's long stop in Las Vegas was first labelled as damage, when it was really a 10-second penalty being served.

The pattern was that a lot of the AI's mistakes looked correct and passed tests. They only showed up when someone compared the output with what actually happened in the race.

## What I would do differently next time
I would capture real API responses on the first day and build the tests on them, instead of on hand-written samples. Most of the bugs above were invisible until real data arrived, and finding them late meant reworking code that I had already reviewed. I would also take on fewer features at once. The project grew quickly with AI help, and each new feature added code I have to be able to explain line by line, so a smaller tool would have been easier to fully understand. Finally, I would write down each AI mistake and how it was caught at the time it happened, rather than reconstructing the story at the end.
