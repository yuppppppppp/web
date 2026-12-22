"""Notify SSE listeners when an event's availability changes.

Revision ID: 8a4c67f29d11
Revises: 7222c5e25ea9
"""

from typing import Sequence, Union

from alembic import op


revision: str = "8a4c67f29d11"
down_revision: Union[str, Sequence[str], None] = "7222c5e25ea9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION notify_event_seats(target_event_id bigint) RETURNS void
        LANGUAGE plpgsql AS $$
        DECLARE
            event_status text;
            free_seats integer;
        BEGIN
            SELECT e.status, (e.capacity - count(r.id))::integer
              INTO event_status, free_seats
              FROM events AS e
              LEFT JOIN registrations AS r
                ON r.event_id = e.id AND r.status = 'active'
             WHERE e.id = target_event_id
             GROUP BY e.id;

            IF FOUND THEN
                PERFORM pg_notify(
                    'seats',
                    json_build_object(
                        'event_id', target_event_id,
                        'free_seats', free_seats,
                        'status', event_status
                    )::text
                );
            END IF;
        END;
        $$;

        CREATE FUNCTION notify_event_row_change() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            PERFORM notify_event_seats(NEW.id);
            RETURN NEW;
        END;
        $$;

        CREATE FUNCTION notify_registration_row_change() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE target_event_id bigint;
        BEGIN
            IF TG_OP = 'DELETE' THEN
                target_event_id := OLD.event_id;
                PERFORM notify_event_seats(target_event_id);
                RETURN OLD;
            END IF;

            target_event_id := NEW.event_id;
            PERFORM notify_event_seats(target_event_id);
            IF TG_OP = 'UPDATE' AND OLD.event_id <> NEW.event_id THEN
                PERFORM notify_event_seats(OLD.event_id);
            END IF;
            RETURN NEW;
        END;
        $$;

        CREATE TRIGGER events_notify_seats
        AFTER INSERT OR UPDATE ON events
        FOR EACH ROW EXECUTE FUNCTION notify_event_row_change();

        CREATE TRIGGER registrations_notify_seats
        AFTER INSERT OR UPDATE OR DELETE ON registrations
        FOR EACH ROW EXECUTE FUNCTION notify_registration_row_change();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS registrations_notify_seats ON registrations")
    op.execute("DROP TRIGGER IF EXISTS events_notify_seats ON events")
    op.execute("DROP FUNCTION IF EXISTS notify_registration_row_change()")
    op.execute("DROP FUNCTION IF EXISTS notify_event_row_change()")
    op.execute("DROP FUNCTION IF EXISTS notify_event_seats(bigint)")
