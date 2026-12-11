def execute_count(cursor, sql, params=()):
    """
    Execute SQL that may return multiple result sets.
    Return the first available count result.
    """

    cursor.execute(sql, params)

    while cursor.description is None:
        if not cursor.nextset():
            return 0

    result = cursor.fetchone()

    return int(result[0]) if result else 0


def get_count(cursor, sql, params=()):
    """
    Execute a single-result count query.
    """

    cursor.execute(sql, params)

    result = cursor.fetchone()

    return int(result[0]) if result else 0
