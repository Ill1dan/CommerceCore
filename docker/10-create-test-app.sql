DO $bootstrap$
DECLARE
    app_password text;
BEGIN
    IF current_database() <> 'commercecore_test'
       OR current_user <> 'commercecore_test_admin' THEN
        RAISE EXCEPTION 'Test role bootstrap requires the CommerceCore test database and administrator';
    END IF;

    app_password := pg_read_file('/run/secrets/test_app_password');

    IF app_password = '' THEN
        RAISE EXCEPTION 'Test application password is empty';
    END IF;

    EXECUTE format(
        'CREATE ROLE commercecore_test_app LOGIN NOSUPERUSER NOCREATEDB '
        'NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',
        app_password
    );
END;
$bootstrap$;