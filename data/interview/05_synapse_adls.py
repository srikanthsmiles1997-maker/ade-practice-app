TOPIC = "Synapse, ADLS & Azure storage"

ITEMS = [
    {
        "level": "easy",
        "q": "What is ADLS Gen2 and how is it different from Blob Storage?",
        "a": """
**ADLS Gen2** = Azure Blob Storage with the **hierarchical namespace (HNS)** enabled.

What HNS adds:
- Real **directories**: renaming/deleting a folder is a single atomic metadata operation (important for Spark/Hive jobs that write to temp folders then rename).
- **POSIX-like ACLs** on files and folders, in addition to Azure RBAC.
- The `abfss://container@account.dfs.core.windows.net/path` driver optimised for analytics.

Same pricing tiers (hot/cool/cold/archive), redundancy options and blob APIs. For analytics workloads always enable HNS.
""",
    },
    {
        "level": "medium",
        "q": "RBAC vs ACLs in ADLS Gen2?",
        "a": """
- **Azure RBAC** roles (e.g. *Storage Blob Data Reader/Contributor/Owner*) apply at subscription, resource group, account or **container** level. Coarse-grained.
- **ACLs** (read/write/execute) apply to individual **folders and files**, for users, groups, service principals or managed identities. Fine-grained. Default ACLs on a folder are inherited by new children (not existing ones).

Evaluation: RBAC is checked first; if a role grants access, ACLs are not checked. If not, ACLs decide. To traverse a path you need **execute (X)** on every parent folder.

Best practice: assign permissions to **Entra ID groups**, not individuals. With Unity Catalog, users rarely access storage directly; UC's managed identity does.
""",
    },
    {
        "level": "easy",
        "q": "Explain the storage redundancy options (LRS, ZRS, GRS, GZRS).",
        "a": """
- **LRS**: 3 copies in one datacenter. Cheapest; no protection against datacenter loss.
- **ZRS**: 3 copies across **availability zones** in one region.
- **GRS**: LRS + async copy to a **paired region** (6 copies). **RA-GRS** adds read access to the secondary.
- **GZRS / RA-GZRS**: ZRS in primary + async copy to the secondary region.

For a production data lake ZRS or GZRS is common; mention RPO (async replication may lose recent writes) and customer-initiated failover.
""",
    },
    {
        "level": "easy",
        "q": "What are the access tiers and lifecycle management policies?",
        "a": """
Tiers: **Hot** (frequent access), **Cool** (≥30 days), **Cold** (≥90 days), **Archive** (≥180 days, offline: must be rehydrated, hours). Lower tiers = cheaper storage but higher access cost and early-deletion penalties.

**Lifecycle management** rules move or delete blobs automatically, e.g. move raw files to Cool after 30 days, Archive after 180, delete after 7 years; delete old snapshots/versions. Don't archive files that Delta tables still reference.
""",
    },
    {
        "level": "medium",
        "q": "What are the components of Azure Synapse Analytics?",
        "a": """
- **Dedicated SQL pool** (formerly SQL DW): provisioned MPP data warehouse with distributed tables; pay per DWU; can be paused.
- **Serverless SQL pool**: query files in the lake (Parquet, CSV, Delta) with T-SQL `OPENROWSET` / external tables; pay per TB scanned.
- **Apache Spark pools**: managed Spark for notebooks and jobs.
- **Synapse Pipelines**: essentially ADF inside the workspace.
- **Synapse Link**: near real-time replication from Cosmos DB / SQL / Dataverse.

Today many new projects choose Databricks or Microsoft Fabric, but Synapse knowledge is still asked about, especially dedicated pool design.
""",
    },
    {
        "level": "hard",
        "q": "Explain distributions in a Synapse dedicated SQL pool.",
        "a": """
Data is spread over **60 distributions**:

- **Hash-distributed**: rows assigned by hash of a column. Use for large **fact** tables. Pick a column with **many distinct values**, even distribution, used in **joins** and not used in WHERE filters heavily. Good choice avoids **data movement** during joins.
- **Round-robin**: even spread with no key. Default; good for staging tables; joins need data movement.
- **Replicated**: full copy cached on each compute node. Use for small **dimension** tables (< ~2 GB).

Check skew with `DBCC PDW_SHOWSPACEUSED`; look for `ShuffleMoveOperation`/`BroadcastMoveOperation` in plans (`EXPLAIN`). Default index is **clustered columnstore**; aim for ≥1M rows per distribution per rowgroup for good compression.
""",
    },
    {
        "level": "medium",
        "q": "How do you load data into a Synapse dedicated SQL pool efficiently?",
        "a": """
- Use the **COPY INTO** statement (recommended) or **PolyBase** external tables to load Parquet/CSV in parallel from ADLS.
- From ADF, the Copy activity with **COPY command** or PolyBase option (staged copy if needed).
- Load into a **round-robin heap staging** table first, then `CTAS` into the final hash-distributed columnstore table.
- Use a dedicated **workload group / larger resource class** for load users.
- Avoid singleton `INSERT`s.
""",
    },
    {
        "level": "medium",
        "q": "What can serverless SQL pool do, and what are its cost traps?",
        "a": """
It queries lake files directly with T-SQL:
```sql
SELECT TOP 10 * FROM OPENROWSET(
  BULK 'https://acct.dfs.core.windows.net/gold/sales/', FORMAT = 'DELTA') AS r;
```
Use it for ad-hoc exploration, logical data warehouse views over the lake, and serving Power BI.

Cost is **per TB processed**, so:
- Prefer **Parquet/Delta** over CSV (column pruning, compression).
- Filter on partition folders (`filepath()` function) and select only needed columns.
- Create **views** with explicit schemas (`WITH (...)`) and proper string types (`VARCHAR(n)` with UTF8 collation).
- Watch out for scanning huge CSV folders repeatedly from dashboards.
""",
    },
    {
        "level": "medium",
        "q": "How do you use Azure Key Vault in a data platform?",
        "a": """
Key Vault stores **secrets** (passwords, connection strings, SAS), **keys** (for encryption, customer-managed keys) and **certificates**.

- ADF: Key Vault linked service; linked services reference secrets by name.
- Databricks: **Key Vault-backed secret scope** → `dbutils.secrets.get("kv-scope", "sql-password")`.
- Access with **managed identities** and Key Vault RBAC (*Key Vault Secrets User*), not access keys.
- Enable soft delete + purge protection; rotate secrets; one vault per environment.
""",
    },
    {
        "level": "medium",
        "q": "Managed identity vs service principal?",
        "a": """
Both are Entra ID identities for applications.

- **Service principal**: an app registration with a **client secret or certificate** you must store and rotate. Works anywhere (also outside Azure, e.g. CI/CD).
- **Managed identity**: an identity managed by Azure for an Azure resource (ADF, VM, Databricks access connector). **No secrets** to handle; Azure rotates credentials automatically.
  - *System-assigned*: tied to one resource's lifecycle.
  - *User-assigned*: standalone, can be shared by several resources.

Prefer managed identities inside Azure; use service principals (ideally with **workload identity federation**, no secret) for CI/CD pipelines.
""",
    },
    {
        "level": "easy",
        "q": "Which file formats do you use in a data lake and why?",
        "a": """
- **CSV/JSON**: common for raw landing; human-readable; no schema enforcement; slow to query; CSV has quoting/encoding issues.
- **Parquet**: columnar, compressed (Snappy), stores schema and min/max stats → fast analytics. Immutable files.
- **Delta**: Parquet + transaction log → ACID, MERGE, time travel. Default for bronze/silver/gold in Databricks.
- **Avro**: row-based with schema; good for streaming/Kafka/Event Hubs capture and schema evolution.
- **ORC**: columnar, mostly Hive ecosystems.

Answer pattern: *land as received, convert to Delta as early as possible.*
""",
    },
    {
        "level": "medium",
        "q": "How would you ingest streaming data on Azure?",
        "a": """
- **Event Hubs** (Kafka-compatible endpoint) receives events from apps/IoT. **IoT Hub** for device scenarios.
- Process with **Databricks Structured Streaming** (Kafka source or Event Hubs connector) → Delta bronze, with checkpoints and watermarks; or **Azure Stream Analytics** for simple SQL-based streaming; or Fabric **Real-Time Intelligence** (Eventstreams, Eventhouse/KQL).
- **Event Hubs Capture** can write raw Avro/Parquet files to ADLS for cheap archival.

Design points: partitions and consumer groups in Event Hubs, throughput units, ordering per partition key, exactly-once with Delta sinks, late data handling.
""",
    },
]
