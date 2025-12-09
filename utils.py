from collections import deque

from flask import Request

from init.instances import logger


def lower_req(request: Request):
    """Convert all request keys to lowercase, supporting JSON, form-data, and file uploads."""

    data = {}

    if request.is_json:
        data.update({key.lower(): value for key, value in request.get_json().items()})

    elif request.form:
        data.update({key.lower(): value for key, value in request.form.items()})

    if request.files:
        data.update({key.lower(): request.files[key] for key in request.files})

    return data

def get_value(val, val_type):
    try:
        if val is None:
            return None
        if val_type == int:
            return int(val)
        elif val_type == float:
            return float(val)
        elif val_type == str:
            return str(val)
        elif val_type == bool:
            return str(val).strip().lower() in ["true", "1", "yes"]
        elif val_type == list:
            if isinstance(val, str):
                parsed_val = eval(val)
                if isinstance(parsed_val, list):
                    return parsed_val
            elif isinstance(val, list):
                return val
        elif val_type == dict:
            if isinstance(val, str):
                parsed_val = eval(val)
                if isinstance(parsed_val, dict):
                    return parsed_val
            elif isinstance(val, dict):
                return val

        else:
                return val

    except (ValueError, TypeError):
        return None



def get_safe(dict, key, val_type=None):
    val = dict.get(key, None)
    if val_type:
        return get_value(val, val_type)
    return val

def topological_sort(tables, fk_graph, dependency_count):
    """
    Perform topological sorting on the Foreign Key dependency graph.
    Ensures parent tables are created before dependent tables.
    """
    queue = deque()
    sorted_order = []
    # Find all tables that have no dependencies (in-degree = 0)
    for table in tables:
        if dependency_count[table] == 0:
            queue.append(table)

    # Process tables in topological order
    while queue:
        table = queue.popleft()
        sorted_order.append(table)

        # Reduce dependency count for dependent tables
        for dependent_table in fk_graph[table]:
            dependency_count[dependent_table] -= 1
            if dependency_count[dependent_table] == 0:
                queue.append(dependent_table)

    # If not all tables are processed, there is a circular dependency
    if len(sorted_order) != len(tables):
        return None  # Circular dependency detected

    return sorted_order