import getpass
import pyodbc

from etl.common.config import (
    SERVER,
    DATABASE,
    DRIVER,
    USERNAME,
)


def get_connection(password=None):
    """
    Create a secure SQL Server connection.

    If password is not provided, prompt for it securely.
    Passwords are never stored in project files.
    """

    if password is None:
        password = getpass.getpass(
            "Enter SQL Server password: "
        )

    connection_string = (
        f"DRIVER={{{DRIVER}}};"
        f"SERVER={SERVER};"
        f"DATABASE={DATABASE};"
        f"UID={USERNAME};"
        f"PWD={password};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
        "Connection Timeout=10;"
    )

    return pyodbc.connect(connection_string)
