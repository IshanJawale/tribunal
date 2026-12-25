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
- **Test that a limit stops something, not that the setting has a value.** The 60-second
  limit had a passing test and never applied to a real call. (Turn 4.)
- **Call the real provider before choosing models.** Being on the free list did not mean
  a model would answer. (Turn 4.)
- **Ask a model for less than the limit.** Models count words badly: asked for 120 or
  fewer, one often went over. Asked for about 90, it did not. (Turn 9.)
- **Try a heavy page on a weak machine too.** The 3D hall drew 165 frames a second here and
  7 without a graphics card. (Turn 11.)
