# TICKET-2 · Finding employees by facts held in other domains

| Field | Value |
|---|---|
| Type | Design discussion |
| Component | `tools/`, `data_access/`, agent boundaries (people, IT, scheduling, finance) |
| Priority | Low (not scheduled) |
| Status | Backlog, nothing decided |
| Reporter | Akshay |
| Created | 2026-11-12 |
| Depends on | the filters on the employee search tool (status, profession, company, city, state, salary), in design now |

## Summary

Decide how the desk answers "which employees ..." questions when the condition
is not a column of `employees` but a row in another domain's table: assigned
equipment, open IT tickets, leave on a date, room bookings, expense claims.

## Background

Five tables point at `employees.emp_id`:

| Table | Column | Domain |
|---|---|---|
| `assets` | `assigned_emp_id` | IT |
| `it_tickets` | `emp_id` | IT |
| `leave_requests` (and `leave_balances`) | `emp_id` | scheduling |
| `room_bookings` | `booked_by` | scheduling |
| `expense_claims` | `emp_id` | finance |

The people agent's tools read only `employees`. The IT, scheduling and finance
agents have no tools yet (`assemble_*_tools` return nothing), so none of these
questions can be answered today.

Questions this ticket is about:

- "Who has a laptop assigned?"
- "Which designers have an open IT ticket?"
- "Who is on leave next Monday?"
- "Who booked the board room this week?"
- "Which employees have a claim waiting for approval?"

## The decision to make

Where does such a condition live?

- **In the owning agent.** Its tool returns the matching `emp_id`s, and the
  orchestrator passes them on when names or details are needed. This keeps each
  table with one agent. It costs a second delegation, and the ids have to travel
  through `finish_task`'s `result`.
- **In the people agent.** Its search tool joins into the other tables. This is
  one call, but the people tools then read every domain's tables, which is the
  split the agents exist to avoid.

Neither is chosen.

## Open questions

- Mixed conditions, such as "active designers with an open ticket": which agent
  applies which half, and in what order?
- Paging: a result of `emp_id`s can be long. Does the owning agent page it, and
  how does a page of ids combine with a second lookup?
- Terminated employees: are they left out by default?
- Permissions: expense and leave data are more sensitive than a name. Which
  roles may ask these questions at all?
- Cost: each extra delegation is at least two more model calls.

## Out of scope

Filters on the employee's own columns. Those are being designed on the employee
search tool and do not cross a domain.
