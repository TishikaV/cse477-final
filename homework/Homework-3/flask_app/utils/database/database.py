import mysql.connector
import csv
from io import StringIO
import itertools
import hashlib
import os
import time
from cryptography.fernet import Fernet
from math import pow


class database:
    def __init__(self, purge=False):
        # ------------------------------------------------------------------
        # DB CONFIG  (matches docker-compose: service name "mysql")
        # ------------------------------------------------------------------
        self.database = "db"
        self.host = "mysql"          # IMPORTANT: this is correct for docker-compose
        self.user = "master"
        self.port = 3306
        self.password = "master"

        # order matters for dropping
        self.tables = [
            "institutions",
            "positions",
            "experiences",
            "skills",
            "feedback",
            "users",
        ]

        # ------------------------------------------------------------------
        # ENCRYPTION CONFIG (from HW3 starter)
        # ------------------------------------------------------------------
        self.encryption = {
            "oneway": {
                "salt": b"averysaltysailortookalongwalkoffashortbridge",
                "n": int(pow(2, 5)),
                "r": 9,
                "p": 1,
            },
            "reversible": {
                "key": "7pK_fnSKIjZKuv_Gwc--sZEMKn2zc8VvD6zS96XcNHE="
            },
        }

    # ======================================================================
    # GENERIC QUERY WITH RETRIES (helps if DB is not ready yet)
    # ======================================================================
    def query(self, query="SELECT * FROM users", parameters=None):
        """
        Run a SQL query and return all rows as a list of dicts.
        Retries a few times if the DB is not ready yet.
        """

        last_err = None
        for attempt in range(8):  # try for ~16 seconds total
            try:
                cnx = mysql.connector.connect(
                    host=self.host,
                    user=self.user,
                    password=self.password,
                    port=self.port,
                    database=self.database,
                    charset="latin1",
                )
                break
            except mysql.connector.errors.InterfaceError as e:
                last_err = e
                print(f"DB not ready yet (attempt {attempt+1}/8). Waiting...")
                time.sleep(2)
        else:
            # if we exhausted the loop without breaking:
            raise last_err

        cur = cnx.cursor(dictionary=True)

        if parameters is not None:
            cur.execute(query, parameters)
        else:
            cur.execute(query)

        rows = cur.fetchall()
        cnx.commit()

        # Return last insert ID for INSERT statements
        if "INSERT" in query.upper():
            cur.execute("SELECT LAST_INSERT_ID()")
            rows = cur.fetchall()
            cnx.commit()

        cur.close()
        cnx.close()
        return rows

    # ======================================================================
    # CREATE TABLES + LOAD INITIAL CSV DATA
    # ======================================================================
    def createTables(self, purge=False, data_path="flask_app/utils/database/"):
        """
        Create/drop tables and load initial CSV data where available.
        """

        if purge:
            # drop in reverse order to satisfy foreign keys
            for table in self.tables[::-1]:
                self.query(f"DROP TABLE IF EXISTS {table}")

        # create tables + optional initial data
        for table in self.tables:
            # create table from SQL file
            with open(data_path + f"create_tables/{table}.sql") as read_file:
                create_statement = read_file.read()
            self.query(create_statement)

            # try to load CSVs if they exist
            try:
                params = []
                with open(data_path + f"initial_data/{table}.csv") as read_file:
                    scsv = read_file.read()

                for row in csv.reader(StringIO(scsv), delimiter=","):
                    params.append(row)

                cols = params[0]
                params = params[1:]
                self.insertRows(table=table, columns=cols, parameters=params)
            except FileNotFoundError:
                print(f"no initial data for table: {table}")
            except Exception as e:
                print(f"error loading initial data for table {table}: {e}")

    # ======================================================================
    # INSERT ROWS
    # ======================================================================
    def insertRows(
        self,
        table="table",
        columns=["x", "y"],
        parameters=[["v11", "v12"], ["v21", "v22"]],
    ):
        has_multiple_rows = any(isinstance(el, list) for el in parameters)
        keys = ",".join(columns)
        values = ",".join(["%s" for _ in columns])

        query = f"INSERT IGNORE INTO {table} ({keys}) VALUES "
        if has_multiple_rows:
            for _ in parameters:
                query += f"({values}),"
            query = query[:-1]
            parameters = list(itertools.chain(*parameters))
        else:
            query += f"({values})"

        insert_id = self.query(query, parameters)[0]["LAST_INSERT_ID()"]
        return insert_id

    # ======================================================================
    # AUTHENTICATION HELPERS
    # ======================================================================
    def createUser(self, email="me@email.com", password="password", role="guest"):
        """
        Creates a new user with:
        - UNIQUE email
        - per-user random salt (BLOB)
        - scrypt hash (BLOB)
        """

        existing = self.query("SELECT * FROM users WHERE email = %s", (email,))
        if len(existing) > 0:
            return {"success": 0, "message": "User already exists"}

        # per-user salt
        salt = os.urandom(16)

        password_hash = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=self.encryption["oneway"]["n"],
            r=self.encryption["oneway"]["r"],
            p=self.encryption["oneway"]["p"],
        )

        self.query(
            "INSERT INTO users (email, password_hash, salt, role) VALUES (%s, %s, %s, %s)",
            (email, password_hash, salt, role),
        )

        return {"success": 1, "message": "User created"}

    def authenticate(self, email="email", password="password"):
        """
        Validates login by recomputing scrypt hash and comparing.
        """

        rows = self.query("SELECT * FROM users WHERE email = %s", (email,))
        if len(rows) == 0:
            return {"success": 0, "message": "Invalid email or password"}

        user = rows[0]
        stored_hash = user["password_hash"]
        stored_salt = user["salt"]

        computed_hash = hashlib.scrypt(
            password.encode("utf-8"),
            salt=stored_salt,
            n=self.encryption["oneway"]["n"],
            r=self.encryption["oneway"]["r"],
            p=self.encryption["oneway"]["p"],
        )

        if computed_hash == stored_hash:
            return {"success": 1, "email": user["email"], "role": user["role"]}
        else:
            return {"success": 0, "message": "Invalid email or password"}

    # ======================================================================
    # ONE-WAY + REVERSIBLE ENCRYPTION
    # ======================================================================
    def onewayEncrypt(self, string):
        encrypted_string = hashlib.scrypt(
            string.encode("utf-8"),
            salt=self.encryption["oneway"]["salt"],
            n=self.encryption["oneway"]["n"],
            r=self.encryption["oneway"]["r"],
            p=self.encryption["oneway"]["p"],
        ).hex()
        return encrypted_string

    def reversibleEncrypt(self, type, message):
        fernet = Fernet(self.encryption["reversible"]["key"])

        if type == "encrypt":
            message = fernet.encrypt(message.encode())
        elif type == "decrypt":
            message = fernet.decrypt(message).decode()

        return message

    # ======================================================================
    # RESUME DATA FOR /resume PAGE
    # ======================================================================
    def getResumeData(self):
        """
        Returns nested resume data structure using DB tables.
        """

        institutions = self.query(
            "SELECT * FROM institutions ORDER BY institution_id"
        )
        positions = self.query("SELECT * FROM positions ORDER BY position_id")
        experiences = self.query(
            "SELECT * FROM experiences ORDER BY experience_id"
        )
        skills = self.query("SELECT * FROM skills ORDER BY skill_id")

        # index by foreign keys
        pos_by_inst = {}
        for p in positions:
            pos_by_inst.setdefault(p["institution_id"], []).append(p)

        exp_by_pos = {}
        for e in experiences:
            exp_by_pos.setdefault(e["position_id"], []).append(e)

        skills_by_exp = {}
        for s in skills:
            skills_by_exp.setdefault(s["experience_id"], []).append(s)

        # attach skills to experiences
        for e in experiences:
            e["skills"] = skills_by_exp.get(e["experience_id"], [])

        # attach experiences to positions
        for p in positions:
            p["experiences"] = exp_by_pos.get(p["position_id"], [])

        # attach positions to institutions
        for inst in institutions:
            inst["positions"] = pos_by_inst.get(inst["institution_id"], [])

        return {"institutions": institutions}
