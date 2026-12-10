SCHEMA_SQL = """
IF OBJECT_ID(N'search_sessions', N'U') IS NULL
BEGIN
    CREATE TABLE search_sessions (
        id           INT IDENTITY(1,1) PRIMARY KEY,
        search_text  NVARCHAR(MAX) NOT NULL,
        path         NVARCHAR(MAX) NOT NULL,
        created_at   DATETIME DEFAULT GETDATE()
    );
END;

IF OBJECT_ID(N'search_results', N'U') IS NULL
BEGIN
    CREATE TABLE search_results (
        id          INT IDENTITY(1,1) PRIMARY KEY,
        session_id  INT NOT NULL FOREIGN KEY REFERENCES search_sessions(id) ON DELETE CASCADE,
        file_name   NVARCHAR(MAX) NOT NULL,
        log_time    DATETIME NOT NULL,
        context     NVARCHAR(MAX) NOT NULL
    );
END;

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name='idx_results_session' AND object_id = OBJECT_ID('search_results'))
BEGIN
    CREATE INDEX idx_results_session ON search_results(session_id);
END;
"""