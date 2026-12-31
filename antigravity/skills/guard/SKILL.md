---
name: guard
description: Commit message guard. Use before every git commit or merge, also when a coding task ends with a commit, and when drafting a commit message in the chat. Keeps the title short, moves references out of it, and keeps the body to what the diff does not show, without losing the reason or a breaking change. Not for pull request text, changelogs or release notes.
---

# Guard for commit messages

The reader scans titles in a log months later, and opens one message to learn
why. They have the diff. They do not have this session.

An explicit user request or a documented repository rule (prefix, length,
template, trailers) wins over anything below. Change only the message, not what
is staged or how commits are split.

1. **Title:** one change, imperative, no full stop. Aim for about 50 characters
   and stay within 72. Follow the case and language of the repository's log, not
   its length. If the commit holds several changes, name the main one; the
   others go in the body.
2. **Type prefix** (`feat:`, `fix(core):`): only if the user, a written rule, or
   a commitlint or Commitizen setup asks for it. If only the log uses prefixes,
   ask the user once whether to keep them; if nobody can answer, follow the log.
3. **References** never go in the title: issue, pull request, work item, task
   and spec ids. Put them on the last line of the body, as `Refs: #123, T019`,
   directly above trailers such as `Co-Authored-By`. Use `Closes: #123` or the
   host's own keyword only if the task says that the commit closes it. A version
   stays in the title only when it is the change itself, as in a release or a
   dependency update.
4. **No body** when the title and the diff say it all; that is normal for a small
   change. Write one when the reader would otherwise miss why a fix was needed, a
   removed or renamed public name, a changed default, a new requirement, a
   security fix, or a gap they would not expect.
5. **Body:** a blank line, lines up to 72 characters, about 60 words at most. The
   reason first, then what changes for people who use the code. A big diff does
   not earn a longer body.
6. **A breaking change** comes first in the body, marked the repository's way or
   with "Breaking:". Name the replacement.
7. **Leave out** lists of files, types or tests, test counts, "all checks pass",
   review rounds and things tried first.
8. State only what the diff and the task show. If the reason is not known, give
   none.
9. A merge or squash message gives the branch's result, then one line for each
   breaking change or changed default. It does not list the commits.

Before you commit, count the title's characters. If the commit should be split,
tell the user, not the commit message.
