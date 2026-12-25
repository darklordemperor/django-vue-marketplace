"""PostgreSQL itself refuses to change the admin history, whatever code asks for it.

TRUNCATE stays possible: the tests and the demo seeder empty all tables with it. The owner of
the table can also drop the trigger, so this stops mistakes and stolen app access, not
someone with full control over the database.
"""

from django.db import migrations

CREATE = """
CREATE FUNCTION audit_entries_append_only() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'audit_entries can only be added to, not changed or deleted';
END
$$;
CREATE TRIGGER audit_entries_append_only
    BEFORE UPDATE OR DELETE ON audit_entries
    FOR EACH ROW EXECUTE FUNCTION audit_entries_append_only();
"""
DROP = """
DROP TRIGGER audit_entries_append_only ON audit_entries;
DROP FUNCTION audit_entries_append_only();
"""


class Migration(migrations.Migration):
    dependencies = [("audit", "0001_initial")]

    operations = [migrations.RunSQL(CREATE, DROP)]
