import mysql.connector
import glob
import csv
import os


class database:
    def __init__(self, purge: bool = False):
        # Match the MySQL user/db created in Dockerfile / Dockerfile-dev
        #   user:     master
        #   password: master
        #   database: db
        self.database = "db"
        self.host = "127.0.0.1"
        self.user = "master"
        self.port = 3306
        self.password = "master"

        if purge:
            self._purge_all_tables()

    # ---------------------------
    # Low-level query helper
    # ---------------------------
    def query(self, query="SELECT 1", parameters=None, fetch=True):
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
            if fetch and upper.startswith("SELECT"):
                rows = cur.fetchall()
            else:
                cnx.commit()
                rows = []
        finally:
            cur.close()
            cnx.close()
        return rows

    # ---------------------------
    # Drop all tables (safe reset)
    # ---------------------------
    def _purge_all_tables(self):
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
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = %s AND table_type = 'BASE TABLE';",
                (self.database,),
            )
            for (tname,) in cur.fetchall():
                cur.execute(f"DROP TABLE IF EXISTS `{tname}`;")
            cnx.commit()
            cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
        finally:
            cur.close()
            cnx.close()

    # ---------------------------
    # Create tables & seed data
    # ---------------------------
    def createTables(self, purge=False):
        """
        Creates every table for which a SQL file exists under:
          flask_app/database/create_tables/*.sql
        Then seeds any CSVs found under:
          flask_app/database/initial_data/*.csv
        """
        if purge:
            self._purge_all_tables()

        # __file__ = .../flask_app/utils/database/database.py
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        # base_dir -> .../flask_app
        create_dir = os.path.join(base_dir, "database", "create_tables")
        seed_dir = os.path.join(base_dir, "database", "initial_data")

        # 1) Create tables from all *.sql files
        for sql_path in sorted(glob.glob(os.path.join(create_dir, "*.sql"))):
            with open(sql_path, "r") as f:
                sql = f.read().strip()
            if sql:
                self.query(sql, fetch=False)

        # 2) Seed CSV data (table name == file name)
        if os.path.isdir(seed_dir):
            for csv_path in sorted(glob.glob(os.path.join(seed_dir, "*.csv"))):
                table = os.path.splitext(os.path.basename(csv_path))[0]
                try:
                    with open(csv_path, newline="") as csvfile:
                        reader = csv.reader(csvfile)
                        rows = [r for r in reader if r]

                    if not rows:
                        continue
                    headers = rows[0]
                    data_rows = rows[1:]
                    if not data_rows:
                        continue
                    self.insertRows(table, headers, data_rows)
                except Exception as e:
                    print(f"No initial data for {table}: {e}")

    # ---------------------------
    # Bulk insert helper
    # ---------------------------
    def insertRows(self, table, columns, rows):
        keys = ", ".join(columns)
        placeholders = ", ".join(["%s"] * len(columns))
        q = f"INSERT INTO `{table}` ({keys}) VALUES ({placeholders})"
        for r in rows:
            self.query(q, r, fetch=False)

    # ---------------------------
    # Resume data (HW2)
    # ---------------------------
    def getResumeData(self):
        """
        Returns nested resume data:
        institutions -> positions -> experiences -> skills
        """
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
