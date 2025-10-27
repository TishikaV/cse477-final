import mysql.connector
import glob
import csv
import os


class Database:
    def __init__(self, purge=False):
        # ✅ Updated MySQL connection info
        self.database = "cse477_hw2"
        self.host = "127.0.0.1"
        self.user = "hw2user"
        self.port = 3306
        self.password = "password123"

        if purge:
            print("⚠️ Purging all tables before setup...")
            self.createTables(purge=True)

    # ---------------------------------------------------
    # Basic query executor
    # ---------------------------------------------------
    def query(self, query="SELECT CURDATE()", parameters=None):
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
            if query.strip().upper().startswith("SELECT"):
                rows = cur.fetchall()
            else:
                cnx.commit()
                rows = []
        except mysql.connector.Error as err:
            print(f"❌ Database error: {err}")
            rows = []
        finally:
            cur.close()
            cnx.close()
        return rows

    # ---------------------------------------------------
    # Display database schema
    # ---------------------------------------------------
    def about(self, nested=False):
        query = """
            SELECT 
                CONCAT(col.table_schema, '.', col.table_name) AS 'table',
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
        results = self.query(query, [self.database])
        if not nested:
            return results

        table_info = {}
        for row in results:
            tname = row["table"]
            cname = row["column_name"]
            table_info.setdefault(tname, {})
            table_info[tname][cname] = {
                "column_comment": row["column_comment"],
                "fk_column_name": row["fk_column_name"],
                "fk_table_name": row["fk_table_name"],
                "is_key": row["is_key"],
            }
        return table_info

    # ---------------------------------------------------
    # Create and seed all tables
    # ---------------------------------------------------
    def createTables(self, purge=False):
        if purge:
            print("Purging existing tables...")
            cnx = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                port=self.port,
                database=self.database,
            )
            cur = cnx.cursor()
            cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
            cur.execute("SHOW TABLES;")
            tables = [t[0] for t in cur.fetchall()]
            for t in tables:
                print(f"Dropping table {t}")
                cur.execute(f"DROP TABLE IF EXISTS {t};")
            cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
            cnx.commit()
            cur.close()
            cnx.close()

        create_path = os.path.join(os.path.dirname(__file__), "../../database/create_tables")
        data_path = os.path.join(os.path.dirname(__file__), "../../database/initial_data")

        # Create tables from SQL files
        sql_files = sorted(glob.glob(os.path.join(create_path, "*.sql")))
        for file in sql_files:
            with open(file, "r") as f:
                sql = f.read()
                print(f"🧱 Creating table from {os.path.basename(file)}")
                self.query(sql)

        # Insert CSV data
        order = ["institutions", "positions", "experiences", "skills", "feedback"]
        for name in order:
            file = os.path.join(data_path, f"{name}.csv")
            if os.path.exists(file):
                with open(file, newline="") as csvfile:
                    reader = csv.reader(csvfile)
                    headers = next(reader)
                    rows = [row for row in reader if row]
                    if rows:
                        print(f"📥 Inserting data into {name}")
                        self.insertRows(name, headers, rows)
                    else:
                        print(f"⚠️ No rows found in {name}.csv — skipping.")

    # ---------------------------------------------------
    # Insert generic rows
    # ---------------------------------------------------
    def insertRows(self, table_name, columns, rows):
        cols = ", ".join(columns)
        placeholders = ", ".join(["%s"] * len(columns))
        query = f"INSERT INTO {table_name} ({cols}) VALUES ({placeholders})"
        for row in rows:
            self.query(query, row)

    # ---------------------------------------------------
    # Retrieve resume data
    # ---------------------------------------------------
    def getResumeData(self):
        data = {}
        institutions = self.query("SELECT * FROM institutions")
        for inst in institutions:
            inst_id = inst["inst_id"]
            data[inst_id] = inst
            data[inst_id]["positions"] = {}

            positions = self.query("SELECT * FROM positions WHERE inst_id=%s", [inst_id])
            for pos in positions:
                pos_id = pos["position_id"]
                data[inst_id]["positions"][pos_id] = pos
                data[inst_id]["positions"][pos_id]["experiences"] = {}

                experiences = self.query("SELECT * FROM experiences WHERE position_id=%s", [pos_id])
                for exp in experiences:
                    exp_id = exp["experience_id"]
                    data[inst_id]["positions"][pos_id]["experiences"][exp_id] = exp
                    data[inst_id]["positions"][pos_id]["experiences"][exp_id]["skills"] = {}

                    skills = self.query("SELECT * FROM skills WHERE experience_id=%s", [exp_id])
                    for sk in skills:
                        sk_id = sk["skill_id"]
                        data[inst_id]["positions"][pos_id]["experiences"][exp_id]["skills"][sk_id] = sk
        return data
