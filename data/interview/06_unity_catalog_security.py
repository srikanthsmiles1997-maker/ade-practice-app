TOPIC = "Unity Catalog & governance"

ITEMS = [
    {
        "level": "easy",
        "q": "What is Unity Catalog?",
        "a": """
Unity Catalog (UC) is Databricks' **central governance layer** across workspaces:

- **Three-level namespace**: `catalog.schema.table` (also views, volumes, functions, models).
- **One metastore per region**, attached to many workspaces.
- **Fine-grained access control** with SQL `GRANT`s to users, groups and service principals.
- **Data lineage** (table and column level), **audit logs**, **system tables**.
- Securing storage via **storage credentials** and **external locations**; **volumes** for non-tabular files.
- **Row filters** and **column masks**, tags, Delta Sharing.

It replaces the old per-workspace Hive metastore and table ACLs.
""",
    },
    {
        "level": "medium",
        "q": "How do permissions work in Unity Catalog? Give example GRANTs.",
        "a": """
Privileges are inherited down the hierarchy (metastore → catalog → schema → object). To read a table a user needs `USE CATALOG` on the catalog, `USE SCHEMA` on the schema and `SELECT` on the table.

```sql
GRANT USE CATALOG ON CATALOG sales TO `data-analysts`;
GRANT USE SCHEMA ON SCHEMA sales.gold TO `data-analysts`;
GRANT SELECT ON SCHEMA sales.gold TO `data-analysts`;          -- all current and future tables
GRANT MODIFY ON TABLE sales.silver.orders TO `etl-sp`;
GRANT READ VOLUME ON VOLUME sales.raw.files TO `data-engineers`;
SHOW GRANTS ON TABLE sales.gold.daily_revenue;
```
Owners have all privileges on their objects. Grant to **groups** (synced from Entra ID), not individuals; run production jobs as **service principals**.
""",
    },
    {
        "level": "medium",
        "q": "How do you implement row-level security and column masking?",
        "a": """
In Unity Catalog:

```sql
-- Row filter: users only see rows for their regions (mapping table) unless they are admins
CREATE FUNCTION sec.region_filter(row_region STRING)
RETURN is_account_group_member('admins')
    OR EXISTS (SELECT 1 FROM sec.user_regions m
               WHERE m.user_email = current_user() AND m.region = row_region);
ALTER TABLE sales.gold.orders SET ROW FILTER sec.region_filter ON (region);

-- Column mask: hide email except for the support group
CREATE FUNCTION sec.mask_email(email STRING)
RETURN CASE WHEN is_account_group_member('support') THEN email ELSE '***' END;
ALTER TABLE sales.gold.customers ALTER COLUMN email SET MASK sec.mask_email;
```

Older alternative: **dynamic views** using `current_user()` / `is_member()` and granting access only to the view. Newer option: **ABAC policies** with governed tags to apply masks across many tables.
""",
    },
    {
        "level": "medium",
        "q": "What is data lineage and why does it matter?",
        "a": """
Lineage tracks how data flows: which source tables and columns produced a target table/column, and which jobs, notebooks and dashboards read or write it.

Unity Catalog captures it **automatically** for queries run on UC-enabled compute and shows it in Catalog Explorer and `system.access.table_lineage` / `column_lineage`.

Uses: impact analysis before changing a column, debugging wrong numbers back to the source, compliance (where does PII flow), and cleaning up unused tables. Microsoft **Purview** can also scan Azure sources and Databricks for enterprise-wide lineage and cataloguing.
""",
    },
    {
        "level": "medium",
        "q": "How do you handle PII in a lakehouse?",
        "a": """
- **Classify and tag** PII columns (UC tags, Purview classification).
- **Minimise**: only bring PII into the lake if needed; drop or pseudonymise early (silver).
- **Pseudonymise**: hash with a salt (`sha2(concat(email, salt), 256)`) or tokenise, keeping a secured mapping table if re-identification is required.
- **Mask** with column masks for most users; **row filters** for regional restrictions.
- **Encrypt** at rest (default), customer-managed keys if needed; TLS in transit.
- **Access** via groups, least privilege, audit with system tables.
- **Right to be forgotten**: delete + `REORG ... PURGE` + `VACUUM` (time travel keeps old files).
""",
    },
    {
        "level": "hard",
        "q": "How would you migrate from the Hive metastore to Unity Catalog?",
        "a": """
1. **Set up UC**: metastore, access connector, storage credentials, external locations, catalogs per environment/domain, groups from Entra ID.
2. **Assess**: inventory tables, mounts, jobs, permissions (Databricks **UCX** tool automates assessment and much of the migration).
3. **Migrate tables**:
   - External tables on ADLS → `SYNC` / create external tables in UC pointing to the same paths.
   - Managed tables in DBFS → `DEEP CLONE` or CTAS into UC managed tables.
4. **Replace mounts** with external locations/volumes; update code paths to three-level names.
5. **Upgrade compute**: access mode *standard (shared)* or *dedicated (single user)* clusters.
6. **Re-create permissions** as UC grants; test jobs; switch over and lock down the old metastore.
""",
    },
    {
        "level": "medium",
        "q": "What is Delta Sharing?",
        "a": """
An **open protocol** for sharing live Delta tables (and views, volumes, models) with other organisations **without copying data**.

- **Databricks-to-Databricks** sharing inside UC, or **open sharing** to any client (pandas, Spark, Power BI) using a credential file.
- Provider creates a **share** and adds tables; the recipient gets read-only access; data is read directly from the provider's storage.
- Can share specific partitions/history and use CDF for incremental reads.
Use cases: sharing data with partners or between business units in different clouds/regions.
""",
    },
    {
        "level": "easy",
        "q": "What are volumes in Unity Catalog?",
        "a": """
**Volumes** govern **non-tabular files** (CSV drops, images, PDFs, JARs, wheels) under UC permissions.

- Path: `/Volumes/<catalog>/<schema>/<volume>/path/file.csv`.
- **Managed volumes** live in UC managed storage; **external volumes** point to an external location.
- Privileges: `READ VOLUME`, `WRITE VOLUME`.
They replace DBFS mounts for file access in UC-enabled workspaces.
""",
    },
    {
        "level": "medium",
        "q": "How do you organise catalogs and schemas across environments?",
        "a": """
Common patterns:
- **Catalog per environment**: `dev`, `test`, `prod`, each with schemas `bronze`, `silver`, `gold` (or by domain). Code uses a parameter for the catalog name.
- **Catalog per domain** (data-mesh style): `sales`, `finance`, with environment separated by **workspace binding** (catalogs visible only in the prod workspace).
- Separate **storage accounts / managed locations** per environment for isolation and cost tracking.

Always parameterise the catalog in jobs (e.g. Asset Bundle variables) so the same code deploys everywhere.
""",
    },
]
