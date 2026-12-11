"""
Contains all tools needed for the people agent
"""


from datetime import date

from google.adk.agents.llm_agent import ToolUnion
from google.adk.tools import ToolContext

from data_access.orchestrator import list_notifications_for
from data_access.people import (
    list_employee_names, find_employee, get_employee_by_emp_id,
    find_employees_within_salary_range,
    get_employment_status, terminate_employee
)
from models.people import END_REASONS

from tools.arguments import as_int
from tools.pagination import pagination_decorator, Page


@pagination_decorator
def _list_employee_names(page: int, page_size: int) -> Page:
    """
    List all employees in the database, one page per call, ordered by emp_id.

    Use this only when the user asks for the whole staff list. It is not suited
    to finding one person: it returns many rows and no details about anyone.

    Arguments:
    page: the page number to read, starting at 1.

    Returns `entries`, one per employee with emp_id and emp_name, and
    `next_page`: the page number to ask for when more is wanted, or a sentence
    saying this was the final page.
    """

    emp_names_w_ids, next_page = list_employee_names(page=page, page_size=page_size)

    return Page(
        entries = emp_names_w_ids,
        filters={},
        next_page=next_page,
        status="ok",
        detail="Employees listed." if emp_names_w_ids else "There are no employees on this page."
    )

@pagination_decorator
def _find_employee(name: str, page: int = 1, *, page_size: int) -> Page:
    """
    Find employee(s) by name, one page per call, ordered by emp_id. A part of the
    name is enough, and upper or lower case does not matter.

    Arguments:
    name: the name, or a part of it, to look for.
    page: the page number to read, starting at 1.

    Returns `status`: "found" when exactly one employee matches, "found_multiple"
    when several do, "missing" when none does.
    `entries`, one per matching employee with their details like name, id,
    employment status, profession, and `next_page`: the page number to ask for
    when more is wanted, or a sentence saying this was the final page.
    """

    # an exception will be carried upstream and trigger the "reflect and retry plugin"
    # configured with the ADK App
    employees, next_page = find_employee(name=name, page=page, page_size=page_size)

    if len(employees) == 0:
        status = "missing"
        detail = "No employee with the given name was found" if page == 1 else "There are no employees on this page."
    elif page == 1 and len(employees) == 1 and next_page is None:
        # exactly one, this must be it
        status = "found"
        detail = "Exactly one employee found, this must be it"
    else:
        # more filtering exists, agent-user couldn't provide us
        status = "found_multiple"
        detail = "Multiple employees found with the same name, please select which one do you mean exactly."

    return Page(
        entries=employees,
        filters={"name": name},
        next_page=next_page,
        status=status,
        detail=detail
    )

def _get_employee_by_id(emp_id: str) -> dict:
    """
    Look up one employee by employee id.
    emp_id: the employee's numeric id, as text, for example "24".
    Returns the employee with these fields: id, name, employment_status, profession.
    """
    status = "fail"
    detail = "Employee retrieval errored out"
    employee = None

    try:
        employee = get_employee_by_emp_id(emp_id=emp_id)
        if employee:
            status = "found"
            detail = "Employee with the given emp_id exists."
        else:
            status = "Not found"
            detail = "Employee with the given emp_id does not exist."
    except Exception as _:
        pass

    return {
        "status": status, 
        "detail": detail,
        "employee": employee
    }

def _list_notifications(emp_id: str) -> dict:
    """
    List notifications of a particular employee
    """

    # an exception will be carried upstream and trigger the "reflect and retry plugin"
    # configured with the ADK App
    employee_id = as_int(emp_id)
    notifications = [] if employee_id is None else [
        {
            "notification_id": n.notification_id,
            "emp_id": n.emp_id,
            "message": n.message,
            "created_at": n.created_at,
        }
        for n in list_notifications_for(emp_id=employee_id)
    ]
    return {
        "status": "ok",
        "notifications": notifications,
        "detail": "Notifications listed for this employee."
    }

# TODO: combine this into find_employee once other filter-tools start individually working.
@pagination_decorator
def _get_employees_in_salary_range(page: int, page_size: int, salary_start: int, salary_end: int) -> Page:
    """
    Return a list of employees whose salary lies in the specified salary range.
    salary_start: defines the lower limit of the salary range.
    salary_end: defines the upper limit of the salary range.
    """

    emp_names_in_salary_range, next_page = find_employees_within_salary_range(
        page=page, page_size=page_size, salary_start=salary_start, salary_end=salary_end)
    
    return Page(
        entries = emp_names_in_salary_range,
        filters={"salary_start": salary_start, "salary_end": salary_end},
        next_page=next_page,
        status="ok",
        detail="Employees listed." if emp_names_in_salary_range else "There are no employees on this page."
    )

def _terminate_employee(emp_id: str, reason: str, end_date: str, note: str = "") -> dict:
    """
    Terminate an existing employee in the firm using their id.
    Hence you need to first find an employee, get to know their emp_id employee id before calling this tool.
    Arguments:
        emp_id: id of the employee to be terminated, as text, for example "24".
        reason: a reason for termination. can be either of resignation, layoff, performance, retirement, other.
        end_date: the last working day, as YYYY-MM-DD.
        note: any send-off or feedback-containing note for the employee to be framed in a professional yet light-hearted tone.

    Returns a `status` and a `detail` sentence. `status` is "ok" when the employee was
    terminated by this call, "already_terminated" or "not_found" when nothing was
    changed, and "fail" when an argument was not usable.
    """

    # Refusals the caller can act on are returned, never raised: the same call would be
    # refused again, so the retry plugin has nothing to gain. Anything unexpected still raises.
    employee_id = as_int(emp_id)
    if employee_id is None:
        return {"status": "fail", "detail": f"emp_id must be a number, got {emp_id!r}."}
    if reason not in END_REASONS:
        return {"status": "fail", "detail": f"reason must be one of: {', '.join(END_REASONS)}."}
    try:
        last_working_day = date.fromisoformat(end_date).isoformat()
    except (TypeError, ValueError):
        return {"status": "fail", "detail": f"end_date must be a date written as YYYY-MM-DD, got {end_date!r}."}

    # checked first so that a refusal costs one read and no write
    employment = get_employment_status(emp_id=employee_id)
    if employment is None:
        return {"status": "not_found", "detail": f"There is no employee with emp_id {employee_id}."}
    name = employment["emp_name"]
    if not employment["is_employed"]:
        return {
            "status": "already_terminated",
            "detail": f"{name} (emp_id {employee_id}) was already terminated: last working day "
                      f"{employment['end_date']}, reason {employment['end_reason']}. Nothing was changed."
        }
    if last_working_day < employment["start_date"]:
        return {
            "status": "fail",
            "detail": f"end_date {last_working_day} is before {name}'s start date {employment['start_date']}."
        }

    was_terminated = terminate_employee(emp_id=employee_id, reason=reason, end_date=last_working_day,
                                        note=note.strip() or None)
    if not was_terminated:
        # the write itself re-tests the status: someone else ended this employment
        # between the check above and the write
        return {
            "status": "already_terminated",
            "detail": f"{name} (emp_id {employee_id}) was terminated by someone else just now. Nothing was changed."
        }

    return {
        "status": "ok",
        "detail": f"{name} (emp_id {employee_id}) is terminated: last working day {last_working_day}, reason {reason}."
    }


def assemble_people_tools() -> list[ToolUnion]:
    return [_list_employee_names, _list_notifications, _find_employee, _get_employee_by_id, _get_employees_in_salary_range,
            _terminate_employee]
