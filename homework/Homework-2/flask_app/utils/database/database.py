cat > flask_app/utils/database/database.py << 'EOF'
import mysql.connector
import glob
import csv
import os


class Database:
    def __init__(self, purge: bool = False):
        # MySQL credentials that match Dockerfile/Dockerfile-dev
        self.database = "db"
        self.host = "127.0.0.1"
        self.user = "master"
        self.port = 3306
        self.password = "master"

        if purge:
            self.createTables(purge=True)

    # ---------------------------------------------------
    # Basic query executor
    # ---------------------------------------------------
    def query(self, query: str = "SELECT CURDATE()", parameters=None):
        cnx = mysql.connector.connect(
            host=self.host,
            user=self.user,
            password=self.password,
            port=self.port,
            database=self.database,
            charset="utf8mb4",
        )
        cur = cnx.cursor(dictionary=True)
        try:
            if parameters:
                cur.execute(query, parameters)
            else:
                cur.execute(query)

            upper = query.strip().upper()
            if upper.startswith("SELECT"):
                rows = cur.fetchall()
            else:
                cnx.commit()
                rows = []
        finally:
            cur.close()
            cnx.close()
        return rows

    # ---------------------------------------------------
    # Display database schema (optional helper)
    # ---------------------------------------------------
    def about(self, nested: bool = False):
        sql = """
            SELECT 
                CONCAT(col.table_schema, '.', col.table_name) AS table_name,
                col.column_name AS column_name,
                col.column_key AS is_key,
                col.column_comment AS column_comment,
                kcu.referenced_column_name AS fk_column_name,
                kcu.referenced_table_name AS fk_table_name
            FROM information_schema.columns col
            JOIN information_schema.tables tab 
                ON col.table_schema = tab.table_schema 
                AND col.table_name = tab.table_name
            LEFT JOIN information_schema.key_column_usage kcu 
                ON col.table_schema = kcu.table_schema
                AND col.table_name = kcu.table_name
                AND col.column_name = kcu.column_name
                AND kcu.referenced_table_schema IS NOT NULL
            WHERE col.table_schema = %s
              AND tab.table_type = 'BASE TABLE'
            ORDER BY col.table_name, col.ordinal_position;
        """
        results = self.query(sql, [self.database])

        if not nested:
            return results

        tables = {}
        for row in results:
            tname = row["table_name"]
            cname = row["column_name"]
            tables.setdefault(tname, {})
            tables[tname][cname] = {
                "column_comment": row["column_comment"],
                "fk_column_name": row["fk_column_name"],
                "fk_table_name": row["fk_table_name"],
                "is_key": row["is_key"],
            }
        return tables

    # ---------------------------------------------------
    # Create and seed all tables
    # ---------------------------------------------------
    def createTables(self, purge: bool = False):
        # Figure out paths like: flask_app/database/create_tables and initial_data
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        # base_dir -> .../flask_app
        create_dir = os.path.join(base_dir, "database", "create_tables")
        seed_dir = os.path.join(base_dir, "database", "initial_data")

        if purge:
            self._purge_all_tables()

        # 1) Create every table defined in *.sql
        sql_files = sorted(glob.glob(os.path.join(create_dir, "*.sql")))
        for path in sql_files:
            with open(path, "r") as f:
                sql = f.read().strip()
            if sql:
                print(f"🧱 Creating table from {os.path.basename(path)}")
                self.query(sql)

        # 2) Seed any CSVs that exist (table name == file name without .csv)
        if os.path.isdir(seed_dir):
            load_order = ["institutions", "positions", "experiences", "skills", "feedback"]
            for name in load_order:
                csv_path = os.path.join(seed_dir, f"{name}.csv")
                if not os.path.exists(csv_path):
                    continue
                with open(csv_path, newline="") as csvfile:
                    reader = csv.reader(csvfile)
                    rows = [r for r in reader if r]

                if not rows:
                    continue

                headers = rows[0]
                data_rows = rows[1:]
                if not data_rows:
                    continue

                print(f"📥 Inserting data into {name}")
                self.insertRows(name, headers, data_rows)

    def _purge_all_tables(self):
        """Drop all base tables in the current schema."""
        cnx = mysql.connector.connect(
            host=self.host,
            user=self.user,
            password=self.password,
            port=self.port,
            database=self.database,
        )
        cur = cnx.cursor()
        try:
            cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
            cur.execute(
                """
                SELECT table_name 
                FROM information_schema.tables
                WHERE table_schema=%s AND table_type='BASE TABLE';
                """,
                (self.database,),
            )
            for (tname,) in cur.fetchall():
                print(f"Dropping table {tname}")
                cur.execute(f"DROP TABLE IF EXISTS `{tname}`;")
            cnx.commit()
            cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
        finally:
            cur.close()
            cnx.close()

    # ---------------------------------------------------
    # Insert generic rows
    # ---------------------------------------------------
    def insertRows(self, table_name, columns, rows):
        cols = ", ".join(columns)
        placeholders = ", ".join(["%s"] * len(columns))
        sql = f"INSERT INTO {table_name} ({cols}) VALUES ({placeholders})"
        for row in rows:
            self.query(sql, row)

    # ---------------------------------------------------
    # Retrieve resume data (for /resume page)
    # ---------------------------------------------------
    def getResumeData(self):
        data = {}
        institutions = self.query("SELECT * FROM institutions")
        for inst in institutions:
            inst_id = inst["inst_id"]
            data[inst_id] = inst
            data[inst_id]["positions"] = {}

            positions = self.query(
                "SELECT * FROM positions WHERE inst_id=%s", [inst_id]
            )
            for pos in positions:
                pos_id = pos["position_id"]
                data[inst_id]["positions"][pos_id] = pos
                data[inst_id]["positions"][pos_id]["experiences"] = {}

                experiences = self.query(
                    "SELECT * FROM experiences WHERE position_id=%s", [pos_id]
                )
                for exp in experiences:
                    exp_id = exp["experience_id"]
                    data[inst_id]["positions"][pos_id]["experiences"][exp_id] = exp
                    data[inst_id]["positions"][pos_id]["experiences"][exp_id]["skills"] = {}

                    skills = self.query(
                        "SELECT * FROM skills WHERE experience_id=%s", [exp_id]
                    )
                    for sk in skills:
                        sk_id = sk["skill_id"]
                        data[inst_id]["positions"][pos_id]["experiences"][exp_id]["skills"][sk_id] = sk
        return data
EOF
