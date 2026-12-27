# Hackathon submission checklist

The target is 200 approved leaderboard points. The points below are targets from the team’s scoring table. Organizer approvals determine the actual total. Deadline is December 30 at 12 AM IST.

| Category | Target | Evidence needed |
| --- | ---: | --- |
| Shipped | 50 | Working submission and reviewer approval |
| Five Sarvam products | 40 | Public implementation and live evidence |
| Commit streak and bonus | 40 | Genuine public commits on all five IST dates |
| Five Indian languages | 10 | Live evidence across Hindi, Tamil, Telugu, Kannada and Malayalam |
| Public demo link | 10 | Authorized, safe deployment |
| Demo video | 10 | Recording with synthetic data and real tool results |
| README | 5 | Public setup and workflow documentation |
| Product feedback | 10 | One accepted feedback submission |
| Seven build posts across at least two days | 28 | Seven distinct, public, accepted posts |
| **Target without judge points** | **203** | All rows approved |

## Usability checkpoint

- **Project:** Unstuck turns a stalled task into a checklist, draft or meeting plan, asking for missing details before continuing.
- **Who tried it:** Record the actual tester relationship without a name. Automated browser checks do not count as a person.
- **Help needed:** Select Yes, With a little help, or Not yet based on the observed attempt.
- **Observed issue:** The supplied browser audit found that a simple three-step checklist triggered an unrelated internship workflow. Use this only if it matches the actual tester's experience.
- **Fix:** Checklist requests now have a separate result path. The regression test checks for three items and no Gmail or Calendar steps.
- **Recording:** Obtain consent before recording, use fictional inputs, and verify the viewing link while signed out.


## Demo recording

1. Attach a synthetic internship brief. Show the extracted role requirements with source references.
2. Start the task with a clear requested output and limited applicant evidence.
3. Reopen the blocked task, add confirmed qualifications, and review the draft.
4. Approve and download the local export. Show its verification receipt.
5. Show a live Indian-language workflow and play the completion briefing after the audio check passes.

## Feedback draft

In Unstuck, 105B JSON mode produced valid JSON that failed our plan schema. The structured-output request with the same task shape returned a locally valid Hindi plan. For new SDK users, a complete example that generates the JSON Schema from Pydantic and hands the response back through local validation would make this transition easier. Include a blocked-plan example where the draft can be empty while the model asks for missing information.
