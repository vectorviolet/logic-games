# Architecture Decision Records

Code and system choices that shape more than one feature: what we decided, why, and what it costs.
The story behind features and UI choices, with screenshots, is in the [devlog](../devlog/README.md).

Status is **Accepted** (in force), **Superseded** (replaced by a later ADR, linked), or **Proposed**
(not decided yet). An ADR is not edited after it is accepted, except to change its status or add
links; a changed decision gets a new ADR that supersedes the old one.

## Records

- [0001](0001-web-build.md) Browser build with a pinned pygbag
- [0002](0002-saves-in-the-user-data-folder.md) Saves in the user data folder (packaged build only)

## Adding an ADR

Add one when a PR makes an architecture or system choice: a new mechanism other code must follow,
a data format, a build or release rule. Take the next number, name the file `NNNN-short-title.md`
and list it above.
