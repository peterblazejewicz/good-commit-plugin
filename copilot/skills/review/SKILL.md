---
name: review
description: Reviews the messages of commits that are not pushed yet, as a person reading the log would, and gives replacement messages to amend them with. Use only when the user, the project's instructions or a workflow hook asks for /good-commit:review or a good-commit review by name, not for other review requests.
argument-hint: "[git-range | commit | message text]"
---

Start the `good-commit:reviewer` agent with the task tool. Give it only
the review target the user gave with this request: a range, a commit or a note.
If the user means a message that you proposed in this conversation and that is not
committed, give it that whole message, word for word, and say which changes it is
for. If there is no target, give it "none". Add no other instructions, no summary
of the work and no opinion about the messages: the reviewer has to read them as
someone who was not here.

When it finishes, reply with its report exactly as written. Do not amend, rebase
or commit anything. If the user then asks you to apply it, reword only commits
that are not pushed, keep their content and trailers, and show the new log.
