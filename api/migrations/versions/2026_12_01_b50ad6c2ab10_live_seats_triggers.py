"""Publish committed seat changes through PostgreSQL."""

from alembic import op

revision = "b50ad6c2ab10"
down_revision = "7222c5e25ea9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION web_ois_notify_seats(p_id bigint, p_status text, p_capacity integer)
        RETURNS void LANGUAGE plpgsql AS $$
        DECLARE seats bigint := 0;
        BEGIN
            IF p_status = 'published' THEN
                SELECT greatest(p_capacity - count(*), 0) INTO seats
                FROM registrations WHERE event_id = p_id AND status = 'active';
            END IF;
            PERFORM pg_notify('seats', json_build_object(
                'event_id', p_id, 'free_seats', seats,
                'status', p_status, 'capacity', p_capacity
            )::text);
        END;
        $$
    """)
    op.execute("""
        CREATE FUNCTION web_ois_events_seats() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP = 'DELETE' THEN
                IF OLD.status = 'published' THEN
                    PERFORM web_ois_notify_seats(OLD.id, 'cancelled', OLD.capacity);
                END IF;
            ELSIF TG_OP = 'INSERT' THEN
                IF NEW.status = 'published' THEN
                    PERFORM web_ois_notify_seats(NEW.id, NEW.status, NEW.capacity);
                END IF;
            ELSIF (OLD.status IS DISTINCT FROM NEW.status
                    AND (OLD.status = 'published' OR NEW.status IN ('published', 'rejected', 'cancelled')))
                    OR (NEW.status = 'published' AND OLD.capacity IS DISTINCT FROM NEW.capacity) THEN
                PERFORM web_ois_notify_seats(NEW.id, NEW.status, NEW.capacity);
            END IF;
            RETURN NULL;
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER events_notify_seats
        AFTER INSERT OR UPDATE OF capacity, status OR DELETE ON events
        FOR EACH ROW EXECUTE FUNCTION web_ois_events_seats()
    """)
    op.execute("""
        CREATE FUNCTION web_ois_registrations_seats() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE ids bigint[];
        DECLARE item record;
        BEGIN
            IF TG_OP = 'INSERT' THEN
                ids := CASE WHEN NEW.status = 'active' THEN ARRAY[NEW.event_id] ELSE '{}' END;
            ELSIF TG_OP = 'DELETE' THEN
                ids := CASE WHEN OLD.status = 'active' THEN ARRAY[OLD.event_id] ELSE '{}' END;
            ELSIF OLD.status IS DISTINCT FROM NEW.status OR OLD.event_id IS DISTINCT FROM NEW.event_id THEN
                ids := ARRAY[
                    CASE WHEN OLD.status = 'active' THEN OLD.event_id END,
                    CASE WHEN NEW.status = 'active' THEN NEW.event_id END
                ];
            ELSE
                RETURN NULL;
            END IF;
            FOR item IN SELECT id, status, capacity FROM events
                WHERE id = ANY(ids) AND status = 'published'
            LOOP
                PERFORM web_ois_notify_seats(item.id, item.status, item.capacity);
            END LOOP;
            RETURN NULL;
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER registrations_notify_seats
        AFTER INSERT OR UPDATE OF event_id, status OR DELETE ON registrations
        FOR EACH ROW EXECUTE FUNCTION web_ois_registrations_seats()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER registrations_notify_seats ON registrations")
    op.execute("DROP FUNCTION web_ois_registrations_seats()")
    op.execute("DROP TRIGGER events_notify_seats ON events")
    op.execute("DROP FUNCTION web_ois_events_seats()")
    op.execute("DROP FUNCTION web_ois_notify_seats(bigint, text, integer)")
