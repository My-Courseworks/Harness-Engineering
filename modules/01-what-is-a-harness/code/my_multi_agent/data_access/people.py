"""Reads and writes for the people domain."""

from sqlalchemy import select, update

from commons.db import session_scope
from models import Employee

# The two status names the employees table allows today. Only this module names them.
_ACTIVE = "active"
_TERMINATED = "terminated"


def list_employee_names(page: int, page_size: int) -> tuple[list[dict], int | None]:
    """
    One page of employees as {emp_id, emp_name}, ordered by id.

    Returns the page's rows and the next page number, or None when this was
    the last page. A page past the end returns no rows and None.
    """
    with session_scope() as session:
        # limit: retrieves all rows of this page + one extra row
        # offset: skip all rows till the offset argument value
        rows = session.execute(
            select(Employee.emp_id, Employee.emp_name)
            .order_by(Employee.emp_id)
            .limit(page_size + 1)
            .offset((page-1)*page_size)
        ).mappings().all()
        # the extra row is only a probe for "is there more": it is never returned
        next_page = page + 1 if len(rows) > page_size else None
        return [dict(emp) for emp in rows[:page_size]], next_page

def find_employee(name: str, page: int, page_size: int) -> tuple[list[dict[str, any]], int | None]:
    """
    One page of the employees whose name contains `name`, ignoring case, ordered by id.

    Returns the page's rows and the next page number, or None when this was the
    last page. Each row is a dict with emp_id, emp_name, profession and status.
    No match gives no rows and None, as does a page past the end.
    Terminated employees are included, so the caller decides whether status matters.
    `%` and `_` inside `name` are matched as literal characters.
    An empty `name` matches every employee.
    """
    with session_scope() as session:
        rows = session.execute(
            select(Employee.emp_id, Employee.emp_name, Employee.profession, Employee.status)
            .where(Employee.emp_name.icontains(name, autoescape=True))
            .order_by(Employee.emp_id)
            .limit(page_size + 1)
            .offset((page-1)*page_size)
        ).mappings().all()
        # the extra row is only a probe for "is there more": it is never returned
        next_page = page + 1 if len(rows) > page_size else None
        return [dict(r) for r in rows[:page_size]], next_page

def get_employee_by_emp_id(emp_id: str) -> dict[str, any] | None:
    """
    The employee with this id, or None when there is no such employee.

    The result is a dict with emp_id, emp_name, profession and status,
    whether the employee is active or terminated.
    `emp_id` is compared as given: SQLite converts numeric text to a number,
    and text that is not a number matches nothing.
    """
    with session_scope() as session:
        row = session.execute(
            select(Employee.emp_id, Employee.emp_name, Employee.profession, Employee.status)
            .where(Employee.emp_id == emp_id)
        ).mappings().one_or_none()
        return dict(row) if row is not None else None

def find_employees_within_salary_range(page: int, page_size: int, salary_start: int, salary_end) -> tuple[list[dict], int | None]:
    """
    """
    with session_scope() as session:
        rows = session.execute(
            select(Employee.emp_id, Employee.emp_name, Employee.status, Employee.profession, Employee.salary)
            .where(Employee.salary.between(salary_start, salary_end))
            .order_by(Employee.emp_id)
            .limit(page_size+1)
            .offset((page-1)*page_size)
        ).mappings().all()

        # the extra row is only a probe for "is there more": it is never returned
        next_page = page + 1 if len(rows) > page_size else None
        return [dict(emp) for emp in rows[:page_size]], next_page

def get_employment_status(emp_id: int) -> dict[str, any] | None:
    """
    Where this employee's employment stands, or None when there is no such employee.

    The result is a dict with emp_id, emp_name, is_employed, start_date, end_date and
    end_reason. end_date and end_reason are None while the employee is employed.
    Callers test is_employed, never a status name, so a status added later needs
    no change on their side.
    """
    with session_scope() as session:
        row = session.execute(
            select(Employee.emp_id, Employee.emp_name, Employee.status, Employee.start_date,
                   Employee.end_date, Employee.end_reason)
            .where(Employee.emp_id == emp_id)
        ).mappings().one_or_none()
        if row is None:
            return None
        return {
            "emp_id": row["emp_id"],
            "emp_name": row["emp_name"],
            "is_employed": row["status"] == _ACTIVE,
            "start_date": row["start_date"],
            "end_date": row["end_date"],
            "end_reason": row["end_reason"],
        }

def terminate_employee(emp_id: int, reason: str, end_date: str, note: str | None = None) -> bool:
    """
    End an active employee's employment. Returns True when this call ended it.

    Returns False, changing nothing, when there is no such employee or the employee
    is not active. The status test is part of the update itself, so of two
    terminations racing for the same employee exactly one returns True, and a
    finished termination is never overwritten.

    reason: one of models.people.END_REASONS. Any other value breaks a database
        constraint and raises.
    end_date: the last working day, as an ISO date (YYYY-MM-DD).
    note: free text kept with the record, or None.
    """
    with session_scope() as session:
        result = session.execute(
            update(Employee)
            .where(Employee.emp_id == emp_id, Employee.status == _ACTIVE)
            .values(status=_TERMINATED, end_date=end_date, end_reason=reason, end_note=note)
        )
        return result.rowcount == 1
