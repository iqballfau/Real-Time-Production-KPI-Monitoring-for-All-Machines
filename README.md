# Real-Time Production KPI Monitoring for All Machines

Machine data from OPC UA and Modbus TCP goes through Node-RED into MSSQL, and Power BI shows OEE, downtime and output for every machine.

> **This is a demo with simulated data.** The 22 machines, their codes, the table design and all values are made up for this repository. It contains no data, code or configuration from a real plant.

![Power BI production overview](docs/images/03-power-bi-overview.png)

## How it works

```mermaid
flowchart LR
  A["13 machines<br/>OPC UA"] --> C["Node-RED<br/>check and calculate OEE"]
  B["9 machines<br/>Modbus TCP"] --> C
  C --> D[("MSSQL")]
  D --> E["Power BI<br/>KPI report"]
```

- **Read only.** The flow uses OPC UA reads and Modbus function code 3. It never writes to a machine.
- **One record format.** Both protocols end in the same KPI record per machine, every 5 seconds.
- **Checked before storing.** Readings with missing values or impossible counts are rejected.
- **OEE = Availability × Performance × Quality**, calculated in Node-RED for live readings, and in SQL and DAX for the history.

![Node-RED flow](docs/images/01-node-red-flow.png)

## Repository contents

| Folder | Contents |
|---|---|
| `simulator/` | Simulated OPC UA and Modbus TCP machines, and the machine list |
| `node-red/` | The flow, its settings, and the script that generates the flow |
| `sql/` | Tables, views and four weeks of simulated history |
| `powerbi/` | Power BI project (PBIP) and the script that generates it |
| `docs/images/` | Screenshots |

## Run the demo

You need Windows, Node.js, SQL Server Express (instance `.\SQLEXPRESS`), ODBC Driver 18 for SQL Server, `sqlcmd` and Power BI Desktop. The demo signs in to SQL Server with your Windows account.

1. Install the packages:

   ```powershell
   npm install
   ```

2. Create the `MAC_Demo` database and load the history:

   ```powershell
   sqlcmd -S .\SQLEXPRESS -E -C -b -i sql\schema.sql
   sqlcmd -S .\SQLEXPRESS -E -C -b -i sql\seed.sql
   ```

3. Start the simulated machines, and leave the window open:

   ```powershell
   npm run simulator
   ```

4. Start Node-RED in a second window, then open <http://127.0.0.1:1895>:

   ```powershell
   npm run node-red
   ```

5. Open `powerbi\MAC_Demo.pbip` in Power BI Desktop and select **Refresh**. If it asks how to sign in, choose Windows and your current credentials.

For another SQL Server, set `MAC_SQL_CONNECTION` to an ODBC connection string before step 4. For Power BI, change `CONN` in `powerbi\build_pbip.py` and run the script again.

## Data model

![MSSQL data model and OEE query](docs/images/02-mssql-data-model.png)

## Weekly evaluation

![Power BI weekly evaluation](docs/images/04-power-bi-weekly-evaluation.png)

## Limits of the demo

- The live readings feed the machine status table. The trend and weekly charts use the simulated history, which covers 23 November to 20 December 2026. The demo has no job that turns live readings into hourly history.
- Power BI imports the data, so the report updates when you refresh it.
- Each machine has six values: status, product, total count, good count, planned minutes and downtime minutes.
- The OPC UA server allows anonymous access without encryption, and the Node-RED editor has no login. Both listen on localhost only. On a real network, use certificates, user accounts and a separate network segment.
