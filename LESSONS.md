# Lessons learned

Each entry is a rule that a correction taught us. Read before starting a task.

- **When a test written from the specification fails, read the specification first.** It
  decides whether the code or the test is wrong. (Turn 2: the test was wrong.)
- **Ask a test writer to list every assumption it made.** Each one marks a place where
  the specification is silent. (Turn 2: this found 2 gaps.)
- **Judge a streaming page in real time.** A headless browser with simulated time took
  its picture before any streamed data arrived. (Turn 3.)
- **Check a limit before taking the thing it protects.** The first run limit connected
  to the model provider and only then refused the run. (Turn 3.)
