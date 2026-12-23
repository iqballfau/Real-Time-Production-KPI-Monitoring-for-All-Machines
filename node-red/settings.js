// Demo settings. The editor listens on localhost only and has no login.
module.exports = {
  uiPort: 1895,
  uiHost: '127.0.0.1',
  userDir: __dirname,
  flowFile: 'flows.json',
  credentialSecret: false, // the demo stores no credentials
  functionGlobalContext: {
    sql: require('msnodesqlv8'),
    conn: process.env.MAC_SQL_CONNECTION ||
      'Driver={ODBC Driver 18 for SQL Server};Server=.\\SQLEXPRESS;Database=MAC_Demo;Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;',
    machines: require('../simulator/machines.json'),
    tags: ['Status', 'ProductId', 'TotalCount', 'GoodCount', 'PlannedMin', 'DowntimeMin']
  },
  telemetry: { enabled: false, updateNotification: false },
  editorTheme: { tours: false, projects: { enabled: false } },
  logging: { console: { level: 'info' } }
};
