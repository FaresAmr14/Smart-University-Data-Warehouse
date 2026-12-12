# Smart University Data Warehouse

A centralized university data integration and management system.

## Technologies
- Python
- Microsoft SQL Server
- JSON
- CSV
- Git and GitHub

## Core Features
- Incremental Loading
- Data Validation
- Duplicate Detection
- Data Lineage
- Version Control
- Error Logging
- Slowly Changing Dimensions (SCD Type 2)


## Public demo dashboard (no local terminal)

The repository includes a standalone Streamlit dashboard that uses **synthetic demonstration data**. It does not connect to SQL Server and does not require the ETL pipeline to be running.

### Deploy it on Streamlit Community Cloud

1. Open https://share.streamlit.io/ and sign in with GitHub.
2. Choose **Create app**.
3. Select this repository: `FaresAmr14/Smart-University-Data-Warehouse`.
4. Select branch: `demo-dashboard-deploy`.
5. Set the app's main file path to: `dashboard/app.py`.
6. Choose **Deploy**.

The dependencies are listed in the repository-root `requirements.txt`. The demo data files are read from `data/sources/`.

After deployment, Streamlit gives you a public URL. Open that URL from any browser; your Mac and its terminal do not need to stay on.

> **Demo notice:** The dashboard displays generated synthetic data for demonstration only. It is not live university data and is not connected to the SQL Server warehouse. The ETL and database project files remain separate and unchanged.
