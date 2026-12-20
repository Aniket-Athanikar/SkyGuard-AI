from skyguard.database import SkyGuardDatabase

TEST_DATABASE_NAME = "skyguard_ai_test"


def test_database_name_configuration(monkeypatch):

    monkeypatch.setattr(
        SkyGuardDatabase,
        "initialize_database",
        lambda self: None
    )
    monkeypatch.setenv("MYSQL_DATABASE", "configured_skyguard_database")

    application_db = SkyGuardDatabase()
    test_db = SkyGuardDatabase(database_name=TEST_DATABASE_NAME)

    assert application_db.config["database"] == "configured_skyguard_database"
    assert test_db.config["database"] == TEST_DATABASE_NAME


def test_mysql_connection():

    db = SkyGuardDatabase(database_name=TEST_DATABASE_NAME)

    with db.connection() as conn:

        cursor = conn.cursor()

        cursor.execute("SELECT DATABASE()")

        result = cursor.fetchone()

        cursor.close()

    assert result[0] == TEST_DATABASE_NAME

    print("Connected to MySQL successfully!")
